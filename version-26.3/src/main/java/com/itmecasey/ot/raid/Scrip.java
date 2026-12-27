package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.List;
import net.minecraft.util.Prediction;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/** Operator's Exchange's money, looked up by name. Its pieces are worth what Exchange says, and change comes back in them. */
final class Scrip {
    private static final Logger LOG = LogUtils.getLogger();
    private static final @Nullable List<Item> PIECES;
    private static final @Nullable Method PAY;
    private static final @Nullable Method CHANGE;
    private static final @Nullable Method VALUE;

    static {
        List<Item> pieces = null;
        Method pay = null;
        Method change = null;
        Method value = null;
        if (BarelyCoreMods.isLoaded("oe")) {
            try {
                Class<?> money = Class.forName("com.itmecasey.oe.trade.Money");
                pay = money.getMethod("pay", int[].class, long.class);
                change = money.getMethod("change", long.class);
                value = money.getMethod("value", int.class);
                @SuppressWarnings("unchecked")
                List<Item> found = (List<Item>) Class.forName("com.itmecasey.oe.OeContent").getField("MONEY").get(null);
                pieces = found;
            } catch (ReflectiveOperationException e) {
                LOG.error("This Operator's Exchange does not tell its money apart: ways out keep their other price", e);
            }
        }
        PIECES = pieces;
        PAY = pay;
        CHANGE = change;
        VALUE = value;
    }

    private Scrip() {
    }

    static boolean there() {
        return PIECES != null;
    }

    static boolean is(ItemStack stack) {
        return PIECES != null && PIECES.contains(stack.getItem());
    }

    /** Total Draks carried in the player's inventory. */
    static long balance(Player player) {
        if (PIECES == null) {
            return 0L;
        }
        try {
            Inventory inventory = player.getInventory();
            long total = 0;
            for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
                int kind = PIECES.indexOf(inventory.getItem(slot).getItem());
                if (kind >= 0) {
                    total += (long) (int) VALUE.invoke(null, kind) * inventory.getItem(slot).getCount();
                }
            }
            return total;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Operator's Exchange", e);
        }
    }

    /** False, and nothing taken, when the inventory does not hold that much. */
    static boolean pay(Player player, int due) {
        try {
            Inventory inventory = player.getInventory();
            int[] have = new int[PIECES.size()];
            long total = 0;
            for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
                int kind = PIECES.indexOf(inventory.getItem(slot).getItem());
                if (kind >= 0) {
                    have[kind] += inventory.getItem(slot).getCount();
                    total += (long) (int) VALUE.invoke(null, kind) * inventory.getItem(slot).getCount();
                }
            }
            if (total < due) {
                return false;
            }
            int[] take = (int[]) PAY.invoke(null, have, (long) due);
            long taken = 0;
            for (int kind = 0; kind < take.length; kind++) {
                taken += (long) (int) VALUE.invoke(null, kind) * take[kind];
                int owed = take[kind];
                for (int slot = 0; slot < inventory.getContainerSize() && owed > 0; slot++) {
                    if (inventory.getItem(slot).is(PIECES.get(kind))) {
                        owed -= inventory.removeItem(slot, owed).getCount();
                    }
                }
            }
            int[] back = (int[]) CHANGE.invoke(null, taken - due);
            for (int kind = 0; kind < back.length; kind++) {
                if (back[kind] > 0) {
                    inventory.placeItemBackInInventory(new ItemStack(PIECES.get(kind), back[kind]), Prediction.SERVER_ONLY);
                }
            }
            if (player instanceof net.minecraft.server.level.ServerPlayer spender) {
                com.itmecasey.ot.progress.Tracker.add(spender.getUUID(), "money.spent", due);
            }
            return true;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Operator's Exchange", e);
        }
    }
}
