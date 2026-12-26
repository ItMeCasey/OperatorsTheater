package com.itmecasey.ot.client;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import com.mojang.logging.LogUtils;
import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.function.Function;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.worldselection.WorldOpenFlows;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPreset;
import net.minecraft.world.level.storage.LevelStorageSource;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Shared helpers for the Escape from Varga custom main menu and sub-screen backdrops.
 * Automatically activates only when {@code varga:textures/gui/menu.png} is present in resources.
 */
public final class VargaMenu {
    private static final Logger LOG = LogUtils.getLogger();

    public static final Identifier BACKDROP = Identifier.fromNamespaceAndPath("varga", "textures/gui/menu.png");
    public static final Identifier WORDMARK = Identifier.fromNamespaceAndPath("varga", "textures/gui/wordmark.png");
    public static final float WORDMARK_ASPECT = 1024.0F / 577.0F;
    public static final Identifier BTN_NORMAL = Identifier.fromNamespaceAndPath("varga", "widget/button");
    public static final Identifier BTN_HOVER = Identifier.fromNamespaceAndPath("varga", "widget/button_hovered");
    public static final Identifier BTN_SELECTED = Identifier.fromNamespaceAndPath("varga", "widget/button_selected");
    private static final Identifier BTN_NORMAL_FILE = Identifier.fromNamespaceAndPath("varga", "textures/gui/sprites/widget/button.png");

    public static final int AMBER = 0xFFE8B45A;
    public static final String RAID_FOLDER = "escape_from_varga";
    public static final String RAID_WORLD_NAME = "Escape from Varga";
    public static final String RAID_MARKER = RaidWorld.MARKER_FILE;
    private static final float BACKDROP_ASPECT = 16.0F / 9.0F;

    private static final ResourceKey<WorldPreset> RAID_PRESET = ResourceKey.create(Registries.WORLD_PRESET, Ids.id("raid"));

    /** Registered by the loader module (e.g. NeoForge's {@code ModListScreen::create}). */
    public static @Nullable Function<Screen, Screen> modListOpener;

    private VargaMenu() {
    }

    /** Returns {@code true} when the Escape from Varga menu wallpaper asset is available. */
    public static boolean active() {
        Minecraft mc = Minecraft.getInstance();
        return mc.getResourceManager().getResource(BACKDROP).isPresent();
    }

    /** Returns {@code true} when custom nine-slice Varga button sprites are present. */
    public static boolean hasButtonSprites() {
        Minecraft mc = Minecraft.getInstance();
        return mc.getResourceManager().getResource(BTN_NORMAL_FILE).isPresent();
    }

    /** Returns {@code true} when the Escape from Varga wordmark logo is present. */
    public static boolean hasWordmark() {
        Minecraft mc = Minecraft.getInstance();
        return mc.getResourceManager().getResource(WORDMARK).isPresent();
    }

    /** Draws the metallic riveted Escape from Varga wordmark preserving its 1024:577 aspect ratio. */
    public static void drawWordmark(GuiGraphicsExtractor graphics, int x, int y, int width, int height) {
        graphics.blit(WORDMARK, x, y, x + width, y + height, 0.0F, 1.0F, 0.0F, 1.0F);
    }

    /** Draws the full-bleed cover-fitted Varga menu wallpaper with an optional dark scrim. */
    public static void drawBackdrop(GuiGraphicsExtractor graphics, int width, int height, int dimAlpha) {
        if (width <= 0 || height <= 0) {
            return;
        }
        float screenAspect = (float) width / (float) height;
        float u0 = 0.0F;
        float v0 = 0.0F;
        float u1 = 1.0F;
        float v1 = 1.0F;
        if (screenAspect > BACKDROP_ASPECT) {
            float crop = BACKDROP_ASPECT / screenAspect;
            v0 = (1.0F - crop) * 0.5F;
            v1 = v0 + crop;
        } else if (screenAspect < BACKDROP_ASPECT) {
            float crop = screenAspect / BACKDROP_ASPECT;
            u0 = (1.0F - crop) * 0.5F;
            u1 = u0 + crop;
        }
        graphics.blit(BACKDROP, 0, 0, width, height, u0, u1, v0, v1);
        if (dimAlpha > 0) {
            graphics.fill(0, 0, width, height, (Math.clamp(dimAlpha, 0, 255) << 24));
        }
    }

    /** Opens the mod list screen for the active loader, if registered. */
    public static void openMods(Minecraft mc, Screen parent) {
        if (modListOpener != null) {
            Screen screen = modListOpener.apply(parent);
            if (screen != null) {
                mc.gui.setScreen(screen);
            }
        }
    }

    /**
     * Loads the existing Raid world directly if present, or auto-creates a new {@code ot:raid}
     * world ({@value #RAID_FOLDER}) and launches straight into the Safehouse with no creation screens.
     */
    public static void openOrCreateRaid(Minecraft mc, Screen parent) {
        LevelStorageSource source = mc.getLevelSource();
        String existing = findExistingRaidFolder(source);
        WorldOpenFlows flows = mc.createWorldOpenFlows();
        if (existing != null) {
            flows.openWorld(existing, () -> mc.gui.setScreen(parent));
            return;
        }

        LevelSettings settings = new LevelSettings(
            RAID_WORLD_NAME,
            GameType.ADVENTURE,
            new LevelSettings.DifficultySettings(Difficulty.NORMAL, false, false),
            false,
            WorldDataConfiguration.DEFAULT
        );
        WorldOptions options = WorldOptions.defaultWithRandomSeed();
        flows.createFreshLevel(RAID_FOLDER, settings, options, registries -> {
            var preset = registries.lookupOrThrow(Registries.WORLD_PRESET).getOrThrow(RAID_PRESET);
            return preset.value().createWorldDimensions();
        }, parent);
    }

    private static @Nullable String findExistingRaidFolder(LevelStorageSource source) {
        if (source.levelExists(RAID_FOLDER)) {
            return RAID_FOLDER;
        }
        Path savesDir = source.getBaseDir();
        if (!Files.isDirectory(savesDir)) {
            return null;
        }
        try (DirectoryStream<Path> stream = Files.newDirectoryStream(savesDir)) {
            for (Path entry : stream) {
                if (Files.isDirectory(entry)
                    && Files.isRegularFile(entry.resolve("level.dat"))
                    && Files.isRegularFile(entry.resolve(RAID_MARKER))) {
                    return entry.getFileName().toString();
                }
            }
        } catch (IOException e) {
            LOG.warn("Could not scan saves directory for Raid world: {}", e.toString());
        }
        return null;
    }
}
