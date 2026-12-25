package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.List;
import net.minecraft.core.HolderLookup;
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
            for (ItemStackWithSlot item : gear) {
                sum += (double) VALUE.invoke(null, market, item.stack(), server.registryAccess()) * item.stack().getCount();
            }
            return sum;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Operator's Exchange", e);
        }
    }

    /** How many more things of each kind are in the second list than in the first. */
    static int gained(List<ItemStackWithSlot> before, List<ItemStackWithSlot> after) {
        java.util.Map<net.minecraft.world.item.Item, Integer> had = new java.util.HashMap<>();
        before.forEach(item -> had.merge(item.stack().getItem(), -item.stack().getCount(), Integer::sum));
        after.forEach(item -> had.merge(item.stack().getItem(), item.stack().getCount(), Integer::sum));
        return had.values().stream().mapToInt(n -> Math.max(0, n)).sum();
    }
}
