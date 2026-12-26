package com.itmecasey.ot.neoforge;

import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.client.AfterScreen;
import com.itmecasey.ot.client.MenuCharacter;
import com.itmecasey.ot.client.OtClient;
import com.itmecasey.ot.client.RaidInteract;
import com.itmecasey.ot.client.RaidMenu;
import com.itmecasey.ot.client.VargaMenu;
import com.itmecasey.ot.client.VargaTitleScreen;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.client.gui.screens.GenericMessageScreen;
import net.minecraft.client.gui.screens.LevelLoadingScreen;
import net.minecraft.client.gui.screens.PauseScreen;
import net.minecraft.client.gui.screens.ProgressScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.neoforged.neoforge.client.event.InputEvent; // core-bypass: Core cannot intercept the mouse wheel for the raid interact menu
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent; // core-bypass: Core cannot hide vanilla HUD layers
import net.neoforged.neoforge.client.event.ScreenEvent; // core-bypass: Core has nothing that replaces the game's own screens
import net.neoforged.neoforge.client.gui.VanillaGuiLayers; // core-bypass: Core cannot hide vanilla HUD layers
import net.neoforged.neoforge.client.gui.modlist.ModListScreen; // core-bypass: Core has no helper to open NeoForge's ModListScreen
import com.itmecasey.ot.client.RaidView;
import com.itmecasey.ot.client.WatchView;
import com.itmecasey.ot.client.SkyView;
import net.minecraft.world.entity.EntityTypes;
import net.neoforged.bus.api.IEventBus; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.ExtractBlockOutlineRenderStateEvent; // core-bypass: Core has nothing for the block outline
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent; // core-bypass: Core registers keys but not their category
import net.neoforged.neoforge.client.event.RenderNameTagEvent; // core-bypass: Core has nothing for name tags
import net.neoforged.neoforge.client.event.ViewportEvent; // core-bypass: Core has nothing for fog
import net.neoforged.neoforge.common.NeoForge; // core-bypass: Core has nothing for the block outline

final class NeoForgeClient {
    private NeoForgeClient() {
    }

    static void init(IEventBus bus) {
        OtClient.init();
        VargaMenu.modListOpener = ModListScreen::create;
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
        // Escape offers only to go back or to give the raid up; death skips vanilla DeathScreen straight to AfterScreen or WatchView;
        // TitleScreen swaps to VargaTitleScreen when the Escape from Varga wallpaper resource is present.
        // core-bypass: Core has nothing that replaces the game's own screens
        NeoForge.EVENT_BUS.addListener(ScreenEvent.Opening.class, event -> {
            if (event.getNewScreen() instanceof TitleScreen && VargaMenu.active()) {
                event.setNewScreen(new VargaTitleScreen());
            } else if (RaidView.inRaid() && event.getNewScreen() instanceof PauseScreen) {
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
        // Replace vanilla panorama/menu background on all main-menu sub-screens when Escape from Varga assets are present
        // core-bypass: Core has no event for replacing sub-screen backgrounds
        NeoForge.EVENT_BUS.addListener(ScreenEvent.Render.Background.class, event -> {
            var screen = event.getScreen();
            if (Minecraft.getInstance().level == null
                && VargaMenu.active()
                && !(screen instanceof VargaTitleScreen)) {
                VargaMenu.drawBackdrop(event.getGuiGraphics(), screen.width, screen.height, 0x99);
                if (VargaMenu.hasWordmark()
                    && (screen instanceof LevelLoadingScreen
                        || screen instanceof GenericMessageScreen
                        || screen instanceof ProgressScreen)) {
                    int w = Math.min(260, Math.max(140, Math.round(screen.width * 0.48F)));
                    int h = Math.round(w / VargaMenu.WORDMARK_ASPECT);
                    int x = (screen.width - w) / 2;
                    int y = Math.max(16, (screen.height - h) / 2 - 42);
                    VargaMenu.drawWordmark(event.getGuiGraphics(), x, y, w, h);
                }
            }
        });
        // Refresh the saved Raid menu character preview when closing the gear screen
        // core-bypass: Core has no screen-closing event
        NeoForge.EVENT_BUS.addListener(ScreenEvent.Closing.class, event -> {
            if (RaidWorld.current() && event.getScreen().getClass().getSimpleName().contains("GearScreen")) {
                MenuCharacter.saveNow();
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
    }
}
