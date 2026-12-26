package com.itmecasey.ot.client;

import com.itmecasey.ot.raid.Landmarks;
import com.itmecasey.ot.raid.Landmarks.LandmarkView;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import org.joml.Matrix4f;

/**
 * Renders lightweight, fog-tinted distant 3D silhouette landmarks on the horizon of raid maps,
 * positioned at the exact compass bearings of the other 6 Varga region maps from {@link Landmarks}.
 * Never renders in Safehouse or Survival.
 */
public final class HorizonLandmarks {
    private static final float RING_RADIUS = 175.0F;
    private static final float BASE_Y = -12.0F;

    private HorizonLandmarks() {
    }

    public static void submit(PoseStack poseStack, SubmitNodeCollector collector) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.level == null || minecraft.player == null || !(RaidView.inRaid() || WatchView.watching())) {
            return;
        }
        String mapId = activeMap(minecraft);
        List<LandmarkView> views = Landmarks.visibleFrom(mapId);
        if (views.isEmpty()) {
            return;
        }

        // Time-of-day factor for subtle dusk/night beacon glints and atmospheric silhouette tint
        long dayTime = minecraft.level.getOverworldClockTime() % 24000L;
        boolean night = dayTime >= 12500L && dayTime <= 23500L;
        float pulse = 0.65F + 0.35F * (float) Math.sin((System.currentTimeMillis() % 4000L) * (Math.PI * 2.0 / 4000.0));

        // Hazy horizon-blended silhouette RGB
        int bodyR = night ? 28 : 96;
        int bodyG = night ? 32 : 94;
        int bodyB = night ? 40 : 96;
        int bodyA = night ? 185 : 145;

        int accentR = night ? 38 : 114;
        int accentG = night ? 44 : 110;
        int accentB = night ? 54 : 112;

        collector.submitCustomGeometry(poseStack, RenderTypes.debugQuads(), (pose, buffer) -> {
            Matrix4f base = new Matrix4f(pose.pose());
            for (LandmarkView view : views) {
                float distFactor = (float) Math.min(1.15, Math.max(0.75, 1.15 - view.distance() * 0.45));
                float r = RING_RADIUS * (1.0F + (float) view.distance() * 0.12F);
                float cx = (float) Math.sin(view.bearingRad()) * r;
                float cz = (float) Math.cos(view.bearingRad()) * r;

                // Local basis facing back toward the camera:
                // fwd = unit vector from origin to landmark; right = perpendicular horizontal vector
                float fx = (float) Math.sin(view.bearingRad());
                float fz = (float) Math.cos(view.bearingRad());
                float rx = fz;
                float rz = -fx;

                float scale = (float) Math.max(0.7, Math.min(1.9, view.heightScale())) * distFactor * 16.0F;
                float baseY = BASE_Y;

                int alpha = (int) (bodyA * Math.max(0.45F, 1.0F - (float) view.distance() * 0.38F));
                int br = night ? bodyR : Math.min(145, bodyR + (int) (view.distance() * 30));
                int bg = night ? bodyG : Math.min(140, bodyG + (int) (view.distance() * 26));
                int bb = night ? bodyB : Math.min(142, bodyB + (int) (view.distance() * 28));

                drawLandmark(base, buffer, view.kind(), cx, baseY, cz, rx, rz, fx, fz, scale,
                    br, bg, bb, alpha, accentR, accentG, accentB, night, pulse);
            }
        });
    }

    private static void drawLandmark(
        Matrix4f m, VertexConsumer vc, Landmarks.Kind kind,
        float cx, float by, float cz, float rx, float rz, float fx, float fz,
        float s, int r, int g, int b, int a, int ar, int ag, int ab, boolean night, float pulse
    ) {
        switch (kind) {
            case TWIN_SPIRE -> {
                // Podium lobby
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.62F * s, 0.62F * s, 0.0F, 0.52F * s, 0.25F * s, r, g, b, a);
                // North tower (stepped)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.52F * s, -0.06F * s, 0.52F * s, 1.85F * s, 0.22F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.44F * s, -0.14F * s, 1.85F * s, 2.25F * s, 0.18F * s, ar, ag, ab, a);
                // South tower (taller stepped)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.06F * s, 0.52F * s, 0.52F * s, 2.20F * s, 0.22F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.14F * s, 0.44F * s, 2.20F * s, 2.68F * s, 0.18F * s, ar, ag, ab, a);
                // High skybridge joining both towers
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.10F * s, 0.10F * s, 1.38F * s, 1.56F * s, 0.14F * s, ar, ag, ab, a);
                // Twin antenna spires
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.31F * s, -0.27F * s, 2.25F * s, 2.85F * s, 0.04F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.27F * s, 0.31F * s, 2.68F * s, 3.35F * s, 0.04F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, -0.29F * s, 2.88F * s, 0.06F * s, 255, 68, 52, (int) (220 * pulse));
                    beacon(m, vc, cx, by, cz, rx, rz, 0.29F * s, 3.38F * s, 0.07F * s, 255, 68, 52, (int) (235 * pulse));
                }
            }
            case CLOCK_TOWER -> {
                // Wide nave base
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.78F * s, 0.78F * s, 0.0F, 0.62F * s, 0.24F * s, r, g, b, a);
                // Tall belfry tower
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.24F * s, 0.24F * s, 0.62F * s, 2.05F * s, 0.22F * s, r, g, b, a);
                // Upper clock crown & spire
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.28F * s, 0.28F * s, 1.55F * s, 1.66F * s, 0.24F * s, ar, ag, ab, a);
                pyramid(m, vc, cx, by, cz, rx, rz, -0.24F * s, 0.24F * s, 2.05F * s, 2.75F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 0.0F, 1.82F * s, 0.11F * s, 240, 198, 118, 215);
                }
            }
            case DAM_WALL -> {
                // Wide concrete dam crest
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -1.55F * s, 1.55F * s, 0.0F, 1.18F * s, 0.28F * s, r, g, b, a);
                // Spillway notch accent & side buttresses
                for (float o : new float[]{-1.15F, -0.60F, 0.60F, 1.15F}) {
                    box(m, vc, cx, by, cz, rx, rz, fx, fz, (o - 0.10F) * s, (o + 0.10F) * s, 0.0F, 1.12F * s, 0.34F * s, ar, ag, ab, a);
                }
                // Intake tower silhouette on crest
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.95F * s, -0.68F * s, 1.18F * s, 1.72F * s, 0.18F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, -0.81F * s, 1.76F * s, 0.06F * s, 255, 92, 60, (int) (210 * pulse));
                }
            }
            case SMOKESTACKS -> {
                // Broad industrial hall
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -1.10F * s, 0.90F * s, 0.0F, 0.78F * s, 0.30F * s, r, g, b, a);
                // Sawtooth roofline ridges
                pyramid(m, vc, cx, by, cz, rx, rz, -1.05F * s, -0.45F * s, 0.78F * s, 1.05F * s, ar, ag, ab, a);
                pyramid(m, vc, cx, by, cz, rx, rz, -0.45F * s, 0.15F * s, 0.78F * s, 1.05F * s, ar, ag, ab, a);
                // Twin tall smokestacks
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.22F * s, 0.42F * s, 0.78F * s, 2.55F * s, 0.14F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.58F * s, 0.76F * s, 0.78F * s, 2.30F * s, 0.14F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 0.32F * s, 2.58F * s, 0.06F * s, 255, 72, 48, (int) (220 * pulse));
                    beacon(m, vc, cx, by, cz, rx, rz, 0.67F * s, 2.33F * s, 0.06F * s, 255, 72, 48, (int) (195 * pulse));
                }
            }
            case EXCAVATOR_CRANE -> {
                // Heavy quarry rim base + gantry cab
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.82F * s, 0.42F * s, 0.0F, 0.55F * s, 0.28F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.58F * s, -0.04F * s, 0.55F * s, 1.15F * s, 0.24F * s, ar, ag, ab, a);
                // Diagonal crane boom extending up-right
                diagQuad(m, vc, cx, by, cz, rx, rz, -0.10F * s, 0.90F * s, 1.15F * s, 2.38F * s, 0.12F * s, r, g, b, a);
                // Counterweight & cable drop
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.88F * s, -0.56F * s, 0.75F * s, 1.05F * s, 0.18F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 1.12F * s, 1.16F * s, 0.95F * s, 2.35F * s, 0.04F * s, ar, ag, ab, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 1.14F * s, 2.40F * s, 0.06F * s, 255, 162, 56, (int) (220 * pulse));
                }
            }
            case TRANSIT_ARCH -> {
                // Flanking station headhouse piers
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -1.15F * s, -0.68F * s, 0.0F, 0.88F * s, 0.26F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.68F * s, 1.15F * s, 0.0F, 0.88F * s, 0.26F * s, r, g, b, a);
                // Wide arched canopy beam spanning portal
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.95F * s, 0.95F * s, 0.88F * s, 1.18F * s, 0.22F * s, ar, ag, ab, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.60F * s, 0.60F * s, 1.18F * s, 1.38F * s, 0.20F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 0.0F, 1.02F * s, 0.14F * s, 224, 184, 108, 195);
                }
            }
            case LIGHTHOUSE -> {
                // Coastal headland base
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.72F * s, 0.72F * s, 0.0F, 0.42F * s, 0.30F * s, r, g, b, a);
                // Tapered lighthouse tower
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.22F * s, 0.22F * s, 0.42F * s, 1.48F * s, 0.20F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.17F * s, 0.17F * s, 1.48F * s, 2.25F * s, 0.16F * s, ar, ag, ab, a);
                // Gallery deck & lantern cap
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.26F * s, 0.26F * s, 2.25F * s, 2.34F * s, 0.22F * s, r, g, b, a);
                pyramid(m, vc, cx, by, cz, rx, rz, -0.18F * s, 0.18F * s, 2.34F * s, 2.72F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 0.0F, 2.48F * s, 0.13F * s, 255, 232, 165, (int) (255 * pulse));
                }
            }
        }
    }

    private static void box(
        Matrix4f m, VertexConsumer vc, float cx, float by, float cz,
        float rx, float rz, float fx, float fz,
        float u0, float u1, float y0, float y1, float halfDepth,
        int r, int g, int b, int a
    ) {
        // Front face facing the camera (-fx, -fz offset)
        float dx = -fx * halfDepth;
        float dz = -fz * halfDepth;
        quad(m, vc,
            cx + rx * u0 + dx, by + y0, cz + rz * u0 + dz,
            cx + rx * u1 + dx, by + y0, cz + rz * u1 + dz,
            cx + rx * u1 + dx, by + y1, cz + rz * u1 + dz,
            cx + rx * u0 + dx, by + y1, cz + rz * u0 + dz,
            r, g, b, a);
        // Back face (keeps silhouette solid from any matrix handness)
        quad(m, vc,
            cx + rx * u1 + dx, by + y0, cz + rz * u1 + dz,
            cx + rx * u0 + dx, by + y0, cz + rz * u0 + dz,
            cx + rx * u0 + dx, by + y1, cz + rz * u0 + dz,
            cx + rx * u1 + dx, by + y1, cz + rz * u1 + dz,
            r, g, b, a);
    }

    private static void pyramid(
        Matrix4f m, VertexConsumer vc, float cx, float by, float cz,
        float rx, float rz, float u0, float u1, float y0, float y1,
        int r, int g, int b, int a
    ) {
        float mid = (u0 + u1) * 0.5F;
        quad(m, vc,
            cx + rx * u0, by + y0, cz + rz * u0,
            cx + rx * u1, by + y0, cz + rz * u1,
            cx + rx * mid, by + y1, cz + rz * mid,
            cx + rx * mid, by + y1, cz + rz * mid,
            r, g, b, a);
        quad(m, vc,
            cx + rx * u1, by + y0, cz + rz * u1,
            cx + rx * u0, by + y0, cz + rz * u0,
            cx + rx * mid, by + y1, cz + rz * mid,
            cx + rx * mid, by + y1, cz + rz * mid,
            r, g, b, a);
    }

    private static void diagQuad(
        Matrix4f m, VertexConsumer vc, float cx, float by, float cz,
        float rx, float rz, float u0, float u1, float y0, float y1, float thick,
        int r, int g, int b, int a
    ) {
        quad(m, vc,
            cx + rx * u0, by + y0, cz + rz * u0,
            cx + rx * (u0 + thick), by + y0, cz + rz * (u0 + thick),
            cx + rx * (u1 + thick), by + y1, cz + rz * (u1 + thick),
            cx + rx * u1, by + y1, cz + rz * u1,
            r, g, b, a);
        quad(m, vc,
            cx + rx * (u0 + thick), by + y0, cz + rz * (u0 + thick),
            cx + rx * u0, by + y0, cz + rz * u0,
            cx + rx * u1, by + y1, cz + rz * u1,
            cx + rx * (u1 + thick), by + y1, cz + rz * (u1 + thick),
            r, g, b, a);
    }

    private static void beacon(
        Matrix4f m, VertexConsumer vc, float cx, float by, float cz,
        float rx, float rz, float u, float y, float halfSize,
        int r, int g, int b, int a
    ) {
        quad(m, vc,
            cx + rx * (u - halfSize), by + y - halfSize, cz + rz * (u - halfSize),
            cx + rx * (u + halfSize), by + y - halfSize, cz + rz * (u + halfSize),
            cx + rx * (u + halfSize), by + y + halfSize, cz + rz * (u + halfSize),
            cx + rx * (u - halfSize), by + y + halfSize, cz + rz * (u - halfSize),
            r, g, b, a);
        quad(m, vc,
            cx + rx * (u + halfSize), by + y - halfSize, cz + rz * (u + halfSize),
            cx + rx * (u - halfSize), by + y - halfSize, cz + rz * (u - halfSize),
            cx + rx * (u - halfSize), by + y + halfSize, cz + rz * (u - halfSize),
            cx + rx * (u + halfSize), by + y + halfSize, cz + rz * (u + halfSize),
            r, g, b, a);
    }

    private static void quad(
        Matrix4f m, VertexConsumer vc,
        float x0, float y0, float z0,
        float x1, float y1, float z1,
        float x2, float y2, float z2,
        float x3, float y3, float z3,
        int r, int g, int b, int a
    ) {
        vc.addVertex(m, x0, y0, z0).setColor(r, g, b, a);
        vc.addVertex(m, x1, y1, z1).setColor(r, g, b, a);
        vc.addVertex(m, x2, y2, z2).setColor(r, g, b, a);
        vc.addVertex(m, x3, y3, z3).setColor(r, g, b, a);
    }

    private static String activeMap(Minecraft minecraft) {
        String raidMap = RaidView.currentMap();
        if (!raidMap.isEmpty()) {
            return Identifier.parse(raidMap).getPath();
        }
        return minecraft.level.dimension().identifier().getPath();
    }
}
