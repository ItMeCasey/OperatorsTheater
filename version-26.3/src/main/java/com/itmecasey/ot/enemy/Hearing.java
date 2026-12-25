package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.raid.RaidHost;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Proxy;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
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
    private static boolean armory;

    private Hearing() {
    }

    /** Takes Operator's Armory's word for how loud its guns are, where its version gives it. */
    public static void init() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Class<?> listener = Class.forName("com.itmecasey.oa.api.Armory$NoiseListener");
            Object ours = Proxy.newProxyInstance(listener.getClassLoader(), new Class<?>[] {listener}, (proxy, method, args) -> switch (method.getName()) {
                case "heard" -> {
                    noise((ServerLevel) args[0], (LivingEntity) args[1], (Vec3) args[2], (double) args[3]);
                    yield null;
                }
                case "hashCode" -> System.identityHashCode(proxy);
                case "equals" -> proxy == args[0];
                default -> "Theater's ears";
            });
            Class.forName("com.itmecasey.oa.api.Armory").getMethod("onNoise", listener).invoke(null, ours);
            armory = true;
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Operator's Armory does not say how loud it is: {}", e.toString());
        }
    }

    /** Every game event of the server passes here; most are not noises. */
    public static void gameEvent(ServerLevel level, Holder<GameEvent> event, Vec3 at, @Nullable Entity source, @Nullable BlockState state) {
        LivingEntity from = source instanceof LivingEntity living ? living : null;
        double radius = 0;
        if (event.is(GameEvent.STEP) || event.is(GameEvent.HIT_GROUND)) {
            if (!(from instanceof ServerPlayer player) || player.isCrouching() || level.getGameTime() - STEPPED.getOrDefault(player.getUUID(), -100L) < STEPS) {
                return;
            }
            STEPPED.put(player.getUUID(), level.getGameTime());
            radius = OtConfig.footstepNoise.get() * surface(level, player.getOnPos()) * (player.isSprinting() ? OtConfig.sprintNoise.get() : 1);
        } else if (event.is(GameEvent.BLOCK_OPEN) || event.is(GameEvent.BLOCK_CLOSE)) {
            radius = OtConfig.doorNoise.get();
        } else if (event.is(GameEvent.BLOCK_DESTROY) && state != null && (state.getSoundType() == SoundType.GLASS || state.is(BlockTags.IMPERMEABLE))) {
            radius = OtConfig.glassNoise.get();
        } else if (event.is(GameEvent.EXPLODE)) {
            radius = OtConfig.explosionNoise.get();
        } else if (event.is(GameEvent.PROJECTILE_SHOOT) && !(armory && from != null && Arms.isGun(from.getMainHandItem()))) {
            radius = OtConfig.gunshotNoise.get();
        }
        noise(level, from, at, radius);
    }

    /** How loud a step is on this: metal, glass and gravel carry, cloth and snow swallow. */
    private static double surface(ServerLevel level, BlockPos under) {
        SoundType sound = level.getBlockState(under).getSoundType();
        if (sound == SoundType.METAL || sound == SoundType.GLASS || sound == SoundType.GRAVEL || sound == SoundType.CHAIN || sound == SoundType.COPPER) {
            return 1.5;
        }
        return sound == SoundType.WOOL || sound == SoundType.SNOW || sound == SoundType.SAND ? .5 : 1;
    }

    /** A noise of this radius in blocks, made by somebody or nobody. */
    public static void noise(ServerLevel level, @Nullable LivingEntity from, Vec3 at, double radius) {
        // players are only listened for in a raid
        if (!OtConfig.hearing.get() || radius <= 0 || from instanceof ServerPlayer player && (!RaidHost.inRaid(player.getUUID()) || player.isCreative() || player.isSpectator())) {
            return;
        }
        if (level.canSeeSky(BlockPos.containing(at.add(0, 1, 0)))) {
            radius *= Math.max(0, 1 - (1 - RaidHost.sky(level, at).hearing()) * OtConfig.weatherHearing.get());
        }
        if (RaidHost.flash(level, at)) {
            radius *= OtConfig.thunderCover.get();
        }
        double reach = radius;
        for (Fighter mob : level.getEntitiesOfClass(Fighter.class, AABB.ofSize(at, reach * 2, Math.min(reach, 48) * 2, reach * 2), one -> one.isAlive() && one != from && one.getTarget() == null)) {
            // their own side and whoever they do not care about is no news
            if (from != null && mob.attitude(from) == null) {
                continue;
            }
            double distance = mob.getEyePosition().distanceTo(at);
            if (distance > reach || distance > reach * muffled(level, mob, at)) {
                continue;
            }
            mob.investigate(at);
        }
    }

    /** What is left of a noise on its way to the ears: less behind a wall, less again behind a thick one or two. */
    private static double muffled(ServerLevel level, Fighter mob, Vec3 at) {
        Vec3 ear = mob.getEyePosition();
        Vec3 source = at.add(0, 1, 0);
        HitResult near = level.clip(new ClipContext(ear, source, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mob));
        if (near.getType() == HitResult.Type.MISS) {
            return 1;
        }
        HitResult far = level.clip(new ClipContext(source, ear, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mob));
        double once = OtConfig.wallMuffle.get();
        return far.getType() != HitResult.Type.MISS && far.getLocation().distanceTo(near.getLocation()) > 3 ? once * once : once;
    }
}
