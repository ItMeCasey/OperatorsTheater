package com.itmecasey.ot.raid;

import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.JsonOps;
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

/** Reads the settings of every map. A running raid keeps the ones it started with. */
public final class SettingsLoader extends SimplePreparableReloadListener<Map<Identifier, MapSettings>> {
    private static final Logger LOG = LogUtils.getLogger();
    private static final FileToIdConverter FILES = FileToIdConverter.json("raid_settings");
    private static volatile Map<Identifier, MapSettings> all = Map.of();

    public static Map<Identifier, MapSettings> all() {
        return all;
    }

    @Override
    protected Map<Identifier, MapSettings> prepare(ResourceManager manager, ProfilerFiller profiler) {
        Map<Identifier, MapSettings> found = new TreeMap<>();
        FILES.listMatchingResources(manager).forEach((file, resource) -> {
            try (Reader reader = resource.openAsReader()) {
                MapSettings.CODEC.parse(JsonOps.INSTANCE, JsonParser.parseReader(reader))
                    .resultOrPartial(problem -> LOG.error("Raid settings {}: {}", file, problem)).ifPresent(settings -> found.put(FILES.fileToId(file), settings));
            } catch (IOException | JsonParseException e) {
                LOG.error("Raid settings {} cannot be read", file, e);
            }
        });
        return found;
    }

    @Override
    protected void apply(Map<Identifier, MapSettings> found, ResourceManager manager, ProfilerFiller profiler) {
        all = found;
    }
}
