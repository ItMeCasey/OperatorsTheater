package com.itmecasey.ot.map;

import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderLookup;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.NoiseColumn;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.BiomeManager;
import net.minecraft.world.level.biome.FixedBiomeSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.blending.Blender;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Fills every plot of a map's dimension with the saved map, chunk by chunk as they are loaded. Around it is nothing, or with
 * {@code surround} its scenery, a wider file with a hole for the map. Past that, or without one, the outermost chunks repeat.
 */
public final class MapGenerator extends ChunkGenerator {
    public static final MapCodec<MapGenerator> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
        Identifier.CODEC.fieldOf("map").forGetter(MapGenerator::map),
        Biome.CODEC.fieldOf("biome").forGetter(g -> g.biome),
        Codec.BOOL.optionalFieldOf("surround", false).forGetter(g -> g.surround)
    ).apply(i, i.stable(MapGenerator::new)));
    private static final Logger LOG = LogUtils.getLogger();

    private final Identifier map;
    private final Holder<Biome> biome;
    private final boolean surround;

    public MapGenerator(Identifier map, Holder<Biome> biome, boolean surround) {
        super(new FixedBiomeSource(biome));
        this.map = map;
        this.biome = biome;
        this.surround = surround;
    }

    /** The map of a dimension, or null when it is not a raid map. */
    public static @Nullable Identifier mapOf(ServerLevel level) {
        return level.getChunkSource().getGenerator() instanceof MapGenerator generator ? generator.map : null;
    }

    public Identifier map() {
        return map;
    }

    @Override
    protected MapCodec<? extends ChunkGenerator> codec() {
        return CODEC;
    }

    @Override
    public CompletableFuture<ChunkAccess> buildTerrain(ChunkAccess chunk, Blender blender, RandomState random, StructureManager structures,
            BiomeManager biomes, @Nullable WorldGenRegion region, Set<Holder<Biome>> possibleBiomes) {
        if (region != null) {
            fill(((net.minecraft.world.level.ServerLevelAccessor) region).getLevel(), chunk);
        }
        Heightmap.primeHeightmaps(chunk, EnumSet.of(
            Heightmap.Types.OCEAN_FLOOR_WG,
            Heightmap.Types.WORLD_SURFACE_WG,
            Heightmap.Types.MOTION_BLOCKING,
            Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
            Heightmap.Types.OCEAN_FLOOR,
            Heightmap.Types.WORLD_SURFACE
        ));
        return CompletableFuture.completedFuture(chunk);
    }

    private void fill(ServerLevel level, ChunkAccess chunk) {
        ChunkPos at = chunk.getPos();
        int plot = Plots.at(at.x(), at.z());
        int mapX = Plots.mapX(plot);
        int mapZ = Plots.mapZ(plot);
        MapFile file = MapStore.of(level.getServer()).forPlot(map, plot).orElse(null);
        if (file == null) {
            return;
        }
        int x = at.x() - mapX;
        int z = at.z() - mapZ;
        boolean inside = file.contains(x, z);
        if (surround && !inside) {
            MapFile scenery = MapStore.of(level.getServer()).scenery(map).orElse(null);
            if (scenery != null) {
                // the same middle as the map
                x += (scenery.width() - file.width()) / 2;
                z += (scenery.length() - file.length()) / 2;
                file = scenery;
            }
        }
        // the chunk that is shown here: further out the nearest one there is
        int fromX = surround ? Math.clamp(x, 0, file.width() - 1) : x;
        int fromZ = surround ? Math.clamp(z, 0, file.length() - 1) : z;
        byte[] packed = file.chunk(fromX, fromZ);
        if (packed != null) {
            try {
                MapChunks.unpack(level, chunk, packed, at.x() - fromX, at.z() - fromZ, inside);
            } catch (IOException e) {
                LOG.error("Chunk {} of the map {} is damaged", at, map, e);
            }
        }
    }

    @Override
    public ChunkGeneratorStructureState createState(HolderLookup<StructureSet> sets, RandomState random, long seed) {
        return ChunkGeneratorStructureState.createForFlat(random, seed, getOrigin(random), biomeSource, Stream.empty());
    }

    @Override
    public void applyBiomeDecoration(WorldGenLevel level, ChunkAccess chunk, StructureManager structures) {
    }

    @Override
    public void spawnOriginalMobs(WorldGenRegion region) {
    }

    @Override
    public int getBaseHeight(int x, int z, Heightmap.Types type, LevelHeightAccessor height, RandomState random) {
        return height.getMinY();
    }

    @Override
    public NoiseColumn getBaseColumn(int x, int z, LevelHeightAccessor height, RandomState random) {
        return new NoiseColumn(height.getMinY(), new BlockState[0]);
    }

    @Override
    public void addDebugScreenInfo(List<String> result, RandomState random, BlockPos feet, SamplerContext sampler) {
    }

    @Override
    public int getMinY() {
        return 0;
    }

    @Override
    public int getGenDepth() {
        return 384;
    }

    @Override
    public int getSeaLevel() {
        return -63;
    }
}
