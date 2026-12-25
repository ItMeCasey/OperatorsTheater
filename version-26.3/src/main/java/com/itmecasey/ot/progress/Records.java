package com.itmecasey.ot.progress;

import com.itmecasey.ot.Ids;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/** What is kept for every player: their statistics and the experience of their skills. */
public final class Records extends SavedData {
    private static final Codec<Map<UUID, Map<String, Double>>> TABLE = Codec.unboundedMap(UUIDUtil.STRING_CODEC, Codec.unboundedMap(Codec.STRING, Codec.DOUBLE));
    private static final SavedDataType<Records> TYPE = new SavedDataType<>(Ids.id("progress"), Records::new, RecordCodecBuilder.create(i -> i.group(
        TABLE.fieldOf("stats").forGetter(records -> copy(records.stats)),
        TABLE.fieldOf("xp").forGetter(records -> copy(records.xp))
    ).apply(i, Records::new)));

    private final Map<UUID, Map<String, Double>> stats = new HashMap<>();
    private final Map<UUID, Map<String, Double>> xp = new HashMap<>();

    private Records() {
    }

    private Records(Map<UUID, Map<String, Double>> stats, Map<UUID, Map<String, Double>> xp) {
        stats.forEach((id, map) -> this.stats.put(id, new HashMap<>(map)));
        xp.forEach((id, map) -> this.xp.put(id, new HashMap<>(map)));
    }

    private static Map<UUID, Map<String, Double>> copy(Map<UUID, Map<String, Double>> table) {
        Map<UUID, Map<String, Double>> out = new HashMap<>();
        table.forEach((id, map) -> out.put(id, Map.copyOf(map)));
        return out;
    }

    public static Records get(MinecraftServer server) {
        return server.getDataStorage().computeIfAbsent(TYPE);
    }

    public Map<String, Double> stats(UUID player) {
        return Map.copyOf(stats.getOrDefault(player, Map.of()));
    }

    public double stat(UUID player, String key) {
        return stats.getOrDefault(player, Map.of()).getOrDefault(key, 0.0);
    }

    public double xp(UUID player, String skill) {
        return xp.getOrDefault(player, Map.of()).getOrDefault(skill, 0.0);
    }

    void add(UUID player, String key, double amount) {
        stats.computeIfAbsent(player, id -> new HashMap<>()).merge(key, amount, Double::sum);
        setDirty();
    }

    /** Keeps the larger one. */
    void best(UUID player, String key, double value) {
        stats.computeIfAbsent(player, id -> new HashMap<>()).merge(key, value, Math::max);
        setDirty();
    }

    void train(UUID player, String skill, double amount) {
        xp.computeIfAbsent(player, id -> new HashMap<>()).merge(skill, amount, Double::sum);
        setDirty();
    }
}
