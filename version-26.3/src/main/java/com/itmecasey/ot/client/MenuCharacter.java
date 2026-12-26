package com.itmecasey.ot.client;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.RaidWorld;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.JsonOps;
import java.io.IOException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Lightweight persisted snapshot of the player's last Raid character loadout
 * ({@code config/ot-menu-character.json}) for the Escape from Varga main menu preview.
 */
public final class MenuCharacter {
    private static final Logger LOG = LogUtils.getLogger();
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    private static final String FILE_NAME = "ot-menu-character.json";
    private static final int SAVE_INTERVAL_TICKS = 40;

    private static int tickCounter;
    private static @Nullable String lastWritten;
    private static boolean loaded;
    private static @Nullable Snapshot cached;

    private MenuCharacter() {
    }

    public record Snapshot(
        ItemStack mainHand,
        ItemStack offHand,
        ItemStack head,
        ItemStack chest,
        ItemStack legs,
        ItemStack feet,
        List<ItemStack> worn
    ) {
        public boolean hasAnyGear() {
            return !mainHand.isEmpty() || !offHand.isEmpty()
                || !head.isEmpty() || !chest.isEmpty()
                || !legs.isEmpty() || !feet.isEmpty()
                || !worn.isEmpty();
        }
    }

    private static Path filePath() {
        return Minecraft.getInstance().gameDirectory.toPath().resolve("config").resolve(FILE_NAME);
    }

    /** Called every client tick. Periodically updates the snapshot while inside a Raid world. */
    static void tick(Minecraft mc) {
        if (!RaidWorld.current() || mc.player == null) {
            tickCounter = 0;
            return;
        }
        if (++tickCounter >= SAVE_INTERVAL_TICKS) {
            tickCounter = 0;
            savePlayer(mc.player);
        }
    }

    /** Called when leaving a world/server. Saves one final Raid snapshot if still in a Raid world. */
    static void leave() {
        tickCounter = 0;
        Minecraft mc = Minecraft.getInstance();
        if (RaidWorld.current() && mc.player != null) {
            savePlayer(mc.player);
        }
        invalidateCache();
    }

    /** Forces an immediate snapshot save (for example when closing GearScreen in a Raid world). */
    public static void saveNow() {
        Minecraft mc = Minecraft.getInstance();
        if (RaidWorld.current() && mc.player != null) {
            savePlayer(mc.player);
        }
    }

    public static void invalidateCache() {
        loaded = false;
        cached = null;
    }

    /** Returns the saved Raid character snapshot, or {@code null} if none has been saved yet. */
    public static @Nullable Snapshot load() {
        if (loaded) {
            return cached;
        }
        loaded = true;
        cached = readFromDisk();
        return cached;
    }

    public static boolean hasSaved() {
        return load() != null;
    }

    private static void savePlayer(LocalPlayer player) {
        try {
            JsonObject root = new JsonObject();
            root.add("mainHand", encodeStack(player.getMainHandItem(), player));
            root.add("offHand", encodeStack(player.getOffhandItem(), player));
            root.add("head", encodeStack(player.getItemBySlot(EquipmentSlot.HEAD), player));
            root.add("chest", encodeStack(player.getItemBySlot(EquipmentSlot.CHEST), player));
            root.add("legs", encodeStack(player.getItemBySlot(EquipmentSlot.LEGS), player));
            root.add("feet", encodeStack(player.getItemBySlot(EquipmentSlot.FEET), player));

            JsonArray worn = new JsonArray();
            for (ItemStack stack : readOaWorn(player)) {
                if (!stack.isEmpty()) {
                    worn.add(encodeStack(stack, player));
                }
            }
            if (!worn.isEmpty()) {
                root.add("worn", worn);
            }

            String json = GSON.toJson(root);
            if (Objects.equals(json, lastWritten)) {
                return;
            }
            Path path = filePath();
            Files.createDirectories(path.getParent());
            Files.writeString(path, json, StandardCharsets.UTF_8);
            lastWritten = json;
            loaded = false;
        } catch (IOException | RuntimeException e) {
            LOG.debug("Failed to save menu character snapshot: {}", e.toString());
        }
    }

    private static JsonObject encodeStack(ItemStack stack, Player player) {
        JsonObject obj = new JsonObject();
        if (stack.isEmpty()) {
            return obj;
        }
        Identifier id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        obj.addProperty("id", id.toString());
        if (stack.getCount() > 1) {
            obj.addProperty("count", stack.getCount());
        }
        try {
            var ops = player.registryAccess().createSerializationContext(JsonOps.INSTANCE);
            ItemStack.CODEC.encodeStart(ops, stack).result().ifPresent(encoded -> obj.add("stack", encoded));
        } catch (RuntimeException ignored) {
            // Fall back to plain item ID if full component encoding fails.
        }
        return obj;
    }

    private static ItemStack decodeStack(@Nullable JsonElement element) {
        if (element == null || !element.isJsonObject()) {
            return ItemStack.EMPTY;
        }
        JsonObject obj = element.getAsJsonObject();
        if (!obj.has("id")) {
            return ItemStack.EMPTY;
        }
        String rawId = obj.get("id").getAsString();
        Identifier id = Identifier.tryParse(rawId);
        if (id == null) {
            return ItemStack.EMPTY;
        }
        Item item = BuiltInRegistries.ITEM.getOptional(id).orElse(null);
        if (item == null) {
            return ItemStack.EMPTY;
        }
        int count = obj.has("count") ? Math.max(1, obj.get("count").getAsInt()) : 1;
        // On the title screen mc.level is null, so construct directly from the registered item.
        // Full stack components are preserved on disk for future in-level consumers.
        return new ItemStack(item, count);
    }

    private static @Nullable Snapshot readFromDisk() {
        Path path = filePath();
        if (!Files.isRegularFile(path)) {
            return null;
        }
        try {
            String raw = Files.readString(path, StandardCharsets.UTF_8);
            JsonElement parsed = JsonParser.parseString(raw);
            if (!parsed.isJsonObject()) {
                return null;
            }
            JsonObject root = parsed.getAsJsonObject();
            List<ItemStack> worn = new ArrayList<>();
            if (root.has("worn") && root.get("worn").isJsonArray()) {
                for (JsonElement el : root.getAsJsonArray("worn")) {
                    ItemStack s = decodeStack(el);
                    if (!s.isEmpty()) {
                        worn.add(s);
                    }
                }
            }
            lastWritten = raw;
            return new Snapshot(
                decodeStack(root.get("mainHand")),
                decodeStack(root.get("offHand")),
                decodeStack(root.get("head")),
                decodeStack(root.get("chest")),
                decodeStack(root.get("legs")),
                decodeStack(root.get("feet")),
                List.copyOf(worn)
            );
        } catch (IOException | RuntimeException e) {
            LOG.debug("Failed to read menu character snapshot: {}", e.toString());
            return null;
        }
    }

    /** Safely reads Operator's Armory worn Carry/Wardrobe items via reflection when OA is loaded. */
    @SuppressWarnings("unchecked")
    private static List<ItemStack> readOaWorn(Player player) {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return List.of();
        }
        List<ItemStack> out = new ArrayList<>();
        String[] candidates = {"com.itmecasey.oa.gear.Carry", "com.itmecasey.oa.gear.Wardrobe"};
        for (String className : candidates) {
            try {
                Class<?> cls = Class.forName(className);
                for (String methodName : new String[]{"worn", "items", "all"}) {
                    try {
                        Method m = cls.getMethod(methodName, Player.class);
                        Object result = m.invoke(null, player);
                        if (result instanceof Iterable<?> iterable) {
                            for (Object item : iterable) {
                                if (item instanceof ItemStack stack && !stack.isEmpty()) {
                                    out.add(stack);
                                }
                            }
                            break;
                        }
                    } catch (NoSuchMethodException ignored) {
                    }
                }
            } catch (ReflectiveOperationException | LinkageError | RuntimeException ignored) {
                // OA API shape varies or is absent; keep snapshot robust.
            }
        }
        return out;
    }
}
