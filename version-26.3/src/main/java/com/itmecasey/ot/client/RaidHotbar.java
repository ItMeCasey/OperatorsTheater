package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.ot.RaidWorld;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/** Departures-styled tactical hotbar rendered in Raid worlds in place of the vanilla hotbar. */
public final class RaidHotbar {
    private static final int SLOT = 20;
    private static final int GAP = 2;
    private static final int COUNT = 9;
    private static final int BOTTOM_MARGIN = 6;
    private static final int OFFHAND_GAP = 6;

    private static final int BACK = 0xCC101210;
    private static final int BORDER = 0xFF3A3E3A;
    private static final int AMBER = 0xFFE8B45A;
    private static final int INDEX = 0x90B4B8B0;

    private RaidHotbar() {
    }

    static int leftEdge(int guiWidth, boolean hasOffhand) {
        int totalWidth = COUNT * SLOT + (COUNT - 1) * GAP;
        int startX = (guiWidth - totalWidth) / 2;
        return hasOffhand ? startX - OFFHAND_GAP - SLOT : startX;
    }

    static int bottomEdge(int guiHeight) {
        return guiHeight - BOTTOM_MARGIN;
    }

    static void draw(Canvas canvas, float partialTick) {
        if (!RaidWorld.current()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        Player player = mc.player;
        if (player == null || mc.gui.hud.isHidden()) {
            return;
        }
        int totalWidth = COUNT * SLOT + (COUNT - 1) * GAP;
        int startX = (canvas.raw().guiWidth() - totalWidth) / 2;
        int y = canvas.raw().guiHeight() - BOTTOM_MARGIN - SLOT;
        Inventory inv = player.getInventory();
        int selected = inv.getSelectedSlot();

        for (int i = 0; i < COUNT; i++) {
            int x = startX + i * (SLOT + GAP);
            boolean active = i == selected;
            drawSlot(canvas, x, y, inv.getItem(i), active, i + 1);
        }

        ItemStack offhand = player.getOffhandItem();
        if (!offhand.isEmpty()) {
            int ox = startX - OFFHAND_GAP - SLOT;
            drawSlot(canvas, ox, y, offhand, false, 0);
        }
    }

    private static void drawSlot(Canvas canvas, int x, int y, ItemStack stack, boolean selected, int number) {
        canvas.fill(x, y, x + SLOT, y + SLOT, BACK);
        canvas.outline(x, y, SLOT, SLOT, selected ? AMBER : BORDER);
        if (selected) {
            // subtle top accent notch on active slot
            canvas.fill(x + 2, y + 1, x + SLOT - 2, y + 2, AMBER);
        }
        if (!stack.isEmpty()) {
            canvas.item(stack, x + 2, y + 2);
            canvas.itemDecorations(stack, x + 2, y + 2);
        }
        if (number > 0) {
            var pose = canvas.raw().pose();
            pose.pushMatrix();
            pose.translate(x + 2.0f, y + 2.0f);
            pose.scale(0.55f, 0.55f);
            canvas.text(net.minecraft.network.chat.Component.literal(Integer.toString(number)), 0, 0, selected ? AMBER : INDEX);
            pose.popMatrix();
        }
    }
}
