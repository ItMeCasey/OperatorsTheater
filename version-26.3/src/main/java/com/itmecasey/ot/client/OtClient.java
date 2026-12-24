package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.BarelyCoreClient;
import com.itmecasey.ot.Ids;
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
        // core-bypass: the key that BarelyCoreClient.keyMapping takes
        BarelyCoreClient.keyMapping(new KeyMapping("key.ot.raid", InputConstants.KEY_O, KEYS), RaidView::press);
        BarelyCoreClient.tick(RaidView::tick);
        BarelyCoreClient.clientLeave(RaidView::clear);
        BarelyCoreClient.hudLayer(Ids.id("raid"), RaidView::draw);
    }
}
