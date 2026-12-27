package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.RaidTime;
import com.itmecasey.ot.raid.TerminalAction;
import com.itmecasey.ot.raid.TerminalAction.Kind;
import com.itmecasey.ot.raid.TerminalPayload;
import com.itmecasey.ot.raid.TerminalPayload.Person;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import org.jspecify.annotations.Nullable;

/**
 * Tarkov-style squad deploy loading screen.
 * Shows every squad member's 3D character with equipped gear, their name, and ready status below them.
 * Unready members are dimmed until they ready up; once everyone is ready, the raid countdown starts.
 * Characters perform continuous idle breathing/sway and occasionally raise into an aiming stance.
 */
public final class DeployScreen extends CoreScreen {
    private static final int WIDTH = 560;
    private static final int HEIGHT = 304;

    private static final int BACK_FULL = 0xFF0A0C0E;
    private static final int HEADER_BG = 0xFF12161A;
    private static final int CARD_READY_BG = 0xFF192026;
    private static final int CARD_DIM_BG = 0xFF0D1013;
    private static final int BORDER_READY = 0xFF56C97D;
    private static final int BORDER_DIM = 0xFF2B3137;
    private static final int DIM_SCRIM = 0xB8090B0E;
    private static final int AMBER = 0xFFE8B45A;
    private static final int GREEN = 0xFF56C97D;
    private static final int WHITE = 0xFFF2F2EE;
    private static final int MUTED = 0xFF7E868C;

    private static final int HEADER_H = 38;
    private static final int FOOTER_H = 36;
    private static final int STAGE_TOP = HEADER_H + 16;
    private static final int STAGE_BOTTOM = HEIGHT - FOOTER_H - 12;

    private TerminalPayload now;
    private TextButton backButton;
    private TextButton readyButton;
    private final long openedAtMs = System.currentTimeMillis();

    public DeployScreen(TerminalPayload initial) {
        super(Component.translatable("gui.ot.deploy.title"), WIDTH, HEIGHT);
        this.now = initial;
    }

    void update(TerminalPayload payload) {
        this.now = payload;
    }

    private static UUID me() {
        return Minecraft.getInstance().getUser().getProfileId();
    }

    private boolean isMeReady() {
        return now.squad().stream().anyMatch(p -> p.id().equals(me()) && p.flag());
    }

    private int readyCount() {
        int n = 0;
        for (Person p : now.squad()) {
            if (p.flag()) {
                n++;
            }
        }
        return n;
    }

    private boolean allReady() {
        return !now.squad().isEmpty() && readyCount() >= now.squad().size();
    }

    private String pickedMap() {
        return RaidTime.stripSuffix(now.picked());
    }

    @Override
    protected void initWidgets() {
        int x = panelLeft();
        int y = panelTop();
        int btnY = y + HEIGHT - 28;
        backButton = addRenderableWidget(new TextButton(x + 16, btnY, 128,
            Component.translatable("gui.ot.deploy.back"),
            () -> {
                if (isMeReady()) {
                    BarelyCorePayloads.sendToServer(TerminalAction.of(Kind.NOT_READY));
                }
                Minecraft.getInstance().gui.setScreen(new TerminalScreen(now));
            }));
        readyButton = addRenderableWidget(new TextButton(x + WIDTH - 144, btnY, 128,
            Component.empty(),
            () -> BarelyCorePayloads.sendToServer(TerminalAction.of(isMeReady() ? Kind.NOT_READY : Kind.READY))));
        updateWidgets();
    }

    @Override
    protected void updateWidgets() {
        boolean ready = isMeReady();
        if (readyButton != null) {
            readyButton.setMessage(Component.translatable(ready ? "gui.ot.deploy.cancel_ready" : "gui.ot.deploy.ready_up")
                .withStyle(ready ? ChatFormatting.GRAY : ChatFormatting.GREEN, ChatFormatting.BOLD));
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public void onClose() {
        if (isMeReady()) {
            BarelyCorePayloads.sendToServer(TerminalAction.of(Kind.NOT_READY));
        }
        super.onClose();
    }

    @Override
    public void removed() {
        super.removed();
        if (Minecraft.getInstance().getConnection() != null
            && !(Minecraft.getInstance().gui.screen() instanceof TerminalScreen)) {
            BarelyCorePayloads.sendToServer(TerminalAction.of(Kind.CLOSE));
        }
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        int screenW = canvas.raw().guiWidth();
        int screenH = canvas.raw().guiHeight();
        int px = panelLeft();
        int py = panelTop();

        // Full-viewport tactical dark backdrop
        canvas.fill(0, 0, screenW, screenH, BACK_FULL);
        // Subtle horizontal tactical scanlines
        for (int gy = 0; gy < screenH; gy += 6) {
            canvas.fill(0, gy, screenW, gy + 1, 0x10FFFFFF);
        }

        // Top header bar
        canvas.fill(px, py, px + WIDTH, py + HEADER_H, HEADER_BG);
        canvas.fill(px, py, px + WIDTH, py + 2, allReady() ? GREEN : AMBER);
        canvas.fill(px, py + HEADER_H - 1, px + WIDTH, py + HEADER_H, 0xFF262D33);

        // Map name & time on left
        String mapId = pickedMap();
        Component mapLabel = mapId.isEmpty()
            ? Component.translatable("gui.ot.deploy.title")
            : RaidView.mapName(mapId).copy().withStyle(ChatFormatting.BOLD);
        RaidTime slot = RaidTime.fromKey(now.picked());
        String clock = RaidTime.formatClock(slot.minuteOfDay(System.currentTimeMillis()));
        Component mapLine = Component.empty()
            .append(mapLabel)
            .append(Component.literal("  ·  " + clock + "  " + RaidTime.phase(slot.minuteOfDay(System.currentTimeMillis()))).withStyle(ChatFormatting.GRAY));
        canvas.text(mapLine, px + 14, py + 15, WHITE);

        // Ready / Countdown readout on right
        int readyCnt = readyCount();
        int totalCnt = now.squad().size();
        Component statusText;
        int statusColor;
        if (allReady()) {
            if (now.countdown() == TerminalPayload.FULL) {
                statusText = Component.translatable("gui.ot.terminal.full");
                statusColor = AMBER;
            } else if (now.countdown() >= 0) {
                statusText = Component.translatable("gui.ot.deploy.countdown", now.countdown());
                statusColor = GREEN;
            } else {
                statusText = Component.translatable("gui.ot.deploy.all_ready");
                statusColor = GREEN;
            }
        } else {
            statusText = Component.translatable("gui.ot.deploy.squad_waiting", readyCnt, totalCnt);
            statusColor = AMBER;
        }
        canvas.text(statusText, px + WIDTH - 14 - canvas.textWidth(statusText), py + 15, statusColor);

        // Draw every squad member card with 3D character + gear
        List<Person> squad = now.squad();
        if (!squad.isEmpty()) {
            int count = squad.size();
            int gap = 12;
            int maxCardW = count == 1 ? 156 : Math.min(132, (WIDTH - 32 - gap * (count - 1)) / count);
            int cardW = Math.max(82, maxCardW);
            int cardH = STAGE_BOTTOM - STAGE_TOP;
            int totalW = count * cardW + (count - 1) * gap;
            int startX = px + (WIDTH - totalW) / 2;
            int startY = py + STAGE_TOP;

            double elapsedSec = (System.currentTimeMillis() - openedAtMs) / 1000.0;
            Minecraft mc = Minecraft.getInstance();

            for (int i = 0; i < count; i++) {
                Person person = squad.get(i);
                int cx = startX + i * (cardW + gap);
                boolean isLeader = i == 0 && count > 1;
                drawMemberCard(canvas, mc, person, cx, startY, cardW, cardH, isLeader, elapsedSec);
            }
        }

        // Bottom footer divider
        canvas.fill(px + 12, py + HEIGHT - FOOTER_H, px + WIDTH - 12, py + HEIGHT - FOOTER_H + 1, 0xFF262D33);
        if (allReady() && now.countdown() >= 0) {
            Component hint = Component.translatable("gui.ot.deploy.starting_soon");
            canvas.text(hint, px + (WIDTH - canvas.textWidth(hint)) / 2, py + HEIGHT - 22, GREEN);
        } else if (!allReady()) {
            Component hint = Component.translatable("gui.ot.deploy.waiting_hint");
            canvas.text(hint, px + (WIDTH - canvas.textWidth(hint)) / 2, py + HEIGHT - 22, MUTED);
        }
    }

    private void drawMemberCard(Canvas canvas, Minecraft mc, Person person, int x, int y, int w, int h, boolean isLeader, double elapsedSec) {
        boolean ready = person.flag();
        int infoH = 38;
        int modelTop = y + 4;
        int modelBottom = y + h - infoH;

        // Card background & border
        canvas.fill(x, y, x + w, y + h, ready ? CARD_READY_BG : CARD_DIM_BG);
        canvas.outline(x, y, w, h, ready ? BORDER_READY : BORDER_DIM);
        canvas.fill(x, y, x + w, y + 2, ready ? GREEN : BORDER_DIM);

        // Compute per-member idle breathing + occasional aiming animation
        long seed = person.id().getLeastSignificantBits() ^ (person.id().getMostSignificantBits() * 31L);
        double phase = Math.abs(seed % 1000L) / 100.0;
        double period = 7.0 + Math.abs((seed >> 10) % 30L) * 0.1; // 7.0s - 10.0s cycle
        double cycleT = (elapsedSec + phase) % period;

        // Aim phase occupies 2.2s of each cycle with smooth 0.25s ease-in / 0.3s ease-out
        float aimWeight = 0.0f;
        if (cycleT < 2.2) {
            if (cycleT < 0.25) {
                aimWeight = (float) (cycleT / 0.25);
            } else if (cycleT > 1.9) {
                aimWeight = (float) ((2.2 - cycleT) / 0.3);
            } else {
                aimWeight = 1.0f;
            }
            aimWeight = aimWeight * aimWeight * (3.0f - 2.0f * aimWeight); // smoothstep
        }

        // Subtle spotlight pedestal behind feet
        int pedY = modelBottom - 8;
        canvas.fill(x + 12, pedY, x + w - 12, pedY + 3, ready ? 0x4456C97D : 0x22384048);

        // Resolve player entity with real skin + equipped gear
        @Nullable Player player = mc.level != null ? mc.level.getPlayerByUUID(person.id()) : null;
        if (player == null && person.id().equals(me())) {
            player = mc.player;
        }

        int midX = x + w / 2;
        int modelH = modelBottom - modelTop;
        int entityScale = Math.clamp(Math.min(w * 42 / 100, modelH * 40 / 100), 34, 62);

        if (player != null) {
            // Virtual look target drives natural idle look-around + tight aiming stance
            double idleSwayX = Math.sin(elapsedSec * 0.9 + phase) * 28.0;
            double idleSwayY = Math.sin(elapsedSec * 1.4 + phase * 1.3) * 10.0;
            double breathBob = Math.sin(elapsedSec * 2.1 + phase) * (ready ? 1.5 : 0.8);

            // When aiming, snap focus forward & slightly elevated downrange with micro-sway
            double aimX = Math.sin(elapsedSec * 3.2 + phase) * 2.0;
            double aimY = -12.0 + Math.cos(elapsedSec * 2.7 + phase) * 1.5;

            float targetX = (float) (midX + idleSwayX * (1.0f - aimWeight) + aimX * aimWeight);
            float targetY = (float) (modelTop + modelH * 0.34 + breathBob + idleSwayY * (1.0f - aimWeight) + aimY * aimWeight);

            InventoryScreen.extractEntityInInventoryFollowsMouse(
                canvas.raw(),
                x + 2,
                modelTop,
                x + w - 2,
                modelBottom,
                entityScale + Math.round(aimWeight * 2.0f),
                0.0625F,
                targetX,
                targetY,
                player);

            if (aimWeight > 0.35f && ready) {
                Component aimTag = Component.translatable("gui.ot.deploy.aiming");
                int tw = canvas.textWidth(aimTag);
                canvas.fill(midX - tw / 2 - 4, modelTop + 4, midX + tw / 2 + 4, modelTop + 15, 0x88101614);
                canvas.text(aimTag, midX - tw / 2, modelTop + 6, 0xAA8FE0AA);
            }
        } else {
            // Fallback silhouette when squadmate is in another dimension or unloaded
            drawFallbackSilhouette(canvas, midX, modelTop + modelH / 2, ready);
        }

        // Dim unready squad members until they ready up
        if (!ready) {
            canvas.fill(x + 1, modelTop, x + w - 1, modelBottom, DIM_SCRIM);
        }

        // Name & Ready Status footer inside the card
        canvas.fill(x + 1, modelBottom, x + w - 1, y + h - 1, ready ? 0xFF141B19 : 0xFF0B0D10);
        canvas.fill(x + 1, modelBottom, x + w - 1, modelBottom + 1, ready ? 0x5556C97D : 0x332B3137);

        String displayName = person.name().isEmpty() ? "Operator" : person.name();
        Component nameComp = Component.literal(displayName);
        if (canvas.textWidth(nameComp) > w - 10) {
            displayName = displayName.substring(0, Math.min(displayName.length(), 10)) + "...";
            nameComp = Component.literal(displayName);
        }
        canvas.text(nameComp, midX - canvas.textWidth(nameComp) / 2, modelBottom + 6, ready ? WHITE : MUTED);

        Component badge = Component.translatable(ready ? "gui.ot.deploy.status_ready" : "gui.ot.deploy.status_not_ready");
        canvas.text(badge, midX - canvas.textWidth(badge) / 2, modelBottom + 18, ready ? GREEN : AMBER);

        if (isLeader) {
            Component leaderTag = Component.translatable("gui.ot.deploy.leader");
            canvas.text(leaderTag, midX - canvas.textWidth(leaderTag) / 2, modelBottom + 28, 0xAA9E8248);
        }
    }

    private static void drawFallbackSilhouette(Canvas canvas, int cx, int cy, boolean ready) {
        int col = ready ? 0xFF3E4A4E : 0xFF23282D;
        // Head
        canvas.fill(cx - 10, cy - 38, cx + 10, cy - 18, col);
        // Torso
        canvas.fill(cx - 16, cy - 16, cx + 16, cy + 16, col);
        // Arms
        canvas.fill(cx - 24, cy - 15, cx - 17, cy + 14, col);
        canvas.fill(cx + 17, cy - 15, cx + 24, cy + 14, col);
        // Legs
        canvas.fill(cx - 14, cy + 18, cx - 2, cy + 50, col);
        canvas.fill(cx + 2, cy + 18, cx + 14, cy + 50, col);
    }
}
