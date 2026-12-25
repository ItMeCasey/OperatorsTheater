package com.itmecasey.ot.raid;

import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.ItemLore;

/**
 * The mark on things that were found in a raid. It is the custom data {@code {ot_found_in_raid:1b}}, so that quest mods and data packs can ask
 * for it without knowing this mod, and a line under the name.
 */
public final class FoundInRaid {
    public static final String KEY = "ot_found_in_raid";

    private FoundInRaid() {
    }

    /** Marks a stack, once. Money stays as it is, so that it still stacks. */
    public static ItemStack mark(ItemStack stack) {
        if (stack.isEmpty() || Scrip.is(stack) || stack.is(net.minecraft.world.item.Items.EMERALD) || is(stack)) {
            return stack;
        }
        CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> tag.putBoolean(KEY, true));
        stack.set(DataComponents.LORE, stack.getOrDefault(DataComponents.LORE, ItemLore.EMPTY).withLineAdded(Component.translatable("gear.ot.found_in_raid")));
        return stack;
    }

    public static boolean is(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        return data != null && data.copyTag().getBooleanOr(KEY, false);
    }
}
