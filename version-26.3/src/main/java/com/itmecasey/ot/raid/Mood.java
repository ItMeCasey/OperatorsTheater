package com.itmecasey.ot.raid;

import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.io.Reader;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.profiling.ProfilerFiller;
import org.slf4j.Logger;

/**
 * What a map is like, from {@code data/<namespace>/raid_mood/<map>.json}: the weather a raid draws, and sounds that are heard now and then from
 * somewhere around.
 */
record Mood(List<Weather> weather, List<Sound> sounds) {
    static final Mood NONE = new Mood(List.of(), List.of());

    /** A kind of weather of {@code data/<namespace>/raid_weather} and how often compared to the others. */
    record Weather(int weight, String kind) {
        static final Codec<Weather> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(1, 1000).fieldOf("weight").forGetter(Weather::weight),
            Codec.STRING.fieldOf("kind").forGetter(Weather::kind)
        ).apply(i, Weather::new));
    }

    /** {@code every} is the least and the most seconds between two; {@code distance} how far from the player it comes from. */
    record Sound(SoundEvent sound, List<Integer> every, float volume, float pitch, float distance) {
        static final Codec<Sound> CODEC = RecordCodecBuilder.create(i -> i.group(
            BuiltInRegistries.SOUND_EVENT.byNameCodec().fieldOf("sound").forGetter(Sound::sound),
            Codec.intRange(1, 3600).listOf(2, 2).fieldOf("every").forGetter(Sound::every),
            Codec.floatRange(0, 1).optionalFieldOf("volume", 1f).forGetter(Sound::volume),
            Codec.floatRange(0.5f, 2).optionalFieldOf("pitch", 1f).forGetter(Sound::pitch),
            Codec.floatRange(0, 128).optionalFieldOf("distance", 10f).forGetter(Sound::distance)
        ).apply(i, Sound::new));

        int wait(Random random) {
            return 20 * (every.get(0) + random.nextInt(Math.max(1, every.get(1) - every.get(0) + 1)));
        }
    }

    static final Codec<Mood> CODEC = RecordCodecBuilder.create(i -> i.group(
        Weather.CODEC.listOf().optionalFieldOf("weather", List.of()).forGetter(Mood::weather),
        Sound.CODEC.listOf().optionalFieldOf("sounds", List.of()).forGetter(Mood::sounds)
    ).apply(i, Mood::new));

    String draw(Random random) {
        int all = weather.stream().mapToInt(Weather::weight).sum();
        int at = all == 0 ? 0 : random.nextInt(all);
        for (Weather one : weather) {
            at -= one.weight;
            if (at < 0) {
                return one.kind;
            }
        }
        return "clear";
    }

    /** What a raid on this map starts with if it starts now: the same for ten minutes, so the terminal can say. */
    static String forecast(Identifier map, long gameTicks) {
        return Loader.all.getOrDefault(map, NONE).draw(new Random(new Random(map.hashCode() * 31L + gameTicks / 12000).nextLong()));
    }

    static final class Loader extends SimplePreparableReloadListener<Map<Identifier, Mood>> {
        private static final Logger LOG = LogUtils.getLogger();
        private static final FileToIdConverter FILES = FileToIdConverter.json("raid_mood");
        static volatile Map<Identifier, Mood> all = Map.of();

        @Override
        protected Map<Identifier, Mood> prepare(ResourceManager manager, ProfilerFiller profiler) {
            Map<Identifier, Mood> found = new TreeMap<>();
            FILES.listMatchingResources(manager).forEach((file, resource) -> {
                try (Reader reader = resource.openAsReader()) {
                    Mood.CODEC.parse(JsonOps.INSTANCE, JsonParser.parseReader(reader))
                        .resultOrPartial(problem -> LOG.error("Raid mood {}: {}", file, problem)).ifPresent(mood -> found.put(FILES.fileToId(file), mood));
                } catch (IOException | JsonParseException e) {
                    LOG.error("Raid mood {} cannot be read", file, e);
                }
            });
            return found;
        }

        @Override
        protected void apply(Map<Identifier, Mood> found, ResourceManager manager, ProfilerFiller profiler) {
            all = found;
        }
    }
}
