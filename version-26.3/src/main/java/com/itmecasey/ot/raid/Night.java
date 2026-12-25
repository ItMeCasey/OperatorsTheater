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
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import org.slf4j.Logger;

/**
 * What the night changes, from {@code data/<namespace>/raid_night/<map>.json}; a map without one uses {@code ot:default}.
 *
 * @param darkness taken off the light of the open sky when enemies look for somebody
 * @param sight a factor on how far they see
 * @param flashlights the share of them with a flashlight, which lights what is near in front of them for them
 * @param lasers the share of them with a laser
 * @param reach how far a flashlight lets them see as by day
 * @param patrols the share of Warden squads that walk a round instead of standing guard, by day a half
 * @param round a factor on how far a round goes
 * @param bosses a factor on the chance of bosses, snipers and the Black Guard
 * @param loot a factor on how much loot a raid that starts at night has
 * @param experience a factor on what skills learn
 */
public record Night(int darkness, double sight, double flashlights, double lasers, double reach, double patrols, double round, double bosses, double loot, double experience, Map<String, Goggles> goggles) {
    /** The share of a group who wear night vision, and thermal. */
    public record Goggles(double nightVision, double thermal) {
        static final Goggles NONE = new Goggles(0, 0);
        static final Codec<Goggles> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.doubleRange(0, 1).optionalFieldOf("night_vision", 0.0).forGetter(Goggles::nightVision),
            Codec.doubleRange(0, 1).optionalFieldOf("thermal", 0.0).forGetter(Goggles::thermal)
        ).apply(i, Goggles::new));
    }

    /** By faction: the better equipped, the more of them. */
    private static Map<String, Goggles> defaults() {
        return Map.ofEntries(
            Map.entry("strays", new Goggles(0.03, 0)),
            Map.entry("wardens", new Goggles(0.08, 0)),
            Map.entry("crows", new Goggles(0.15, 0.02)),
            Map.entry("hunters", new Goggles(0.2, 0.05)),
            Map.entry("black_guard", new Goggles(0.3, 0.1)),
            Map.entry("foreman", new Goggles(0.25, 0.08)),
            Map.entry("marlowes", new Goggles(0.25, 0.08)),
            Map.entry("varga", new Goggles(0.25, 0.08)),
            Map.entry("church", new Goggles(0.25, 0.08)),
            Map.entry("powderman", new Goggles(0.25, 0.08)),
            Map.entry("conductor", new Goggles(0.25, 0.08)));
    }

    public static final Night DEFAULT = new Night(11, .8, .6, .35, 20, .8, .7, 1.5, 1.3, 1.25, defaults());
    public Goggles goggles(String group) {
        return goggles.getOrDefault(group, Goggles.NONE);
    }

    private static final Codec<Night> CODEC = RecordCodecBuilder.create(i -> i.group(
        Codec.intRange(0, 15).optionalFieldOf("darkness", DEFAULT.darkness).forGetter(Night::darkness),
        Codec.doubleRange(0, 4).optionalFieldOf("sight", DEFAULT.sight).forGetter(Night::sight),
        Codec.doubleRange(0, 1).optionalFieldOf("flashlights", DEFAULT.flashlights).forGetter(Night::flashlights),
        Codec.doubleRange(0, 1).optionalFieldOf("lasers", DEFAULT.lasers).forGetter(Night::lasers),
        Codec.doubleRange(0, 64).optionalFieldOf("reach", DEFAULT.reach).forGetter(Night::reach),
        Codec.doubleRange(0, 1).optionalFieldOf("patrols", DEFAULT.patrols).forGetter(Night::patrols),
        Codec.doubleRange(.1, 4).optionalFieldOf("round", DEFAULT.round).forGetter(Night::round),
        Codec.doubleRange(0, 10).optionalFieldOf("bosses", DEFAULT.bosses).forGetter(Night::bosses),
        Codec.doubleRange(0, 10).optionalFieldOf("loot", DEFAULT.loot).forGetter(Night::loot),
        Codec.doubleRange(0, 10).optionalFieldOf("experience", DEFAULT.experience).forGetter(Night::experience),
        Codec.unboundedMap(Codec.STRING, Goggles.CODEC).optionalFieldOf("goggles", defaults()).forGetter(Night::goggles)
    ).apply(i, Night::new));

    private static volatile Map<Identifier, Night> all = Map.of();

    static Night of(Identifier map) {
        return all.getOrDefault(map, all.getOrDefault(Ids.id("default"), DEFAULT));
    }

    static final class Loader extends SimplePreparableReloadListener<Map<Identifier, Night>> {
        private static final Logger LOG = LogUtils.getLogger();
        private static final FileToIdConverter FILES = FileToIdConverter.json("raid_night");

        @Override
        protected Map<Identifier, Night> prepare(ResourceManager manager, ProfilerFiller profiler) {
            Map<Identifier, Night> found = new TreeMap<>();
            FILES.listMatchingResources(manager).forEach((file, resource) -> {
                try (Reader reader = resource.openAsReader()) {
                    CODEC.parse(JsonOps.INSTANCE, JsonParser.parseReader(reader))
                        .resultOrPartial(problem -> LOG.error("Raid night {}: {}", file, problem)).ifPresent(night -> found.put(FILES.fileToId(file), night));
                } catch (IOException | JsonParseException e) {
                    LOG.error("Raid night {} cannot be read", file, e);
                }
            });
            return found;
        }

        @Override
        protected void apply(Map<Identifier, Night> found, ResourceManager manager, ProfilerFiller profiler) {
            all = found;
        }
    }
}
