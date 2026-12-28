package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.raid.Loudness;
import com.itmecasey.ot.raid.RaidHost;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/**
 * What enemies hear. Shots, blasts, steps, doors and breaking glass reach those near enough, less far through walls, in bad weather and under
 * thunder. Who hears something goes to look and calls its own; a fight only starts once they see somebody.
 */
public final class Hearing {
    /** A player's steps are listened to this often. */
    private static final int STEPS = 10;
    private static final Map<UUID, Long> STEPPED = new WeakHashMap<>();
    /** Armory tells its other noises, and its shots. */
    private static boolean armory;
    private static boolean shots;
    /** Every enemy that is loaded, so that a noise heard across a map asks no chunk for them. */
    static final Set<Fighter> EARS = Collections.newSetFromMap(new WeakHashMap<>());
    private static final Map<UUID, Long> HEARD = new WeakHashMap<>();
    private static final Map<UUID, Long> FIRED = new WeakHashMap<>();
    private static final List<Pending> PENDING = new ArrayList<>();

    private record Pending(UUID player, Vec3 from, SoundEvent sound, float far, int due) {
    }

    private Hearing() {
    }

    /** Takes Operator's Armory's word for its shots and other noises, where its version gives it. */
    public static void init() {
        BarelyCoreEvents.serverTick(Hearing::tick);
        BarelyCoreEvents.serverStopping(server -> {
            PENDING.clear();
            EARS.clear();
        });
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        armory = listen("NoiseListener", "onNoise", args -> noise((ServerLevel) args[0], (LivingEntity) args[1], (Vec3) args[2], (double) args[3]));
        shots = listen("ShotListener", "onShot", args -> shot((ServerLevel) args[0], (LivingEntity) args[1], (Vec3) args[2], (String) args[3], (boolean) args[4], (boolean) args[5],
            (SoundEvent) args[6], (double) args[7]));
    }

    private static boolean listen(String type, String register, Consumer<Object[]> heard) {
        try {
            Class<?> listener = Class.forName("com.itmecasey.oa.api.Armory$" + type);
            Object ours = Proxy.newProxyInstance(listener.getClassLoader(), new Class<?>[] {listener}, (proxy, method, args) -> switch (method.getName()) {
                case "hashCode" -> System.identityHashCode(proxy);
                case "equals" -> proxy == args[0];
                case "toString" -> "Theater's ears";
                default -> {
                    heard.accept(args);
                    yield null;
                }
            });
            Class.forName("com.itmecasey.oa.api.Armory").getMethod(register, listener).invoke(null, ours);
            return true;
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Operator's Armory has no {}: {}", register, e.toString());
            return false;
        }
    }

    /** One of Armory's shots, with what makes it loud or quiet. */
    private static void shot(ServerLevel level, LivingEntity from, Vec3 at, String caliber, boolean suppressed, boolean subsonic, SoundEvent sound, double near) {
        double range = suppressed ? subsonic ? OtConfig.subsonicShot.get() : OtConfig.suppressedShot.get() : switch (Loudness.kind(caliber)) {
            case PISTOL -> OtConfig.pistolShot.get();
            case SHOTGUN -> OtConfig.shotgunShot.get();
            case HEAVY -> OtConfig.heavyShot.get();
            case RIFLE -> OtConfig.rifleShot.get();
        };
        noise(level, from, at, range);
        carry(level, from, at, range, sound, near);
    }

    /** Every game event of the server passes here; most are not noises. */
    public static void gameEvent(ServerLevel level, Holder<GameEvent> event, Vec3 at, @Nullable Entity source, @Nullable BlockState state) {
        LivingEntity from = source instanceof LivingEntity living ? living : null;
        double radius = 0;
        if (event.is(GameEvent.STEP.key()) || event.is(GameEvent.HIT_GROUND.key())) {
            if (!(from instanceof ServerPlayer player) || player.isCrouching() || level.getGameTime() - STEPPED.getOrDefault(player.getUUID(), -100L) < STEPS) {
                return;
            }
            STEPPED.put(player.getUUID(), level.getGameTime());
            radius = OtConfig.footstepNoise.get() * surface(level, player.getOnPos()) * (player.isSprinting() ? OtConfig.sprintNoise.get() : 1);
        } else if (event.is(GameEvent.BLOCK_OPEN.key()) || event.is(GameEvent.BLOCK_CLOSE.key())) {
            radius = OtConfig.doorNoise.get();
        } else if (event.is(GameEvent.BLOCK_DESTROY.key()) && state != null && (state.getSoundType(level, BlockPos.containing(at), null) == SoundType.GLASS || state.is(BlockTags.IMPERMEABLE))) {
            radius = OtConfig.glassNoise.get();
        } else if (event.is(GameEvent.EXPLODE.key())) {
            radius = OtConfig.explosionNoise.get();
            carry(level, from, at, radius, SoundEvents.GENERIC_EXPLODE.value(), 64);
        } else if (event.is(GameEvent.PROJECTILE_SHOOT.key()) && !(shots && from != null && Arms.isGun(from.getMainHandItem()))) {
            radius = OtConfig.rifleShot.get();
        }
        noise(level, from, at, radius);
    }

    /** How loud a step is on this: metal, glass and gravel carry, cloth and snow swallow. */
    private static double surface(ServerLevel level, BlockPos under) {
        SoundType sound = level.getBlockState(under).getSoundType(level, under, null);
        if (sound == SoundType.METAL || sound == SoundType.GLASS || sound == SoundType.GRAVEL || sound == SoundType.CHAIN || sound == SoundType.COPPER) {
            return 1.5;
        }
        return sound == SoundType.WOOL || sound == SoundType.SNOW || sound == SoundType.SAND ? .5 : 1;
    }

    /** A noise that carries this many blocks in the open, made by somebody or nobody. */
    public static void noise(ServerLevel level, @Nullable LivingEntity from, Vec3 at, double radius) {
        // players are only listened for in a raid
        if (!OtConfig.hearing.get() || radius <= 0 || from instanceof ServerPlayer player && (!RaidHost.inRaid(player.getUUID()) || player.isCreative() || player.isSpectator())) {
            return;
        }
        // automatic fire is one noise to them
        if (from != null) {
            Long last = HEARD.get(from.getUUID());
            if (last != null && level.getGameTime() - last < 10 && radius > 100) {
                return;
            }
            HEARD.put(from.getUUID(), level.getGameTime());
        }
        double reach = radius * source(level, at);
        List<Fighter> hearers = new ArrayList<>();
        for (Fighter mob : EARS) {
            if (mob.level() == level && mob.isAlive() && mob != from && mob.getTarget() == null && RaidHost.together(level, at, mob.position())
                // their own side and whoever they do not care about is no news
                && (from == null || mob.attitude(from) != null) && mob.getEyePosition().distanceToSqr(at) <= reach * reach) {
                hearers.add(mob);
            }
        }
        hearers.sort(Comparator.comparingDouble(mob -> mob.distanceToSqr(at)));
        int come = OtConfig.nearSearchers.get();
        int look = OtConfig.middleSearchers.get();
        for (Fighter mob : hearers) {
            double distance = mob.getEyePosition().distanceTo(at);
            double left = reach * muffled(level, mob);
            if (distance > left) {
                continue;
            }
            Loudness.Band band = Loudness.band(distance, left, OtConfig.nearBand.get(), OtConfig.middleBand.get());
            if (band == Loudness.Band.NEAR && come > 0) {
                come--;
                mob.investigate(at);
            } else if (band == Loudness.Band.MIDDLE && look > 0 && mob.moves()) {
                look--;
                mob.investigate(at);
            } else {
                mob.alert(at, band != Loudness.Band.FAR);
            }
        }
    }

    /** What is left of a noise for where it was made: much less indoors, very little underground. */
    private static double source(ServerLevel level, Vec3 at) {
        BlockPos pos = BlockPos.containing(at.add(0, 1, 0));
        double left = 1;
        if (!level.canSeeSky(pos)) {
            boolean under = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, pos.getX(), pos.getZ()) - pos.getY() > 8;
            left = under ? OtConfig.undergroundMuffle.get() : OtConfig.indoorMuffle.get();
        }
        left *= Math.max(0, 1 - (1 - RaidHost.sky(level, at).hearing()) * OtConfig.weatherHearing.get());
        return RaidHost.flash(level, at) ? left * OtConfig.thunderCover.get() : left;
    }

    /** And for where it is heard: less inside walls. Cheap on purpose: only whether the sky is over the ears. */
    private static double muffled(ServerLevel level, Fighter mob) {
        return level.canSeeSky(BlockPos.containing(mob.getEyePosition())) ? 1 : OtConfig.wallMuffle.get();
    }

    // ---- what players hear of it ----

    /** Those too far for the sound itself hear it later, quieter and duller, from where it was. */
    private static void carry(ServerLevel level, @Nullable LivingEntity from, Vec3 at, double range, SoundEvent sound, double near) {
        if (!OtConfig.distantSounds.get() || from != null && level.getGameTime() - FIRED.getOrDefault(from.getUUID(), -10L) < 2) {
            return;
        }
        if (from != null) {
            FIRED.put(from.getUUID(), level.getGameTime());
        }
        double reach = range * source(level, at);
        for (ServerPlayer player : level.players()) {
            double distance = player.position().distanceTo(at);
            if (player != from && distance > near && distance <= reach && PENDING.size() < 512 && RaidHost.inRaid(player.getUUID()) && RaidHost.together(level, at, player.position())) {
                PENDING.add(new Pending(player.getUUID(), at, sound, (float) (distance / reach), level.getServer().getTickCount() + Loudness.delay(distance)));
            }
        }
    }

    private static void tick(MinecraftServer server) {
        if (PENDING.isEmpty()) {
            return;
        }
        int now = server.getTickCount();
        for (Iterator<Pending> all = PENDING.iterator(); all.hasNext();) {
            Pending one = all.next();
            if (one.due > now) {
                continue;
            }
            all.remove();
            ServerPlayer player = server.getPlayerList().getPlayer(one.player);
            if (player == null) {
                continue;
            }
            // played a few steps off, on the side it came from
            Vec3 way = one.from.subtract(player.getEyePosition()).normalize().scale(4);
            Vec3 at = player.getEyePosition().add(way);
            player.connection.send(new ClientboundSoundPacket(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(one.sound), SoundSource.HOSTILE, at.x, at.y, at.z,
                (float) Math.max(.1, (1 - one.far) * OtConfig.distantVolume.get()), Math.max(.5F, .95F - .35F * one.far), player.getRandom().nextLong())); // core-bypass: a sound to one listener
        }
    }
}
