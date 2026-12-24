package com.itmecasey.ot.map;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;

/** Saves the workshop copy of a map as the map, a few chunks at a time so that a large one does not stop the server. */
public final class MapSaver {
    private static final int AT_ONCE = 64;
    private static final List<MapSaver> RUNNING = new ArrayList<>();

    private final ServerLevel level;
    private final Identifier map;
    private final MapFile old;
    /** Told null when the map is saved, or what went wrong. */
    private final Consumer<Exception> done;
    private final Map<Integer, byte[]> chunks = new HashMap<>();
    private final List<ChunkPos> waiting = new ArrayList<>();
    private int next;

    private MapSaver(ServerLevel level, Identifier map, MapFile old, Consumer<Exception> done) {
        this.level = level;
        this.map = map;
        this.old = old;
        this.done = done;
    }

    /** False when the map has no file, is being saved already or its workshop is being cleared. */
    public static boolean start(ServerLevel level, Consumer<Exception> done) {
        Identifier map = MapGenerator.mapOf(level);
        if (map == null || RaidPlots.of(level).book().isDirty(PlotBook.WORKSHOP) || saving(level)) {
            return false;
        }
        return MapStore.of(level.getServer()).get(map).map(old -> RUNNING.add(new MapSaver(level, map, old, done))).orElse(false);
    }

    public static boolean saving(ServerLevel level) {
        return RUNNING.stream().anyMatch(s -> s.level == level);
    }

    static void tickAll() {
        for (MapSaver saver : List.copyOf(RUNNING)) {
            try {
                if (saver.tick()) {
                    RUNNING.remove(saver);
                    saver.done.accept(null);
                }
            } catch (IOException | RuntimeException e) {
                RUNNING.remove(saver);
                saver.done.accept(e);
            }
        }
    }

    static void stop() {
        RUNNING.clear();
    }

    private boolean tick() throws IOException {
        int count = old.width() * old.length();
        int mapX = Plots.mapX(PlotBook.WORKSHOP);
        int mapZ = Plots.mapZ(PlotBook.WORKSHOP);
        while (waiting.size() < AT_ONCE && next < count) {
            waiting.add(new ChunkPos(mapX + next % old.width(), mapZ + next / old.width()));
            next++;
        }
        for (ChunkPos at : List.copyOf(waiting)) {
            // runs out by itself soon after the last time it is asked for
            level.getChunkSource().addTicketWithRadius(TicketType.ENDER_PEARL, at, 0);
            LevelChunk chunk = level.getChunkSource().getChunkNow(at.x(), at.z());
            if (chunk != null && level.areEntitiesLoaded(at.pack())) {
                byte[] packed = MapChunks.pack(level, chunk, mapX, mapZ);
                if (packed != null) {
                    chunks.put(old.key(at.x() - mapX, at.z() - mapZ), packed);
                }
                waiting.remove(at);
            }
        }
        if (next < count || !waiting.isEmpty()) {
            return false;
        }
        MapStore.of(level.getServer()).save(map, new MapFile(old.width(), old.length(), chunks));
        return true;
    }
}
