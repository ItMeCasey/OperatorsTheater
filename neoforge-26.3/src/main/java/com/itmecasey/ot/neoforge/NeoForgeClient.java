package com.itmecasey.ot.neoforge;

import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.client.OtClient;
import com.itmecasey.ot.client.RaidView;
import net.minecraft.world.entity.EntityTypes;
import net.neoforged.bus.api.IEventBus; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.ExtractBlockOutlineRenderStateEvent; // core-bypass: Core has nothing for the block outline
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.RenderNameTagEvent; // core-bypass: Core has nothing for name tags
import net.neoforged.neoforge.common.NeoForge; // core-bypass: Core has nothing for the block outline

final class NeoForgeClient {
    private NeoForgeClient() {
    }

    static void init(IEventBus bus) {
        OtClient.init();
        // core-bypass: Core registers keys but not their category
        bus.addListener(RegisterKeyMappingsEvent.class, event -> event.registerCategory(OtClient.KEYS));
        // no black outline around what is looked at, anywhere in a Raid world
        // core-bypass: Core has nothing for the block outline
        NeoForge.EVENT_BUS.addListener(ExtractBlockOutlineRenderStateEvent.class, event -> {
            if (RaidWorld.current()) {
                event.setCanceled(true);
            }
        });
        // in a raid nobody shows their name: the squad is marked by the mod and everybody else is a stranger
        // core-bypass: Core has nothing for name tags
        NeoForge.EVENT_BUS.addListener(RenderNameTagEvent.DoRender.class, event -> {
            var type = event.getEntityRenderState().entityType;
            if (RaidView.inRaid() && (type == EntityTypes.PLAYER || type == EntityTypes.MANNEQUIN)) {
                event.setCanceled(true);
            }
        });
    }
}
