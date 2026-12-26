package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.RaidWorld;
import java.lang.reflect.Method;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.player.Player;

/**
 * Minimalist Tarkov-style bottom-left stance silhouette and walk-speed bar for Raid worlds.
 * Reads live posture state from Operator's Armory's public API via reflection.
 */
public final class RaidStanceHud {
    private static final int HOTBAR_GAP = 6;
    private static final int MIN_EDGE_MARGIN = 4;
    private static final int CARD_W = 42;
    private static final int CARD_H = 40;

    private static final int BAR_W = 4;
    private static final int BAR_H = 28;
    private static final int BAR_OX = 31;
    private static final int BAR_OY = 6;

    private static final int SIL_OX = 6;
    private static final int SIL_OY = 5;
    private static final int GROUND_Y = 28;

    private static final int BACK = 0xB8101210;
    private static final int BORDER = 0xFF3A3E3A;
    private static final int TRACK = 0xFF232723;
    private static final int NOTCH = 0xFF4B514B;
    private static final int GROUND = 0xFF3A3E3A;
    private static final int AMBER = 0xFFE8B45A;
    private static final int QUIET = 0xFFB8C4BC;
    private static final int SILHOUETTE = 0xFFF2F2EE;

    private static final float MIN_SPEED = 0.25F;
    private static final float MAX_SPEED = 1.0F;
    private static final float QUIET_SPEED = 0.30F;

    private static boolean resolved;
    private static Method stanceMethod;
    private static Method speedMethod;

    private RaidStanceHud() {
    }

    private static boolean ensureResolved() {
        if (resolved) {
            return stanceMethod != null && speedMethod != null;
        }
        resolved = true;
        if (!BarelyCoreMods.isLoaded("oa")) {
            return false;
        }
        try {
            Class<?> armory = Class.forName("com.itmecasey.oa.api.Armory");
            Method stance = armory.getMethod("stanceIndex", Player.class);
            Method speed = armory.getMethod("walkSpeed", Player.class);
            stanceMethod = stance;
            speedMethod = speed;
            return true;
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            stanceMethod = null;
            speedMethod = null;
            return false;
        }
    }

    static int stanceIndex(Player player) {
        if (!ensureResolved()) {
            return 0;
        }
        try {
            return (Integer) stanceMethod.invoke(null, player);
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            return 0;
        }
    }

    static float walkSpeed(Player player) {
        if (!ensureResolved()) {
            return MAX_SPEED;
        }
        try {
            return (Float) speedMethod.invoke(null, player);
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            return MAX_SPEED;
        }
    }

    static void draw(Canvas canvas, float partialTick) {
        if (!RaidWorld.current() || !ensureResolved()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || mc.gui.hud.isHidden()) {
            return;
        }
        int stance;
        float speed;
        try {
            stance = (Integer) stanceMethod.invoke(null, player);
            speed = (Float) speedMethod.invoke(null, player);
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            return;
        }

        int x = Math.max(MIN_EDGE_MARGIN, RaidHotbar.leftEdge(canvas.raw().guiWidth(), !player.getOffhandItem().isEmpty()) - HOTBAR_GAP - CARD_W);
        int y = RaidHotbar.bottomEdge(canvas.raw().guiHeight()) - CARD_H;

        // Card backing + subtle 1px border
        canvas.fill(x, y, x + CARD_W, y + CARD_H, BACK);
        canvas.outline(x, y, CARD_W, CARD_H, BORDER);

        // Stance silhouette
        int sx = x + SIL_OX;
        int sy = y + SIL_OY;
        canvas.fill(sx + 1, sy + GROUND_Y, sx + 21, sy + GROUND_Y + 1, GROUND);
        drawSilhouette(canvas, sx, sy, stance);

        // Vertical walk-speed bar
        int bx = x + BAR_OX;
        int by = y + BAR_OY;
        canvas.fill(bx, by, bx + BAR_W, by + BAR_H, TRACK);

        float clamped = Math.clamp(speed, MIN_SPEED, MAX_SPEED);
        float fraction = (clamped - MIN_SPEED) / (MAX_SPEED - MIN_SPEED);
        int fillH = Math.max(2, Math.round(fraction * BAR_H));
        int fillColor = clamped <= QUIET_SPEED ? QUIET : AMBER;
        canvas.fill(bx, by + BAR_H - fillH, bx + BAR_W, by + BAR_H, fillColor);

        // Subtle quarter-step ticks on the right edge of the speed bar
        for (int i = 1; i <= 3; i++) {
            int ty = by + (BAR_H * i) / 4;
            canvas.fill(bx + BAR_W, ty, bx + BAR_W + 1, ty + 1, NOTCH);
        }
    }

    private static void drawSilhouette(Canvas canvas, int sx, int sy, int stance) {
        switch (stance) {
            case 2 -> {
                // Prone: flat horizontal silhouette resting on ground line
                canvas.fill(sx + 1, sy + 23, sx + 3, sy + 28, SILHOUETTE);   // boots
                canvas.fill(sx + 2, sy + 25, sx + 7, sy + 28, SILHOUETTE);   // legs
                canvas.fill(sx + 7, sy + 24, sx + 15, sy + 28, SILHOUETTE);  // torso
                canvas.fill(sx + 14, sy + 23, sx + 17, sy + 27, SILHOUETTE); // shoulder
                canvas.fill(sx + 15, sy + 26, sx + 20, sy + 28, SILHOUETTE); // braced arm
                canvas.fill(sx + 16, sy + 21, sx + 20, sy + 25, SILHOUETTE); // head
            }
            case 1 -> {
                // Crouch: knee-bent operator leaning slightly forward
                canvas.fill(sx + 10, sy + 10, sx + 14, sy + 14, SILHOUETTE); // head
                canvas.fill(sx + 7, sy + 14, sx + 14, sy + 20, SILHOUETTE);  // torso
                canvas.fill(sx + 6, sy + 15, sx + 8, sy + 20, SILHOUETTE);   // rear arm
                canvas.fill(sx + 14, sy + 15, sx + 17, sy + 18, SILHOUETTE); // front arm
                canvas.fill(sx + 8, sy + 20, sx + 15, sy + 23, SILHOUETTE);  // thigh/knee
                canvas.fill(sx + 7, sy + 22, sx + 10, sy + 28, SILHOUETTE);  // rear shin
                canvas.fill(sx + 13, sy + 23, sx + 16, sy + 28, SILHOUETTE); // front shin
            }
            default -> {
                // Stand: upright operator silhouette
                canvas.fill(sx + 9, sy + 3, sx + 13, sy + 7, SILHOUETTE);   // head
                canvas.fill(sx + 10, sy + 7, sx + 12, sy + 8, SILHOUETTE);  // neck
                canvas.fill(sx + 7, sy + 8, sx + 15, sy + 16, SILHOUETTE);  // torso
                canvas.fill(sx + 5, sy + 9, sx + 7, sy + 17, SILHOUETTE);   // left arm
                canvas.fill(sx + 15, sy + 9, sx + 17, sy + 17, SILHOUETTE); // right arm
                canvas.fill(sx + 8, sy + 16, sx + 14, sy + 18, SILHOUETTE); // waist
                canvas.fill(sx + 8, sy + 18, sx + 10, sy + 27, SILHOUETTE); // left leg
                canvas.fill(sx + 12, sy + 18, sx + 14, sy + 27, SILHOUETTE);// right leg
                canvas.fill(sx + 7, sy + 26, sx + 10, sy + 28, SILHOUETTE); // left boot
                canvas.fill(sx + 12, sy + 26, sx + 15, sy + 28, SILHOUETTE);// right boot
            }
        }
    }
}
