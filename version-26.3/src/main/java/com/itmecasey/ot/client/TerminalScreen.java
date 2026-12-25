package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.raid.RaidClock;
import com.itmecasey.ot.raid.TerminalAction;
import com.itmecasey.ot.raid.TerminalAction.Kind;
import com.itmecasey.ot.raid.TerminalPayload;
import com.itmecasey.ot.raid.TerminalPayload.MapInfo;
import com.itmecasey.ot.raid.TerminalPayload.Person;
import java.util.List;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

/** Pick a map, gather a squad, get ready. The server decides everything; this shows what it last said. */
public final class TerminalScreen extends CoreScreen {
    private static final int WIDTH = 400;
    private static final int HEIGHT = 216;
    private static final int TOP = 32;
    private static final int BOTTOM = HEIGHT - 8;
    private static final int MAPS_WIDTH = 108;
    private static final int INFO = 8 + MAPS_WIDTH + 10;
    private static final int INFO_WIDTH = 104;
    private static final int PEOPLE = INFO + INFO_WIDTH + 10;
    private static final int PEOPLE_WIDTH = WIDTH - 8 - PEOPLE;
    private static final int SQUAD_HEIGHT = 5 * RowList.ROW + 2;
    private static final int OTHERS_TOP = TOP + SQUAD_HEIGHT + 16;

    private TerminalPayload now;
    private TextButton ready;
    private TextButton leave;
    private TextButton day;
    private TextButton night;
    private TextButton insure;
    private TextButton claim;
    private TextButton scav;
    private static final String NIGHT = "@night";

    public TerminalScreen(TerminalPayload now) {
        super(Component.translatable("block.ot.raid_terminal"), WIDTH, HEIGHT);
        this.now = now;
    }

    static void show(TerminalPayload payload) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.gui.screen() instanceof TerminalScreen screen) {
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
        return now.maps().stream().filter(map -> map.id().equals(pickedMap())).findFirst().orElse(null);
    }

    private String pickedMap() {
        return atNight() ? now.picked().substring(0, now.picked().length() - NIGHT.length()) : now.picked();
    }

    private boolean atNight() {
        return now.picked().endsWith(NIGHT);
    }

    private void pick(String map, boolean night) {
        send(new TerminalAction(Kind.PICK, night ? map + NIGHT : map, me()));
    }

    private static void send(TerminalAction action) {
        BarelyCorePayloads.sendToServer(action);
    }

    @Override
    protected void initWidgets() {
        int x = panelLeft();
        int y = panelTop();
        // above the scav run, the policy and the claim
        addRenderableWidget(new TextButton(x + 8, y + BOTTOM - 4 * TextButton.HEIGHT - 12, MAPS_WIDTH, text("safehouse"), () -> {
            send(TerminalAction.of(Kind.SAFEHOUSE));
            onClose();
        }));
        addRenderableWidget(new RowList(x + 8, y + TOP, MAPS_WIDTH, BOTTOM - TOP - 4 * (TextButton.HEIGHT + 4), text("maps"), () -> now.maps().stream()
            .map(map -> new RowList.Row(RaidView.mapName(map.id()), Component.empty(), map.id().equals(pickedMap()), leader())).toList(),
            row -> pick(now.maps().get(row).id(), atNight())));
        addRenderableWidget(new RowList(x + PEOPLE, y + TOP, PEOPLE_WIDTH, SQUAD_HEIGHT, text("squad"), () -> now.squad().stream()
            .map(person -> new RowList.Row(Component.literal(person.name()), person.flag() ? text("is_ready") : Component.empty(), false, false)).toList(), row -> {
            }));
        addRenderableWidget(new RowList(x + PEOPLE, y + OTHERS_TOP, PEOPLE_WIDTH, BOTTOM - OTHERS_TOP, text("players"), () -> now.others().stream()
            .map(person -> new RowList.Row(Component.literal(person.name()), text(person.flag() ? "join" : person.invited() ? "invited" : "invite"), false,
                person.flag() || leader() && !person.invited())).toList(), row -> {
                    Person person = now.others().get(row);
                    send(new TerminalAction(person.flag() ? Kind.ACCEPT : Kind.INVITE, "", person.id()));
                }));
        ready = addRenderableWidget(new TextButton(x + INFO, y + BOTTOM - TextButton.HEIGHT, INFO_WIDTH, text("ready"),
            () -> send(TerminalAction.of(isReady() ? Kind.NOT_READY : Kind.READY))));
        int half = (INFO_WIDTH - 4) / 2;
        day = addRenderableWidget(new TextButton(x + INFO, y + TOP + 83, half, Component.empty(), () -> pick(pickedMap(), false)));
        night = addRenderableWidget(new TextButton(x + INFO + half + 4, y + TOP + 83, half, Component.empty(), () -> pick(pickedMap(), true)));
        insure = addRenderableWidget(new TextButton(x + 8, y + BOTTOM - 2 * TextButton.HEIGHT - 4, MAPS_WIDTH, Component.empty(), () -> send(TerminalAction.of(Kind.INSURE))));
        claim = addRenderableWidget(new TextButton(x + 8, y + BOTTOM - TextButton.HEIGHT, MAPS_WIDTH, Component.empty(), () -> send(TerminalAction.of(Kind.CLAIM))));
        scav = addRenderableWidget(new TextButton(x + 8, y + BOTTOM - 3 * TextButton.HEIGHT - 8, MAPS_WIDTH, text("scav"), () -> send(TerminalAction.of(Kind.SCAV))));
        leave = addRenderableWidget(new TextButton(x + INFO, y + BOTTOM - 2 * TextButton.HEIGHT - 4, INFO_WIDTH, text("leave"), () -> send(TerminalAction.of(Kind.LEAVE))));
    }

    @Override
    protected void updateWidgets() {
        MapInfo map = picked();
        ready.setMessage(text(isReady() ? "not_ready" : "ready"));
        ready.active = map != null && now.squad().size() <= map.squadSize();
        ready.visible = ready.active;
        for (TextButton button : List.of(day, night)) {
            boolean late = button == night;
            Component time = Component.literal(RaidClock.text(late ? (now.time() + 720) % 1440 : now.time()));
            button.setMessage(late == atNight() ? time.copy().withStyle(ChatFormatting.UNDERLINE) : time);
            button.visible = map != null;
            button.active = map != null && leader();
        }
        TerminalPayload.Cover cover = now.cover();
        insure.setMessage(text(cover.scrip() ? "insure_scrip" : "insure_emeralds", cover.cost()));
        insure.visible = cover.items() > 0;
        insure.active = insure.visible;
        claim.setMessage(text("claim", cover.ready()));
        claim.visible = cover.ready() > 0;
        claim.active = claim.visible;
        int wait = now.scavWait();
        scav.setMessage(wait > 0 ? text("scav_wait", String.format(java.util.Locale.ROOT, "%d:%02d", wait / 60, wait % 60)) : text("scav"));
        scav.visible = map != null && now.squad().size() == 1;
        scav.active = scav.visible && wait == 0;
        leave.visible = now.squad().size() > 1;
        leave.active = leave.visible;
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        int x = panelLeft();
        int y = panelTop();
        int muted = canvas.color(Color.TEXT_MUTED);
        canvas.text(text("maps"), x + 9, y + TOP - 11, muted);
        canvas.text(text("squad"), x + PEOPLE + 1, y + TOP - 11, muted);
        canvas.text(text("players"), x + PEOPLE + 1, y + OTHERS_TOP - 11, muted);
        MapInfo map = picked();
        if (map == null) {
            return;
        }
        canvas.text(RaidView.mapName(map.id()), x + INFO, y + TOP - 11, canvas.color(Color.ACCENT));
        List<Component[]> lines = List.of(
            line("time", text("minutes", map.minutes())),
            line("weather", Component.translatable("ot.weather." + map.weather())),
            line("max_players", Component.literal(Integer.toString(map.players()))),
            line("squad_size", Component.literal(Integer.toString(map.squadSize()))),
            line("pvp", text(map.pvp() ? "on" : "off")),
            line("running", Component.literal(Integer.toString(map.running()))),
            line("waiting", Component.literal(Integer.toString(map.waiting()))));
        for (int i = 0; i < lines.size(); i++) {
            int lineY = y + TOP + 3 + i * 11;
            canvas.text(lines.get(i)[0], x + INFO, lineY, muted);
            canvas.text(lines.get(i)[1], x + INFO + INFO_WIDTH - canvas.textWidth(lines.get(i)[1]), lineY, canvas.color(Color.TEXT));
        }
        if (now.countdown() >= 0 || now.countdown() == TerminalPayload.FULL) {
            Component text = now.countdown() == TerminalPayload.FULL ? text("full") : text("deploying", now.countdown());
            canvas.text(text, x + INFO + (INFO_WIDTH - canvas.textWidth(text)) / 2, y + BOTTOM - 3 * TextButton.HEIGHT - 12, canvas.color(Color.ACCENT));
        }
    }

    private static Component[] line(String key, Component value) {
        return new Component[] {text(key), value};
    }

    @Override
    public void removed() {
        super.removed();
        if (Minecraft.getInstance().getConnection() != null) {
            send(TerminalAction.of(Kind.CLOSE));
        }
    }
}
