package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.faction.Faction;
import com.itmecasey.ot.raid.FactionPick;
import com.itmecasey.ot.raid.FactionScreenPayload;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

/** The three factions, and what changing costs for somebody who already has one. */
public final class FactionScreen extends CoreScreen {
    private static final int WIDTH = 200;
    private static final int HEIGHT = 128;
    private static final int TOP = 28;

    private static FactionScreenPayload waiting;

    private final FactionScreenPayload now;

    private FactionScreen(FactionScreenPayload now) {
        super(Component.translatable("gui.ot.faction.title"), WIDTH, HEIGHT);
        this.now = now;
    }

    static void show(FactionScreenPayload payload) {
        waiting = payload;
    }

    /** A newcomer's arrives while the world is still loading, so it waits until no other screen is up. */
    static void tick(Minecraft minecraft) {
        if (waiting != null && minecraft.player != null && minecraft.gui.screen() == null) {
            minecraft.gui.setScreen(new FactionScreen(waiting));
            waiting = null;
        }
    }

    static void press(Minecraft minecraft) {
        BarelyCorePayloads.sendToServer(new FactionPick(""));
    }

    static void clear() {
        waiting = null;
    }

    @Override
    protected void initWidgets() {
        int y = panelTop() + TOP;
        for (Faction faction : Faction.values()) {
            TextButton button = addRenderableWidget(new TextButton(panelLeft() + 8, y, WIDTH - 16, Component.translatable("faction.ot." + faction.id()), () -> {
                BarelyCorePayloads.sendToServer(new FactionPick(faction.id()));
                onClose();
            }));
            button.active = !faction.id().equals(now.faction());
            y += TextButton.HEIGHT + 6;
        }
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        if (!now.faction().isEmpty()) {
            Component price = Component.translatable(now.scrip() ? "gui.ot.faction.price_scrip" : "gui.ot.faction.price_emeralds", now.scrip() ? Drak.amount(now.price()) : now.price());
            canvas.text(price, panelLeft() + (WIDTH - canvas.textWidth(price)) / 2, panelTop() + HEIGHT - 16, canvas.color(Color.TEXT_MUTED));
        }
    }
}
