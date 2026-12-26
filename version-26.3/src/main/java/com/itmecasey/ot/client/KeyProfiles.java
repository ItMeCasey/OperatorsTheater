package com.itmecasey.ot.client;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.itmecasey.ot.RaidWorld;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.logging.LogUtils;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import org.slf4j.Logger;

/**
 * Keeps separate Raid and Survival keybind profiles in {@code config/ot-keys-raid.json}
 * and {@code config/ot-keys-survival.json}. Saves the outgoing profile whenever leaving
 * a world or switching modes, snapshots Survival bindings on first Survival entry, and
 * seeds Tarkov-style defaults on first Raid entry.
 */
public final class KeyProfiles {
    private static final Logger LOG = LogUtils.getLogger();
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    private static final String RAID = "raid";
    private static final String SURVIVAL = "survival";
    private static final String UNKNOWN = "key.keyboard.unknown";
    private static final String BEI_PREFIX = "key.bei.";

    private static final Map<String, String> RAID_DEFAULTS = Map.ofEntries(
            Map.entry("key.oa.crouch", "key.keyboard.c"),
            Map.entry("key.oa.prone", "key.keyboard.z"),
            Map.entry("key.oa.walk_slow", "key.keyboard.x"),
            Map.entry("key.oa.lean_left", "key.keyboard.q"),
            Map.entry("key.oa.lean_right", "key.keyboard.e"),
            Map.entry("key.oa.gear", "key.keyboard.tab"),
            Map.entry("key.inventory", UNKNOWN),
            Map.entry("key.playerlist", "key.keyboard.grave.accent"),
            Map.entry("key.sprint", "key.keyboard.left.shift"),
            Map.entry("key.sneak", UNKNOWN),
            Map.entry("key.oa.reload", "key.keyboard.r"),
            Map.entry("key.oa.fire_mode", "key.keyboard.b"),
            Map.entry("key.oa.lamp", "key.keyboard.t"),
            Map.entry("key.oa.goggles", "key.keyboard.n"),
            Map.entry("key.oa.headlamp", "key.keyboard.h"),
            Map.entry("key.oa.grenade", "key.keyboard.g"),
            Map.entry("key.oa.melee", "key.keyboard.v"),
            Map.entry("key.oa.strike", UNKNOWN),
            Map.entry("key.oa.check", "key.keyboard.y"),
            Map.entry("key.oa.field_strip", "key.keyboard.k"),
            Map.entry("key.oa.zero_up", "key.keyboard.page.up"),
            Map.entry("key.oa.zero_down", "key.keyboard.page.down"),
            Map.entry("key.oa.windage_left", "key.keyboard.left"),
            Map.entry("key.oa.windage_right", "key.keyboard.right"),
            Map.entry("key.ot.raid", "key.keyboard.o"),
            Map.entry("key.ot.interact", "key.keyboard.f"),
            Map.entry("key.ot.map", "key.keyboard.m"),
            Map.entry("key.ot.faction", "key.keyboard.semicolon"),
            Map.entry("key.drop", "key.keyboard.backspace"),
            Map.entry("key.swapOffhand", "key.keyboard.u"),
            Map.entry("key.chat", "key.keyboard.enter"),
            Map.entry("key.push_to_talk", "key.keyboard.caps.lock"),
            Map.entry("key.mute_microphone", "key.keyboard.comma"),
            Map.entry("key.voice_chat", "key.keyboard.period"),
            Map.entry("key.voice_chat_group", "key.keyboard.apostrophe"),
            Map.entry("key.smwti.hold", UNKNOWN),
            Map.entry("iris.keybind.reload", UNKNOWN),
            Map.entry("iris.keybind.shaderPackSelection", UNKNOWN),
            Map.entry("iris.keybind.toggleShaders", UNKNOWN)
    );

    private static String active;

    private KeyProfiles() {
    }

    static void tick(Minecraft minecraft) {
        if (minecraft.player == null || minecraft.level == null || minecraft.options == null) {
            return;
        }
        String mode = RaidWorld.current() ? RAID : SURVIVAL;
        if (mode.equals(active)) {
            return;
        }
        if (active != null) {
            save(minecraft, active);
        }
        loadOrSeed(minecraft, mode);
        active = mode;
    }

    static void leave() {
        if (active == null) {
            return;
        }
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.options != null) {
            save(minecraft, active);
        }
        active = null;
    }

    private static Path profilePath(Minecraft minecraft, String mode) {
        return minecraft.gameDirectory.toPath().resolve("config").resolve("ot-keys-" + mode + ".json");
    }

    private static void save(Minecraft minecraft, String mode) {
        Map<String, String> bindings = capture(minecraft.options.keyMappings);
        write(profilePath(minecraft, mode), bindings);
    }

    private static void loadOrSeed(Minecraft minecraft, String mode) {
        Path file = profilePath(minecraft, mode);
        if (Files.isRegularFile(file)) {
            Map<String, String> loaded = read(file);
            if (!loaded.isEmpty()) {
                apply(minecraft, loaded);
                return;
            }
        }
        if (RAID.equals(mode)) {
            Map<String, String> seeded = seedRaidDefaults(capture(minecraft.options.keyMappings));
            write(file, seeded);
            apply(minecraft, seeded);
        } else {
            Map<String, String> snapshot = capture(minecraft.options.keyMappings);
            write(file, snapshot);
        }
    }

    private static Map<String, String> capture(KeyMapping[] mappings) {
        Map<String, String> bindings = new TreeMap<>();
        for (KeyMapping mapping : mappings) {
            if (mapping != null) {
                bindings.put(mapping.getName(), mapping.saveString());
            }
        }
        return bindings;
    }

    static Map<String, String> seedRaidDefaults(Map<String, String> current) {
        Map<String, String> result = new TreeMap<>(current);
        for (String name : current.keySet()) {
            if (name.startsWith(BEI_PREFIX)) {
                result.put(name, UNKNOWN);
            }
        }
        result.putAll(RAID_DEFAULTS);
        return result;
    }

    private static void apply(Minecraft minecraft, Map<String, String> bindings) {
        boolean changed = false;
        for (KeyMapping mapping : minecraft.options.keyMappings) {
            if (mapping == null) {
                continue;
            }
            String value = bindings.get(mapping.getName());
            if (value == null || value.isEmpty()) {
                continue;
            }
            try {
                mapping.setKey(InputConstants.getKey(value));
                changed = true;
            } catch (IllegalArgumentException e) {
                LOG.warn("Ignoring invalid key binding '{}' -> '{}'", mapping.getName(), value);
            }
        }
        if (changed) {
            KeyMapping.resetMapping();
            try {
                minecraft.options.save();
            } catch (RuntimeException e) {
                LOG.warn("Failed to save options after applying key profile", e);
            }
        }
    }

    private static Map<String, String> read(Path file) {
        Map<String, String> bindings = new TreeMap<>();
        try {
            String raw = Files.readString(file, StandardCharsets.UTF_8);
            JsonElement parsed = JsonParser.parseString(raw);
            if (parsed == null || !parsed.isJsonObject()) {
                LOG.warn("Ignoring malformed key profile {} (expected JSON object)", file);
                return bindings;
            }
            JsonObject obj = parsed.getAsJsonObject();
            for (Map.Entry<String, JsonElement> entry : obj.entrySet()) {
                JsonElement val = entry.getValue();
                if (val != null && val.isJsonPrimitive() && val.getAsJsonPrimitive().isString()) {
                    bindings.put(entry.getKey(), val.getAsString());
                }
            }
        } catch (IOException | RuntimeException e) {
            LOG.warn("Failed to read key profile {}", file, e);
        }
        return bindings;
    }

    private static void write(Path file, Map<String, String> bindings) {
        try {
            Path parent = file.getParent();
            if (parent != null) {
                Files.createDirectories(parent);
            }
            Files.writeString(file, GSON.toJson(bindings), StandardCharsets.UTF_8);
        } catch (IOException | RuntimeException e) {
            LOG.warn("Failed to write key profile {}", file, e);
        }
    }
}
