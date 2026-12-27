package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.raid.MapPayload;
import com.itmecasey.ot.raid.RaidPayload.State;
import com.mojang.blaze3d.platform.NativeImage;
import java.io.IOException;
import java.io.InputStream;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

/** The raid's map from above, showing only the ways out in a tactical overlay. Where a map has floors, it shows the one the player is on. */
public final class MapScreen extends CoreScreen {
    private static final int MOST_WIDTH = 384;
    private static final int MOST_HEIGHT = 208;
    private static final int TOP = 20;
    private static final int EDGE = 8;
    private static final int TACTICAL_TINT = 0xFFD4CBB8;
    private static final int GRID_COLOR = 0x1E101210;
    private static final int FRAME_COLOR = 0xFF5A5240;
    private static final int CORNER_COLOR = 0xFFE8B45A;
    private static final Map<Identifier, int[]> IMAGE_SIZES = new ConcurrentHashMap<>();

    private final MapPayload map;
    private final float scale;

    private MapScreen(MapPayload map, float scale) {
        super(RaidView.mapName(map.map()), Math.max(120, Math.round(map.width() * scale)) + 2 * EDGE, Math.round(map.length() * scale) + TOP + EDGE);
        this.map = map;
        this.scale = scale;
    }

    static void open(Minecraft minecraft, MapPayload map) {
        if (minecraft.gui.screen() == null) {
            minecraft.gui.setScreen(new MapScreen(map, Math.min((float) MOST_WIDTH / map.width(), (float) MOST_HEIGHT / map.length())));
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public boolean keyPressed(KeyEvent event) {
        if (OtClient.MAP.matches(event)) {
            onClose();
            return true;
        }
        return super.keyPressed(event);
    }

    /** Metro has its streets, its halls and its tunnels, one below the other. */
    private String picture(double y) {
        String path = map.map().substring(map.map().indexOf(':') + 1);
        if (path.equals("metro")) {
            path = y < 48 ? "metro_tracks" : y < 62 ? "metro_hall" : "metro";
        }
        return path;
    }

    private int[] imageSize(String path) {
        Identifier id = Identifier.fromNamespaceAndPath(ModInfo.ID, "textures/gui/map/" + path + ".png");
        return IMAGE_SIZES.computeIfAbsent(id, key -> {
            var res = Minecraft.getInstance().getResourceManager().getResource(key);
            if (res.isPresent()) {
                try (InputStream in = res.get().open(); NativeImage image = NativeImage.read(in)) {
                    return new int[] { image.getWidth(), image.getHeight() };
                } catch (IOException ignored) {
                }
            }
            return new int[] { map.width(), map.length() };
        });
    }

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        var player = Minecraft.getInstance().player;
        if (player == null) {
            return;
        }
        int drawW = Math.round(map.width() * scale);
        int drawH = Math.round(map.length() * scale);
        int left = panelLeft() + (panelWidth() - drawW) / 2;
        int top = panelTop() + TOP;
        String texPath = picture(player.getY());
        int[] texSize = imageSize(texPath);
        int texW = Math.max(1, texSize[0]);
        int texH = Math.max(1, texSize[1]);
        // Preserve the satellite image's native aspect ratio so non-matching PNG dimensions are never squished or stretched.
        float imgScale = Math.min((float) drawW / texW, (float) drawH / texH);
        int imgW = Math.round(texW * imgScale);
        int imgH = Math.round(texH * imgScale);
        int imgLeft = left + (drawW - imgW) / 2;
        int imgTop = top + (drawH - imgH) / 2;
        if (imgW != drawW || imgH != drawH) {
            canvas.fill(left, top, left + drawW, top + drawH, 0xFF101210);
        }
        var pose = canvas.raw().pose();
        pose.pushMatrix();
        pose.translate(imgLeft, imgTop);
        pose.scale(imgScale, imgScale);
        canvas.texture(ModInfo.ID, "textures/gui/map/" + texPath + ".png", 0, 0, 0, 0, texW, texH, texW, texH, TACTICAL_TINT);
        pose.popMatrix();
        // Subtle desaturated tactical wash and map grid so it reads as a carried paper/briefing map
        canvas.fill(left, top, left + drawW, top + drawH, 0x1A181510);
        int gridStep = 32;
        for (int gx = left + gridStep; gx < left + drawW; gx += gridStep) {
            canvas.fill(gx, top, gx + 1, top + drawH, GRID_COLOR);
        }
        for (int gy = top + gridStep; gy < top + drawH; gy += gridStep) {
            canvas.fill(left, gy, left + drawW, gy + 1, GRID_COLOR);
        }
        canvas.outline(left - 1, top - 1, drawW + 2, drawH + 2, FRAME_COLOR);
        int tick = 7;
        // Amber corner ticks matching the terminal theme
        canvas.fill(left - 2, top - 2, left - 2 + tick, top - 1, CORNER_COLOR);
        canvas.fill(left - 2, top - 2, left - 1, top - 2 + tick, CORNER_COLOR);
        canvas.fill(left + drawW + 2 - tick, top - 2, left + drawW + 2, top - 1, CORNER_COLOR);
        canvas.fill(left + drawW + 1, top - 2, left + drawW + 2, top - 2 + tick, CORNER_COLOR);
        canvas.fill(left - 2, top + drawH + 1, left - 2 + tick, top + drawH + 2, CORNER_COLOR);
        canvas.fill(left - 2, top + drawH + 2 - tick, left - 1, top + drawH + 2, CORNER_COLOR);
        canvas.fill(left + drawW + 2 - tick, top + drawH + 1, left + drawW + 2, top + drawH + 2, CORNER_COLOR);
        canvas.fill(left + drawW + 1, top + drawH + 2 - tick, left + drawW + 2, top + drawH + 2, CORNER_COLOR);
        for (MapPayload.Spot spot : map.spots()) {
            State state = RaidView.stateOf(spot.id());
            int x = left + Math.round(spot.x() * scale);
            int z = top + Math.round(spot.z() * scale);
            int color = RaidView.colorOf(state);
            canvas.fill(x - 3, z - 3, x + 3, z + 3, 0xFF101210);
            canvas.fill(x - 2, z - 2, x + 2, z + 2, color);
            Component name = RaidView.wayName(map.map(), spot.id());
            int wide = canvas.textWidth(name);
            int textX = Math.clamp(x - wide / 2, left, Math.max(left, left + drawW - wide));
            int textY = z > top + 14 ? z - 13 : z + 5;
            canvas.fill(textX - 2, textY - 1, textX + wide + 2, textY + 9, 0xA0101210);
            canvas.text(name, textX, textY, color);
        }
        int intel = RaidView.intelMarks();
        if (intel > 0) {
            Component badge = Component.translatable("gui.ot.map.intel", intel);
            int bw = canvas.textWidth(badge);
            int bx = left + drawW - bw - 6;
            int by = panelTop() + 6;
            canvas.fill(bx - 3, by - 1, bx + bw + 3, by + 9, 0xA0101210);
            canvas.text(badge, bx, by, CORNER_COLOR);
        }
    }
}
