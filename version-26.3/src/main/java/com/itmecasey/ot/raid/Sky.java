package com.itmecasey.ot.raid;

import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.itmecasey.ot.Ids;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.io.Reader;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import org.slf4j.Logger;

/**
 * One kind of weather, from {@code data/<namespace>/raid_weather/<kind>.json}.
 *
 * @param rain how hard it rains, 0 to 1
 * @param thunder how dark the thunder clouds are, 0 to 1
 * @param clouds Arc Effects' cloud style, or {@code off} for the game's own
 * @param fog how many blocks can be seen out of doors, 0 for no fog
 * @param falls {@code snow} or {@code dust} in the air, or empty
 * @param sight a factor on how far enemies see somebody out of doors
 * @param hearing a factor on how far their shouts carry
 * @param lightning the least and most seconds between two strikes, empty for none
 * @param wind the least and most meters a second it blows, for Operator's Armory's bullets
 */
public record Sky(float rain, float thunder, String clouds, float fog, String falls, double sight, double hearing, List<Integer> lightning, List<Double> wind) {
    static final Sky CLEAR = new Sky(0, 0, "off", 0, "", 1, 1, List.of(), List.of(1.0, 4.0));
    private static final Codec<Sky> CODEC = RecordCodecBuilder.create(i -> i.group(
        Codec.floatRange(0, 1).optionalFieldOf("rain", 0f).forGetter(Sky::rain),
        Codec.floatRange(0, 1).optionalFieldOf("thunder", 0f).forGetter(Sky::thunder),
        Codec.STRING.optionalFieldOf("clouds", "off").forGetter(Sky::clouds),
        Codec.floatRange(0, 512).optionalFieldOf("fog", 0f).forGetter(Sky::fog),
        Codec.STRING.optionalFieldOf("falls", "").forGetter(Sky::falls),
        Codec.doubleRange(.05, 2).optionalFieldOf("sight", 1.0).forGetter(Sky::sight),
        Codec.doubleRange(0, 2).optionalFieldOf("hearing", 1.0).forGetter(Sky::hearing),
        Codec.intRange(1, 3600).listOf(0, 2).optionalFieldOf("lightning", List.of()).forGetter(Sky::lightning),
        Codec.doubleRange(0, 60).listOf(2, 2).optionalFieldOf("wind", List.of(1.0, 4.0)).forGetter(Sky::wind)
    ).apply(i, Sky::new));

    private static volatile Map<Identifier, Sky> all = Map.of();

    static Sky of(String kind) {
        return all.getOrDefault(Ids.id(kind), CLEAR);
    }

    static final class Loader extends SimplePreparableReloadListener<Map<Identifier, Sky>> {
        private static final Logger LOG = LogUtils.getLogger();
        private static final FileToIdConverter FILES = FileToIdConverter.json("raid_weather");

        @Override
        protected Map<Identifier, Sky> prepare(ResourceManager manager, ProfilerFiller profiler) {
            Map<Identifier, Sky> found = new TreeMap<>();
            FILES.listMatchingResources(manager).forEach((file, resource) -> {
                try (Reader reader = resource.openAsReader()) {
                    CODEC.parse(JsonOps.INSTANCE, JsonParser.parseReader(reader))
                        .resultOrPartial(problem -> LOG.error("Raid weather {}: {}", file, problem)).ifPresent(sky -> found.put(FILES.fileToId(file), sky));
                } catch (IOException | JsonParseException e) {
                    LOG.error("Raid weather {} cannot be read", file, e);
                }
            });
            return found;
        }

        @Override
        protected void apply(Map<Identifier, Sky> found, ResourceManager manager, ProfilerFiller profiler) {
            all = found;
        }
    }
}
