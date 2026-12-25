package com.itmecasey.ot.compat;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.itmecasey.ot.Ids;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * What enemies wear and what loot barrels hold, for the recipe viewers, read from the loot tables in this mod's own jar. A data pack's changes do
 * not show here. Items of mods that are not there are left out.
 */
public final class Drops {
    public static final int COLUMNS = 8;
    public static final String TITLE = "category.ot.drops";

    /** Who or what, shown as {@code source}, and everything it can have. */
    public record Page(Identifier id, ItemStack source, List<ItemStack> drops) {
    }

    private Drops() {
    }

    public static List<Page> pages() {
        List<Page> pages = new ArrayList<>();
        enemy(pages, "stray", "strays");
        enemy(pages, "warden", "wardens");
        enemy(pages, "crow", "crows");
        enemy(pages, "operator", "operators");
        enemy(pages, "black_guard", "black_guard");
        enemy(pages, "hunter", "hunters");
        enemy(pages, "foreman", "foreman");
        enemy(pages, "foreman_guard", "foreman_guards");
        for (String boss : List.of("jack", "ruth", "dean", "varga", "varga_guard", "sexton", "widow", "powderman", "conductor")) {
            enemy(pages, boss, boss);
        }
        for (String spot : List.of("general", "weapons", "weapons_armory", "medical", "valuables", "loose")) {
            ItemStack barrel = new ItemStack(Items.BARREL);
            barrel.set(DataComponents.CUSTOM_NAME, Component.translatable("loot.ot." + spot));
            page(pages, spot, barrel, "loot/" + spot);
        }
        return pages;
    }

    /** Rows of slots the fullest page needs. */
    public static int rows(List<Page> pages) {
        return Math.max(1, (pages.stream().mapToInt(page -> page.drops().size()).max().orElse(1) + COLUMNS - 1) / COLUMNS);
    }

    private static void enemy(List<Page> pages, String entity, String table) {
        BuiltInRegistries.ITEM.getOptional(Ids.id(entity + "_spawn_egg"))
                .ifPresent(egg -> page(pages, entity, new ItemStack(egg), "gear/" + table, "gear/" + table + "_without_guns"));
    }

    private static void page(List<Page> pages, String name, ItemStack source, String... tables) {
        Map<String, ItemStack> found = new LinkedHashMap<>();
        for (String table : tables) {
            walk(read(table), found);
        }
        if (!found.isEmpty()) {
            pages.add(new Page(Ids.id("drops/" + name), source, List.copyOf(found.values())));
        }
    }

    private static JsonElement read(String table) {
        try (InputStream in = Drops.class.getResourceAsStream("/data/ot/loot_table/" + table + ".json")) {
            if (in != null) {
                try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
                    return JsonParser.parseReader(reader);
                }
            }
        } catch (IOException | RuntimeException e) {
            java.util.logging.Logger.getLogger("ot").warning("Operator's Theater: could not read the loot table " + table + ": " + e);
        }
        return new JsonObject();
    }

    private static void walk(JsonElement element, Map<String, ItemStack> found) {
        if (element.isJsonArray()) {
            element.getAsJsonArray().forEach(child -> walk(child, found));
        }
        if (!element.isJsonObject()) {
            return;
        }
        JsonObject object = element.getAsJsonObject();
        String type = object.has("type") && object.get("type").isJsonPrimitive() ? object.get("type").getAsString() : "";
        if (type.equals("minecraft:item") && object.has("name")) {
            item(object, found);
        } else if (type.equals("minecraft:loot_table") && object.has("value") && object.get("value").isJsonPrimitive()) {
            walk(read(object.get("value").getAsString().replace("ot:", "")), found);
        } else {
            object.asMap().values().forEach(child -> walk(child, found));
        }
    }

    private static void item(JsonObject entry, Map<String, ItemStack> found) {
        String id = entry.get("name").getAsString();
        Item item = BuiltInRegistries.ITEM.getOptional(Identifier.parse(id)).orElse(null);
        if (item == null) {
            return;
        }
        // a name of its own tells the signature things apart from the plain ones
        String name = "";
        JsonElement text = entry.toString().contains("minecraft:custom_name") ? find(entry, "minecraft:custom_name") : null;
        if (text != null && text.isJsonObject() && text.getAsJsonObject().has("translate")) {
            name = text.getAsJsonObject().get("translate").getAsString();
        }
        ItemStack stack = new ItemStack(item);
        if (!name.isEmpty()) {
            stack.set(DataComponents.CUSTOM_NAME, Component.translatable(name));
        }
        found.putIfAbsent(id + " " + name, stack);
    }

    private static JsonElement find(JsonElement element, String key) {
        if (element.isJsonObject()) {
            if (element.getAsJsonObject().has(key)) {
                return element.getAsJsonObject().get(key);
            }
            for (JsonElement child : element.getAsJsonObject().asMap().values()) {
                JsonElement found = find(child, key);
                if (found != null) {
                    return found;
                }
            }
        } else if (element.isJsonArray()) {
            for (JsonElement child : element.getAsJsonArray()) {
                JsonElement found = find(child, key);
                if (found != null) {
                    return found;
                }
            }
        }
        return null;
    }
}
