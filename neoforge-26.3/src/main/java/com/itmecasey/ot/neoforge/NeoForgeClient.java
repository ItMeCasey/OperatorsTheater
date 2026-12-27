package com.itmecasey.ot.neoforge;

import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.client.AfterScreen;
import com.itmecasey.ot.client.HorizonLandmarks;
import com.itmecasey.ot.client.OtClient;
import com.itmecasey.ot.client.RaidInteract;
import com.itmecasey.ot.client.RaidMenu;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.client.gui.screens.PauseScreen;
import net.minecraft.client.gui.screens.advancements.AdvancementsScreen;
import net.neoforged.neoforge.client.event.InputEvent; // core-bypass: Core cannot intercept the mouse wheel for the raid interact menu
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent; // core-bypass: Core cannot hide vanilla HUD layers
import net.neoforged.neoforge.client.event.ScreenEvent; // core-bypass: Core has nothing that replaces the game's own screens
import net.neoforged.neoforge.client.gui.VanillaGuiLayers; // core-bypass: Core cannot hide vanilla HUD layers
import com.itmecasey.ot.client.RaidView;
import com.itmecasey.ot.client.WatchView;
import com.itmecasey.ot.client.SkyView;
import net.minecraft.world.entity.EntityTypes;
import net.neoforged.bus.api.IEventBus; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.ExtractBlockOutlineRenderStateEvent; // core-bypass: Core has nothing for the block outline
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.RenderNameTagEvent; // core-bypass: Core has nothing for name tags
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent; // core-bypass: Core has nothing for custom horizon geometry
import net.neoforged.neoforge.client.event.ViewportEvent; // core-bypass: Core has nothing for fog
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
        // the raid's fog, out of doors
        // core-bypass: Core has nothing for fog
        NeoForge.EVENT_BUS.addListener(ViewportEvent.RenderFog.class, event -> {
            float sees = SkyView.fog();
            if (sees > 0 && sees < event.getFarPlaneDistance()) {
                event.setFarPlaneDistance(sees);
                event.setNearPlaneDistance(Math.min(event.getNearPlaneDistance(), sees * .15F));
            }
        });
        // Escape offers the raid menu inside raids and the Safehouse; death skips vanilla DeathScreen straight to AfterScreen or WatchView
        // core-bypass: Core has nothing that replaces the game's own screens
        NeoForge.EVENT_BUS.addListener(ScreenEvent.Opening.class, event -> {
            if (RaidWorld.current() && event.getNewScreen() instanceof AdvancementsScreen) {
                event.setCanceled(true);
            } else if ((RaidView.inRaid() || RaidWorld.current()) && event.getNewScreen() instanceof PauseScreen) {
                event.setNewScreen(new RaidMenu());
            } else if (event.getNewScreen() instanceof DeathScreen
                && (RaidView.inRaid() || WatchView.watching() || RaidWorld.current() || AfterScreen.hasPending())) {
                AfterScreen after = AfterScreen.openPending();
                if (after != null) {
                    event.setNewScreen(after);
                } else {
                    event.setCanceled(true);
                }
                var player = Minecraft.getInstance().player;
                if (player != null && !player.isAlive()) {
                    player.respawn();
                }
            }
        });
        // in a raid nobody shows their name: the squad is marked by the mod and everybody else is a stranger
        // core-bypass: Core has nothing for name tags
        NeoForge.EVENT_BUS.addListener(RenderNameTagEvent.DoRender.class, event -> {
            var type = event.getEntityRenderState().entityType;
            if ((RaidView.inRaid() || WatchView.watching()) && (type == EntityTypes.PLAYER || type == EntityTypes.MANNEQUIN)) {
                event.setCanceled(true);
            }
        });
        // hide vanilla HUD chrome inside Raid worlds only (replaced by RaidHotbar + contextual RaidInteract/TaskRadar)
        // core-bypass: Core cannot hide vanilla HUD layers
        NeoForge.EVENT_BUS.addListener(RenderGuiLayerEvent.Pre.class, event -> {
            if (!RaidWorld.current()) {
                return;
            }
            var layer = event.getName();
            if (layer.equals(VanillaGuiLayers.PLAYER_HEALTH)
                || layer.equals(VanillaGuiLayers.FOOD_LEVEL)
                || layer.equals(VanillaGuiLayers.ARMOR_LEVEL)
                || layer.equals(VanillaGuiLayers.CONTEXTUAL_INFO_BAR_BACKGROUND)
                || layer.equals(VanillaGuiLayers.CONTEXTUAL_INFO_BAR)
                || layer.equals(VanillaGuiLayers.EXPERIENCE_LEVEL)
                || layer.equals(VanillaGuiLayers.HOTBAR)
                || layer.equals(VanillaGuiLayers.CROSSHAIR)) {
                event.setCanceled(true);
            }
        });
        // scroll wheel cycles contextual interaction menu options without swapping the hotbar slot
        // core-bypass: Core cannot intercept the mouse wheel for the raid interact menu
        NeoForge.EVENT_BUS.addListener(InputEvent.MouseScrollingEvent.class, event -> {
            if (RaidWorld.current() && RaidInteract.onScroll(event.getScrollDeltaY())) {
                event.setCanceled(true);
            }
        });
        // distant horizon landmark silhouettes visible from every raid map
        // core-bypass: Core has nothing for custom horizon geometry
        NeoForge.EVENT_BUS.addListener(SubmitCustomGeometryEvent.class, event ->
            HorizonLandmarks.submit(event.getPoseStack(), event.getSubmitNodeCollector()));
    }
}
