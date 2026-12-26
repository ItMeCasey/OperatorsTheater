package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.raid.MapPayload;
import com.itmecasey.ot.raid.RaidPayload.State;
import net.minecraft.client.Minecraft;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.network.chat.Component;

/** The raid's map from above, with the player and the ways out. Where a map has floors, it shows the one the player is on. */
public final class MapScreen extends CoreScreen {
    private static final int MOST_WIDTH = 384;
    private static final int MOST_HEIGHT = 208;
    private static final int TOP = 20;
    private static final int EDGE = 8;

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

    @Override
    protected void drawBackground(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        super.drawBackground(canvas, mouseX, mouseY, partialTick);
        var player = Minecraft.getInstance().player;
        if (player == null) {
            return;
        }
        int left = panelLeft() + (panelWidth() - Math.round(map.width() * scale)) / 2;
        int top = panelTop() + TOP;
        var pose = canvas.raw().pose();
        pose.pushMatrix();
        pose.translate(left, top);
        pose.scale(scale, scale);
        canvas.texture(ModInfo.ID, "textures/gui/map/" + picture(player.getY()) + ".png", 0, 0, 0, 0, map.width(), map.length(), map.width(), map.length(), 0xFFFFFFFF);
        pose.popMatrix();
        for (MapPayload.Spot spot : map.spots()) {
            State state = RaidView.stateOf(spot.id());
            int x = left + Math.round(spot.x() * scale);
            int z = top + Math.round(spot.z() * scale);
            int color = RaidView.colorOf(state);
            canvas.fill(x - 3, z - 3, x + 3, z + 3, 0xFF101210);
            canvas.fill(x - 2, z - 2, x + 2, z + 2, color);
            Component name = RaidView.wayName(map.map(), spot.id());
            int wide = canvas.textWidth(name);
            int textX = Math.clamp(x - wide / 2, left, Math.max(left, left + Math.round(map.width() * scale) - wide));
            int textY = z > top + 14 ? z - 13 : z + 5;
            canvas.fill(textX - 2, textY - 1, textX + wide + 2, textY + 9, 0xA0101210);
            canvas.text(name, textX, textY, color);
        }
        int intel = RaidView.intelMarks();
        if (intel > 0) {
            Component badge = Component.translatable("gui.ot.map.intel", intel);
            int bw = canvas.textWidth(badge);
            int bx = left + Math.round(map.width() * scale) - bw - 6;
            int by = panelTop() + 6;
            canvas.fill(bx - 3, by - 1, bx + bw + 3, by + 9, 0xA0101210);
            canvas.text(badge, bx, by, 0xFFE8B45A);
        }
        double px = Math.clamp(player.getX() - map.cornerX(), 0, map.width());
        double pz = Math.clamp(player.getZ() - map.cornerZ(), 0, map.length());
        int x = left + (int) Math.round(px * scale);
        int z = top + (int) Math.round(pz * scale);
        canvas.fill(x - 3, z - 3, x + 3, z + 3, 0xFF101210);
        canvas.fill(x - 2, z - 2, x + 2, z + 2, 0xFFFFFFFF);
        // which way they look
        double yaw = Math.toRadians(player.getYRot());
        for (int step = 3; step <= 8; step++) {
            int dx = x + (int) Math.round(-Math.sin(yaw) * step);
            int dz = z + (int) Math.round(Math.cos(yaw) * step);
            canvas.fill(dx - 1, dz - 1, dx + 1, dz + 1, 0xFFFFFFFF);
        }
    }
}
