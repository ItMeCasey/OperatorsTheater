package com.itmecasey.ot.raid;

import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.map.MapGenerator;
import com.itmecasey.ot.map.PlotBook;
import com.itmecasey.ot.map.Plots;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.JsonOps;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.RegistryOps;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * What an operator marks in the workshop copy of a map: where squads start, the ways out, the places for loot and the locked doors. The first change
 * copies the datapack's settings and loot spots into the world folder, {@code ot/markers/<namespace>/<map>.json}; from then on that file is the map's.
 */
public final class Markers {
    public static final String TOOL = "marker_tool";
    public static final List<String> MODES = List.of("spawn", "way_out", "loose", "safe", "weapon_crate", "ammo_box", "medical_case", "toolbox", "duffel_bag", "vault_door", "store_door");
    private static final Logger LOG = LogUtils.getLogger();

    /** The settings and the loot spots of a map as marked. */
    private record Marked(MapSettings settings, LootSpots loot) {
    }

    private static final Map<Identifier, Optional<Marked>> READ = new HashMap<>();
    private static @Nullable MinecraftServer of;
    private static final Map<UUID, String> MODE = new HashMap<>();
    /** The first corner of a way out somebody is marking. */
    private static final Map<UUID, BlockPos> CORNER = new HashMap<>();

    private Markers() {
    }

    static @Nullable MapSettings settings(MinecraftServer server, Identifier map) {
        return marked(server, map).map(Marked::settings).orElse(SettingsLoader.all().get(map));
    }

    static @Nullable LootSpots loot(MinecraftServer server, Identifier map) {
        return marked(server, map).map(Marked::loot).orElse(LootSpots.all().get(map));
    }

    private static Path file(MinecraftServer server, Identifier map) {
        return server.getWorldPath(LevelResource.ROOT).resolve("ot/markers").resolve(map.getNamespace()).resolve(map.getPath() + ".json");
    }

    private static Optional<Marked> marked(MinecraftServer server, Identifier map) {
        if (of != server) {
            of = server;
            READ.clear();
        }
        return READ.computeIfAbsent(map, id -> {
            Path file = file(server, id);
            if (!Files.exists(file)) {
                return Optional.empty();
            }
            try {
                JsonObject json = JsonParser.parseString(Files.readString(file)).getAsJsonObject();
                RegistryOps<com.google.gson.JsonElement> ops = server.registryAccess().createSerializationContext(JsonOps.INSTANCE);
                return Optional.of(new Marked(MapSettings.CODEC.parse(ops, json.get("settings")).getOrThrow(), LootSpots.CODEC.parse(ops, json.get("loot")).getOrThrow()));
            } catch (IOException | RuntimeException e) {
                LOG.error("Markers {} cannot be read; the datapack's are used", file, e);
                return Optional.empty();
            }
        });
    }

    private static boolean save(MinecraftServer server, Identifier map, Marked marked) {
        RegistryOps<com.google.gson.JsonElement> ops = server.registryAccess().createSerializationContext(JsonOps.INSTANCE);
        JsonObject json = new JsonObject();
        json.add("settings", MapSettings.CODEC.encodeStart(ops, marked.settings).getOrThrow());
        json.add("loot", LootSpots.CODEC.encodeStart(ops, marked.loot).getOrThrow());
        Path file = file(server, map);
        try {
            Files.createDirectories(file.getParent());
            Files.writeString(file, new GsonBuilder().setPrettyPrinting().create().toJson(json));
        } catch (IOException e) {
            LOG.error("Markers {} cannot be written", file, e);
            return false;
        }
        READ.put(map, Optional.of(marked));
        return true;
    }

    /** Back to what the datapack says. */
    public static boolean discard(MinecraftServer server, Identifier map) {
        try {
            READ.remove(map);
            return Files.deleteIfExists(file(server, map));
        } catch (IOException e) {
            LOG.error("Markers of {} cannot be discarded", map, e);
            return false;
        }
    }

    static boolean allowed(ServerPlayer player) {
        return player.canUseGameMasterBlocks();
    }

    /** The tool was used on air: choose what it places. */
    public static void choose(ServerPlayer player) {
        if (allowed(player)) {
            BarelyCorePayloads.sendToPlayer(player, new MarkerPayload(MODE.getOrDefault(player.getUUID(), MODES.getFirst())));
        }
    }

    static void chosen(MarkerAction action, ServerPlayer player) {
        if (allowed(player) && MODES.contains(action.mode())) {
            MODE.put(player.getUUID(), action.mode());
            CORNER.remove(player.getUUID());
        }
    }

    private static boolean inWorkshop(ServerPlayer player) {
        return MapGenerator.mapOf(player.level()) != null && Plots.at(player.getBlockX() >> 4, player.getBlockZ() >> 4) == PlotBook.WORKSHOP;
    }

    private static void say(ServerPlayer player, String key, Object... with) {
        player.sendOverlayMessage(Component.translatable("ot.marker." + key, with));
    }

    /** Takes a click on a block with the tool before the block does, so that doors and barrels can be marked too. */
    static InteractionResult clicked(Player player, Level level, InteractionHand hand, BlockHitResult hit) {
        if (!BuiltInRegistries.ITEM.getKey(player.getItemInHand(hand).getItem()).getPath().equals(TOOL)) {
            return InteractionResult.PASS;
        }
        if (player instanceof ServerPlayer server) {
            use(server, hit.getBlockPos(), hit.getBlockPos().relative(hit.getDirection()), server.isShiftKeyDown());
        }
        return InteractionResult.SUCCESS;
    }

    /** The tool was used on a block: {@code target} is the free place against the face. */
    private static void use(ServerPlayer player, BlockPos clicked, BlockPos target, boolean remove) {
        if (!allowed(player)) {
            return;
        }
        if (!inWorkshop(player)) {
            say(player, "workshop");
            return;
        }
        MinecraftServer server = player.level().getServer();
        Identifier map = MapGenerator.mapOf(player.level());
        MapSettings settings = settings(server, map);
        if (settings == null) {
            say(player, "no_settings");
            return;
        }
        LootSpots loot = loot(server, map);
        if (loot == null) {
            loot = new LootSpots(Map.of(), List.of(), List.of());
        }
        int cornerX = Plots.mapX(PlotBook.WORKSHOP) * 16;
        int cornerZ = Plots.mapZ(PlotBook.WORKSHOP) * 16;
        BlockPos at = target.offset(-cornerX, 0, -cornerZ);
        Vec3 middle = new Vec3(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
        List<MapSettings.Spawn> spawns = new ArrayList<>(settings.spawns());
        List<MapSettings.Extract> extracts = new ArrayList<>(settings.extracts());
        List<MapSettings.Lock> locks = new ArrayList<>(settings.locks());
        List<LootSpots.Container> containers = new ArrayList<>(loot.containers());
        List<LootSpots.Loose> loose = new ArrayList<>(loot.loose());
        String mode = MODE.getOrDefault(player.getUUID(), MODES.getFirst());
        if (remove) {
            BlockPos door = clicked.offset(-cornerX, 0, -cornerZ);
            boolean gone = locks.removeIf(lock -> lock.at().equals(door) || lock.at().above().equals(door));
            gone = gone || removeFirst(containers, spot -> spot.pos().distSqr(at) <= 2);
            gone = gone || removeFirst(loose, spot -> spot.pos().distanceToSqr(middle) <= 2);
            // a map keeps a start and a way out
            gone = gone || spawns.size() > 1 && removeFirst(spawns, spawn -> spawn.pos().distanceToSqr(middle) <= 4);
            gone = gone || extracts.size() > 1 && removeFirst(extracts, extract -> extract.contains(middle));
            if (!gone) {
                say(player, "nothing");
                return;
            }
        } else if (mode.equals("spawn")) {
            spawns.add(new MapSettings.Spawn(middle, Math.round(player.getYRot())));
        } else if (mode.equals("way_out")) {
            BlockPos first = CORNER.remove(player.getUUID());
            if (first == null) {
                CORNER.put(player.getUUID(), at);
                say(player, "corner");
                return;
            }
            int number = 1;
            while (hasWay(extracts, "marked_" + number)) {
                number++;
            }
            extracts.add(new MapSettings.Extract("marked_" + number, BlockPos.min(first, at), BlockPos.max(first, at).above(2), 7, 1, Optional.empty(), Optional.empty(), Optional.empty()));
        } else if (mode.equals("loose")) {
            loose.add(new LootSpots.Loose("industrial", loose.stream().filter(spot -> spot.pos().distanceToSqr(middle) < 256).map(LootSpots.Loose::area).findFirst().orElse(""), middle));
        } else if (mode.endsWith("_door")) {
            BlockPos door = clicked.offset(-cornerX, 0, -cornerZ);
            if (!BuiltInRegistries.BLOCK.getKey(player.level().getBlockState(clicked).getBlock()).getPath().equals("locked_door")) {
                say(player, "not_a_door");
                return;
            }
            if (!BuiltInRegistries.BLOCK.getKey(player.level().getBlockState(clicked.below()).getBlock()).getPath().equals("locked_door")) {
                // the lower half was clicked
            } else {
                door = door.below();
            }
            BlockPos lower = door;
            Identifier key = Identifier.fromNamespaceAndPath("ot", "key_" + map.getPath() + "_" + mode.substring(0, mode.indexOf('_')));
            var item = BuiltInRegistries.ITEM.getOptional(key);
            if (item.isEmpty()) {
                say(player, "no_key", key.toString());
                return;
            }
            locks.removeIf(lock -> lock.at().equals(lower));
            locks.add(new MapSettings.Lock(lower, item.get(), 0.5f));
        } else {
            Direction facing = player.getDirection().getOpposite();
            containers.add(new LootSpots.Container(mode, "industrial", containers.stream().filter(spot -> spot.pos().distSqr(at) < 256).map(LootSpots.Container::area).findFirst().orElse(""), at, facing, false));
        }
        MapSettings changed = new MapSettings(settings.minutes(), settings.squads(), settings.squadSize(), settings.players(), settings.countdown(), settings.pvp(), settings.friendlyFire(),
            List.copyOf(spawns), List.copyOf(extracts), List.copyOf(locks), settings.spots());
        if (save(server, map, new Marked(changed, new LootSpots(loot.areas(), List.copyOf(containers), List.copyOf(loose))))) {
            say(player, remove ? "removed" : "placed", Component.translatable("ot.marker.mode." + mode));
        } else {
            say(player, "not_saved");
        }
    }

    private static <T> boolean removeFirst(List<T> list, Predicate<T> which) {
        for (int i = 0; i < list.size(); i++) {
            if (which.test(list.get(i))) {
                list.remove(i);
                return true;
            }
        }
        return false;
    }

    private static boolean hasWay(List<MapSettings.Extract> extracts, String id) {
        return extracts.stream().anyMatch(extract -> extract.id().equals(id));
    }

    /** Shows the markers around those who hold the tool in a workshop. */
    static void tick(MinecraftServer server) {
        if (server.getTickCount() % 10 != 0) {
            return;
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            if (!allowed(player) || !BuiltInRegistries.ITEM.getKey(player.getMainHandItem().getItem()).getPath().equals(TOOL) || !inWorkshop(player)) {
                continue;
            }
            Identifier map = MapGenerator.mapOf(player.level());
            MapSettings settings = settings(server, map);
            LootSpots loot = loot(server, map);
            Vec3 corner = new Vec3(Plots.mapX(PlotBook.WORKSHOP) * 16, 0, Plots.mapZ(PlotBook.WORKSHOP) * 16);
            if (settings != null) {
                settings.spawns().forEach(spawn -> show(player, ParticleTypes.HAPPY_VILLAGER, spawn.pos().add(corner).add(0, 1, 0), 6));
                settings.extracts().forEach(extract -> {
                    for (int x : new int[] {extract.from().getX(), extract.to().getX() + 1}) {
                        for (int z : new int[] {extract.from().getZ(), extract.to().getZ() + 1}) {
                            show(player, ParticleTypes.END_ROD, new Vec3(x, extract.from().getY() + 1, z).add(corner), 1);
                        }
                    }
                });
                settings.locks().forEach(lock -> show(player, ParticleTypes.WAX_ON, Vec3.atCenterOf(lock.at()).add(corner), 8));
            }
            if (loot != null) {
                loot.containers().forEach(spot -> show(player, ParticleTypes.FLAME, Vec3.atCenterOf(spot.pos()).add(corner).add(0, 0.6, 0), 1));
                loot.loose().forEach(spot -> show(player, ParticleTypes.CRIT, spot.pos().add(corner).add(0, 0.2, 0), 2));
            }
        }
    }

    private static void show(ServerPlayer player, ParticleOptions particle, Vec3 at, int count) {
        if (player.distanceToSqr(at) < 32 * 32) {
            ((ServerLevel) player.level()).sendParticles(player, particle, false, false, at.x, at.y, at.z, count, 0.15, 0.15, 0.15, 0);
        }
    }
}
