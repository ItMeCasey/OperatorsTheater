package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.BarelyCoreClient;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.enemy.BlackGuard;
import com.itmecasey.ot.enemy.Crow;
import com.itmecasey.ot.enemy.Stray;
import com.itmecasey.ot.enemy.Warden;
import com.itmecasey.ot.raid.Raids;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;

/** The client half of {@link com.itmecasey.ot.OperatorsTheater}. */
public final class OtClient {
    // core-bypass: the category of the keys that BarelyCoreClient.keyMapping takes; each loader registers it
    public static final KeyMapping.Category KEYS = new KeyMapping.Category(Ids.id("main"));

    private OtClient() {
    }

    public static void init() {
        Raids.onTerminal = TerminalScreen::show;
        Raids.onRaid = RaidView::update;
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
