package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.ot.raid.RaidPayload;
import com.itmecasey.ot.raid.RaidPayload.State;
import com.itmecasey.ot.raid.RaidPayload.Way;
import com.itmecasey.ot.raid.RaidTap;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

/** Time left and the ways out, for a few seconds after the raid key; and how long until the player is out, always. */
public final class RaidView {
    private static final int WIDTH = 170;
    private static final int WHITE = 0xFFF2F2EE;
    private static final int MUTED = 0xFFB4B8B0;
    private static final int GREEN = 0xFF9BD17A;
    private static final int AMBER = 0xFFE8B45A;
    private static final int RED = 0xFFE0634A;
    private static final int BACK = 0xCC101210;
    private static final int BORDER = 0xFF3A3E3A;

    private static RaidPayload now = RaidPayload.OVER;
    private static int ticksLeft;
    private static int leaveTicks;
    private static int leaveTotal;
    private static final RaidTap tap = new RaidTap();

    private RaidView() {
    }

    static void update(RaidPayload payload) {
        if (now.ticksLeft() < 0 && payload.ticksLeft() >= 0) {
            tap.enterRaid();
        }
        if (!payload.leaving().equals(now.leaving())) {
            leaveTotal = payload.leaveTicks();
        }
        now = payload;
        ticksLeft = payload.ticksLeft();
        leaveTicks = payload.leaveTicks();
    }

    /** Whether the player is in a raid now. */
    public static boolean inRaid() {
        return now.ticksLeft() >= 0;
    }

    /** Current raid map id string, or empty if not in a raid. */
    public static String currentMap() {
        return inRaid() ? now.map() : "";
    }

    /** Remaining raid ticks on the client. */
    static int ticksLeft() {
        return Math.max(0, ticksLeft);
    }

    /** Whether the current raid is a Scav run. */
    static boolean isScav() {
        return inRaid() && now.scav();
    }

    /** Bonus raid intel marker count granted by the player's Safehouse Radio station. */
    static int intelMarks() {
        return inRaid() ? now.intelMarks() : 0;
    }

    static void clear() {
        now = RaidPayload.OVER;
        tap.clear();
    }

    static void tick(Minecraft minecraft) {
        if (minecraft.isPaused()) {
            return;
        }
        ticksLeft = Math.max(0, ticksLeft - 1);
        leaveTicks = Math.max(0, leaveTicks - 1);
        tap.tick();
    }

    static void press(Minecraft minecraft) {
        if (now.ticksLeft() >= 0) {
            tap.press();
        }
    }

    static Component mapName(String map) {
        Identifier id = Identifier.parse(map);
        return Component.translatableWithFallback(id.toLanguageKey("raid_map"), id.getPath());
    }

    static State stateOf(String way) {
        return now.ways().stream().filter(w -> w.id().equals(way)).map(Way::state).findFirst().orElse(State.UNKNOWN);
    }

    static int colorOf(State state) {
        return state == State.OPEN || state == State.WAITING ? GREEN : state == State.GONE ? MUTED : AMBER;
    }

    static Component wayName(String map, String way) {
        return way.startsWith("marked_") ? Component.translatable("gui.ot.way.marked", way.substring(7))
            : Component.translatableWithFallback(Identifier.parse(map).toLanguageKey("raid_map") + ".way." + way, way);
    }

    static void draw(Canvas canvas, float partialTick) {
        if (now.ticksLeft() < 0) {
            return;
        }
        int width = canvas.raw().guiWidth();
        if (tap.showing()) {
            if (tap.showExtracts()) {
                list(canvas, width - WIDTH - 8, 8);
            } else {
                compactTime(canvas, width - 8, 8);
            }
        }
        if (!now.leaving().isEmpty()) {
            leaving(canvas, width / 2, canvas.raw().guiHeight() / 2 + 34);
        }
    }

    private static void compactTime(Canvas canvas, int right, int y) {
        Component map = mapName(now.map());
        Component time = Component.literal(String.format(Locale.ROOT, "%d:%02d", ticksLeft / 1200, ticksLeft / 20 % 60));
        int w = Math.max(92, canvas.textWidth(map) + canvas.textWidth(time) + 22);
        int x = right - w;
        canvas.fill(x, y, x + w, y + 18, BACK);
        canvas.outline(x, y, w, 18, BORDER);
        canvas.fill(x, y, x + 2, y + 18, ticksLeft < 5 * 1200 ? RED : AMBER);
        canvas.text(map, x + 6, y + 5, MUTED);
        canvas.text(time, x + w - 6 - canvas.textWidth(time), y + 5, ticksLeft < 5 * 1200 ? RED : WHITE);
    }

    private static void list(Canvas canvas, int x, int y) {
        int h = 20 + now.ways().size() * 12;
        canvas.fill(x, y, x + WIDTH, y + h, BACK);
        canvas.outline(x, y, WIDTH, h, BORDER);
        canvas.fill(x, y, x + 2, y + h, AMBER);
        canvas.text(mapName(now.map()), x + 6, y + 5, MUTED);
        Component time = Component.literal(String.format(Locale.ROOT, "%d:%02d", ticksLeft / 1200, ticksLeft / 20 % 60));
        canvas.text(time, x + WIDTH - 6 - canvas.textWidth(time), y + 5, ticksLeft < 5 * 1200 ? RED : WHITE);
        int line = y + 18;
        for (Way way : now.ways()) {
            canvas.text(wayName(now.map(), way.id()), x + 6, line, way.state() == State.GONE ? MUTED : WHITE);
            Component state = state(way);
            canvas.text(state, x + WIDTH - 6 - canvas.textWidth(state), line, colorOf(way.state()));
            line += 12;
        }
    }

    private static Component state(Way way) {
        if (way.item().isEmpty()) {
            return Component.translatable("gui.ot.way." + way.state().name().toLowerCase(Locale.ROOT));
        }
        if (way.item().equals("scrip")) {
            return Component.translatable("gui.ot.way.scrip", Drak.amount(way.count()));
        }
        Component item = BuiltInRegistries.ITEM.getValue(Identifier.parse(way.item())).getDefaultInstance().getHoverName();
        return way.count() == 1 ? item : Component.translatable("gui.ot.way.price", way.count(), item);
    }

    private static void leaving(Canvas canvas, int middle, int y) {
        Component text = Component.translatable("gui.ot.leaving", wayName(now.map(), now.leaving()), String.format(Locale.ROOT, "%.1f", leaveTicks / 20.0));
        int half = Math.max(60, canvas.textWidth(text) / 2 + 6);
        canvas.fill(middle - half, y, middle + half, y + 18, BACK);
        canvas.text(text, middle - canvas.textWidth(text) / 2, y + 4, WHITE);
        int done = leaveTotal == 0 ? 0 : 2 * half * (leaveTotal - leaveTicks) / leaveTotal;
        canvas.fill(middle - half, y + 16, middle - half + Math.clamp(done, 0, 2 * half), y + 18, GREEN);
    }
}
