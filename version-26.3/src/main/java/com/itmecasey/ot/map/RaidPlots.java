package com.itmecasey.ot.map;

import com.itmecasey.ot.Ids;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import it.unimi.dsi.fastutil.longs.LongSet;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.UUID;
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
import net.minecraft.world.level.chunk.storage.IOWorker;
import net.minecraft.world.level.entity.ChunkEntities;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/** The copies of one map: opens a fresh one for a raid, and clears it off the disk when the raid is over. Kept with the dimension. */
public final class RaidPlots extends SavedData {
    /** Chunks around a map that can have been loaded by somebody in it: the largest view distance and what loading needs beyond it. */
    private static final int REACH = 48;
    private static final int CLEANED_PER_TICK = 1024;

    private static final Codec<PlotBook> BOOK = RecordCodecBuilder.create(i -> i.group(
        Open.CODEC.listOf().fieldOf("open").forGetter(book -> book.open().entrySet().stream().map(e -> new Open(e.getKey(), e.getValue())).toList()),
        Codec.INT.listOf().fieldOf("dirty").forGetter(book -> List.copyOf(book.dirty()))
    ).apply(i, (open, dirty) -> new PlotBook(open.stream().collect(Collectors.toMap(Open::plot, Open::raid)), dirty)));
    private static final SavedDataType<RaidPlots> TYPE = new SavedDataType<>(Ids.id("plots"), () -> new RaidPlots(new PlotBook()), BOOK.xmap(RaidPlots::new, plots -> plots.book));

    private final PlotBook book;
    /** How far the plot being cleaned is. */
    private int cleaning = -1;
    private int next;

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
        OptionalInt dirty = book.nextDirty();
        if (dirty.isEmpty()) {
            return;
        }
        int plot = dirty.getAsInt();
        if (plot != cleaning) {
            cleaning = plot;
            next = 0;
        }
        int side = Plots.LARGEST_MAP + 2 * REACH;
        int fromX = Plots.mapX(plot) - REACH;
        int fromZ = Plots.mapZ(plot) - REACH;
        if (inUse(level, plot)) {
            next = 0;
            return;
        }
        for (int end = Math.min(next + CLEANED_PER_TICK, side * side); next < end; next++) {
            erase(level, new ChunkPos(fromX + next % side, fromZ + next / side));
        }
        if (next == side * side) {
            cleaning = -1;
            book.cleaned(plot);
            MapStore.of(level.getServer()).unpin(MapGenerator.mapOf(level), plot);
            save(level);
        }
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

    private static void erase(ServerLevel level, ChunkPos at) {
        level.getChunkSource().chunkMap.write(at, IOWorker.STORE_EMPTY);
        level.entityManager.permanentStorage.storeEntities(new ChunkEntities<>(at, List.of()));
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
