package com.itmecasey.ot.safehouse;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.menu.BarelyCoreMenu;
import com.itmecasey.ot.ModInfo;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** Monolithic, scrollable container menu backed directly by the owner's {@link Houses.House#items}. */
public final class StashMenu extends AbstractContainerMenu {
    public static final int PANEL_WIDTH = 188;
    public static final int GRID_X = 8;
    public static final int GRID_Y = 22;
    public static final int SLOT_SIZE = 18;
    public static final int GRID_W = StashSort.COLUMNS * SLOT_SIZE;
    public static final int GRID_H = StashSort.VISIBLE_ROWS * SLOT_SIZE;
    public static final int SCROLLBAR_X = GRID_X + GRID_W + 4;
    public static final int SCROLLBAR_W = 6;
    public static final int DIVIDER_Y = GRID_Y + GRID_H + 5;
    public static final int INV_X = 8;
    public static final int INV_Y = DIVIDER_Y + 6;
    public static final int HOTBAR_Y = INV_Y + 3 * SLOT_SIZE + 4;
    public static final int PANEL_HEIGHT = HOTBAR_Y + SLOT_SIZE + 8;

    private static final double REACH = 8.0;

    public static final BarelyCoreMenu<StashMenu, Integer> MENU = BarelyCoreMenu.register(
        ModInfo.ID, "stash", ByteBufCodecs.VAR_INT, StashMenu::new);

    private final int stashSlots;
    private final Container stash;
    private final Houses.@Nullable House house;
    private final @Nullable ServerPlayer owner;
    private final @Nullable BlockPos stationPos;
    private boolean loading;
    private final DataSlot canUpgradeData = addDataSlot(DataSlot.standalone());

    /** Ensures the static {@link #MENU} field is initialized during mod setup. */
    static void init() {
    }

    /** Client-side constructor invoked by {@link BarelyCoreMenu}. */
    private StashMenu(int containerId, Inventory playerInventory, int stashSlots) {
        this(containerId, playerInventory, StashSort.roundSlots(Math.max(StashSort.DEFAULT_SLOTS, stashSlots)), null, null, null, false);
    }

    /** Server-side constructor backed by the player's Safehouse storage map. */
    StashMenu(int containerId, Inventory playerInventory, int stashSlots, Houses.@Nullable House house, @Nullable ServerPlayer owner, @Nullable BlockPos stationPos, boolean canUpgrade) {
        super(MENU.type(), containerId);
        this.stashSlots = StashSort.roundSlots(Math.max(StashSort.DEFAULT_SLOTS, stashSlots));
        this.house = house;
        this.owner = owner;
        this.stationPos = stationPos;
        this.canUpgradeData.set(canUpgrade ? 1 : 0);
        this.stash = new SimpleContainer(this.stashSlots) {
            @Override
            public void setChanged() {
                super.setChanged();
                if (!loading) {
                    flushToHouse();
                }
            }
        };
        if (house != null) {
            this.loading = true;
            try {
                for (int i = 0; i < this.stashSlots; i++) {
                    ItemStack stored = house.items.get(i);
                    if (stored != null && !stored.isEmpty()) {
                        stash.setItem(i, stored);
                    }
                }
            } finally {
                this.loading = false;
            }
        }
        // Stash slots sit off-screen from vanilla's fixed-position hit testing; StashScreen renders and clicks the visible 6x9 window.
        for (int i = 0; i < this.stashSlots; i++) {
            addSlot(new StashSlot(stash, i));
        }
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(playerInventory, col + row * 9 + 9, INV_X + col * SLOT_SIZE + 1, INV_Y + row * SLOT_SIZE + 1));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(playerInventory, col, INV_X + col * SLOT_SIZE + 1, HOTBAR_Y + 1));
        }
    }

    public int stashSlots() {
        return stashSlots;
    }

    public boolean canUpgrade() {
        return canUpgradeData.get() != 0;
    }

    public int usedSlots() {
        int used = 0;
        for (int i = 0; i < stashSlots; i++) {
            if (!stash.getItem(i).isEmpty()) {
                used++;
            }
        }
        return used;
    }

    public ItemStack stashItem(int index) {
        if (index < 0 || index >= stashSlots) {
            return ItemStack.EMPTY;
        }
        return stash.getItem(index);
    }

    private void flushToHouse() {
        if (house == null || owner == null) {
            return;
        }
        for (int i = 0; i < stashSlots; i++) {
            ItemStack stack = stash.getItem(i);
            if (stack.isEmpty()) {
                house.items.remove(i);
            } else {
                house.items.put(i, stack);
            }
        }
        Houses.of(owner.level().getServer()).setDirty();
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = slots.get(index);
        if (!slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack current = slot.getItem();
        ItemStack copy = current.copy();
        if (index < stashSlots) {
            boolean moved = false;
            // 1. Hotbar first (always unlocked, even in Raid worlds with OA lockInventory).
            if (moveItemStackTo(current, stashSlots + 27, stashSlots + 36, false)) {
                moved = true;
            }
            // 2. If Operator's Armory is loaded, overflow directly into the player's worn backpack on the server.
            if (!current.isEmpty() && !player.level().isClientSide() && stowInBackpack(player, current)) {
                moved = true;
            }
            // 3. Only try vanilla's 27 main inventory slots if they are not locked.
            if (!current.isEmpty() && !isInventoryLocked(player) && moveItemStackTo(current, stashSlots, stashSlots + 27, false)) {
                moved = true;
            }
            if (!moved) {
                return ItemStack.EMPTY;
            }
        } else if (!moveItemStackTo(current, 0, stashSlots, false)) {
            return ItemStack.EMPTY;
        }
        if (current.isEmpty()) {
            slot.setByPlayer(ItemStack.EMPTY);
        } else {
            slot.setChanged();
        }
        return copy;
    }

    private static boolean stowInBackpack(Player player, ItemStack stack) {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return false;
        }
        try {
            Object ok = Class.forName("com.itmecasey.oa.item.Carry")
                .getMethod("stow", Player.class, ItemStack.class)
                .invoke(null, player, stack);
            return Boolean.TRUE.equals(ok);
        } catch (ReflectiveOperationException | RuntimeException e) {
            LogUtils.getLogger().warn("Could not stow item into Operator's Armory backpack: {}", e.toString());
            return false;
        }
    }

    private static boolean isInventoryLocked(Player player) {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return false;
        }
        try {
            Object locked = Class.forName("com.itmecasey.oa.item.Carry")
                .getMethod("locked", Player.class)
                .invoke(null, player);
            return Boolean.TRUE.equals(locked);
        } catch (ReflectiveOperationException | RuntimeException e) {
            return false;
        }
    }

    @Override
    public boolean stillValid(Player player) {
        if (house == null || owner == null) {
            return true;
        }
        if (!player.isAlive() || !house.owner.equals(player.getUUID()) || !Safehouse.inside(owner)) {
            return false;
        }
        return stationPos == null || owner.position().distanceToSqr(Vec3.atCenterOf(stationPos)) < REACH * REACH;
    }

    @Override
    public void removed(Player player) {
        super.removed(player);
        flushToHouse();
    }

    /** Handles the client Sort button packet safely on the server. */
    static void handleSort(StashSortAction action, ServerPlayer player) {
        if (player.containerMenu instanceof StashMenu menu && menu.stillValid(player)) {
            menu.sort();
        }
    }

    /** Handles the client Upgrade button packet by closing the Stash and opening Storage's Desk view. */
    static void handleUpgrade(StashUpgradeAction action, ServerPlayer player) {
        if (player.containerMenu instanceof StashMenu menu
            && menu.stillValid(player)
            && menu.house != null
            && menu.stationPos != null
            && menu.house.owner.equals(player.getUUID())
            && Safehouse.inside(player)) {
            BlockPos pos = menu.stationPos;
            player.closeContainer();
            Desk.openDesk(player, Home.STORAGE, pos);
        }
    }

    /** Merges matching stacks and sorts all unlocked stash slots with zero item loss. */
    private void sort() {
        List<ItemStack> merged = new ArrayList<>();
        for (int i = 0; i < stashSlots; i++) {
            ItemStack stack = stash.getItem(i);
            if (stack.isEmpty()) {
                continue;
            }
            ItemStack remaining = stack.copy();
            for (ItemStack existing : merged) {
                if (remaining.isEmpty()) {
                    break;
                }
                if (ItemStack.isSameItemSameComponents(existing, remaining) && existing.getCount() < existing.getMaxStackSize()) {
                    int space = existing.getMaxStackSize() - existing.getCount();
                    int move = Math.min(space, remaining.getCount());
                    existing.grow(move);
                    remaining.shrink(move);
                }
            }
            if (!remaining.isEmpty()) {
                merged.add(remaining);
            }
        }
        List<StashSort.SortKey> keys = new ArrayList<>(merged.size());
        for (int i = 0; i < merged.size(); i++) {
            ItemStack stack = merged.get(i);
            Identifier id = BuiltInRegistries.ITEM.getKey(stack.getItem());
            keys.add(new StashSort.SortKey(
                categoryOf(id.getNamespace()),
                id.getNamespace(),
                id.getPath(),
                stack.getHoverName().getString(),
                stack.getCount(),
                false,
                i));
        }
        int[] order = StashSort.sortOrder(keys);
        for (int i = 0; i < stashSlots; i++) {
            stash.setItem(i, i < order.length ? merged.get(order[i]) : ItemStack.EMPTY);
        }
        stash.setChanged();
        broadcastChanges();
    }

    private static int categoryOf(String namespace) {
        return switch (namespace) {
            case "ot" -> 0;
            case "oa" -> 1;
            case "oe" -> 2;
            case "oi" -> 3;
            case "minecraft" -> 5;
            default -> 4;
        };
    }

    private static final class StashSlot extends Slot {
        StashSlot(Container container, int index) {
            super(container, index, -10000, -10000);
        }

        @Override
        public boolean isActive() {
            return false;
        }
    }
}
