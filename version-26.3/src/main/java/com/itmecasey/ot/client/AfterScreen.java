package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.raid.AfterPayload;
import com.itmecasey.ot.raid.AfterPayload.Hit;
import com.itmecasey.ot.raid.PostRaidHealPayload;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import org.jspecify.annotations.Nullable;

/**
 * Tarkov-style After-Action Report shown after Extracted (Survived), Killed in Action, or Missing in Action.
 * Displays outcome banner, summary stats, body hit diagram, hits taken, killer/cause, and an optional
 * post-raid Medical Trader heal button for Draks whenever damage was taken.
 */
public final class AfterScreen extends CoreScreen {
    private static final int WIDTH = 432;
    private static final int HEIGHT = 256;
    private static final int BANNER_H = 26;
    private static final int TOP = 34;
    private static final int BODY = 100;
    private static final int STATS = 132;
    private static final int STATS_X = 8 + BODY + 6;
    private static final int HITS_X = STATS_X + STATS + 6;
    private static final int FOOTER_H = 32;

    /** Each zone of Armory's, as x, y, width and height in the drawing; the back stands beside the body. */
    private static final Object[][] ZONES = {
        {"head", 34, 0, 20, 9}, {"face", 34, 10, 20, 12}, {"neck", 39, 23, 10, 6}, {"chest", 30, 30, 28, 34}, {"sides", 22, 30, 7, 34},
        {"sides", 59, 30, 7, 34}, {"groin", 30, 65, 28, 12}, {"thighs", 30, 78, 13, 34}, {"thighs", 45, 78, 13, 34}, {"shins", 30, 113, 13, 36},
        {"shins", 45, 113, 13, 36}, {"back", 74, 30, 18, 46}};

    private static @Nullable AfterPayload waiting;

    private final AfterPayload after;
    private final int healCost;
    private boolean healed;

    private AfterScreen(AfterPayload after) {
        super(text(after.outcome().name().toLowerCase(Locale.ROOT)), WIDTH, HEIGHT);
        this.after = after;
        this.healCost = computeHealCost(after);
    }

    /** Computes the medical trader post-raid healing fee in Draks from damage taken and outcome. */
    private static int computeHealCost(AfterPayload after) {
        double damage = 0;
        int throughHits = 0;
        for (Hit hit : after.hits()) {
            if (hit.through()) {
                damage += Math.max(0, hit.damage());
                throughHits++;
            }
        }
        if (after.outcome() == AfterPayload.Outcome.KILLED || after.outcome() == AfterPayload.Outcome.MISSING) {
            return (int) Math.min(2500, 450 + Math.ceil(damage) * 10);
        }
        if (throughHits == 0 && damage <= 0.01) {
            return 0;
        }
        return (int) Math.min(2000, Math.max(80, Math.ceil(damage) * 15 + throughHits * 35));
    }

    private static Component text(String key, Object... with) {
        return Component.translatable("gui.ot.after." + key, with);
    }

    private static Component zone(String zone) {
        return text("zone." + zone);
    }

    private int bannerFill() {
        return switch (after.outcome()) {
            case EXTRACTED -> 0xFF214A31;
            case KILLED -> 0xFF5A1E1C;
            case MISSING -> 0xFF573816;
        };
    }

    private int bannerAccent() {
        return switch (after.outcome()) {
            case EXTRACTED -> 0xFF56C97D;
            case KILLED -> 0xFFE05246;
            case MISSING -> 0xFFE8A44A;
        };
    }

    private Component outcomeHeading() {
        return switch (after.outcome()) {
            case EXTRACTED -> text("banner.survived");
            case KILLED -> text("banner.killed");
            case MISSING -> text("banner.missing");
        };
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
        double dmgTaken = after.hits().stream().filter(Hit::through).mapToDouble(Hit::damage).sum();
        if (dmgTaken > 0) {
            rows.add(row(text("damage_taken"), Component.literal(String.format(Locale.ROOT, "%.1f", dmgTaken))));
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
        boolean showOutcomeLine = after.outcome() != AfterPayload.Outcome.EXTRACTED;
        int listH = HEIGHT - TOP - FOOTER_H - 8 - (showOutcomeLine ? 22 : 0);
        List<RowList.Row> stats = stats();
        List<RowList.Row> hits = hits();
        addRenderableWidget(new RowList(x + STATS_X, y + TOP, STATS, listH, text("stats"), () -> stats, row -> {
        }));
        addRenderableWidget(new RowList(x + HITS_X, y + TOP, WIDTH - 8 - HITS_X, listH, text("hits_taken"), () -> hits, row -> {
        }));

        int btnY = y + HEIGHT - 26;
        if (healCost > 0) {
            Component label = healed
                ? text("healed_button")
                : text("heal_button", Drak.amount(healCost));
            TextButton[] healRef = new TextButton[1];
            TextButton healBtn = new TextButton(x + 8, btnY, 178, label, () -> {
                if (!healed) {
                    healed = true;
                    BarelyCorePayloads.sendToServer(new PostRaidHealPayload(healCost));
                    if (healRef[0] != null) {
                        healRef[0].setMessage(text("healed_button"));
                        healRef[0].active = false;
                    }
                }
            });
            healRef[0] = healBtn;
            healBtn.active = !healed;
            addRenderableWidget(healBtn);
        }
        addRenderableWidget(new TextButton(x + WIDTH - 108, btnY, 100, text("continue"), this::onClose));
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
        int leftPanel = panelLeft();
        int topPanel = panelTop();

        // Outcome status banner (Survived / Killed in Action / Missing in Action)
        int accent = bannerAccent();
        canvas.fill(leftPanel + 1, topPanel + 1, leftPanel + WIDTH - 1, topPanel + BANNER_H, bannerFill());
        canvas.fill(leftPanel + 1, topPanel + 1, leftPanel + WIDTH - 1, topPanel + 3, accent);
        canvas.text(outcomeHeading(), leftPanel + 10, topPanel + 9, accent);
        Component summary = Component.empty()
            .append(RaidView.mapName(after.map()))
            .append("  ·  ")
            .append(String.format(Locale.ROOT, "%d:%02d", after.seconds() / 60, after.seconds() % 60))
            .append("  ·  ")
            .append(text("kills"))
            .append(" ")
            .append(Integer.toString(after.kills()));
        canvas.text(summary, leftPanel + WIDTH - 10 - canvas.textWidth(summary), topPanel + 9, 0xFFEAECE8);

        // Body zone hit diagram
        int x = leftPanel + 8;
        int y = topPanel + TOP + 4;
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

        // Killer / Cause readout for both KIA and MIA
        if (after.outcome() != AfterPayload.Outcome.EXTRACTED) {
            int line = topPanel + HEIGHT - FOOTER_H - 22;
            if (after.outcome() == AfterPayload.Outcome.KILLED && !after.killer().getString().isEmpty()) {
                canvas.text(text("killer"), x, line, canvas.color(Color.TEXT_MUTED));
                canvas.text(after.killer(), x + STATS_X - 8, line, accent);
            }
            Component causeText = !after.cause().getString().isEmpty()
                ? after.cause()
                : after.outcome() == AfterPayload.Outcome.MISSING ? text("missing_reason") : Component.empty();
            if (!causeText.getString().isEmpty()) {
                canvas.text(text("cause"), x, line + 11, canvas.color(Color.TEXT_MUTED));
                canvas.text(causeText, x + STATS_X - 8, line + 11, canvas.color(Color.TEXT));
            }
        }

        // Bottom footer divider
        canvas.fill(leftPanel + 8, topPanel + HEIGHT - FOOTER_H, leftPanel + WIDTH - 8, topPanel + HEIGHT - FOOTER_H + 1, 0xFF2E342E);
        if (healCost == 0) {
            canvas.text(text("no_damage"), leftPanel + 10, topPanel + HEIGHT - 20, 0xFF7CA88A);
        }
    }
}
