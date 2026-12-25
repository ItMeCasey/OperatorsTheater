package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.raid.AfterPayload;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import org.jspecify.annotations.Nullable;

/** How the raid went, once the player is home, or has come back from the dead. */
public final class AfterScreen extends CoreScreen {
    private static final int WIDTH = 190;
    private static final int LINE = 12;

    private static @Nullable AfterPayload waiting;

    private final List<Component[]> lines;

    private AfterScreen(AfterPayload after, List<Component[]> lines) {
        super(text(after.outcome().name().toLowerCase(Locale.ROOT)), WIDTH, 32 + lines.size() * LINE);
        this.lines = lines;
    }

    private static Component text(String key, Object... with) {
        return Component.translatable("gui.ot.after." + key, with);
    }

    private static List<Component[]> lines(AfterPayload after) {
        List<Component[]> lines = new ArrayList<>();
        lines.add(new Component[] {text("map"), RaidView.mapName(after.map())});
        lines.add(new Component[] {text("time"), Component.literal(String.format(Locale.ROOT, "%d:%02d", after.seconds() / 60, after.seconds() % 60))});
        lines.add(new Component[] {text("kills"), Component.literal(Integer.toString(after.kills()))});
        if (after.outcome() == AfterPayload.Outcome.EXTRACTED) {
            lines.add(new Component[] {text("items"), Component.literal(Integer.toString(after.items()))});
            if (after.value() >= 0) {
                lines.add(new Component[] {text("value"), Component.translatable("gui.ot.way.scrip", after.value())});
            }
        }
        if (!after.killer().getString().isEmpty()) {
            lines.add(new Component[] {text("killer"), after.killer()});
        }
        return lines;
    }

    static void show(AfterPayload after) {
        waiting = after;
    }

    /** Not over the death screen or anything else that is open. */
    static void tick(Minecraft minecraft) {
        if (waiting != null && minecraft.player != null && minecraft.player.isAlive() && minecraft.gui.screen() == null) {
            minecraft.gui.setScreen(new AfterScreen(waiting, lines(waiting)));
            waiting = null;
        }
    }

    static void clear() {
        waiting = null;
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        int y = panelTop() + 24;
        for (Component[] line : lines) {
            canvas.text(line[0], panelLeft() + 8, y, canvas.color(Color.TEXT));
            canvas.text(line[1], panelLeft() + WIDTH - 8 - canvas.textWidth(line[1]), y, canvas.color(Color.TEXT));
            y += LINE;
        }
    }
}
