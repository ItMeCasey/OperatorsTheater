package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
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
import java.util.Random;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** One running raid: its players, its clock and its ways out. */
final class Raid {
    private static final int RESEND = 100;

    static final class Member {
        final UUID id;
        final int squad;
        final Vec3 start;
        /** Extracted, dead, missing or taken away: this raid is over for them. */
        boolean done;
        /** The body that stands in for a player whose connection is gone. By id, because its chunk may leave memory. */
        @Nullable UUID standIn;
        @Nullable Way in;
        int stood;
        RaidPayload sent = RaidPayload.OVER;

        Member(UUID id, int squad, Vec3 start) {
            this.id = id;
            this.squad = squad;
            this.start = start;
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
    final ServerLevel level;
    final Identifier map;
    final MapSettings settings;
    final int cornerX;
    final int cornerZ;
    final int width;
    final int length;
    final Map<UUID, Member> members = new LinkedHashMap<>();
    /** The places for loot this raid fills, drawn when it was opened. */
    final LootSpots loot;
    /** Those that are not handed over yet, because their chunk was not loaded so far. */
    final Map<ChunkPos, LootSpots> waiting;
    final List<Way> ways = new ArrayList<>();
    final RaidEnemies enemies;
    int ticksLeft;

    Raid(Ticket ticket, ServerLevel level, MapSettings settings, int plot) {
        this.id = ticket.raid();
        this.level = level;
        this.map = MapGenerator.mapOf(level);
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
        LootSpots spots = LootSpots.all().get(map);
        this.loot = spots == null ? new LootSpots(Map.of(), List.of(), List.of()) : spots.pick(new Random(level.getRandom().nextLong()));
        this.waiting = RaidLoot.wanted() ? loot.byChunk(cornerX, cornerZ) : new HashMap<>();
        this.enemies = new RaidEnemies(this);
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

    /** Gives the loot mod the places in chunks that are loaded by now. */
    void placeLoot() {
        for (ChunkPos at : List.copyOf(waiting.keySet())) {
            if (level.getChunkSource().getChunkNow(at.x(), at.z()) != null) {
                LootSpots here = waiting.remove(at);
                RaidLoot.place(level, id, map, List.copyOf(here.containers()), List.copyOf(here.loose()));
            }
        }
    }

    void tick() {
        ticksLeft--;
        if (ticksLeft % 5 == 0 && !waiting.isEmpty()) {
            placeLoot();
        }
        enemies.tick();
        for (Way way : ways) {
            if (way.leaves > 0) {
                way.leaves--;
            }
            if (ticksLeft % 20 == 0 && way.there && !way.gone && way.extract.lever().isPresent()) {
                way.powered = powered(way.extract.lever().get());
            }
            if (way.there && !way.gone && way.extract.chance() < 1 && ticksLeft % 10 == 0) {
                Vec3 at = world(way.extract.middle());
                level.sendParticles(ParticleTypes.CAMPFIRE_SIGNAL_SMOKE, at.x, at.y + 0.5, at.z, 1, 0.1, 0.1, 0.1, 0.01);
            }
        }
        for (Member member : members.values()) {
            ServerPlayer player = member.done ? null : player(member);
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
        if (left(member) <= 0) {
            RaidHost.extracted(this, member, player);
        }
    }

    /** Ticks until the way out a member stands in takes them. */
    private static int left(Member member) {
        return member.in.extract.price().isPresent() ? member.in.leaves : member.in.extract.seconds() * 20 - member.stood;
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

    private boolean powered(BlockPos local) {
        BlockState state = level.getBlockState(local.offset(cornerX, 0, cornerZ));
        return state.getValueOrElse(BlockStateProperties.POWERED, false);
    }

    /** A player used an item: pays for the way out they stand in, when that is its price. */
    boolean pay(ServerPlayer player, ItemStack held) {
        Vec3 local = player.position().subtract(cornerX, 0, cornerZ);
        for (Way way : ways) {
            MapSettings.Price price = way.extract.price().orElse(null);
            if (price == null || !held.is(price.item()) || !way.extract.contains(local) || state(way, player) != State.NEEDS_PRICE) {
                continue;
            }
            Inventory inventory = player.getInventory();
            if (inventory.countItem(price.item()) < price.count()) {
                return false;
            }
            int owed = price.count();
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

    /** Players are told when something changed and now and then to keep the clock right, not every tick. */
    void tell(Member member, ServerPlayer player) {
        // a flare can be seen, so ways that are not there every time stay unknown until somebody looks
        List<RaidPayload.Way> list = ways.stream().map(way -> {
            State state = way.extract.chance() < 1 && way != member.in && !way.gone ? State.UNKNOWN : state(way, player);
            return switch (state) {
                case NEEDS_KEY -> new RaidPayload.Way(way.extract.id(), state, BuiltInRegistries.ITEM.getKey(way.extract.key().orElseThrow()).toString(), 1);
                case NEEDS_PRICE -> new RaidPayload.Way(way.extract.id(), state, BuiltInRegistries.ITEM.getKey(way.extract.price().orElseThrow().item()).toString(),
                    way.extract.price().orElseThrow().count());
                default -> new RaidPayload.Way(way.extract.id(), state, "", 0);
            };
        }).toList();
        String leaving = member.in == null ? "" : member.in.extract.id();
        if (ticksLeft % RESEND == 0 || !list.equals(member.sent.ways()) || !leaving.equals(member.sent.leaving()) || member.sent.ticksLeft() < 0) {
            member.sent = new RaidPayload(map.toString(), ticksLeft, list, leaving, member.in == null ? 0 : Math.max(0, left(member)));
            BarelyCorePayloads.sendToPlayer(player, member.sent);
        }
    }

    void arrive(Member member, ServerPlayer player) {
        member.done = false;
        member.sent = RaidPayload.OVER;
        player.setGameMode(GameType.ADVENTURE);
        Vec3 at = world(member.start);
        long before = members.values().stream().takeWhile(other -> other != member).filter(other -> other.squad == member.squad).count();
        // side by side, so that a squad does not start inside each other
        double angle = before * Math.PI / 3;
        double out = before == 0 ? 0 : 1;
        Vec3 beside = at.add(Math.cos(angle) * out, 0, Math.sin(angle) * out);
        level.getChunk(BlockPos.containing(at));
        if (!level.noCollision(player.getType().getDimensions().makeBoundingBox(beside))) {
            beside = at;
        }
        player.teleportTo(level, beside.x, beside.y, beside.z, Set.of(), yaw(member), 0, true);
        player.sendSystemMessage(Component.translatable("ot.raid.deployed", name(map)));
    }

    static Component name(Identifier map) {
        return Component.translatable(map.toLanguageKey("raid_map"));
    }
}
