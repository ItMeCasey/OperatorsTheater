package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.raid.RaidTime;
import com.itmecasey.ot.raid.TerminalAction;
import com.itmecasey.ot.raid.TerminalAction.Kind;
import com.itmecasey.ot.raid.TerminalPayload;
import com.itmecasey.ot.raid.TerminalPayload.MapInfo;
import com.itmecasey.ot.raid.TerminalPayload.Person;
import com.mojang.blaze3d.platform.InputConstants;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

/**
 * Interactive region map deploy terminal. Click a tactical pin on the Varga region map,
 * choose a time-of-day preset, manage squad members, and deploy.
 * Designed to fit cleanly inside 640x360 (1920x1080 at GUI scale 3).
 */
public final class TerminalScreen extends CoreScreen {
    private static final int WIDTH = 560;
    private static final int HEIGHT = 324;

    private static final int MAP_X = 8;
    private static final int MAP_Y = 26;
    private static final int MAP_W = 352;
    private static final int MAP_H = 198; // exact 16:9 matching 1344x756 artwork
    private static final String MAP_TEXTURE = "textures/gui/varga_region_map.png";
    private static final Identifier MAP_TEXTURE_ID = Identifier.fromNamespaceAndPath(ModInfo.ID, MAP_TEXTURE);

    private static final int TIME_LABEL_Y = MAP_Y + MAP_H + 5;
    private static final int TIME_Y = TIME_LABEL_Y + 11;
    private static final int UTIL_Y = TIME_Y + TextButton.HEIGHT + 6;
    private static final int DEPLOY_Y = UTIL_Y + TextButton.HEIGHT + 6;

    private static final int RIGHT_X = MAP_X + MAP_W + 8;
    private static final int RIGHT_W = WIDTH - 8 - RIGHT_X;
    private static final int SQUAD_HEADER_Y = 125;
    private static final int SQUAD_Y = SQUAD_HEADER_Y + 11;
    private static final int SQUAD_H = 66;
    private static final int PLAYERS_HEADER_Y = SQUAD_Y + SQUAD_H + 5;
    private static final int PLAYERS_Y = PLAYERS_HEADER_Y + 11;
    private static final int PLAYERS_H = 68;

    private static final int AMBER = 0xFFE8B45A;
    private static final int AMBER_DIM = 0xAA8F6E35;
    private static final int SLATE_BG = 0xFF121619;
    private static final int SLATE_GRID = 0xFF1E252A;
    private static final int SLATE_BORDER = 0xFF3A434A;
    private static final int PIN_IDLE = 0xFFD0D8DC;
    private static final int PIN_LOCKED = 0xFF566068;
    private static final int PIN_BACK = 0xCC101417;

    private static final int PIN_HIT_RADIUS = 14;

    private record Pin(String path, float u, float v) {
    }

    private static final List<Pin> PINS = List.of(
        new Pin("quarry", 0.17f, 0.25f),
        new Pin("dam", 0.42f, 0.23f),
        new Pin("factory", 0.21f, 0.65f),
        new Pin("old_town", 0.52f, 0.50f),
        new Pin("metro", 0.52f, 0.84f),
        new Pin("harbor", 0.74f, 0.62f),
        new Pin("downtown", 0.64f, 0.30f));

    private TerminalPayload now;
    private TextButton ready;
    private TextButton leave;
    private TextButton[] timeButtons;
    private TextButton insure;
    private TextButton claim;
    private TextButton scav;
    private TextButton safehouse;
    private Boolean mapTextureExists;
    private int lastClockSecond = -1;
    private String lastClockMapId;
    private RaidTime lastClockSlot;
    private boolean lastReady;
    private boolean lastClockLeader;
    private MapInfo lastInfoMap;
    private List<Component[]> cachedInfoLines = List.of();

    public TerminalScreen(TerminalPayload now) {
        super(Component.translatable("block.ot.raid_terminal"), WIDTH, HEIGHT);
        this.now = now;
    }

    static void show(TerminalPayload payload) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.gui.screen() instanceof DeployScreen deploy) {
            deploy.update(payload);
        } else if (minecraft.gui.screen() instanceof TerminalScreen screen) {
            screen.now = payload;
        } else if (payload.open()) {
            minecraft.gui.setScreen(new TerminalScreen(payload));
        }
    }

    static Component text(String key, Object... with) {
        return Component.translatable("gui.ot.terminal." + key, with);
    }

    private static UUID me() {
        return Minecraft.getInstance().getUser().getProfileId();
    }

    private boolean leader() {
        return !now.squad().isEmpty() && now.squad().getFirst().id().equals(me());
    }

    private boolean isReady() {
        return now.squad().stream().anyMatch(person -> person.id().equals(me()) && person.flag());
    }

    private MapInfo picked() {
        String id = pickedMap();
        return now.maps().stream().filter(map -> map.id().equals(id)).findFirst().orElse(null);
    }

    private MapInfo mapByPath(String path) {
        return now.maps().stream().filter(map -> mapPath(map.id()).equals(path)).findFirst().orElse(null);
    }

    private static String mapPath(String fullId) {
        int colon = fullId.indexOf(':');
        return colon >= 0 ? fullId.substring(colon + 1) : fullId;
    }

    private String pickedMap() {
        return RaidTime.stripSuffix(now.picked());
    }

    private RaidTime selectedTime() {
        return RaidTime.fromKey(now.picked());
    }

    private void pick(String map, RaidTime time) {
        if (map == null || map.isEmpty()) {
            return;
        }
        send(new TerminalAction(Kind.PICK, RaidTime.withTime(map, time), me()));
    }

    private static void send(TerminalAction action) {
        BarelyCorePayloads.sendToServer(action);
    }

    private boolean hasMapTexture() {
        if (mapTextureExists == null) {
            mapTextureExists = Minecraft.getInstance().getResourceManager().getResource(MAP_TEXTURE_ID).isPresent();
        }
        return mapTextureExists;
    }

    @Override
    protected void initWidgets() {
        int x = panelLeft();
        int y = panelTop();

        // 2 side-by-side live ticking clock slots (always exactly 12 hours apart)
        RaidTime[] slots = RaidTime.values();
        timeButtons = new TextButton[slots.length];
        int gap = 4;
        int tw = (MAP_W - gap) / 2;
        for (int i = 0; i < slots.length; i++) {
            final RaidTime slot = slots[i];
            int bx = x + MAP_X + i * (tw + gap);
            int bw = i == slots.length - 1 ? (MAP_X + MAP_W - (bx - x)) : tw;
            timeButtons[i] = addRenderableWidget(new TextButton(bx, y + TIME_Y, bw, Component.empty(),
                () -> pick(pickedMap(), slot)));
        }

        // Utility row: Safehouse, Scav Run, Insure, Claim
        int uw = (MAP_W - gap * 3) / 4;
        safehouse = addRenderableWidget(new TextButton(x + MAP_X, y + UTIL_Y, uw, text("safehouse"), () -> {
            send(TerminalAction.of(Kind.SAFEHOUSE));
            onClose();
        }));
        scav = addRenderableWidget(new TextButton(x + MAP_X + (uw + gap), y + UTIL_Y, uw, text("scav"),
            () -> send(TerminalAction.of(Kind.SCAV))));
        insure = addRenderableWidget(new TextButton(x + MAP_X + 2 * (uw + gap), y + UTIL_Y, uw, Component.empty(),
            () -> send(TerminalAction.of(Kind.INSURE))));
        claim = addRenderableWidget(new TextButton(x + MAP_X + 3 * (uw + gap), y + UTIL_Y, MAP_W - 3 * (uw + gap), Component.empty(),
            () -> send(TerminalAction.of(Kind.CLAIM))));

        // Primary Deploy / Ready button confirming <Map> · <Time>
        ready = addRenderableWidget(new TextButton(x + MAP_X, y + DEPLOY_Y, MAP_W, text("ready"),
            () -> {
                if (isReady()) {
                    send(TerminalAction.of(Kind.NOT_READY));
                } else {
                    send(TerminalAction.of(Kind.READY));
                    Minecraft.getInstance().gui.setScreen(new DeployScreen(now));
                }
            }));

        // Right column: Squad + Online Players + Leave Squad
        addRenderableWidget(new RowList(x + RIGHT_X, y + SQUAD_Y, RIGHT_W, SQUAD_H, text("squad"), () -> now.squad().stream()
            .map(person -> new RowList.Row(Component.literal(person.name()), person.flag() ? text("is_ready") : Component.empty(), false, false)).toList(),
            row -> {
            }));
        addRenderableWidget(new RowList(x + RIGHT_X, y + PLAYERS_Y, RIGHT_W, PLAYERS_H, text("players"), () -> now.others().stream()
            .map(person -> new RowList.Row(Component.literal(person.name()), text(person.flag() ? "join" : person.invited() ? "invited" : "invite"), false,
                person.flag() || leader() && !person.invited())).toList(),
            row -> {
                Person person = now.others().get(row);
                send(new TerminalAction(person.flag() ? Kind.ACCEPT : Kind.INVITE, "", person.id()));
            }));
        leave = addRenderableWidget(new TextButton(x + RIGHT_X, y + DEPLOY_Y, RIGHT_W, text("leave"),
            () -> send(TerminalAction.of(Kind.LEAVE))));
        lastClockSecond = -1;
        lastClockMapId = null;
        lastClockSlot = null;
    }

    @Override
    protected void updateWidgets() {
        MapInfo map = picked();
        updateLiveClocks(map, System.currentTimeMillis());

        if (map != null) {
            ready.active = now.squad().size() <= map.squadSize();
            ready.visible = true;
        } else {
            ready.setMessage(text("select_map"));
            ready.active = false;
            ready.visible = true;
        }

        TerminalPayload.Cover cover = now.cover();
        insure.setMessage(text(cover.scrip() ? "insure_scrip" : "insure_emeralds", cover.scrip() ? Drak.amount(cover.cost()) : cover.cost()));
        insure.visible = cover.items() > 0;
        insure.active = insure.visible;
        claim.setMessage(text("claim", cover.ready()));
        claim.visible = cover.ready() > 0;
        claim.active = claim.visible;

        int wait = now.scavWait();
        scav.setMessage(wait > 0 ? text("scav_wait", String.format(Locale.ROOT, "%d:%02d", wait / 60, wait % 60)) : text("scav"));
        scav.visible = map != null && now.squad().size() == 1;
        scav.active = scav.visible && wait == 0;

        safehouse.visible = true;
        safehouse.active = true;

        leave.visible = now.squad().size() > 1;
        leave.active = leave.visible;
    }

    private void updateLiveClocks(MapInfo map, long epochMs) {
        RaidTime chosen = selectedTime();
        String mapId = map != null ? map.id() : null;
        boolean readyState = isReady();
        boolean isLeader = leader();
        int secKey = chosen.secondOfDay(epochMs);
        if (secKey == lastClockSecond
            && Objects.equals(mapId, lastClockMapId)
            && chosen == lastClockSlot
            && readyState == lastReady
            && isLeader == lastClockLeader) {
            return;
        }
        lastClockSecond = secKey;
        lastClockMapId = mapId;
        lastClockSlot = chosen;
        lastReady = readyState;
        lastClockLeader = isLeader;

        RaidTime[] slots = RaidTime.values();
        for (int i = 0; i < slots.length; i++) {
            RaidTime slot = slots[i];
            int sec = slot.secondOfDay(epochMs);
            int min = sec / 60;
            String phase = RaidTime.phase(min);
            String cue = RaidTime.night(min) ? "\u263D" : "\u2600";
            String clock = RaidTime.formatClockWithSeconds(sec);
            Component label = Component.literal(cue + " " + clock + "  " + phase);
            if (slot == chosen) {
                label = label.copy().withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD);
            } else if (RaidTime.night(min)) {
                label = label.copy().withStyle(ChatFormatting.GRAY);
            }
            timeButtons[i].setMessage(label);
            timeButtons[i].visible = map != null;
            timeButtons[i].active = map != null && isLeader;
        }
        if (map != null) {
            if (readyState) {
                ready.setMessage(text("not_ready"));
            } else {
                String clock = RaidTime.formatClock(chosen.minuteOfDay(epochMs));
                String label = "DEPLOY \u00B7 " + RaidView.mapName(map.id()).getString().toUpperCase(Locale.ROOT) + " \u00B7 " + clock;
                ready.setMessage(Component.literal(label).withStyle(ChatFormatting.BOLD));
            }
        }
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        if (event.button() == InputConstants.MOUSE_BUTTON_LEFT && leader()) {
            double mx = event.x();
            double my = event.y();
            int mapLeft = panelLeft() + MAP_X;
            int mapTop = panelTop() + MAP_Y;
            if (mx >= mapLeft && mx <= mapLeft + MAP_W && my >= mapTop && my <= mapTop + MAP_H) {
                Pin hit = hitPin(mx, my, mapLeft, mapTop);
                if (hit != null) {
                    MapInfo info = mapByPath(hit.path());
                    if (info != null) {
                        pick(info.id(), selectedTime());
                        return true;
                    }
                }
            }
        }
        return super.mouseClicked(event, doubleClick);
    }

    private Pin hitPin(double mx, double my, int mapLeft, int mapTop) {
        Pin best = null;
        double bestDist = PIN_HIT_RADIUS * PIN_HIT_RADIUS;
        for (Pin pin : PINS) {
            double px = mapLeft + pin.u() * MAP_W;
            double py = mapTop + pin.v() * MAP_H;
            double dx = mx - px;
            double dy = my - py;
            double d2 = dx * dx + dy * dy;
            if (d2 <= bestDist) {
                bestDist = d2;
                best = pin;
            }
        }
        return best;
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        int x = panelLeft();
        int y = panelTop();
        int muted = canvas.color(Color.TEXT_MUTED);

        drawRegionMap(canvas, x + MAP_X, y + MAP_Y, mouseX, mouseY);

        MapInfo map = picked();
        updateLiveClocks(map, System.currentTimeMillis());

        canvas.text(text("time_select"), x + MAP_X + 1, y + TIME_LABEL_Y, muted);
        RaidTime chosen = selectedTime();
        if (map != null) {
            // Subtle accent underline bar under the active live clock button
            int gap = 4;
            int tw = (MAP_W - gap) / 2;
            int idx = chosen.ordinal();
            int bx = x + MAP_X + idx * (tw + gap);
            int bw = idx == 1 ? (MAP_X + MAP_W - (bx - x)) : tw;
            canvas.fill(bx, y + TIME_Y + TextButton.HEIGHT + 1, bx + bw, y + TIME_Y + TextButton.HEIGHT + 3, AMBER);
        }

        drawInfoPanel(canvas, x + RIGHT_X, y + MAP_Y, muted);
        canvas.text(text("squad"), x + RIGHT_X + 1, y + SQUAD_HEADER_Y, muted);
        canvas.text(text("players"), x + RIGHT_X + 1, y + PLAYERS_HEADER_Y, muted);
    }

    private void drawRegionMap(Canvas canvas, int left, int top, int mouseX, int mouseY) {
        if (hasMapTexture()) {
            var pose = canvas.raw().pose();
            pose.pushMatrix();
            pose.translate(left, top);
            pose.scale(MAP_W / 1344f, MAP_H / 756f);
            canvas.texture(ModInfo.ID, MAP_TEXTURE, 0, 0, 0, 0, 1344, 756, 1344, 756, 0xFFFFFFFF);
            pose.popMatrix();
            // Subtle tactical vignette border inside the map
            canvas.fill(left, top, left + MAP_W, top + 1, 0x66000000);
            canvas.fill(left, top + MAP_H - 1, left + MAP_W, top + MAP_H, 0x66000000);
        } else {
            canvas.fill(left, top, left + MAP_W, top + MAP_H, SLATE_BG);
            for (int gx = 32; gx < MAP_W; gx += 32) {
                canvas.fill(left + gx, top, left + gx + 1, top + MAP_H, SLATE_GRID);
            }
            for (int gy = 32; gy < MAP_H; gy += 32) {
                canvas.fill(left, top + gy, left + MAP_W, top + gy + 1, SLATE_GRID);
            }
            Component label = Component.literal("VARGA REGION // TACTICAL GRID");
            canvas.text(label, left + 8, top + 6, 0xFF566068);
        }

        canvas.outline(left, top, MAP_W, MAP_H, SLATE_BORDER);
        // Corner tactical brackets
        int c = AMBER_DIM;
        canvas.fill(left, top, left + 8, top + 1, c);
        canvas.fill(left, top, left + 1, top + 8, c);
        canvas.fill(left + MAP_W - 8, top, left + MAP_W, top + 1, c);
        canvas.fill(left + MAP_W - 1, top, left + MAP_W, top + 8, c);
        canvas.fill(left, top + MAP_H - 1, left + 8, top + MAP_H, c);
        canvas.fill(left, top + MAP_H - 8, left + 1, top + MAP_H, c);
        canvas.fill(left + MAP_W - 8, top + MAP_H - 1, left + MAP_W, top + MAP_H, c);
        canvas.fill(left + MAP_W - 1, top + MAP_H - 8, left + MAP_W, top + MAP_H, c);

        Pin hovered = (mouseX >= left && mouseX <= left + MAP_W && mouseY >= top && mouseY <= top + MAP_H)
            ? hitPin(mouseX, mouseY, left, top)
            : null;
        String pickedPath = mapPath(pickedMap());

        for (Pin pin : PINS) {
            MapInfo info = mapByPath(pin.path());
            int px = left + Math.round(pin.u() * MAP_W);
            int py = top + Math.round(pin.v() * MAP_H);
            boolean isSelected = info != null && pin.path().equals(pickedPath);
            boolean isHovered = pin == hovered && info != null;
            int coreColor = info == null ? PIN_LOCKED : (isSelected || isHovered ? AMBER : PIN_IDLE);

            if (isSelected) {
                int pulse = (int) ((System.currentTimeMillis() / 350L) % 2L);
                int r = 7 + pulse;
                canvas.outline(px - r, py - r, r * 2, r * 2, AMBER);
            } else if (isHovered) {
                canvas.outline(px - 6, py - 6, 12, 12, AMBER_DIM);
            }

            canvas.fill(px - 4, py - 4, px + 4, py + 4, 0xFF0A0D10);
            canvas.fill(px - 3, py - 3, px + 3, py + 3, coreColor);
            if (isSelected) {
                canvas.fill(px - 1, py - 1, px + 1, py + 1, 0xFF0A0D10);
            }

            Component label = info != null
                ? RaidView.mapName(info.id())
                : Component.translatableWithFallback("raid_map." + ModInfo.ID + "." + pin.path(), pin.path());
            int lw = canvas.textWidth(label);
            int tx = Math.clamp(px - lw / 2, left + 4, left + MAP_W - lw - 4);
            int ty = py + 8 < top + MAP_H - 12 ? py + 8 : py - 16;
            canvas.fill(tx - 2, ty - 1, tx + lw + 2, ty + 9, PIN_BACK);
            if (isSelected) {
                canvas.fill(tx - 2, ty + 9, tx + lw + 2, ty + 10, AMBER);
            }
            canvas.text(label, tx, ty, coreColor);
        }
    }

    private void drawInfoPanel(Canvas canvas, int x, int y, int muted) {
        MapInfo map = picked();
        if (map == null) {
            canvas.text(text("select_map"), x, y + 4, muted);
            return;
        }
        canvas.text(RaidView.mapName(map.id()), x, y, AMBER);
        if (!map.equals(lastInfoMap)) {
            lastInfoMap = map;
            cachedInfoLines = List.of(
                line("time", text("minutes", map.minutes())),
                line("weather", Component.translatable("ot.weather." + map.weather())),
                line("max_players", Component.literal(Integer.toString(map.players()))),
                line("squad_size", Component.literal(Integer.toString(map.squadSize()))),
                line("pvp", text(map.pvp() ? "on" : "off")),
                line("running", Component.literal(Integer.toString(map.running()))),
                line("waiting", Component.literal(Integer.toString(map.waiting()))));
        }
        List<Component[]> lines = cachedInfoLines;
        for (int i = 0; i < lines.size(); i++) {
            int lineY = y + 12 + i * 11;
            canvas.text(lines.get(i)[0], x, lineY, muted);
            canvas.text(lines.get(i)[1], x + RIGHT_W - canvas.textWidth(lines.get(i)[1]), lineY, canvas.color(Color.TEXT));
        }
        if (now.countdown() >= 0 || now.countdown() == TerminalPayload.FULL) {
            Component text = now.countdown() == TerminalPayload.FULL ? text("full") : text("deploying", now.countdown());
            canvas.text(text, x + (RIGHT_W - canvas.textWidth(text)) / 2, y + 89, AMBER);
        }
    }

    private static Component[] line(String key, Component value) {
        return new Component[] {text(key), value};
    }

    @Override
    public void removed() {
        super.removed();
        if (Minecraft.getInstance().getConnection() != null
            && !(Minecraft.getInstance().gui.screen() instanceof DeployScreen)) {
            send(TerminalAction.of(Kind.CLOSE));
        }
    }
}
