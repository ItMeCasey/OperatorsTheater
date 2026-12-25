package com.itmecasey.ot.raid;

import net.minecraft.world.item.Item;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.util.Mth;
import java.util.HashSet;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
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
import net.minecraft.sounds.SoundSource;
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
    /** The minute of the day it started at. */
    final int started;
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
    final Mood.Weather weather;
    /** Ticks until each of the mood's sounds is heard again. */
    private final int[] quiet;

    Raid(Ticket ticket, ServerLevel level, MapSettings settings, int plot) {
        this.id = ticket.raid();
        this.scav = ticket.scav();
        this.level = level;
        this.map = MapGenerator.mapOf(level);
        this.night = Night.of(map);
        this.started = RaidClock.offered(level.getServer().overworld().getGameTime(), OtConfig.raidClockRate.get(), ticket.night());
        this.settings = settings;
        this.cornerX = Plots.mapX(plot) * 16;
        this.cornerZ = Plots.mapZ(plot) * 16;
        MapFile file = MapStore.of(level.getServer()).get(map).orElseThrow();
        this.width = file.width() * 16;
        this.length = file.length() * 16;
        this.ticksLeft = settings.minutes() * 60 * 20;
        List<MapSettings.Spawn> spawns = new ArrayList<>(settings.spawns());
        Collections.shuffle(spawns, new Random(level.getRandom().nextLong()));
        for (int squad = 0; squad < ticket.squads().size(); squad++) {
            Vec3 start = spawns.get(squad % spawns.size()).pos();
            for (UUID player : ticket.squads().get(squad)) {
                members.put(player, new Member(player, squad, start));
            }
        }
        LootSpots spots = Markers.loot(level.getServer(), map);
        this.loot = spots == null ? new LootSpots(Map.of(), List.of(), List.of()) : spots.pick(new Random(level.getRandom().nextLong()), RaidClock.night(started) ? night.loot() : 1);
        this.waiting = loot.byChunk(cornerX, cornerZ);
        // a key lies where something loose could, anywhere on the map, whether or not this raid puts loot there
        // never behind a locked door, and each at a place of its own
        List<LootSpots.Loose> open = new ArrayList<>(spots == null ? List.of() : spots.loose().stream().filter(spot -> !spot.area().startsWith("locked_")).toList());
        for (MapSettings.Lock lock : settings.locks()) {
            if (!open.isEmpty() && level.getRandom().nextFloat() < lock.chance()) {
                keys.put(world(open.remove(level.getRandom().nextInt(open.size())).pos()), lock.key());
            }
        }
        this.enemies = new RaidEnemies(this);
        this.mood = Mood.Loader.all.getOrDefault(map, Mood.NONE);
        this.weather = mood.draw(random);
        this.quiet = mood.sounds().stream().mapToInt(sound -> sound.wait(random)).toArray();
        boolean any = false;
        for (Extract extract : settings.extracts()) {
            boolean there = level.getRandom().nextFloat() < extract.chance();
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
        return RaidClock.after(started, settings.minutes() * 1200L - ticksLeft, OtConfig.raidClockRate.get());
    }

    boolean dark() {
        return RaidClock.night(minute());
    }

    /** The sky of this raid, to one player alone. */
    private void sendClock(ServerPlayer player) {
        int rate = OtConfig.raidClockRate.get();
        level.registryAccess().lookupOrThrow(Registries.WORLD_CLOCK).get(Ids.id("raid")).ifPresent(clock -> player.connection.send(
            new ClientboundSetTimePacket(level.getServer().overworld().getGameTime(), Map.of(clock, new ClockNetworkState(RaidClock.dayTicks(minute()), 0, RaidClock.dayRate(rate))))));
    }

    void tick() {
        ticksLeft--;
        if (ticksLeft % 5 == 0 && !(waiting.isEmpty() && keys.isEmpty())) {
            placeLoot();
        }
        bring();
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
                leave(member, player);
                if (!member.done) {
                    tell(member, player);
                }
            }
        }
        for (Way way : ways) {
            if (way.leaves == 0) {
                way.leaves = -1;
                way.gone = true;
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

    void sendWeather(ServerPlayer player) {
        sendClock(player);
        boolean rains = weather.rain() > 0;
        player.connection.send(new ClientboundGameEventPacket(rains ? ClientboundGameEventPacket.START_RAINING : ClientboundGameEventPacket.STOP_RAINING, 0));
        player.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.RAIN_LEVEL_CHANGE, weather.rain()));
        player.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.THUNDER_LEVEL_CHANGE, weather.thunder()));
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
        return member.in.extract.price().isPresent() ? member.in.leaves : (int) (member.in.extract.seconds() * 20 * (1 - skill(player, "raid.extract_time"))) - member.stood;
    }

    private double skill(ServerPlayer player, String effect) {
        return com.itmecasey.ot.progress.Progress.bonus(level.getServer(), player.getUUID(), effect);
    }

    /** A price after what a player's skill takes off it. */
    private int price(ServerPlayer player, int full) {
        return Math.max(1, (int) Math.round(full * (1 - skill(player, "raid.extract_price"))));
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
                way.leaves = Math.max(1, way.extract.seconds() * 20);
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
            way.leaves = Math.max(1, way.extract.seconds() * 20);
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
        // a flare can be seen, so ways that are not there every time stay unknown until somebody looks
        List<RaidPayload.Way> list = ways.stream().map(way -> {
            State state = way.extract.chance() < 1 && way != member.in && !way.gone && !known(way, player) ? State.UNKNOWN : state(way, player);
            return switch (state) {
                case NEEDS_KEY -> new RaidPayload.Way(way.extract.id(), state, BuiltInRegistries.ITEM.getKey(way.extract.key().orElseThrow()).toString(), 1);
                case NEEDS_PRICE -> scrip(way.extract.price().orElseThrow()) ? new RaidPayload.Way(way.extract.id(), state, SCRIP, price(player, way.extract.price().orElseThrow().scrip()))
                    : new RaidPayload.Way(way.extract.id(), state, BuiltInRegistries.ITEM.getKey(way.extract.price().orElseThrow().item()).toString(), price(player, way.extract.price().orElseThrow().count()));
                default -> new RaidPayload.Way(way.extract.id(), state, "", 0);
            };
        }).toList();
        String leaving = member.in == null ? "" : member.in.extract.id();
        if (ticksLeft % RESEND == 0 || !list.equals(member.sent.ways()) || !leaving.equals(member.sent.leaving()) || member.sent.ticksLeft() < 0) {
            member.sent = new RaidPayload(map.toString(), ticksLeft, list, leaving, member.in == null ? 0 : Math.max(0, left(member, player)));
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
        player.sendSystemMessage(Component.translatable("ot.raid.deployed", name(map)));
        sendMap(player);
        sendWeather(player);
    }

    /** What the player's map screen needs. */
    void sendMap(ServerPlayer player) {
        List<MapPayload.Spot> spots = ways.stream().map(way -> {
            Vec3 middle = way.extract.middle();
            return new MapPayload.Spot(way.extract.id(), (int) middle.x, (int) middle.y, (int) middle.z);
        }).toList();
        BarelyCorePayloads.sendToPlayer(player, new MapPayload(map.toString(), cornerX, cornerZ, width, length, spots));
    }

    static Component name(Identifier map) {
        return Component.translatable(map.toLanguageKey("raid_map"));
    }
}
