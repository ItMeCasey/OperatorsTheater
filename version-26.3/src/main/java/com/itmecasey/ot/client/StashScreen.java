package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.safehouse.StashMenu;
import com.itmecasey.ot.safehouse.StashSort;
import com.itmecasey.ot.safehouse.StashSortAction;
import com.itmecasey.ot.safehouse.StashUpgradeAction;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;

/** Departures-themed monolithic scrollable Stash screen for the Safehouse storage station. */
public final class StashScreen extends AbstractContainerScreen<StashMenu> { // core-bypass: custom monolithic scrollable stash layout
    private static final int BACK = 0xCC101210;
    private static final int BORDER = 0xFF3E443E;
    private static final int AMBER = 0xFFF0A020;
    private static final int SLOT_BG = 0x80181B18;
    private static final int SLOT_BORDER = 0xFF2E332E;
    private static final int SLOT_HOVER = 0x40F0A020;
    private static final int TEXT = 0xFFE8E8E4;
    private static final int MUTED = 0xFF8C928C;
    private static final int TRACK = 0x80181B18;
    private static final int THUMB = 0xFF666E66;
    private static final int BTN_BG = 0xFF1D201D;
    private static final int BTN_HOVER = 0xFF2B302B;

    private static final int AMBER_BORDER = 0xB8F0A020;
    private static final int SORT_W = 30;
    private static final int SORT_H = 12;
    private static final int BTN_GAP = 3;
    private static final int UPGRADE_W = 48;

    private int scrollRow;
    private boolean draggingThumb;
    private double dragGrabOffset;

    public StashScreen(StashMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, StashMenu.PANEL_WIDTH, StashMenu.PANEL_HEIGHT);
    }

    @Override
    protected void init() {
        super.init();
        scrollRow = StashSort.clampScrollRow(scrollRow, menu.stashSlots());
    }

    private int gridLeft() {
        return leftPos + StashMenu.GRID_X;
    }

    private int gridTop() {
        return topPos + StashMenu.GRID_Y;
    }

    private int barLeft() {
        return leftPos + StashMenu.SCROLLBAR_X;
    }

    private int sortLeft() {
        return leftPos + StashMenu.PANEL_WIDTH - 8 - SORT_W;
    }

    private int sortTop() {
        return topPos + 6;
    }

    private int upgradeWidth() {
        return Math.max(UPGRADE_W, font.width(Component.translatable("gui.ot.stash.upgrade")) + 6);
    }

    private int upgradeLeft() {
        return sortLeft() - BTN_GAP - upgradeWidth();
    }

    private boolean insideSort(double mouseX, double mouseY) {
        return mouseX >= sortLeft() && mouseX < sortLeft() + SORT_W && mouseY >= sortTop() && mouseY < sortTop() + SORT_H;
    }

    private boolean insideUpgrade(double mouseX, double mouseY) {
        if (!menu.canUpgrade()) {
            return false;
        }
        int ux = upgradeLeft();
        int uw = upgradeWidth();
        return mouseX >= ux && mouseX < ux + uw && mouseY >= sortTop() && mouseY < sortTop() + SORT_H;
    }

    private boolean insideScrollbar(double mouseX, double mouseY) {
        return mouseX >= barLeft() && mouseX < barLeft() + StashMenu.SCROLLBAR_W
            && mouseY >= gridTop() && mouseY < gridTop() + StashMenu.GRID_H;
    }

    private int stashSlotAt(double mouseX, double mouseY) {
        int gx = gridLeft();
        int gy = gridTop();
        if (mouseX < gx || mouseX >= gx + StashMenu.GRID_W || mouseY < gy || mouseY >= gy + StashMenu.GRID_H) {
            return -1;
        }
        int col = (int) ((mouseX - gx) / StashMenu.SLOT_SIZE);
        int localRow = (int) ((mouseY - gy) / StashMenu.SLOT_SIZE);
        int index = (scrollRow + localRow) * StashSort.COLUMNS + col;
        return index >= 0 && index < menu.stashSlots() ? index : -1;
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
        // Panel shell: dark translucent charcoal, 1px border, 2px amber top accent
        graphics.fill(leftPos, topPos, leftPos + imageWidth, topPos + imageHeight, BACK);
        graphics.outline(leftPos, topPos, imageWidth, imageHeight, BORDER);
        graphics.fill(leftPos, topPos, leftPos + imageWidth, topPos + 2, AMBER);

        // Header: STASH title + used/total counter + Upgrade + Sort buttons
        Component header = Component.translatable("gui.ot.stash.title");
        graphics.text(font, header, leftPos + 8, topPos + 8, AMBER);
        Component counter = Component.translatable("gui.ot.stash.slots", menu.usedSlots(), menu.stashSlots());
        graphics.text(font, counter, leftPos + 8 + font.width(header) + 5, topPos + 8, MUTED);

        int sy = sortTop();
        if (menu.canUpgrade()) {
            boolean hoverUpgrade = insideUpgrade(mouseX, mouseY);
            int ux = upgradeLeft();
            int uw = upgradeWidth();
            graphics.fill(ux, sy, ux + uw, sy + SORT_H, hoverUpgrade ? BTN_HOVER : BTN_BG);
            graphics.outline(ux, sy, uw, SORT_H, hoverUpgrade ? AMBER : AMBER_BORDER);
            Component upgradeLabel = Component.translatable("gui.ot.stash.upgrade");
            graphics.text(font, upgradeLabel, ux + (uw - font.width(upgradeLabel)) / 2, sy + 2, AMBER);
        }

        boolean hoverSort = insideSort(mouseX, mouseY);
        int sx = sortLeft();
        graphics.fill(sx, sy, sx + SORT_W, sy + SORT_H, hoverSort ? BTN_HOVER : BTN_BG);
        graphics.outline(sx, sy, SORT_W, SORT_H, hoverSort ? AMBER : BORDER);
        Component sortLabel = Component.translatable("gui.ot.stash.sort");
        graphics.text(font, sortLabel, sx + (SORT_W - font.width(sortLabel)) / 2, sy + 2, hoverSort ? AMBER : TEXT);

        // Divider between stash grid and player inventory
        int dy = topPos + StashMenu.DIVIDER_Y;
        graphics.fill(leftPos + 8, dy, leftPos + imageWidth - 8, dy + 1, BORDER);

        // Player inventory (9x3) and hotbar (9x1) slot frames
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                drawSlotFrame(graphics, leftPos + StashMenu.INV_X + col * StashMenu.SLOT_SIZE, topPos + StashMenu.INV_Y + row * StashMenu.SLOT_SIZE);
            }
        }
        for (int col = 0; col < 9; col++) {
            drawSlotFrame(graphics, leftPos + StashMenu.INV_X + col * StashMenu.SLOT_SIZE, topPos + StashMenu.HOTBAR_Y);
        }

        // Scrollbar track and draggable thumb
        int bx = barLeft();
        int by = gridTop();
        int trackH = StashMenu.GRID_H;
        graphics.fill(bx, by, bx + StashMenu.SCROLLBAR_W, by + trackH, TRACK);
        graphics.outline(bx, by, StashMenu.SCROLLBAR_W, trackH, SLOT_BORDER);
        if (StashSort.maxScrollRow(menu.stashSlots()) > 0) {
            int thumbH = StashSort.thumbHeight(trackH, menu.stashSlots());
            int thumbY = by + StashSort.thumbTop(scrollRow, trackH, thumbH, menu.stashSlots());
            boolean thumbActive = draggingThumb || insideScrollbar(mouseX, mouseY);
            graphics.fill(bx + 1, thumbY + 1, bx + StashMenu.SCROLLBAR_W - 1, thumbY + thumbH - 1, thumbActive ? AMBER : THUMB);
        }
    }

    @Override
    protected void extractLabels(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        // Rendered inside extractBackground using the Departures header layout.
    }

    @Override
    protected void extractSlots(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        super.extractSlots(graphics, mouseX, mouseY);
        // AbstractContainerScreen already translates graphics.pose() by (leftPos, topPos) in extractSlots.
        int gx = StashMenu.GRID_X;
        int gy = StashMenu.GRID_Y;
        int hovered = stashSlotAt(mouseX, mouseY);

        for (int localRow = 0; localRow < StashSort.VISIBLE_ROWS; localRow++) {
            int row = scrollRow + localRow;
            for (int col = 0; col < StashSort.COLUMNS; col++) {
                int index = row * StashSort.COLUMNS + col;
                int x = gx + col * StashMenu.SLOT_SIZE;
                int y = gy + localRow * StashMenu.SLOT_SIZE;
                drawSlotFrame(graphics, x, y);
                if (index < menu.stashSlots()) {
                    if (index == hovered) {
                        graphics.fill(x + 1, y + 1, x + StashMenu.SLOT_SIZE - 1, y + StashMenu.SLOT_SIZE - 1, SLOT_HOVER);
                        if (!menu.getCarried().isEmpty()) {
                            graphics.outline(x, y, StashMenu.SLOT_SIZE, StashMenu.SLOT_SIZE, AMBER);
                        }
                    }
                    ItemStack stack = menu.stashItem(index);
                    if (!stack.isEmpty()) {
                        graphics.item(stack, x + 1, y + 1);
                        graphics.itemDecorations(font, stack, x + 1, y + 1);
                    }
                }
            }
        }
    }

    @Override
    protected void extractTooltip(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        if (menu.getCarried().isEmpty()) {
            int hovered = stashSlotAt(mouseX, mouseY);
            if (hovered >= 0) {
                ItemStack stack = menu.stashItem(hovered);
                if (!stack.isEmpty()) {
                    graphics.setTooltipForNextFrame(font, stack, mouseX, mouseY);
                    return;
                }
            }
        }
        super.extractTooltip(graphics, mouseX, mouseY);
    }

    private static void drawSlotFrame(GuiGraphicsExtractor graphics, int x, int y) {
        graphics.fill(x, y, x + StashMenu.SLOT_SIZE, y + StashMenu.SLOT_SIZE, SLOT_BG);
        graphics.outline(x, y, StashMenu.SLOT_SIZE, StashMenu.SLOT_SIZE, SLOT_BORDER);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        double mouseX = event.x();
        double mouseY = event.y();
        if (event.button() == InputConstants.MOUSE_BUTTON_LEFT && insideUpgrade(mouseX, mouseY)) {
            BarelyCorePayloads.sendToServer(new StashUpgradeAction());
            if (minecraft != null) {
                minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0F));
            }
            return true;
        }
        if (event.button() == InputConstants.MOUSE_BUTTON_LEFT && insideSort(mouseX, mouseY)) {
            BarelyCorePayloads.sendToServer(new StashSortAction());
            if (minecraft != null) {
                minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0F));
            }
            return true;
        }
        if (event.button() == InputConstants.MOUSE_BUTTON_LEFT && insideScrollbar(mouseX, mouseY) && StashSort.maxScrollRow(menu.stashSlots()) > 0) {
            int trackH = StashMenu.GRID_H;
            int thumbH = StashSort.thumbHeight(trackH, menu.stashSlots());
            int thumbTop = gridTop() + StashSort.thumbTop(scrollRow, trackH, thumbH, menu.stashSlots());
            if (mouseY >= thumbTop && mouseY <= thumbTop + thumbH) {
                dragGrabOffset = mouseY - thumbTop;
            } else {
                dragGrabOffset = thumbH / 2.0;
                scrollRow = StashSort.scrollRowForThumb(mouseY - gridTop() - dragGrabOffset, trackH, thumbH, menu.stashSlots());
            }
            draggingThumb = true;
            return true;
        }
        int stashIndex = stashSlotAt(mouseX, mouseY);
        if (stashIndex >= 0) {
            int clickButton = switch (event.button()) {
                case InputConstants.MOUSE_BUTTON_LEFT -> 0;
                case InputConstants.MOUSE_BUTTON_RIGHT -> 1;
                case InputConstants.MOUSE_BUTTON_MIDDLE -> 2;
                default -> event.button();
            };
            ContainerInput input = event.hasShiftDown() ? ContainerInput.QUICK_MOVE
                : event.button() == InputConstants.MOUSE_BUTTON_MIDDLE ? ContainerInput.CLONE : ContainerInput.PICKUP;
            slotClicked(menu.getSlot(stashIndex), stashIndex, clickButton, input);
            return true;
        }
        return super.mouseClicked(event, doubleClick);
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        if (draggingThumb) {
            int trackH = StashMenu.GRID_H;
            int thumbH = StashSort.thumbHeight(trackH, menu.stashSlots());
            scrollRow = StashSort.scrollRowForThumb(event.y() - gridTop() - dragGrabOffset, trackH, thumbH, menu.stashSlots());
            return true;
        }
        return super.mouseDragged(event, dx, dy);
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent event) {
        draggingThumb = false;
        return super.mouseReleased(event);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (scrollY != 0 && StashSort.maxScrollRow(menu.stashSlots()) > 0) {
            int delta = scrollY > 0 ? -1 : 1;
            scrollRow = StashSort.clampScrollRow(scrollRow + delta, menu.stashSlots());
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    @Override
    public boolean keyPressed(KeyEvent event) {
        if (minecraft != null && hoveredStashHotbarSwap(event)) {
            return true;
        }
        return super.keyPressed(event);
    }

    private boolean hoveredStashHotbarSwap(KeyEvent event) {
        double mouseX = minecraft.mouseHandler.getScaledXPos(minecraft.getWindow());
        double mouseY = minecraft.mouseHandler.getScaledYPos(minecraft.getWindow());
        int stashIndex = stashSlotAt(mouseX, mouseY);
        if (stashIndex < 0) {
            return false;
        }
        for (int i = 0; i < 9; i++) {
            if (minecraft.options.keyHotbarSlots[i].matches(event)) {
                slotClicked(menu.getSlot(stashIndex), stashIndex, i, ContainerInput.SWAP);
                return true;
            }
        }
        return false;
    }
}
