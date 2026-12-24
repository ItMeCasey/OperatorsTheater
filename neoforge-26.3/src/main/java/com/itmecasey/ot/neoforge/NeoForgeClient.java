package com.itmecasey.ot.neoforge;

import com.itmecasey.ot.client.OtClient;
import net.neoforged.bus.api.IEventBus; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent; // core-bypass: Core registers keys but not their category

final class NeoForgeClient {
    private NeoForgeClient() {
    }

    static void init(IEventBus bus) {
        OtClient.init();
        // core-bypass: Core registers keys but not their category
        bus.addListener(RegisterKeyMappingsEvent.class, event -> event.registerCategory(OtClient.KEYS));
    }
}
