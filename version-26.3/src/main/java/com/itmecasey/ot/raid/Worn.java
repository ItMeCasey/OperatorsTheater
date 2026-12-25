package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.List;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * The rig, the backpack and the secure container of Operator's Armory, which are worn beside the inventory. Looked up by name like
 * {@code Arms}; without Armory nobody wears any of them.
 */
public final class Worn {
    private static final Logger LOG = LogUtils.getLogger();
    public static final int RIG = 0;
    public static final int BACK = 1;
    public static final int SECURE = 2;
    private static final @Nullable Method ALL;
    private static final @Nullable Method SET;

    static {
        Method all = null;
        Method set = null;
        if (BarelyCoreMods.isLoaded("oa")) {
            try {
                Class<?> carry = Class.forName("com.itmecasey.oa.item.Carry");
                all = carry.getMethod("all", LivingEntity.class);
                set = carry.getMethod("set", LivingEntity.class, int.class, ItemStack.class);
            } catch (ReflectiveOperationException e) {
                LOG.error("This Operator's Armory does not say what is worn: rigs and backpacks are kept through death", e);
                all = null;
            }
        }
        ALL = all;
        SET = set;
    }

    private Worn() {
    }

    public static boolean there() {
        return ALL != null && SET != null;
    }

    /** Copies of what is in the three places, with contents. Empty without Armory. */
    @SuppressWarnings("unchecked")
    public static List<ItemStack> get(LivingEntity body) {
        if (!there()) {
            return List.of();
        }
        try {
            return ((List<ItemStack>) ALL.invoke(null, body)).stream().map(ItemStack::copy).toList();
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Operator's Armory", e);
        }
    }

    public static void set(LivingEntity body, int place, ItemStack stack) {
        if (there()) {
            try {
                SET.invoke(null, body, place, stack);
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Operator's Armory", e);
            }
        }
    }

    /** What death takes: the rig and the backpack. The secure container stays with its owner. */
    static void strip(LivingEntity body) {
        set(body, RIG, ItemStack.EMPTY);
        set(body, BACK, ItemStack.EMPTY);
    }
}
