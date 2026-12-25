package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.BarelyCoreClient;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.enemy.BlackGuard;
import com.itmecasey.ot.enemy.Crow;
import com.itmecasey.ot.enemy.Stray;
import com.itmecasey.ot.enemy.Warden;
import com.itmecasey.ot.raid.MapPayload;
import com.itmecasey.ot.raid.Raids;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;

/** The client half of {@link com.itmecasey.ot.OperatorsTheater}. */
public final class OtClient {
    // core-bypass: the category of the keys that BarelyCoreClient.keyMapping takes; each loader registers it
    public static final KeyMapping.Category KEYS = new KeyMapping.Category(Ids.id("main"));

    // core-bypass: the key that BarelyCoreClient.keyMapping takes
    static final KeyMapping MAP = new KeyMapping("key.ot.map", InputConstants.KEY_M, KEYS);
    private static MapPayload map;

    private OtClient() {
    }

    public static void init() {
        Raids.onTerminal = TerminalScreen::show;
        Raids.onRaid = payload -> {
            RaidView.update(payload);
            if (payload.ticksLeft() < 0) {
                map = null;
            }
        };
        Raids.onMap = payload -> map = payload;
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
        BarelyCoreClient.entityRenderer(() -> OtContent.STRAY, context -> new FighterRenderer<>(context, "stray", Stray.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.WARDEN, context -> new FighterRenderer<>(context, "warden", Warden.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.CROW, context -> new FighterRenderer<>(context, "crow", Crow.LOOKS));
        BarelyCoreClient.entityRenderer(() -> OtContent.BLACK_GUARD, context -> new FighterRenderer<>(context, "black_guard", BlackGuard.LOOKS));
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.raid", InputConstants.KEY_O, KEYS), RaidView::press);
        BarelyCoreClient.tick(RaidView::tick);
        BarelyCoreClient.clientLeave(RaidView::clear);
        BarelyCoreClient.hudLayer(Ids.id("raid"), RaidView::draw);
    }
}
