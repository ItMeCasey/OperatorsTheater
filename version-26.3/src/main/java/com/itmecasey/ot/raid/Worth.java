package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.DynamicOps;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/** What things are worth, as Operator's Exchange sees it. Looked up by name. */
final class Worth {
    private static final Logger LOG = LogUtils.getLogger();
    private static final @Nullable Method MARKET;
    private static final @Nullable Method VALUE;

    static {
        Method market = null;
        Method value = null;
        if (BarelyCoreMods.isLoaded("oe")) {
            try {
                market = Class.forName("com.itmecasey.oe.market.MarketLoader").getMethod("get", MinecraftServer.class);
                value = Class.forName("com.itmecasey.oe.market.Appraisal").getMethod("value", market.getReturnType(), ItemStack.class, HolderLookup.Provider.class);
            } catch (ReflectiveOperationException e) {
                LOG.error("This Operator's Exchange does not say what things are worth", e);
                market = null;
            }
        }
        MARKET = market;
        VALUE = value;
    }

    private Worth() {
    }

    /** Of all of it, or -1 without Exchange. */
    static double of(MinecraftServer server, List<ItemStackWithSlot> gear) {
        if (MARKET == null || VALUE == null) {
            return -1;
        }
        try {
            Object market = MARKET.invoke(null, server);
            double sum = 0;
            for (ItemStack stack : unpacked(server.registryAccess(), gear)) {
                sum += (double) VALUE.invoke(null, market, stack, server.registryAccess()) * stack.getCount();
            }
            return sum;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Operator's Exchange", e);
        }
    }

    /**
     * Every stack on its own: what is in a bag, a box or the pockets of armor comes out of it, at any depth. Looked for in the saved form, because
     * armor keeps its pockets' contents in its own way.
     */
    private static List<ItemStack> unpacked(HolderLookup.Provider registries, List<ItemStackWithSlot> gear) {
        DynamicOps<Tag> ops = registries.createSerializationContext(NbtOps.INSTANCE);
        List<ItemStack> out = new ArrayList<>();
        gear.forEach(item -> unpack(ops, item.stack(), out));
        return out;
    }

    private static void unpack(DynamicOps<Tag> ops, ItemStack stack, List<ItemStack> out) {
        Tag saved = ItemStack.CODEC.encodeStart(ops, stack).result().orElse(null);
        List<Tag> inner = new ArrayList<>();
        if (saved != null) {
            take(saved, inner);
        }
        if (inner.isEmpty()) {
            out.add(stack);
            return;
        }
        out.add(ItemStack.CODEC.parse(ops, saved).result().orElse(stack));
        inner.forEach(tag -> ItemStack.CODEC.parse(ops, tag).result().ifPresent(held -> unpack(ops, held, out)));
    }

    /** Cuts the contents out of a saved stack and collects them. */
    private static void take(Tag tag, List<Tag> inner) {
        if (tag instanceof CompoundTag map) {
            for (String key : List.copyOf(map.keySet())) {
                if (map.get(key) instanceof ListTag list && (key.equals("minecraft:container") || key.equals("minecraft:bundle_contents"))) {
                    for (Tag entry : list) {
                        Tag held = entry instanceof CompoundTag slot && slot.get("item") != null ? slot.get("item") : entry;
                        inner.add(held);
                    }
                    map.remove(key);
                } else {
                    take(map.get(key), inner);
                }
            }
        } else if (tag instanceof ListTag list) {
            list.forEach(entry -> take(entry, inner));
        }
    }

    /** How many more things of each kind are in the second list than in the first. */
    static int gained(HolderLookup.Provider registries, List<ItemStackWithSlot> before, List<ItemStackWithSlot> after) {
        java.util.Map<net.minecraft.world.item.Item, Integer> had = new java.util.HashMap<>();
        unpacked(registries, before).forEach(stack -> had.merge(stack.getItem(), -stack.getCount(), Integer::sum));
        unpacked(registries, after).forEach(stack -> had.merge(stack.getItem(), stack.getCount(), Integer::sum));
        return had.values().stream().mapToInt(n -> Math.max(0, n)).sum();
    }
}
