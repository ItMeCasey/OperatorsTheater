package com.itmecasey.ot.map;

import com.itmecasey.ot.Ids;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import it.unimi.dsi.fastutil.longs.LongSet;
import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.stream.Collectors;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.SectionPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiRecord;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.storage.EntityStorage;
import net.minecraft.world.level.chunk.storage.RegionFile;
import net.minecraft.world.level.chunk.storage.RegionFileStorage;
import net.minecraft.world.level.chunk.storage.SimpleRegionStorage;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/** The copies of one map: opens a fresh one for a raid, and clears it off the disk when the raid is over. Kept with the dimension. */
public final class RaidPlots extends SavedData {
    private static final Logger LOG = LogUtils.getLogger();
    /** Region files along one side of a plot. */
    private static final int REGIONS = Plots.SIZE / 32;
    /** Ticks until a plot that could not be erased is tried again. */
    private static final int RETRY = 200;

    private static final Codec<PlotBook> BOOK = RecordCodecBuilder.create(i -> i.group(
        Open.CODEC.listOf().fieldOf("open").forGetter(book -> book.open().entrySet().stream().map(e -> new Open(e.getKey(), e.getValue())).toList()),
        Codec.INT.listOf().fieldOf("dirty").forGetter(book -> List.copyOf(book.dirty()))
    ).apply(i, (open, dirty) -> new PlotBook(open.stream().collect(Collectors.toMap(Open::plot, Open::raid)), dirty)));
    private static final SavedDataType<RaidPlots> TYPE = new SavedDataType<>(Ids.id("plots"), () -> new RaidPlots(new PlotBook()), BOOK.xmap(RaidPlots::new, plots -> plots.book));

    private final PlotBook book;
    private int cleaning;
    private int pause;
    /** Done when the files of the plot being cleaned are gone; gives what went wrong. */
    private @Nullable CompletableFuture<@Nullable IOException> erasing;

    private record Open(int plot, UUID raid) {
        static final Codec<Open> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.INT.fieldOf("plot").forGetter(Open::plot), UUIDUtil.CODEC.fieldOf("raid").forGetter(Open::raid)).apply(i, Open::new));
    }

    private RaidPlots(PlotBook book) {
        this.book = book;
    }

    public static RaidPlots of(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(TYPE);
    }

    public PlotBook book() {
        return book;
    }

    /** A fresh copy of the map for this raid, or nothing when the map has no file. */
    public OptionalInt open(ServerLevel level, UUID raid) {
        Identifier map = MapGenerator.mapOf(level);
        Optional<MapFile> file = map == null ? Optional.empty() : MapStore.of(level.getServer()).get(map);
        if (file.isEmpty()) {
            return OptionalInt.empty();
        }
        int plot = book.open(raid);
        MapStore.of(level.getServer()).pin(map, plot, file.get());
        save(level);
        return OptionalInt.of(plot);
    }

    public boolean close(ServerLevel level, UUID raid) {
        boolean closed = book.close(raid).isPresent();
        if (closed) {
            save(level);
        }
        return closed;
    }

    public void resetWorkshop(ServerLevel level) {
        book.resetWorkshop();
        save(level);
    }

    /** Raids that were running when the server stopped are over. */
    void started(ServerLevel level) {
        book.closeAll();
        save(level);
    }

    /** Written at once: after a crash, a plot with old chunks must not look free. */
    private void save(ServerLevel level) {
        setDirty();
        level.getDataStorage().scheduleSave();
    }

    void tick(ServerLevel level) {
        if (erasing != null) {
            if (erasing.isDone()) {
                IOException problem = erasing.join();
                erasing = null;
                if (problem == null) {
                    book.cleaned(cleaning);
                    MapStore.of(level.getServer()).unpin(MapGenerator.mapOf(level), cleaning);
                    save(level);
                } else {
                    // something else holds a file; the plot stays closed until it lets go
                    LOG.warn("Plot {} could not be erased yet", cleaning, problem);
                    pause = RETRY;
                }
            }
            return;
        }
        OptionalInt dirty = book.nextDirty();
        if (dirty.isEmpty() || pause-- > 0 || inUse(level, dirty.getAsInt())) {
            return;
        }
        pause = 0;
        cleaning = dirty.getAsInt();
        erasing = erase(level.getChunkSource().chunkMap, cleaning)
            .thenCombine(erase(((EntityStorage) level.entityManager.permanentStorage).simpleRegionStorage, cleaning), (chunks, entities) -> chunks != null ? chunks : entities);
    }

    /** A chunk still in memory would be saved again after it was erased. */
    private static boolean inUse(ServerLevel level, int plot) {
        ChunkMap chunks = level.getChunkSource().chunkMap;
        return holds(chunks.updatingChunkMap.keySet(), plot) || holds(chunks.visibleChunkMap.keySet(), plot) || holds(chunks.pendingUnloads.keySet(), plot)
            || holds(level.entityManager.chunkLoadStatuses.keySet(), plot);
    }

    private static boolean holds(LongSet chunks, int plot) {
        for (long key : chunks) {
            if (Plots.at(ChunkPos.getX(key), ChunkPos.getZ(key)) == plot) {
                return true;
            }
        }
        return false;
    }

    /**
     * Deletes the region files of a plot, which no other plot shares. It runs where the game reads and writes them, after everything that was
     * waiting to be written. Emptying the chunks one by one would write to the disk for each, and keep new raids from loading meanwhile.
     */
    private static CompletableFuture<@Nullable IOException> erase(SimpleRegionStorage chunks, int plot) {
        return chunks.synchronize(false).thenCompose(written -> chunks.worker.submitTask(() -> {
            try {
                RegionFileStorage files = chunks.worker.storage;
                int fromX = Math.floorDiv(Plots.mapX(plot), Plots.SIZE) * REGIONS;
                int fromZ = Math.floorDiv(Plots.mapZ(plot), Plots.SIZE) * REGIONS;
                for (int i = 0; i < REGIONS * REGIONS; i++) {
                    ChunkPos first = ChunkPos.minFromRegion(fromX + i % REGIONS, fromZ + i / REGIONS);
                    Optional<RegionFile> open = files.regionCache.remove(ChunkPos.pack(first.getRegionX(), first.getRegionZ()));
                    if (open != null && open.isPresent()) {
                        open.get().close();
                    }
                    Files.deleteIfExists(files.regionPath(first));
                }
                eraseLarge(files.regionPath(ChunkPos.ZERO).getParent(), plot);
                return null;
            } catch (IOException e) {
                return e;
            }
        }));
    }

    /** Chunks too large for a region file have one of their own: c.x.z.mcc. */
    private static void eraseLarge(Path folder, int plot) throws IOException {
        if (!Files.isDirectory(folder)) {
            return;
        }
        try (DirectoryStream<Path> large = Files.newDirectoryStream(folder, "c.*.mcc")) {
            for (Path file : large) {
                String[] name = file.getFileName().toString().split("\\.");
                if (name.length == 4 && Plots.at(Integer.parseInt(name[1]), Integer.parseInt(name[2])) == plot) {
                    Files.deleteIfExists(file);
                }
            }
        }
    }

    /** Copied chunks skip the block updates that tell the game about beds, barrels and the like, and an older copy may have left some. */
    static void loaded(ServerLevel level, LevelChunk chunk) {
        if (MapGenerator.mapOf(level) == null) {
            return;
        }
        PoiManager places = level.getPoiManager();
        ChunkPos at = chunk.getPos();
        List<PoiRecord> old = places.getInChunk(type -> true, at, PoiManager.Occupancy.ANY).toList();
        old.stream().filter(place -> !place.getPoiType().value().is(chunk.getBlockState(place.getPos()))).forEach(place -> places.remove(place.getPos()));
        for (int i = 0; i < chunk.getSections().length; i++) {
            if (chunk.getSections()[i].maybeHas(PoiTypes::hasPoi)) {
                SectionPos.of(at, chunk.getSectionYFromSectionIndex(i)).blocksInside().forEach(pos -> PoiTypes.forState(chunk.getBlockState(pos))
                    .filter(type -> places.getType(pos).isEmpty()).ifPresent(type -> places.add(pos.immutable(), type)));
            }
        }
    }
}
