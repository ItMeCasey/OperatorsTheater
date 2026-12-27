package com.itmecasey.ot.raid;

import net.minecraft.world.item.Item;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.util.Mth;
import java.util.HashSet;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.enemy.NightKit;
import com.itmecasey.ot.map.MapFile;
import com.itmecasey.ot.map.MapGenerator;
import com.itmecasey.ot.map.MapStore;
import com.itmecasey.ot.map.Plots;
import com.itmecasey.ot.raid.MapSettings.Extract;
import com.itmecasey.ot.raid.RaidPayload.State;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Random;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ClientboundSetTimePacket;
import net.minecraft.world.clock.ClockNetworkState;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundGameEventPacket;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** One running raid: its players, its clock and its ways out. */
final class Raid {
    private static final int RESEND = 100;

    static final class Member {
        final UUID id;
        final int squad;
        final Vec3 start;
        String name = "";
        final RaidLog log = new RaidLog();
        /** What their report listed when they lost their connection. */
        java.util.List<AfterPayload.Line> lines = java.util.List.of();
        /** Fallen and watching their squad, or about to once they are back; and whether it has begun. */
        boolean watching;
        boolean watches;
        int watched;
        int watchFor;
        java.util.@Nullable UUID watchedId;

        String name(ServerPlayer mate) {
            return mate.getGameProfile().name();
        }

        /** The kit a scav run started with. */
        java.util.List<net.minecraft.world.ItemStackWithSlot> kit = java.util.List.of();
        /** Whether they are on the map. Before that their start is being loaded, and they are still where they were. */
        boolean there;
        /** The clock when they arrived, and whom they have killed since. */
        int arrived;
        int kills;
        /** Extracted, dead, missing or taken away: this raid is over for them. */
        boolean done;
        /** The body that stands in for a player whose connection is gone. By id, because its chunk may leave memory. */
        @Nullable UUID standIn;
        @Nullable Way in;
        int stood;
        /** Named extract zones this member has already entered in this raid, to throttle {@code ExchangeHooks.reached}. */
        final Set<String> reached = new HashSet<>();
        /** Normalized {@code spot|item} keys this member has already placed in this raid. */
        final Set<String> placedKeys = new HashSet<>();
        /** Currently active item/beacon placement, or null if not planting. */
        @Nullable Planting planting;
        /** How it ended for them, or null while it has not, and where they were last seen. */
        SquadPayload.@Nullable State fate;
        Vec3 seen;
        RaidPayload sent = RaidPayload.OVER;

        Member(UUID id, int squad, Vec3 start) {
            this.id = id;
            this.squad = squad;
            this.start = start;
            this.seen = start;
        }
    }

    static final class Planting {
        final String spotId;
        final String itemId;
        final Identifier itemKey;
        final Vec3 worldPos;
        final double cancelDistance;
        int elapsed;
        final int total;

        Planting(String spotId, String itemId, Identifier itemKey, Vec3 worldPos, double cancelDistance, int total) {
            this.spotId = spotId;
            this.itemId = itemId;
            this.itemKey = itemKey;
            this.worldPos = worldPos;
            this.cancelDistance = cancelDistance;
            this.total = total;
        }
    }

    record PlacedMarker(Vec3 worldPos, String spotId, String itemId) {
    }

    /** Spots where a player has successfully placed a task item/beacon in this raid. */
    private final List<PlacedMarker> placedMarkers = new ArrayList<>();

    static final class Way {
        final Extract extract;
        /** Whether it can be used at all in this raid. */
        final boolean there;
        /** Ticks until a paid one leaves; -1 before it is paid. */
        int leaves = -1;
        boolean gone;
        /** Whether its lever is on. Looked up once a second, because the lever's chunk may have to be loaded for it. */
        boolean powered;

        Way(Extract extract, boolean there) {
            this.extract = extract;
            this.there = there;
        }
    }

    final UUID id;
    /** A free run with a drawn kit instead of the player's own gear. */
    final boolean scav;
    /** The tactical time preset selected for this raid. */
    final RaidTime time;
    /** The minute of the day it started at. */
    final int started;
    /** Squad-ready gate keeping the raid frozen until all connected members load in. */
    private DeploySync deploySync = new DeploySync(List.of());
    private final Map<UUID, Vec3> freezePos = new HashMap<>();
    /** What the night changes on this map. */
    final Night night;
    final ServerLevel level;
    final Identifier map;
    final MapSettings settings;
    final int cornerX;
    final int cornerZ;
    final int width;
    final int length;
    final Map<UUID, Member> members = new LinkedHashMap<>();
    /** The body of every player who fell, and the stand-in of who is away, for what was insured on them. */
    final Map<UUID, net.minecraft.world.entity.decoration.Mannequin> bodies = new HashMap<>();
    /** The places for loot this raid fills, drawn when it was opened. */
    final LootSpots loot;
    /** How many ticks it lasts. */
    final int duration;
    /** Those that are not handed over yet, because their chunk was not loaded so far. */
    final Map<ChunkPos, LootSpots> waiting;
    final List<Way> ways = new ArrayList<>();
    /** The doors someone has unlocked. */
    private final Set<BlockPos> unlocked = new HashSet<>();
    /** Keys that are still to be laid down, by where. */
    private final Map<Vec3, Item> keys = new HashMap<>();
    final RaidEnemies enemies;
    int ticksLeft;
    private final Random random = new Random();
    final Mood mood;
    /** The kind of weather now, and what that kind is. */
    String weather;
    Sky sky;
    /** Ticks until the weather is drawn again, until the next lightning, and for how long its flash still lights. */
    private int change;
    private int strike;
    int flash;
    /** Ticks until each of the mood's sounds is heard again. */
    private final int[] quiet;

    Raid(Ticket ticket, ServerLevel level, MapSettings settings, int plot) {
        this.id = ticket.raid();
        this.scav = ticket.scav();
        this.time = ticket.time() == null ? (ticket.night() ? RaidTime.SLOT_B : RaidTime.SLOT_A) : ticket.time();
        this.level = level;
        this.map = MapGenerator.mapOf(level);
        this.night = Night.of(map);
        this.started = Math.floorMod(ticket.startMinute(), RaidTime.MINUTES_PER_DAY);
        this.settings = settings;
        this.cornerX = Plots.mapX(plot) * 16;
        this.cornerZ = Plots.mapZ(plot) * 16;
        MapFile file = MapStore.of(level.getServer()).get(map).orElseThrow();
        this.width = file.width() * 16;
        this.length = file.length() * 16;
        this.duration = (int) Math.max(1200, settings.minutes() * 1200 * OtConfig.raidLength.get());
        this.ticksLeft = duration;
        List<MapSettings.Spawn> spawns = new ArrayList<>(settings.spawns());
        Collections.shuffle(spawns, new Random(level.getRandom().nextLong()));
        for (int squad = 0; squad < ticket.squads().size(); squad++) {
            Vec3 start = spawns.get(squad % spawns.size()).pos();
            for (UUID player : ticket.squads().get(squad)) {
                members.put(player, new Member(player, squad, start));
            }
        }
        LootSpots spots = Markers.loot(level.getServer(), map);
        this.loot = spots == null ? new LootSpots(Map.of(), List.of(), List.of()) : spots.pick(new Random(level.getRandom().nextLong()), OtConfig.lootAmount.get() * (RaidClock.night(started) ? night.loot() * OtConfig.nightLoot.get() : 1));
        this.waiting = loot.byChunk(cornerX, cornerZ);
        // a key lies where something loose could, anywhere on the map, whether or not this raid puts loot there
        // never behind a locked door, and each at a place of its own
        List<LootSpots.Loose> open = new ArrayList<>(spots == null ? List.of() : spots.loose().stream().filter(spot -> !spot.area().startsWith("locked_")).toList());
        for (MapSettings.Lock lock : settings.locks()) {
            if (!open.isEmpty() && level.getRandom().nextFloat() < lock.chance() * OtConfig.keyChance.get()) {
                keys.put(world(open.remove(level.getRandom().nextInt(open.size())).pos()), lock.key());
            }
        }
        this.enemies = new RaidEnemies(this);
        this.mood = Mood.Loader.all.getOrDefault(map, Mood.NONE);
        this.weather = Mood.forecast(map, level.getServer().overworld().getGameTime());
        this.sky = Sky.of(weather);
        Wind.blow(level, sky);
        this.change = nextChange();
        this.quiet = mood.sounds().stream().mapToInt(sound -> sound.wait(random)).toArray();
        boolean any = false;
        for (Extract extract : settings.extracts()) {
            boolean there = level.getRandom().nextFloat() < extract.chance() * OtConfig.extractChance.get();
            any |= there;
            ways.add(new Way(extract, there));
        }
        if (!any) {
            // never a raid nobody can leave
            Way first = ways.removeFirst();
            ways.addFirst(new Way(first.extract, true));
        }
    }

    Vec3 world(Vec3 local) {
        return local.add(cornerX, 0, cornerZ);
    }

    float yaw(Member member) {
        return settings.spawns().stream().filter(spawn -> spawn.pos().equals(member.start)).findFirst().map(MapSettings.Spawn::yaw).orElse(0f);
    }

    boolean over() {
        return ticksLeft <= 0 || members.values().stream().allMatch(member -> member.done);
    }

    private @Nullable ServerPlayer player(Member member) {
        ServerPlayer player = level.getServer().getPlayerList().getPlayer(member.id);
        return player != null && player.level() == level && player.isAlive() ? player : null;
    }

    /** Gives the loot mod the places in chunks that are loaded by now, or fills them without one. */
    void placeLoot() {
        keys.entrySet().removeIf(key -> {
            Vec3 at = key.getKey();
            if (level.getChunkSource().getChunkNow(Mth.floor(at.x) >> 4, Mth.floor(at.z) >> 4) == null) {
                return false;
            }
            ItemEntity lying = new ItemEntity(level, at.x, at.y + 0.1, at.z, FoundInRaid.mark(new ItemStack(key.getValue())), 0, 0, 0);
            lying.setUnlimitedLifetime();
            level.addFreshEntity(lying);
            return true;
        });
        for (ChunkPos at : List.copyOf(waiting.keySet())) {
            if (level.getChunkSource().getChunkNow(at.x(), at.z()) != null) {
                LootSpots here = waiting.remove(at);
                if (RaidLoot.wanted()) {
                    RaidLoot.place(level, id, map, List.copyOf(here.containers()), List.copyOf(here.loose()));
                    // Only spawn safehouse parts in chunks/spots without duplicate loose stacking:
                    // offset slightly via SimpleLoot.parts avoids stacking two entities at the exact same spot.
                    SimpleLoot.parts(level, here.loose());
                } else {
                    SimpleLoot.place(level, here.containers(), here.loose());
                }
            }
        }
    }

    /** Whether this player may move the locked door at this place in the level: it is unlocked, or they carry its key and unlock it now. */
    boolean opens(ServerPlayer player, BlockPos pos) {
        if (unlocked.contains(pos)) {
            return true;
        }
        MapSettings.Lock lock = settings.locks().stream().filter(l -> l.at().offset(cornerX, 0, cornerZ).equals(pos)).findFirst().orElse(null);
        if (lock == null) {
            return false;
        }
        if (!player.getInventory().hasAnyMatching(stack -> stack.is(lock.key()))) {
            player.sendOverlayMessage(Component.translatable("ot.raid.locked", new ItemStack(lock.key()).getHoverName()));
            return false;
        }
        unlocked.add(pos);
        com.itmecasey.ot.progress.Tracker.add(player.getUUID(), "doors.unlocked", 1);
        return true;
    }

    /** The minute of the day it is in this raid. */
    int minute() {
        return RaidClock.after(started, (long) duration - ticksLeft, OtConfig.raidClockRate.get());
    }

    boolean dark() {
        return RaidClock.night(minute());
    }

    void initDeploySync() {
        this.deploySync = new DeploySync(members.keySet());
    }

    boolean frozen() {
        return !deploySync.started();
    }

    void memberReady(ServerPlayer player) {
        if (!frozen() || !deploySync.isExpected(player.getUUID())) {
            return;
        }
        DeploySync.Counts before = deploySync.counts();
        boolean transitioned = deploySync.markReady(player.getUUID());
        DeploySync.Counts after = deploySync.counts();
        if (transitioned) {
            unfreezeAndStart();
        } else if (after.ready() != before.ready() || after.expected() != before.expected()) {
            broadcastSync(true, after.ready(), after.expected(), 0);
        }
    }

    void memberDisconnected(UUID id) {
        if (!frozen()) {
            return;
        }
        freezePos.remove(id);
        boolean transitioned = deploySync.removeMember(id);
        DeploySync.Counts after = deploySync.counts();
        if (transitioned) {
            unfreezeAndStart();
        } else if (after.expected() > 0) {
            broadcastSync(true, after.ready(), after.expected(), 0);
        }
    }

    private static void setFrozenState(ServerPlayer player, boolean frozen) {
        if (player.getAbilities().invulnerable != frozen) {
            player.getAbilities().invulnerable = frozen;
            player.onUpdateAbilities();
        }
    }

    private void unfreezeAndStart() {
        DeploySync.Counts counts = deploySync.counts();
        freezePos.clear();
        for (Member member : members.values()) {
            ServerPlayer player = member.done ? null : player(member);
            if (player != null) {
                setFrozenState(player, false);
                sendWeather(player);
                tell(member, player);
            }
        }
        broadcastSync(false, counts.ready(), counts.expected(), RaidSyncPayload.DEFAULT_FADE_MS);
    }

    private void broadcastSync(boolean waiting, int readyCount, int expectedCount, int fadeMs) {
        RaidSyncPayload payload = new RaidSyncPayload(waiting, readyCount, expectedCount, fadeMs);
        for (Member member : members.values()) {
            ServerPlayer player = member.done ? null : level.getServer().getPlayerList().getPlayer(member.id);
            if (player != null && player.level() == level) {
                BarelyCorePayloads.sendToPlayer(player, payload);
            }
        }
    }

    /** The sky of this raid, to one player alone. */
    private void sendClock(ServerPlayer player) {
        int rate = OtConfig.raidClockRate.get();
        long dayTicks = ticksLeft == duration ? RaidTime.dayTickForMinute(started) : RaidClock.dayTicks(minute());
        float dayRate = frozen() ? 0F : RaidClock.dayRate(rate);
        level.registryAccess().lookupOrThrow(Registries.WORLD_CLOCK).get(Ids.id("raid")).ifPresent(clock -> player.connection.send(
            new ClientboundSetTimePacket(level.getServer().overworld().getGameTime(), Map.of(clock, new ClockNetworkState(dayTicks, 0, dayRate)))));
    }

    void tick() {
        if (ticksLeft % 5 == 0 && !(waiting.isEmpty() && keys.isEmpty())) {
            placeLoot();
        }
        bring();
        if (frozen()) {
            for (Member member : members.values()) {
                ServerPlayer player = member.done || !member.there ? null : player(member);
                if (player != null) {
                    setFrozenState(player, true);
                    player.setDeltaMovement(Vec3.ZERO);
                    Vec3 anchor = freezePos.getOrDefault(member.id, player.position());
                    if (player.position().distanceToSqr(anchor) > 0.0025) {
                        player.teleportTo(level, anchor.x, anchor.y, anchor.z, Set.of(), player.getYRot(), player.getXRot(), true);
                    }
                }
            }
            return;
        }
        ticksLeft--;
        keepStandIns();
        enemies.tick();
        atmosphere();
        if (ticksLeft % 10 == 0) {
            tellSquads();
        }
        for (Way way : ways) {
            if (way.leaves > 0) {
                way.leaves--;
            }
            if (ticksLeft % 20 == 0 && way.there && !way.gone && way.extract.lever().isPresent()) {
                power(way, way.extract.lever().get());
            }
            if (way.there && !way.gone && way.extract.chance() < 1 && ticksLeft % 10 == 0) {
                Vec3 at = world(way.extract.middle());
                level.sendParticles(ParticleTypes.CAMPFIRE_SIGNAL_SMOKE, at.x, at.y + 0.5, at.z, 1, 0.1, 0.1, 0.1, 0.01);
            }
        }
        for (Member member : members.values()) {
            ServerPlayer player = member.done || !member.there ? null : player(member);
            if (player != null) {
                keepInside(player);
                tickPlanting(member, player);
                leave(member, player);
                if (!member.done) {
                    tell(member, player);
                }
            } else if (member.planting != null) {
                member.planting = null;
            }
        }
        if (ticksLeft % 10 == 0 && !placedMarkers.isEmpty()) {
            pulsePlacedMarkers();
        }
        for (Way way : ways) {
            if (way.leaves == 0) {
                way.leaves = -1;
                way.gone = true;
            }
        }
    }

    /** A stand-in stays alive to the world with nobody near: it bleeds on, and leaving is no way to stop that. */
    private void keepStandIns() {
        for (Member member : members.values()) {
            net.minecraft.world.entity.decoration.Mannequin standIn = member.done || member.standIn == null ? null : bodies.get(member.id);
            if (standIn != null) {
                level.getChunkSource().addTicketWithRadius(TicketType.ENDER_PEARL, standIn.chunkPosition(), 2);
            }
        }
    }

    /** Everybody is told how the rest of their squad is, also those who fell or got out. */
    private void tellSquads() {
        for (Member member : members.values()) {
            ServerPlayer player = member.done || !member.there ? null : player(member);
            if (player == null) {
                continue;
            }
            List<SquadPayload.Mate> mates = members.values().stream().filter(other -> other != member && other.squad == member.squad && other.there).map(this::mate).toList();
            if (!mates.isEmpty()) {
                BarelyCorePayloads.sendToPlayer(player, new SquadPayload(mates));
            }
        }
    }

    private SquadPayload.Mate mate(Member member) {
        ServerPlayer player = member.done ? null : player(member);
        net.minecraft.world.entity.LivingEntity body = player;
        if (body == null && member.standIn != null && level.getEntity(member.standIn) instanceof net.minecraft.world.entity.LivingEntity standIn) {
            body = standIn;
        }
        if (body != null) {
            member.seen = body.position();
        }
        SquadPayload.State state = member.done ? member.fate == null ? SquadPayload.State.OUT : member.fate : player == null ? SquadPayload.State.AWAY : SquadPayload.State.HERE;
        BlockPos at = BlockPos.containing(member.seen);
        return new SquadPayload.Mate(member.id, member.name, state, body == null ? 0 : Math.clamp(body.getHealth() / body.getMaxHealth(), 0, 1), at.getX(), at.getY(), at.getZ());
    }

    /** The raid's weather is told to each player alone, again and again because the server's own would take its place. */
    private void atmosphere() {
        List<ServerPlayer> here = members.values().stream().filter(member -> member.there && !member.done).map(this::player).filter(Objects::nonNull).toList();
        if (--change <= 0) {
            change = nextChange();
            weather = mood.draw(random);
            sky = Sky.of(weather);
            Wind.blow(level, sky);
            here.forEach(this::sendWeather);
        }
        lightning(here);
        if (ticksLeft % 40 == 0) {
            here.forEach(this::sendWeather);
        }
        for (int i = 0; i < quiet.length; i++) {
            if (--quiet[i] > 0) {
                continue;
            }
            Mood.Sound sound = mood.sounds().get(i);
            quiet[i] = sound.wait(random);
            double angle = random.nextDouble() * Math.PI * 2;
            // everybody hears it from the same side, at the same distance
            double dx = Math.cos(angle) * sound.distance();
            double dz = Math.sin(angle) * sound.distance();
            long seed = random.nextLong();
            for (ServerPlayer player : here) {
                player.connection.send(new ClientboundSoundPacket(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(sound.sound()), SoundSource.AMBIENT, player.getX() + dx, player.getY() + 2, player.getZ() + dz,
                    Math.max(sound.volume(), sound.volume() * sound.distance() / 12), sound.pitch(), seed));
            }
        }
    }

    /** Between the least and the most minutes the server says. */
    private int nextChange() {
        int least = OtConfig.weatherChangeMin.get();
        return 1200 * least + level.getRandom().nextInt(1200 * Math.max(0, OtConfig.weatherChangeMax.get() - least) + 1);
    }

    /** A strike out of doors near one of them: seen, heard and lighting everything for a moment. */
    private void lightning(List<ServerPlayer> here) {
        if (flash > 0) {
            flash--;
        }
        if (sky.lightning().size() < 2 || here.isEmpty() || OtConfig.lightningRate.get() <= 0 || --strike > 0) {
            return;
        }
        strike = (int) (20 * (sky.lightning().get(0) + random.nextInt(Math.max(1, sky.lightning().get(1) - sky.lightning().get(0) + 1))) / OtConfig.lightningRate.get());
        ServerPlayer near = here.get(random.nextInt(here.size()));
        double angle = random.nextDouble() * Math.PI * 2;
        double far = 24 + random.nextInt(48);
        int x = (int) Math.clamp(near.getX() + Math.cos(angle) * far, cornerX, cornerX + width - 1);
        int z = (int) Math.clamp(near.getZ() + Math.sin(angle) * far, cornerZ, cornerZ + length - 1);
        if (level.getChunkSource().getChunkNow(x >> 4, z >> 4) == null) {
            return;
        }
        Vec3 ground = new Vec3(x + .5, level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z), z + .5);
        flash = 10;
        ArcFx.strike(level, ground.add(0, 60, 0), ground);
        long seed = random.nextLong();
        for (ServerPlayer player : here) {
            player.connection.send(new ClientboundSoundPacket(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(SoundEvents.LIGHTNING_BOLT_THUNDER), SoundSource.WEATHER,
                ground.x, ground.y, ground.z, 16, .8F + random.nextFloat() * .3F, seed));
            if (level.canSeeSky(BlockPos.containing(player.getEyePosition()))) {
                // night vision blooms
                ArcFx.flash(player, (float) (OtConfig.lightningFlash.get() * (NightKit.nightVision(player) ? .9 : .35)));
            }
        }
    }

    void sendWeather(ServerPlayer player) {
        BarelyCorePayloads.sendToPlayer(player, new SkyPayload(sky.clouds(), (float) (sky.fog() * OtConfig.fogDistance.get()), sky.falls(), sky.rain(), sky.thunder()));
        sendClock(player);
        // In MC 26.3 START_RAINING sets rainLevel=0 and STOP_RAINING sets rainLevel=1, so sending them periodically
        // causes rain to flash off/on every sync cycle. RAIN_LEVEL_CHANGE/THUNDER_LEVEL_CHANGE set oRainLevel=rainLevel directly.
        player.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.RAIN_LEVEL_CHANGE, sky.rain()));
        player.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.THUNDER_LEVEL_CHANGE, sky.thunder()));
    }

    private void keepInside(ServerPlayer player) {
        double x = Math.clamp(player.getX(), cornerX + 0.3, cornerX + width - 0.3);
        double z = Math.clamp(player.getZ(), cornerZ + 0.3, cornerZ + length - 0.3);
        if (x != player.getX() || z != player.getZ()) {
            player.teleportTo(x, player.getY(), z);
        }
    }

    private void leave(Member member, ServerPlayer player) {
        Vec3 local = player.position().subtract(cornerX, 0, cornerZ);
        Way in = ways.stream().filter(way -> way.extract.contains(local) && state(way, player) == State.OPEN || way.leaves >= 0 && way.extract.contains(local)).findFirst().orElse(null);
        if (in != member.in) {
            member.in = in;
            member.stood = 0;
            if (in != null && member.reached.add(in.extract.id())) {
                com.itmecasey.ot.progress.ExchangeHooks.reached(member.id, in.extract.id(), map);
            }
        }
        if (in == null) {
            return;
        }
        member.stood++;
        if (left(member, player) <= 0) {
            RaidHost.extracted(this, member, player);
        }
    }

    /** Ticks until the way out a member stands in takes them. */
    private int left(Member member, ServerPlayer player) {
        return member.in.extract.price().isPresent() ? member.in.leaves : (int) (member.in.extract.seconds() * OtConfig.extractTime.get() * 20 * (1 - skill(player, "raid.extract_time"))) - member.stood;
    }

    private double skill(ServerPlayer player, String effect) {
        return com.itmecasey.ot.progress.Progress.bonus(level.getServer(), player.getUUID(), effect);
    }

    /** A price after what a player's skill takes off it. */
    private int price(ServerPlayer player, int full) {
        return Math.max(1, (int) Math.round(full * OtConfig.extractPrice.get() * (1 - skill(player, "raid.extract_price"))));
    }

    private State state(Way way, ServerPlayer player) {
        if (way.gone) {
            return State.GONE;
        }
        if (!way.there) {
            return State.UNKNOWN;
        }
        if (way.extract.lever().isPresent() && !way.powered) {
            return State.NO_POWER;
        }
        if (way.extract.key().isPresent() && !player.getInventory().contains(stack -> stack.is(way.extract.key().get()))) {
            return State.NEEDS_KEY;
        }
        if (way.extract.price().isPresent()) {
            return way.leaves >= 0 ? State.WAITING : State.NEEDS_PRICE;
        }
        return State.OPEN;
    }

    /** A lever can only be switched by somebody near it, so while its chunk is away it stays as it was: nothing waits for the chunk. */
    private void power(Way way, BlockPos local) {
        BlockPos at = local.offset(cornerX, 0, cornerZ);
        LevelChunk chunk = level.getChunkSource().getChunkNow(at.getX() >> 4, at.getZ() >> 4);
        if (chunk != null) {
            way.powered = chunk.getBlockState(at).getValueOrElse(BlockStateProperties.POWERED, false);
        }
    }

    /** What the client is told in place of an item when the price is money. */
    static final String SCRIP = "scrip";

    private static boolean scrip(MapSettings.Price price) {
        return price.scrip() > 0 && Scrip.there();
    }

    /** A player used an item: pays for the way out they stand in, when that is its price. */
    boolean pay(ServerPlayer player, ItemStack held) {
        Vec3 local = player.position().subtract(cornerX, 0, cornerZ);
        for (Way way : ways) {
            MapSettings.Price price = way.extract.price().orElse(null);
            if (price == null || !way.extract.contains(local) || state(way, player) != State.NEEDS_PRICE) {
                continue;
            }
            if (scrip(price)) {
                if (!Scrip.is(held) || !Scrip.pay(player, price(player, price.scrip()))) {
                    continue;
                }
                way.leaves = (int) Math.max(1, way.extract.seconds() * 20 * OtConfig.extractTime.get());
                return true;
            }
            if (!held.is(price.item())) {
                continue;
            }
            Inventory inventory = player.getInventory();
            int owed = price(player, price.count());
            if (inventory.countItem(price.item()) < owed) {
                return false;
            }
            for (int slot = 0; slot < inventory.getContainerSize() && owed > 0; slot++) {
                if (inventory.getItem(slot).is(price.item())) {
                    owed -= inventory.removeItem(slot, owed).getCount();
                }
            }
            way.leaves = (int) Math.max(1, way.extract.seconds() * 20 * OtConfig.extractTime.get());
            return true;
        }
        return false;
    }

    /** Whether a player's sense for the map tells them about a way out they have not seen. */
    private boolean known(Way way, ServerPlayer player) {
        return player.position().distanceTo(world(way.extract.middle())) <= skill(player, "raid.intel");
    }

    /** Players are told when something changed and now and then to keep the clock right, not every tick. */
    void tell(Member member, ServerPlayer player) {
        int intelMarks = com.itmecasey.ot.safehouse.Safehouse.radioMarks(player);
        int[] revealed = {0};
        // a flare can be seen, so ways that are not there every time stay unknown until somebody looks (or Radio intel reveals them)
        List<RaidPayload.Way> list = ways.stream().map(way -> {
            boolean unknown = way.extract.chance() < 1 && way != member.in && !way.gone && !known(way, player);
            if (unknown && revealed[0] < intelMarks) {
                revealed[0]++;
                unknown = false;
            }
            State state = unknown ? State.UNKNOWN : state(way, player);
            return switch (state) {
                case NEEDS_KEY -> new RaidPayload.Way(way.extract.id(), state, BuiltInRegistries.ITEM.getKey(way.extract.key().orElseThrow()).toString(), 1);
                case NEEDS_PRICE -> scrip(way.extract.price().orElseThrow()) ? new RaidPayload.Way(way.extract.id(), state, SCRIP, price(player, way.extract.price().orElseThrow().scrip()))
                    : new RaidPayload.Way(way.extract.id(), state, BuiltInRegistries.ITEM.getKey(way.extract.price().orElseThrow().item()).toString(), price(player, way.extract.price().orElseThrow().count()));
                default -> new RaidPayload.Way(way.extract.id(), state, "", 0);
            };
        }).toList();
        String leaving = member.in == null ? "" : member.in.extract.id();
        if (ticksLeft % RESEND == 0 || !list.equals(member.sent.ways()) || !leaving.equals(member.sent.leaving()) || intelMarks != member.sent.intelMarks() || member.sent.ticksLeft() < 0) {
            member.sent = new RaidPayload(map.toString(), ticksLeft, list, leaving, member.in == null ? 0 : Math.max(0, left(member, player)), intelMarks, scav);
            BarelyCorePayloads.sendToPlayer(player, member.sent);
        }
    }

    /**
     * Takes those who are still outside to their start as soon as it is there. Asking for it each tick keeps it coming, and the server
     * never stands still for it.
     */
    void bring() {
        for (Member member : List.copyOf(members.values())) {
            if (member.there || member.done) {
                continue;
            }
            ChunkPos start = ChunkPos.containing(BlockPos.containing(world(member.start)));
            level.getChunkSource().addTicketWithRadius(TicketType.ENDER_PEARL, start, 1);
            ServerPlayer player = level.getServer().getPlayerList().getPlayer(member.id);
            if (player != null && player.isAlive() && level.getChunkSource().getChunkNow(start.x(), start.z()) != null) {
                // what is on the cursor or in a crafting grid goes back into the inventory first
                player.closeContainer();
                player.stopRiding();
                if (Vault.of(level.getServer()).deposit(player, id, scav)) {
                    if (scav) {
                        ScavRuns.equip(player);
                        member.kit = Vault.carried(player);
                        ScavRuns.of(level.getServer()).went(member.id);
                    }
                    arrive(member, player);
                } else {
                    members.remove(member.id);
                }
            }
        }
    }

    private void arrive(Member member, ServerPlayer player) {
        member.there = true;
        member.log.start(player);
        member.name = player.getGameProfile().name();
        member.arrived = ticksLeft;
        member.sent = RaidPayload.OVER;
        player.setGameMode(GameType.ADVENTURE);
        Vec3 at = world(member.start);
        long before = members.values().stream().takeWhile(other -> other != member).filter(other -> other.squad == member.squad).count();
        // side by side, so that a squad does not start inside each other
        double angle = before * Math.PI / 3;
        double out = before == 0 ? 0 : 1;
        Vec3 beside = at.add(Math.cos(angle) * out, 0, Math.sin(angle) * out);
        if (!level.noCollision(player.getType().getDimensions().makeBoundingBox(beside))) {
            beside = at;
        }
        player.teleportTo(level, beside.x, beside.y, beside.z, Set.of(), yaw(member), 0, true);
        if (frozen()) {
            freezePos.put(member.id, beside);
            setFrozenState(player, true);
            player.setDeltaMovement(Vec3.ZERO);
            DeploySync.Counts counts = deploySync.counts();
            BarelyCorePayloads.sendToPlayer(player, new RaidSyncPayload(true, counts.ready(), counts.expected(), 0));
        }
        com.itmecasey.ot.safehouse.Safehouse.applyRaidBonuses(player);
        player.sendSystemMessage(Component.translatable("ot.raid.deployed", name(map)));
        sendMap(player);
        sendWeather(player);
        tell(member, player);
    }

    /** Begins a 5-second task-item or beacon placement at {@code spotId}. */
    void startPlace(ServerPlayer player, String spotId, String itemId) {
        Member member = members.get(player.getUUID());
        if (member == null || member.done || !member.there || !player.isAlive()) {
            return;
        }
        Identifier itemKey = Identifier.tryParse(itemId);
        if (itemKey == null) {
            return;
        }
        Item item = BuiltInRegistries.ITEM.getOptional(itemKey).orElse(null);
        if (item == null) {
            return;
        }
        MapSettings.PlaceSpot spot = settings.effectivePlaceSpots().stream()
            .filter(candidate -> candidate.id().equalsIgnoreCase(spotId))
            .findFirst().orElse(null);
        if (spot == null) {
            return;
        }
        Vec3 worldPos = world(spot.pos());
        if (!PlaceState.withinRadius(player.getX(), player.getY(), player.getZ(), worldPos.x, worldPos.y, worldPos.z, spot.radius() + 1.0)) {
            return;
        }
        String dedupKey = PlaceState.placementKey(spot.id(), itemKey.toString());
        if (member.placedKeys.contains(dedupKey)) {
            player.sendOverlayMessage(Component.translatable("ot.raid.place.already", new ItemStack(item).getHoverName()));
            return;
        }
        if (!hasItem(player, item)) {
            player.sendOverlayMessage(Component.translatable("ot.raid.place.missing", new ItemStack(item).getHoverName()));
            return;
        }
        if (member.planting != null && PlaceState.placementKey(member.planting.spotId, member.planting.itemId).equals(dedupKey)) {
            return;
        }
        double cancelDist = Math.max(PlaceState.CANCEL_DISTANCE, spot.radius() + 1.0);
        member.planting = new Planting(spot.id(), itemKey.toString(), itemKey, worldPos, cancelDist, PlaceState.PLANT_TICKS);
        sendPlantProgress(player, member.planting, item);
    }

    private void tickPlanting(Member member, ServerPlayer player) {
        Planting planting = member.planting;
        if (planting == null) {
            return;
        }
        Item item = BuiltInRegistries.ITEM.getOptional(planting.itemKey).orElse(null);
        boolean cancelled = item == null
            || PlaceState.shouldCancel(player.getX(), player.getY(), player.getZ(),
                planting.worldPos.x, planting.worldPos.y, planting.worldPos.z,
                planting.cancelDistance, player.isAlive())
            || !hasItem(player, item);
        int nextElapsed = planting.elapsed + 1;
        PlaceState.Step step = PlaceState.step(nextElapsed, planting.total, cancelled);
        if (step == PlaceState.Step.CANCELLED) {
            member.planting = null;
            player.sendOverlayMessage(Component.translatable("ot.raid.place.cancelled"));
            return;
        }
        planting.elapsed = nextElapsed;
        if (step == PlaceState.Step.TICKING) {
            if (planting.elapsed % 4 == 0) {
                sendPlantProgress(player, planting, item);
            }
            return;
        }
        // Complete: consume 1 matching item (main hand first, then inventory)
        if (!consumeOne(player, item)) {
            member.planting = null;
            player.sendOverlayMessage(Component.translatable("ot.raid.place.missing", new ItemStack(item).getHoverName()));
            return;
        }
        member.planting = null;
        member.placedKeys.add(PlaceState.placementKey(planting.spotId, planting.itemId));
        placedMarkers.add(new PlacedMarker(planting.worldPos, planting.spotId, planting.itemId));
        level.sendParticles(ParticleTypes.END_ROD, planting.worldPos.x, planting.worldPos.y + 0.6, planting.worldPos.z, 12, 0.25, 0.3, 0.25, 0.02);
        level.playSound(null, planting.worldPos.x, planting.worldPos.y, planting.worldPos.z,
            SoundEvents.EXPERIENCE_ORB_PICKUP, SoundSource.PLAYERS, 0.7f, 1.2f);
        player.sendOverlayMessage(Component.translatable("ot.raid.place.done", new ItemStack(item).getHoverName(), prettySpot(planting.spotId)));
        com.itmecasey.ot.progress.ExchangeHooks.placed(member.id, planting.itemKey, planting.spotId, map);
    }

    private void sendPlantProgress(ServerPlayer player, Planting planting, Item item) {
        double pct = PlaceState.progress(planting.elapsed, planting.total);
        String left = String.format(Locale.ROOT, "%.1f", PlaceState.secondsLeft(planting.elapsed, planting.total));
        String bar = PlaceState.progressBar(pct, 10);
        player.sendOverlayMessage(Component.translatable("ot.raid.place.planting", new ItemStack(item).getHoverName(), left, bar));
    }

    private void pulsePlacedMarkers() {
        double angleOffset = (ticksLeft / 10.0) * 0.45;
        for (PlacedMarker marker : placedMarkers) {
            Vec3 pos = marker.worldPos();
            if (level.getChunkSource().getChunkNow(Mth.floor(pos.x) >> 4, Mth.floor(pos.z) >> 4) == null) {
                continue;
            }
            for (int i = 0; i < 6; i++) {
                double a = angleOffset + (Math.PI * 2.0 * i) / 6.0;
                double px = pos.x + Math.cos(a) * 0.75;
                double pz = pos.z + Math.sin(a) * 0.75;
                level.sendParticles(ParticleTypes.END_ROD, px, pos.y + 0.25, pz, 1, 0.0, 0.03, 0.0, 0.0);
            }
        }
    }

    private static boolean hasItem(ServerPlayer player, Item item) {
        if (player.getMainHandItem().is(item)) {
            return true;
        }
        return player.getInventory().contains(stack -> stack.is(item));
    }

    private static boolean consumeOne(ServerPlayer player, Item item) {
        ItemStack main = player.getMainHandItem();
        if (main.is(item) && !main.isEmpty()) {
            main.shrink(1);
            player.getInventory().setChanged();
            return true;
        }
        Inventory inv = player.getInventory();
        for (int slot = 0; slot < inv.getContainerSize(); slot++) {
            ItemStack stack = inv.getItem(slot);
            if (stack.is(item) && !stack.isEmpty()) {
                stack.shrink(1);
                inv.setChanged();
                return true;
            }
        }
        return false;
    }

    private static Component prettySpot(String id) {
        String pretty = id.replace('_', ' ');
        return pretty.isEmpty() ? Component.literal(id) : Component.literal(Character.toUpperCase(pretty.charAt(0)) + pretty.substring(1));
    }

    /** What the player's map screen needs. */
    void sendMap(ServerPlayer player) {
        List<MapPayload.Spot> spots = ways.stream().map(way -> {
            Vec3 middle = way.extract.middle();
            return new MapPayload.Spot(way.extract.id(), (int) middle.x, (int) middle.y, (int) middle.z);
        }).toList();
        List<MapPayload.PlaceSpot> placeSpots = settings.effectivePlaceSpots().stream()
            .map(spot -> new MapPayload.PlaceSpot(spot.id(), spot.pos().x, spot.pos().y, spot.pos().z, spot.radius(), settings.isExplicitPlaceSpot(spot.id())))
            .toList();
        BarelyCorePayloads.sendToPlayer(player, new MapPayload(map.toString(), cornerX, cornerZ, width, length, spots, placeSpots));
    }

    static Component name(Identifier map) {
        return Component.translatable(map.toLanguageKey("raid_map"));
    }
}
