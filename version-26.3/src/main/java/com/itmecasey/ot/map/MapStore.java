package com.itmecasey.ot.map;

import com.itmecasey.ot.ModInfo;
import com.mojang.logging.LogUtils;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.world.level.storage.LevelResource;
import org.slf4j.Logger;

/**
 * The saved maps of the running server. A map edited here is kept in the world folder, {@code ot/maps/<namespace>/<path>.zip}, and is used
 * instead of the one in the datapack, {@code data/<namespace>/raid_map/<path>.zip}. Read by chunk threads.
 */
public final class MapStore {
    private static final Logger LOG = LogUtils.getLogger();
    private static volatile MapStore current;

    private final MinecraftServer server;
    private final Map<Identifier, Optional<MapFile>> maps = new ConcurrentHashMap<>();
    private final Map<Identifier, Optional<MapFile>> scenery = new ConcurrentHashMap<>();
    /** What each open raid was started with. Saving a map does not change the raids that are running on it. */
    private final Map<Copy, MapFile> pinned = new ConcurrentHashMap<>();

    private record Copy(Identifier map, int plot) {
    }

    private MapStore(MinecraftServer server) {
        this.server = server;
    }

    public static synchronized MapStore of(MinecraftServer server) {
        if (current == null || current.server != server) {
            current = new MapStore(server);
        }
        return current;
    }

    static synchronized void stop() {
        current = null;
    }

    public Optional<MapFile> get(Identifier map) {
        return maps.computeIfAbsent(map, this::load);
    }

    /** What is to be seen around a map, {@code data/<namespace>/raid_scenery/<path>.zip}. Nobody gets there. */
    public Optional<MapFile> scenery(Identifier map) {
        return scenery.computeIfAbsent(map, id -> {
            try {
                return shipped(id, "raid_scenery/");
            } catch (IOException e) {
                LOG.error("Could not read the scenery of {}", id, e);
                return Optional.empty();
            }
        });
    }

    Optional<MapFile> forPlot(Identifier map, int plot) {
        MapFile pin = pinned.get(new Copy(map, plot));
        return pin == null ? get(map) : Optional.of(pin);
    }

    void pin(Identifier map, int plot, MapFile file) {
        pinned.put(new Copy(map, plot), file);
    }

    void unpin(Identifier map, int plot) {
        pinned.remove(new Copy(map, plot));
    }

    /** Written beside the old file first, so a crash never leaves half a map. */
    public void save(Identifier map, MapFile file) throws IOException {
        Path to = path(map);
        Files.createDirectories(to.getParent());
        Path part = to.resolveSibling(to.getFileName() + ".part");
        try (OutputStream out = Files.newOutputStream(part)) {
            file.write(out);
        }
        Files.move(part, to, StandardCopyOption.REPLACE_EXISTING);
        maps.put(map, Optional.of(file));
    }

    private Optional<MapFile> load(Identifier map) {
        try {
            Path edited = path(map);
            if (Files.isRegularFile(edited)) {
                try (InputStream in = Files.newInputStream(edited)) {
                    return Optional.of(MapFile.read(in));
                }
            }
            Optional<MapFile> shipped = shipped(map, "raid_map/");
            if (shipped.isPresent()) {
                return shipped;
            }
            LOG.warn("There is no map file for {}", map);
        } catch (IOException e) {
            LOG.error("Could not read the map {}", map, e);
        }
        return Optional.empty();
    }

    private Optional<MapFile> shipped(Identifier map, String folder) throws IOException {
        Optional<Resource> file = server.getResourceManager().getResource(map.withPath(path -> folder + path + ".zip"));
        if (file.isEmpty()) {
            return Optional.empty();
        }
        try (InputStream in = file.get().open()) {
            return Optional.of(MapFile.read(in));
        }
    }

    private Path path(Identifier map) {
        return server.getWorldPath(LevelResource.ROOT).resolve(ModInfo.ID).resolve("maps").resolve(map.getNamespace()).resolve(map.getPath() + ".zip");
    }
}
