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
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.slf4j.Logger;

/**
 * Issues the one-time Day-1 Raid starter loadout directly into the player's monolithic Safehouse Stash,
 * leaving the player completely empty on spawn. Safely skips optional mods when absent.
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
        int capacity = stashCapacity(house);
        boolean stashed = false;
        int given = 0;

        for (ItemStack raw : kit) {
            if (raw.isEmpty() || raw.is(Items.AIR)) {
                continue;
            }
            ItemStack remaining = raw.copy();
            if (putInStash(house, capacity, remaining)) {
                stashed = true;
                given++;
            }
            if (!remaining.isEmpty()) {
                LOG.warn("Starter loadout item could not fit in Stash for {}: {}", player.getScoreboardName(), remaining);
            }
        }

        if (stashed) {
            Houses.of(player.level().getServer()).setDirty();
        }
        if (given > 0) {
            LOG.info("Granted starter loadout to {} in Safehouse Stash: {} item stacks (capacity={})", player.getScoreboardName(), given, capacity);
            player.sendSystemMessage(Component.translatable("ot.safehouse.starter_granted_stash"));
        } else {
            LOG.warn("Starter loadout granted 0 items to {} (kit.size={}, capacity={})", player.getScoreboardName(), kit.size(), capacity);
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
        // 1. Primary carbine (IW4 iron sights) + spare loaded mags + 5.56 FMJ ammo box
        addGunBuild(items, StarterPolicy.PRIMARY_BUILD);
        addLoadedMags(items, StarterPolicy.PRIMARY_MAG, StarterPolicy.PRIMARY_ROUND, StarterPolicy.PRIMARY_MAG_COUNT);
        addAmmoBox(items, StarterPolicy.PRIMARY_ROUND, StarterPolicy.PRIMARY_AMMO_BOX_ROUNDS);

        // 2. Second primary (M9K SMG) + spare loaded mags + 9x19mm FMJ ammo box
        addGunBuild(items, StarterPolicy.SECONDARY_PRIMARY_BUILD);
        addLoadedMags(items, StarterPolicy.SECONDARY_PRIMARY_MAG, StarterPolicy.SECONDARY_PRIMARY_ROUND, StarterPolicy.SECONDARY_PRIMARY_MAG_COUNT);
        addAmmoBox(items, StarterPolicy.SECONDARY_PRIMARY_ROUND, StarterPolicy.SECONDARY_PRIMARY_AMMO_BOX_ROUNDS);

        // 3. Sidearm (Marek M9C) + spare loaded mags + 9x19mm FMJ ammo box
        addGunBuild(items, StarterPolicy.SIDEARM_BUILD);
        addLoadedMags(items, StarterPolicy.SIDEARM_MAG, StarterPolicy.SIDEARM_ROUND, StarterPolicy.SIDEARM_MAG_COUNT);
        addAmmoBox(items, StarterPolicy.SIDEARM_ROUND, StarterPolicy.AMMO_BOX_ROUNDS);

        // 4. Protective & carry gear (helmet, flak vests, headset, light rig, day pack, flashbangs)
        for (StarterPolicy.Entry entry : StarterPolicy.GEAR) {
            addIfPresent(items, entry.id(), entry.count());
        }
    }

    private static void addGunBuild(List<ItemStack> items, String buildName) {
        try {
            Class<?> gunParts = Class.forName("com.itmecasey.oa.gun.GunParts");
            Class<?> partTree = Class.forName("com.itmecasey.oa.gun.PartTree");
            Class<?> gunItem = Class.forName("com.itmecasey.oa.GunItem");
            @SuppressWarnings("unchecked")
            Map<String, ?> builds = (Map<String, ?>) gunParts.getMethod("builds").invoke(null);
            Object tree = builds.get(buildName);
            if (tree != null) {
                ItemStack gun = (ItemStack) gunItem.getMethod("loaded", partTree).invoke(null, tree);
                if (!gun.isEmpty() && !gun.is(Items.AIR)) {
                    items.add(gun);
                }
            }
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("Could not assemble starter weapon '{}' from Operator's Armory: {}", buildName, e.toString());
        }
    }

    private static void addLoadedMags(List<ItemStack> items, String magId, String roundId, int count) {
        try {
            Class<?> rounds = Class.forName("com.itmecasey.oa.item.Rounds");
            Method full = rounds.getMethod("full", String.class, String.class);
            for (int i = 0; i < count; i++) {
                ItemStack mag = (ItemStack) full.invoke(null, magId, roundId);
                if (!mag.isEmpty() && !mag.is(Items.AIR)) {
                    items.add(mag);
                }
            }
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("Could not fill starter magazines '{}', adding empty magazines if present: {}", magId, e.toString());
            addIfPresent(items, magId, count);
        }
    }

    private static void addAmmoBox(List<ItemStack> items, String roundId, int roundCount) {
        ItemStack box = resolve(StarterPolicy.AMMO_BOX, 1);
        if (!box.isEmpty()) {
            try {
                Class<?> rounds = Class.forName("com.itmecasey.oa.item.Rounds");
                rounds.getMethod("set", ItemStack.class, List.class).invoke(null, box, Collections.nCopies(roundCount, roundId));
            } catch (ReflectiveOperationException | RuntimeException e) {
                LOG.warn("Could not fill starter ammo box '{}' with '{}': {}", StarterPolicy.AMMO_BOX, roundId, e.toString());
            }
            items.add(box);
        }
    }

    private static void addIfPresent(List<ItemStack> items, String id, int count) {
        ItemStack stack = resolve(id, count);
        if (!stack.isEmpty()) {
            items.add(stack);
        } else {
            LOG.warn("Starter loadout item not found in registry: {} x{}", id, count);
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
