package com.itmecasey.ot.raid;

import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.JsonOps;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.io.Reader;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Function;
import java.util.random.RandomGenerator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;

/**
 * Where loot can be on a map, from {@code data/<namespace>/raid_loot/<map>.json}. Positions count from the lowest corner of the map; the height is the
 * real one. It only says what may be there, not what is in it. Every raid fills some of the spots by chance, {@link #pick}; an area has a least and a most of them.
 */
public record LootSpots(Map<String, Area> areas, List<Container> containers, List<Loose> loose) {
    public static final Codec<LootSpots> CODEC = RecordCodecBuilder.create(i -> i.group(
        Codec.unboundedMap(Codec.STRING, Area.CODEC).optionalFieldOf("areas", Map.of()).forGetter(LootSpots::areas),
        Container.CODEC.listOf().optionalFieldOf("containers", List.of()).forGetter(LootSpots::containers),
        Loose.CODEC.listOf().optionalFieldOf("loose", List.of()).forGetter(LootSpots::loose)
    ).apply(i, LootSpots::new));
    private static volatile Map<Identifier, LootSpots> all = Map.of();

    public static Map<Identifier, LootSpots> all() {
        return all;
    }

    /** The spots one raid uses. A spot whose area has no limits is always among them. */
    public LootSpots pick(RandomGenerator random) {
        return pick(random, 1);
    }

    /** {@code more} is a factor on how many of a limited area's spots are used. */
    LootSpots pick(RandomGenerator random, double more) {
        return new LootSpots(areas, pick(containers, Container::area, Area::containers, random, more), pick(loose, Loose::area, Area::loose, random, more));
    }

    private <T> List<T> pick(List<T> spots, Function<T, String> areaOf, Function<Area, Range> rangeOf, RandomGenerator random, double more) {
        Map<String, List<T>> byArea = new TreeMap<>();
        spots.forEach(spot -> byArea.computeIfAbsent(areaOf.apply(spot), a -> new ArrayList<>()).add(spot));
        List<T> out = new ArrayList<>();
        byArea.forEach((name, found) -> {
            Area area = areas.get(name);
            if (area == null) {
                out.addAll(found);
                return;
            }
            Range range = rangeOf.apply(area);
            Collections.shuffle(found, random);
            out.addAll(found.subList(0, Math.min(found.size(), (int) Math.round(random.nextInt(range.least(), range.most() + 1) * more))));
        });
        return List.copyOf(out);
    }

    /** The same places in the level, for a copy of the map with this corner, by chunk. */
    Map<ChunkPos, LootSpots> byChunk(int cornerX, int cornerZ) {
        Map<ChunkPos, LootSpots> out = new HashMap<>();
        for (Container spot : containers) {
            BlockPos at = spot.pos.offset(cornerX, 0, cornerZ);
            out.computeIfAbsent(ChunkPos.containing(at), c -> new LootSpots(areas, new ArrayList<>(), new ArrayList<>())).containers
                .add(new Container(spot.kind, spot.place, spot.area, at, spot.facing, spot.block));
        }
        for (Loose spot : loose) {
            Vec3 at = spot.pos.add(cornerX, 0, cornerZ);
            out.computeIfAbsent(ChunkPos.containing(BlockPos.containing(at)), c -> new LootSpots(areas, new ArrayList<>(), new ArrayList<>())).loose
                .add(new Loose(spot.place, spot.area, at));
        }
        return out;
    }

    /** How many containers and loose things a raid puts into one area. */
    public record Area(Range containers, Range loose) {
        static final Codec<Area> CODEC = RecordCodecBuilder.create(i -> i.group(
            Range.CODEC.optionalFieldOf("containers", Range.NONE).forGetter(Area::containers),
            Range.CODEC.optionalFieldOf("loose", Range.NONE).forGetter(Area::loose)
        ).apply(i, Area::new));
    }

    /** From the least to the most, both included. In the file a list of the two. */
    public record Range(int least, int most) {
        static final Range NONE = new Range(0, 0);
        static final Codec<Range> CODEC = Codec.intRange(0, 10000).listOf(2, 2).comapFlatMap(
            v -> v.get(0) <= v.get(1) ? DataResult.success(new Range(v.get(0), v.get(1))) : DataResult.error(() -> "the least is more than the most: " + v),
            range -> List.of(range.least, range.most));
    }

    /**
     * A container of a kind such as toolbox, safe or stash in a place such as house or bunker. With {@code block} it is a piece of furniture or a wreck
     * that is part of the map; without, the block is free and something is to be put there.
     */
    public record Container(String kind, String place, String area, BlockPos pos, Direction facing, boolean block) {
        static final Codec<Container> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("kind").forGetter(Container::kind),
            Codec.STRING.fieldOf("place").forGetter(Container::place),
            Codec.STRING.optionalFieldOf("area", "").forGetter(Container::area),
            BlockPos.CODEC.fieldOf("pos").forGetter(Container::pos),
            Direction.CODEC.optionalFieldOf("facing", Direction.NORTH).forGetter(Container::facing),
            Codec.BOOL.optionalFieldOf("block", false).forGetter(Container::block)
        ).apply(i, Container::new));
    }

    /** A place on a floor, a table or a shelf where an item can lie. */
    public record Loose(String place, String area, Vec3 pos) {
        static final Codec<Loose> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("place").forGetter(Loose::place),
            Codec.STRING.optionalFieldOf("area", "").forGetter(Loose::area),
            Vec3.CODEC.fieldOf("pos").forGetter(Loose::pos)
        ).apply(i, Loose::new));
    }

    static final class Loader extends SimplePreparableReloadListener<Map<Identifier, LootSpots>> {
        private static final Logger LOG = LogUtils.getLogger();
        private static final FileToIdConverter FILES = FileToIdConverter.json("raid_loot");

        @Override
        protected Map<Identifier, LootSpots> prepare(ResourceManager manager, ProfilerFiller profiler) {
            Map<Identifier, LootSpots> found = new TreeMap<>();
            FILES.listMatchingResources(manager).forEach((file, resource) -> {
                try (Reader reader = resource.openAsReader()) {
                    LootSpots.CODEC.parse(JsonOps.INSTANCE, JsonParser.parseReader(reader))
                        .resultOrPartial(problem -> LOG.error("Loot spots {}: {}", file, problem)).ifPresent(spots -> found.put(FILES.fileToId(file), spots));
                } catch (IOException | JsonParseException e) {
                    LOG.error("Loot spots {} cannot be read", file, e);
                }
            });
            return found;
        }

        @Override
        protected void apply(Map<Identifier, LootSpots> found, ResourceManager manager, ProfilerFiller profiler) {
            all = found;
        }
    }
}
