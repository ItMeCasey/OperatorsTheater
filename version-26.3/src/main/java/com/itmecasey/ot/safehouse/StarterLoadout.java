package com.itmecasey.ot.safehouse;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.slf4j.Logger;

/**
 * Issues the one-time Day-1 Raid starter loadout into the player's inventory, with any overflow
 * placed directly into their monolithic Safehouse Stash. Safely skips optional mods when absent.
 */
final class StarterLoadout {
    private static final Logger LOG = LogUtils.getLogger();

    private StarterLoadout() {
    }

    static void grant(ServerPlayer player, Houses.House house) {
        List<ItemStack> kit = buildKit();
        if (kit.isEmpty()) {
            return;
        }
        Inventory inventory = player.getInventory();
        int capacity = stashCapacity(house);
        boolean stashed = false;
        int given = 0;

        for (ItemStack raw : kit) {
            if (raw.isEmpty() || raw.is(Items.AIR)) {
                continue;
            }
            ItemStack remaining = raw.copy();
            inventory.add(remaining);
            if (!remaining.isEmpty()) {
                if (putInStash(house, capacity, remaining)) {
                    stashed = true;
                } else {
                    LOG.warn("Starter loadout overflow could not fit in Stash for {}: {}", player.getScoreboardName(), remaining);
                }
            }
            given++;
        }

        if (stashed) {
            Houses.of(player.level().getServer()).setDirty();
        }
        if (given > 0) {
            player.sendSystemMessage(Component.translatable(stashed ? "ot.safehouse.starter_granted_stash" : "ot.safehouse.starter_granted"));
        }
    }

    private static List<ItemStack> buildKit() {
        List<ItemStack> items = new ArrayList<>();
        if (BarelyCoreMods.isLoaded("oa")) {
            addArmoryGear(items);
        }
        if (BarelyCoreMods.isLoaded("oi")) {
            for (StarterPolicy.Entry entry : StarterPolicy.MEDICAL_AND_RATIONS) {
                addIfPresent(items, entry.id(), entry.count());
            }
        }
        if (BarelyCoreMods.isLoaded("oe")) {
            addIfPresent(items, StarterPolicy.SCRIP.id(), StarterPolicy.SCRIP.count());
        }
        return items;
    }

    private static void addArmoryGear(List<ItemStack> items) {
        // 1. Assembled and loaded Marek M9C sidearm
        try {
            Class<?> gunParts = Class.forName("com.itmecasey.oa.gun.GunParts");
            Class<?> partTree = Class.forName("com.itmecasey.oa.gun.PartTree");
            Class<?> gunItem = Class.forName("com.itmecasey.oa.GunItem");
            @SuppressWarnings("unchecked")
            Map<String, ?> builds = (Map<String, ?>) gunParts.getMethod("builds").invoke(null);
            Object tree = builds.get(StarterPolicy.SIDEARM_BUILD);
            if (tree != null) {
                ItemStack pistol = (ItemStack) gunItem.getMethod("loaded", partTree).invoke(null, tree);
                if (!pistol.isEmpty() && !pistol.is(Items.AIR)) {
                    items.add(pistol);
                }
            }
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("Could not assemble starter sidearm '{}' from Operator's Armory: {}", StarterPolicy.SIDEARM_BUILD, e.toString());
        }

        // 2. Two full spare magazines
        try {
            Class<?> rounds = Class.forName("com.itmecasey.oa.item.Rounds");
            Method full = rounds.getMethod("full", String.class, String.class);
            for (int i = 0; i < StarterPolicy.SIDEARM_MAG_COUNT; i++) {
                ItemStack mag = (ItemStack) full.invoke(null, StarterPolicy.SIDEARM_MAG, StarterPolicy.SIDEARM_ROUND);
                if (!mag.isEmpty() && !mag.is(Items.AIR)) {
                    items.add(mag);
                }
            }
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("Could not fill starter magazines '{}', adding empty magazines if present: {}", StarterPolicy.SIDEARM_MAG, e.toString());
            addIfPresent(items, StarterPolicy.SIDEARM_MAG, StarterPolicy.SIDEARM_MAG_COUNT);
        }

        // 3. Ammo box with 50 rounds of 9x19mm FMJ
        ItemStack box = resolve(StarterPolicy.AMMO_BOX, 1);
        if (!box.isEmpty()) {
            try {
                Class<?> rounds = Class.forName("com.itmecasey.oa.item.Rounds");
                rounds.getMethod("set", ItemStack.class, List.class).invoke(null, box, Collections.nCopies(StarterPolicy.AMMO_BOX_ROUNDS, StarterPolicy.SIDEARM_ROUND));
            } catch (ReflectiveOperationException | RuntimeException e) {
                LOG.warn("Could not fill starter ammo box '{}' with '{}': {}", StarterPolicy.AMMO_BOX, StarterPolicy.SIDEARM_ROUND, e.toString());
            }
            items.add(box);
        }

        // 4. Basic rig
        addIfPresent(items, StarterPolicy.RIG, 1);
    }

    private static void addIfPresent(List<ItemStack> items, String id, int count) {
        ItemStack stack = resolve(id, count);
        if (!stack.isEmpty()) {
            items.add(stack);
        }
    }

    private static ItemStack resolve(String rawId, int count) {
        if (count <= 0) {
            return ItemStack.EMPTY;
        }
        Identifier id = Identifier.tryParse(rawId);
        if (id == null) {
            return ItemStack.EMPTY;
        }
        Optional<Item> found = BuiltInRegistries.ITEM.getOptional(id);
        if (found.isEmpty() || found.get() == Items.AIR) {
            return ItemStack.EMPTY;
        }
        return new ItemStack(found.get(), count);
    }

    private static int stashCapacity(Houses.House house) {
        Catalog.Station station = SafehouseData.catalog().stations().get(Home.STORAGE);
        if (station == null) {
            return StashSort.DEFAULT_SLOTS;
        }
        int tier = Math.max(1, house.home.tier(Home.STORAGE));
        return StashSort.roundSlots(Math.max(StashSort.DEFAULT_SLOTS, (int) station.tier(tier).effect("slots", StashSort.DEFAULT_SLOTS)));
    }

    private static boolean putInStash(Houses.House house, int capacity, ItemStack remaining) {
        boolean changed = false;
        for (int i = 0; i < capacity && !remaining.isEmpty(); i++) {
            ItemStack existing = house.items.get(i);
            if (existing != null && !existing.isEmpty() && ItemStack.isSameItemSameComponents(existing, remaining)
                && existing.getCount() < existing.getMaxStackSize()) {
                int move = Math.min(existing.getMaxStackSize() - existing.getCount(), remaining.getCount());
                existing.grow(move);
                remaining.shrink(move);
                changed = true;
            }
        }
        for (int i = 0; i < capacity && !remaining.isEmpty(); i++) {
            ItemStack existing = house.items.get(i);
            if (existing == null || existing.isEmpty()) {
                int move = Math.min(remaining.getMaxStackSize(), remaining.getCount());
                ItemStack placed = remaining.copy();
                placed.setCount(move);
                house.items.put(i, placed);
                remaining.shrink(move);
                changed = true;
            }
        }
        return changed;
    }
}
