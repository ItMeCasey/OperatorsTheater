package com.itmecasey.ot.safehouse;

import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.itmecasey.ot.ModInfo;
import com.mojang.logging.LogUtils;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.TreeMap;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import org.slf4j.Logger;

/** Reads {@code safehouse_station} and {@code safehouse_flat}, where data packs change what things cost, take and make. */
public final class SafehouseData extends SimplePreparableReloadListener<Catalog> {
    private static final Logger LOG = LogUtils.getLogger();
    private static volatile Catalog catalog = Catalog.EMPTY;

    private static JsonObject parts;

    /** The mod's own list of parts, which is read before the registries open and no data pack changes. */
    private static synchronized JsonObject parts() {
        if (parts == null) {
            try (Reader reader = new InputStreamReader(Objects.requireNonNull(SafehouseData.class.getResourceAsStream("/data/ot/safehouse_parts.json")), StandardCharsets.UTF_8)) {
                parts = JsonParser.parseReader(reader).getAsJsonObject();
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        }
        return parts;
    }

    static List<String> partNames() {
        return parts().keySet().stream().map(id -> id.substring(id.indexOf(':') + 1)).toList();
    }

    static int stack(String name) {
        JsonObject part = parts().getAsJsonObject(ModInfo.ID + ":" + name);
        return part == null ? 16 : part.get("stack").getAsInt();
    }

    static String rarity(String name) {
        JsonObject part = parts().getAsJsonObject(ModInfo.ID + ":" + name);
        return part == null ? "" : part.get("rarity").getAsString();
    }

    public static Catalog catalog() {
        return catalog;
    }

    private static Map<String, JsonObject> read(ResourceManager manager, String folder) {
        FileToIdConverter files = FileToIdConverter.json(folder);
        Map<String, JsonObject> found = new TreeMap<>();
        files.listMatchingResources(manager).forEach((file, resource) -> {
            try (Reader reader = resource.openAsReader()) {
                found.put(files.fileToId(file).getPath(), JsonParser.parseReader(reader).getAsJsonObject());
            } catch (IOException | JsonParseException | IllegalStateException e) {
                LOG.error("{} cannot be read", file, e);
            }
        });
        return found;
    }

    @Override
    protected Catalog prepare(ResourceManager manager, ProfilerFiller profiler) {
        Map<String, Catalog.Station> stations = new LinkedHashMap<>();
        read(manager, "safehouse_station").forEach((id, json) -> {
            try {
                stations.put(id, Catalog.station(id, json));
            } catch (RuntimeException e) {
                LOG.error("Safehouse station {} is not right", id, e);
            }
        });
        List<Catalog.Flat> flats = new ArrayList<>();
        read(manager, "safehouse_flat").forEach((id, json) -> {
            try {
                flats.add(Catalog.flat(json));
            } catch (RuntimeException e) {
                LOG.error("Safehouse flat {} is not right", id, e);
            }
        });
        return Catalog.of(stations, flats);
    }

    @Override
    protected void apply(Catalog found, ResourceManager manager, ProfilerFiller profiler) {
        catalog = found;
    }
}
