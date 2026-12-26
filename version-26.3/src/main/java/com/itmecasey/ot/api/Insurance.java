package com.itmecasey.ot.api;

import com.itmecasey.ot.raid.InsuranceBook;
import java.util.List;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

/** Insurance, for a mod whose traders sell it. Names and arguments here stay as they are. Everything runs on the server thread. */
public final class Insurance {
    private static boolean provided;

    private Insurance() {
    }

    /** Call once while mods load: the caller sells insurance and hands the gear back, so the raid terminal does neither. */
    public static void provider() {
        provided = true;
    }

    public static boolean provided() {
        return provided;
    }

    /** Whether this stack can be insured: it does not stack and is not insured yet. */
    public static boolean insurable(ItemStack stack) {
        return InsuranceBook.insurable(stack);
    }

    /** Insures a stack in the player's inventory for their next raid. False when it cannot be. The caller takes the price. */
    public static boolean insure(ServerPlayer player, ItemStack stack) {
        return insure(player, stack, 0);
    }

    /**
     * Insures a stack in the player's inventory for their next raid with a per-policy return delay in real minutes.
     * Values {@code <= 0} fall back to the configured default. False when it cannot be insured. The caller takes the price.
     */
    public static boolean insure(ServerPlayer player, ItemStack stack, int returnMinutes) {
        if (!InsuranceBook.insurable(stack)) {
            return false;
        }
        InsuranceBook.mark(stack, player.getUUID(), returnMinutes);
        return true;
    }

    /**
     * Copies of the rig and the backpack the player wears beside the inventory: always the rig at 0 and the backpack at 1, an empty stack
     * for one that is not worn. An empty list without Operator's Armory. Which can be insured, {@link #insurable} tells.
     */
    public static List<ItemStack> worn(ServerPlayer player) {
        return InsuranceBook.worn(player);
    }

    /** Insures the piece at this index of {@link #worn}. False when it cannot be. The caller takes the price. */
    public static boolean insureWorn(ServerPlayer player, int index) {
        return insureWorn(player, index, 0);
    }

    /**
     * Insures the piece at this index of {@link #worn} with a per-policy return delay in real minutes.
     * Values {@code <= 0} fall back to the configured default. False when it cannot be insured. The caller takes the price.
     */
    public static boolean insureWorn(ServerPlayer player, int index, int returnMinutes) {
        return InsuranceBook.insureWorn(player, index, returnMinutes);
    }

    public static boolean insured(ItemStack stack) {
        return InsuranceBook.insurer(stack) != null;
    }

    /** Copies of the returned gear that waits for this player now. */
    public static List<ItemStack> ready(ServerPlayer player) {
        return InsuranceBook.of(player.level().getServer()).ready(player.getUUID());
    }

    /** Hands over the returned gear and forgets it: the caller gives it to the player. */
    public static List<ItemStack> take(ServerPlayer player) {
        return InsuranceBook.of(player.level().getServer()).take(player.getUUID());
    }
}
