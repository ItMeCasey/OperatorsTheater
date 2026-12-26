package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.LeaveRaid;
import java.util.Locale;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.network.chat.Component;

/** What Escape brings up in a raid or the Safehouse, in place of the game's menu. */
public final class RaidMenu extends CoreScreen {
    private static final int WIDTH = 176;
    private static final int HEADER_H = 18;
    private static final int BUTTON_GAP = 4;
    private static final int HEIGHT = 22 + HEADER_H + 6 + 3 * TextButton.HEIGHT + 2 * BUTTON_GAP + 10;

    private static final int CARD_BACK = 0xCC101210;
    private static final int BORDER = 0xFF3A3E3A;
    private static final int AMBER = 0xFFE8B45A;
    private static final int RED = 0xFFE0634A;
    private static final int WHITE = 0xFFF2F2EE;
    private static final int MUTED = 0xFFB4B8B0;
    private static final int SCAV_BADGE = 0xFF6FA8DC;
    private static final int PMC_BADGE = 0xFF9BD17A;

    private boolean confirmingLeave;

    public RaidMenu() {
        super(Component.translatable("gui.ot.menu"), WIDTH, HEIGHT);
    }

    @Override
    protected void initWidgets() {
        int x = panelLeft() + 8;
        int w = WIDTH - 16;
        int y = panelTop() + 22 + HEADER_H + 6;
        boolean inRaid = RaidView.inRaid();

        if (confirmingLeave && inRaid) {
            int btnY = y + TextButton.HEIGHT + BUTTON_GAP;
            addRenderableWidget(new TextButton(x, btnY, w, Component.translatable("gui.ot.menu.confirm_leave"), () -> {
                BarelyCorePayloads.sendToServer(new LeaveRaid());
                onClose();
            }));
            addRenderableWidget(new TextButton(x, btnY + TextButton.HEIGHT + BUTTON_GAP, w, Component.translatable("gui.ot.menu.cancel"), () -> {
                confirmingLeave = false;
                rebuildWidgets();
            }));
            return;
        }

        // Locked 3-button layout: Leave Raid / Settings / Return to Raid
        Component leaveLabel = inRaid
            ? Component.translatable("gui.ot.menu.leave")
            : Component.translatable("gui.ot.menu.save_exit");
        Component returnLabel = inRaid
            ? Component.translatable("gui.ot.menu.return")
            : Component.translatable("gui.ot.menu.return_safehouse");

        addRenderableWidget(new TextButton(x, y, w, leaveLabel, () -> {
            if (inRaid) {
                confirmingLeave = true;
                rebuildWidgets();
            } else if (minecraft != null) {
                minecraft.disconnectFromWorld(ClientLevel.DEFAULT_QUIT_MESSAGE);
            }
        }));
        addRenderableWidget(new TextButton(x, y + TextButton.HEIGHT + BUTTON_GAP, w, Component.translatable("gui.ot.menu.settings"),
            () -> {
                if (minecraft != null) {
                    minecraft.gui.setScreen(new OptionsScreen(this, minecraft.options));
                }
            }));
        addRenderableWidget(new TextButton(x, y + 2 * (TextButton.HEIGHT + BUTTON_GAP), w, returnLabel, this::onClose));
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        int x = panelLeft() + 8;
        int w = WIDTH - 16;
        int hy = panelTop() + 22;

        boolean inRaid = RaidView.inRaid();
        canvas.fill(x, hy, x + w, hy + HEADER_H, CARD_BACK);
        canvas.outline(x, hy, w, HEADER_H, BORDER);

        if (inRaid) {
            int ticks = RaidView.ticksLeft();
            boolean urgent = ticks < 5 * 1200;
            boolean scav = RaidView.isScav();
            canvas.fill(x, hy, x + 2, hy + HEADER_H, urgent ? RED : AMBER);

            Component map = RaidView.mapName(RaidView.currentMap());
            Component badge = Component.translatable(scav ? "gui.ot.menu.scav" : "gui.ot.menu.pmc");
            Component time = Component.literal(String.format(Locale.ROOT, "%d:%02d", ticks / 1200, ticks / 20 % 60));

            int badgeW = canvas.textWidth(badge);
            int badgeX = x + 6;
            int badgeColor = scav ? SCAV_BADGE : PMC_BADGE;
            canvas.fill(badgeX - 1, hy + 4, badgeX + badgeW + 2, hy + HEADER_H - 4, (badgeColor & 0x00FFFFFF) | 0x2E000000);
            canvas.text(badge, badgeX, hy + 5, badgeColor);

            canvas.text(map, badgeX + badgeW + 6, hy + 5, MUTED);
            canvas.text(time, x + w - 6 - canvas.textWidth(time), hy + 5, urgent ? RED : WHITE);

            if (confirmingLeave) {
                Component warn = Component.translatable(scav ? "gui.ot.menu.mia_warning_scav" : "gui.ot.menu.mia_warning");
                int wy = hy + HEADER_H + 8;
                canvas.text(warn, panelLeft() + (WIDTH - canvas.textWidth(warn)) / 2, wy, RED);
            }
        } else {
            canvas.fill(x, hy, x + 2, hy + HEADER_H, AMBER);
            Component label = Component.translatable("gui.ot.menu.safehouse");
            canvas.text(label, x + 6, hy + 5, WHITE);
        }
    }

    @Override
    public boolean keyPressed(KeyEvent event) {
        if (event.isEscape() && confirmingLeave) {
            confirmingLeave = false;
            rebuildWidgets();
            return true;
        }
        return super.keyPressed(event);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
