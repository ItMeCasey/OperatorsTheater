package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.raid.AfterPayload;
import com.itmecasey.ot.raid.AfterPayload.Hit;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import org.jspecify.annotations.Nullable;

/** How the raid went, once the player is home: what they did, and where on the body they were hit, by whom and with what. */
public final class AfterScreen extends CoreScreen {
    private static final int WIDTH = 420;
    private static final int HEIGHT = 224;
    private static final int TOP = 24;
    private static final int BODY = 100;
    private static final int STATS = 130;
    private static final int STATS_X = 8 + BODY + 6;
    private static final int HITS_X = STATS_X + STATS + 6;

    /** Each zone of Armory's, as x, y, width and height in the drawing; the back stands beside the body. */
    private static final Object[][] ZONES = {
        {"head", 34, 0, 20, 9}, {"face", 34, 10, 20, 12}, {"neck", 39, 23, 10, 6}, {"chest", 30, 30, 28, 34}, {"sides", 22, 30, 7, 34},
        {"sides", 59, 30, 7, 34}, {"groin", 30, 65, 28, 12}, {"thighs", 30, 78, 13, 34}, {"thighs", 45, 78, 13, 34}, {"shins", 30, 113, 13, 36},
        {"shins", 45, 113, 13, 36}, {"back", 74, 30, 18, 46}};

    private static @Nullable AfterPayload waiting;

    private final AfterPayload after;

    private AfterScreen(AfterPayload after) {
        super(text(after.outcome().name().toLowerCase(Locale.ROOT)), WIDTH, HEIGHT);
        this.after = after;
    }

    private static Component text(String key, Object... with) {
        return Component.translatable("gui.ot.after." + key, with);
    }

    private static Component zone(String zone) {
        return text("zone." + zone);
    }

    private List<RowList.Row> stats() {
        List<RowList.Row> rows = new ArrayList<>();
        rows.add(row(text("map"), RaidView.mapName(after.map())));
        rows.add(row(text("time"), Component.literal(String.format(Locale.ROOT, "%d:%02d", after.seconds() / 60, after.seconds() % 60))));
        rows.add(row(text("kills"), Component.literal(Integer.toString(after.kills()))));
        if (after.outcome() == AfterPayload.Outcome.EXTRACTED) {
            rows.add(row(text("items"), Component.literal(Integer.toString(after.items()))));
            if (after.value() >= 0) {
                rows.add(row(text("value"), Component.translatable("gui.ot.way.scrip", Drak.amount(after.value()))));
            }
        }
        after.stats().forEach(line -> rows.add(row(line.name(), line.value())));
        return rows;
    }

    /** Two rows for each hit: where, with what and how much; then who, with which round/detail and from how far. */
    private List<RowList.Row> hits() {
        List<RowList.Row> rows = new ArrayList<>();
        for (Hit hit : after.hits()) {
            Component damage = hit.through() ? Component.literal(String.format(Locale.ROOT, "%.1f", hit.damage())) : text("stopped");
            rows.add(new RowList.Row(Component.empty().append(zone(hit.zone())).append(" - ").append(hit.weapon()), damage, true, true));
            boolean hasAttacker = !hit.attacker().getString().isEmpty();
            boolean hasRound = !hit.round().getString().isEmpty();
            Component meta = hasAttacker && hasRound ? Component.empty().append(hit.attacker()).append(" - ").append(hit.round())
                : hasAttacker ? hit.attacker()
                : hasRound ? hit.round()
                : Component.empty();
            Component dist = hasAttacker || hit.distance() > 0 ? Component.literal(hit.distance() + " m") : Component.empty();
            rows.add(row(meta, dist));
        }
        return rows;
    }

    private static RowList.Row row(Component left, Component right) {
        return new RowList.Row(left, right, false, false);
    }

    @Override
    protected void initWidgets() {
        int x = panelLeft();
        int y = panelTop();
        int height = HEIGHT - TOP - 8 - (after.outcome() == AfterPayload.Outcome.KILLED ? 26 : 0);
        List<RowList.Row> stats = stats();
        List<RowList.Row> hits = hits();
        addRenderableWidget(new RowList(x + STATS_X, y + TOP, STATS, height, text("stats"), () -> stats, row -> {
        }));
        addRenderableWidget(new RowList(x + HITS_X, y + TOP, WIDTH - 8 - HITS_X, height, text("hits_taken"), () -> hits, row -> {
        }));
    }

    /** Whether a raid report is waiting to be shown. */
    public static boolean hasPending() {
        return waiting != null;
    }

    /** Returns a screen for the pending raid report, keeping {@code waiting} until closed so a respawn dimension swap cannot drop it. */
    public static @Nullable AfterScreen openPending() {
        return waiting == null ? null : new AfterScreen(waiting);
    }

    static void show(AfterPayload after) {
        waiting = after;
    }

    /** Not over the death screen or anything else that is open. */
    static void tick(Minecraft minecraft) {
        if (waiting != null && minecraft.player != null && minecraft.player.isAlive() && !WatchView.watching() && minecraft.gui.screen() == null) {
            minecraft.gui.setScreen(new AfterScreen(waiting));
            waiting = null;
        }
    }

    static void clear() {
        waiting = null;
    }

    @Override
    public void onClose() {
        if (waiting == after) {
            waiting = null;
        }
        super.onClose();
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        int x = panelLeft() + 8;
        int y = panelTop() + TOP + 4;
        for (Object[] zone : ZONES) {
            String name = (String) zone[0];
            long struck = after.hits().stream().filter(hit -> hit.zone().equals(name)).count();
            boolean through = after.hits().stream().anyMatch(hit -> hit.zone().equals(name) && hit.through());
            int left = x + (int) zone[1];
            int top = y + (int) zone[2];
            int width = (int) zone[3];
            int height = (int) zone[4];
            canvas.fill(left, top, left + width, top + height, struck == 0 ? 0xFF4A4E48 : through ? 0xFFB8432F : 0xFFC9963C);
            if (struck > 0 && width >= 10) {
                Component count = Component.literal(Long.toString(struck));
                canvas.text(count, left + (width - canvas.textWidth(count)) / 2, top + (height - 8) / 2, 0xFFFFFFFF);
            }
        }
        canvas.text(zone("back"), x + 73, y + 78, canvas.color(Color.TEXT_MUTED));
        if (after.outcome() == AfterPayload.Outcome.KILLED) {
            int line = panelTop() + HEIGHT - 30;
            if (!after.killer().getString().isEmpty()) {
                canvas.text(text("killer"), x, line, canvas.color(Color.TEXT_MUTED));
                canvas.text(after.killer(), x + STATS_X - 8, line, canvas.color(Color.ACCENT));
            }
            canvas.text(text("cause"), x, line + 12, canvas.color(Color.TEXT_MUTED));
            canvas.text(after.cause(), x + STATS_X - 8, line + 12, canvas.color(Color.TEXT));
        }
    }
}
