package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.BarelyCoreClient;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.enemy.BlackGuard;
import com.itmecasey.ot.enemy.Hunter;
import com.itmecasey.ot.enemy.Operator;
import com.itmecasey.ot.enemy.Boss;
import com.itmecasey.ot.enemy.Crow;
import com.itmecasey.ot.enemy.Foreman;
import com.itmecasey.ot.enemy.ForemanGuard;
import com.itmecasey.ot.enemy.Stray;
import com.itmecasey.ot.enemy.Warden;
import com.itmecasey.ot.raid.FactionDesk;
import com.itmecasey.ot.raid.MapPayload;
import com.itmecasey.ot.raid.Raids;
import com.itmecasey.ot.safehouse.Desk;
import com.itmecasey.ot.safehouse.StashMenu;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;

/** The client half of {@link com.itmecasey.ot.OperatorsTheater}. */
public final class OtClient {
    // core-bypass: the category of the keys that BarelyCoreClient.keyMapping takes; each loader registers it
    public static final KeyMapping.Category KEYS = new KeyMapping.Category(Ids.id("main"));

    // core-bypass: the key that BarelyCoreClient.keyMapping takes
    static final KeyMapping MAP = new KeyMapping("key.ot.map", InputConstants.KEY_M, KEYS);
    private static MapPayload map;

    static MapPayload currentMap() {
        return map;
    }

    private OtClient() {
    }

    public static void init() {
        ProgressTabs.init();
        InsuranceMenu.init();
        BarelyCoreClient.configScreen(ModInfo.ID);
        Raids.onTerminal = TerminalScreen::show;
        Desk.onScreen = DeskScreen::show;
        BarelyCoreClient.screen(StashMenu.MENU, StashScreen::new);
        Raids.onRaid = payload -> {
            RaidView.update(payload);
            if (payload.ticksLeft() < 0) {
                SquadView.clear();
                DeployFadeView.clear();
                map = null;
            }
        };
        Raids.onSync = DeployFadeView::onSync;
        Raids.onSquad = SquadView::update;
        Raids.onSky = SkyView::update;
        BarelyCoreClient.tick(SkyView::tick);
        BarelyCoreClient.clientLeave(SkyView::clear);
        BarelyCoreClient.tick(SafehouseMusic::tick);
        BarelyCoreClient.clientLeave(SafehouseMusic::clear);
        BarelyCoreClient.tick(MapAmbience::tick);
        BarelyCoreClient.clientLeave(MapAmbience::clear);
        BarelyCoreClient.tick(TurnSounds::tick);
        BarelyCoreClient.clientLeave(TurnSounds::clear);
        Raids.onWatch = WatchView::update;
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.watch_next", InputConstants.KEY_RIGHT, KEYS), minecraft -> WatchView.press(1));
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.watch_previous", InputConstants.KEY_LEFT, KEYS), minecraft -> WatchView.press(-1));
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.watch_stop", InputConstants.KEY_BACKSPACE, KEYS), minecraft -> WatchView.press(0));
        BarelyCoreClient.tick(WatchView::tick);
        BarelyCoreClient.clientLeave(WatchView::clear);
        BarelyCoreClient.hudLayer(Ids.id("watch"), WatchView::draw);
        Raids.onMap = payload -> {
            map = payload;
            net.minecraft.client.Minecraft mc = net.minecraft.client.Minecraft.getInstance();
            if (mc.gui.screen() instanceof DeployScreen) {
                mc.gui.setScreen(null);
            }
            DeployFadeView.onMap();
        };
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(MAP, minecraft -> {
            if (map != null) {
                MapScreen.open(minecraft, map);
            }
        });
        BarelyCoreClient.clientLeave(() -> map = null);
        Raids.onAfter = AfterScreen::show;
        Raids.onMarkers = payload -> MarkerScreen.show(payload.mode());
        BarelyCoreClient.tick(AfterScreen::tick);
        BarelyCoreClient.clientLeave(AfterScreen::clear);
        ArmoryLights.init();
        RaidInteract.registerArmoryUsable();
        BarelyCoreClient.clientLeave(RaidWorld::left);
        FactionDesk.onScreen = FactionScreen::show;
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.faction", InputConstants.KEY_K, KEYS), FactionScreen::press);
        BarelyCoreClient.tick(FactionScreen::tick);
        BarelyCoreClient.clientLeave(FactionScreen::clear);
        BarelyCoreClient.entityRenderer(() -> OtContent.STRAY, context -> new FighterRenderer<>(context, "stray", Stray.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.WARDEN, context -> new FighterRenderer<>(context, "warden", Warden.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.CROW, context -> new FighterRenderer<>(context, "crow", Crow.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.OPERATOR, context -> new FighterRenderer<>(context, "operator", Operator.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.BLACK_GUARD, context -> new FighterRenderer<>(context, "black_guard", BlackGuard.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.HUNTER, context -> new FighterRenderer<>(context, "hunter", Hunter.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.FOREMAN, context -> new FighterRenderer<>(context, "foreman", Foreman.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.FOREMAN_GUARD, context -> new FighterRenderer<>(context, "foreman_guard", ForemanGuard.LOOKS));
        for (Boss.Kind kind : Boss.Kind.values()) {
            BarelyCoreClient.entityRenderer(() -> OtContent.boss(kind.ordinal()), context -> new FighterRenderer<>(context, kind.id, kind.looks));
        }
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.raid", InputConstants.KEY_O, KEYS), RaidView::press);
        BarelyCoreClient.tick(RaidView::tick);
        BarelyCoreClient.clientLeave(RaidView::clear);
        BarelyCoreClient.hudLayer(Ids.id("raid"), RaidView::draw);
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.interact", InputConstants.KEY_F, KEYS), RaidInteract::press);
        BarelyCoreClient.tick(RaidInteract::tick);
        BarelyCoreClient.clientLeave(RaidInteract::clear);
        BarelyCoreClient.hudLayer(Ids.id("interact"), RaidInteract::draw);
        BarelyCoreClient.hudLayer(Ids.id("hotbar"), RaidHotbar::draw);
        BarelyCoreClient.hudLayer(Ids.id("stance"), RaidStanceHud::draw);
        BarelyCoreClient.tick(TaskRadar::tick);
        BarelyCoreClient.clientLeave(TaskRadar::clear);
        BarelyCoreClient.hudLayer(Ids.id("radar"), TaskRadar::draw);
        BarelyCoreClient.clientLeave(SquadView::clear);
        BarelyCoreClient.hudLayer(Ids.id("squad"), SquadView::draw);
        BarelyCoreClient.tick(DeployFadeView::tick);
        BarelyCoreClient.clientLeave(DeployFadeView::clear);
        BarelyCoreClient.hudLayer(Ids.id("deploy_fade"), DeployFadeView::draw);
    }
}
