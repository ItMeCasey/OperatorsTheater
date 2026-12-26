package com.itmecasey.ot.client;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.raid.Landmarks;
import com.itmecasey.ot.raid.Landmarks.LandmarkView;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.renderpearl.api.pipeline.ColorTargetState;
import com.mojang.renderpearl.api.pipeline.CompareOp;
import com.mojang.renderpearl.api.pipeline.DepthStencilState;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderSetup;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import org.joml.Matrix4f;

/**
 * Renders lightweight, fog-tinted distant 3D silhouette landmarks on the horizon of raid maps,
 * positioned at the exact compass bearings of the other 6 Varga region maps from {@link Landmarks},
 * backed by a deterministic per-map ambient skyline ring so no map feels isolated in void.
 * Never renders in Safehouse or Survival.
 */
public final class HorizonLandmarks {
    private static final float RING_RADIUS = 175.0F;
    private static final float AMBIENT_RADIUS = 202.0F;
    private static final float BASE_Y = -12.0F;
    /** Deep downward skirt relative to BASE_Y so rooftops never reveal floating skyline bases. */
    private static final float SKIRT_Y = -64.0F;

    private static final Identifier RAID_CLOCK_ID = Ids.id("raid");
    private static final float[] DAM_BUTTRESS_OFFSETS = {-1.15F, -0.60F, 0.60F, 1.15F};
    private static final Map<String, AmbientRing> AMBIENT_RINGS = new HashMap<>();

    private record AmbientBox(
        float cx, float cz, float rx, float rz, float fx, float fz,
        float u0, float u1, float y0, float y1, float halfDepth,
        int dr, int dg, int db, int da
    ) {
    }

    private record AmbientPyramid(
        float cx, float cz, float rx, float rz,
        float u0, float u1, float y0, float y1,
        int dr, int dg, int db, int da
    ) {
    }

    private record AmbientBeacon(
        float cx, float cz, float rx, float rz,
        float u, float y, float halfSize,
        int r, int g, int b, int baseAlpha, float pulseBase, float pulseScale
    ) {
    }

    private record AmbientRing(AmbientBox[] boxes, AmbientPyramid[] pyramids, AmbientBeacon[] beacons) {
        static final AmbientRing EMPTY = new AmbientRing(new AmbientBox[0], new AmbientPyramid[0], new AmbientBeacon[0]);
    }

    /** Opaque, depth-tested, depth-writing quad pipeline so distant silhouettes occlude cleanly with zero X-ray seams. */
    private static final RenderPipeline SILHOUETTE_PIPELINE = RenderPipeline.builder(RenderPipelines.DEBUG_FILLED_SNIPPET)
        .withLocation("ot/pipeline/horizon_silhouettes")
        .withColorTargetState(ColorTargetState.DEFAULT)
        .withDepthStencilState(new DepthStencilState(CompareOp.GREATER_THAN_OR_EQUAL, true))
        .withCull(false)
        .build();
    private static final RenderType SILHOUETTE_RENDER_TYPE = RenderType.create(
        "ot_horizon_silhouettes",
        RenderSetup.builder(SILHOUETTE_PIPELINE).createRenderSetup()
    );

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

        // Smooth dusk/night factor from the active raid's clock (matching Raid.sendClock), falling back to overworld clock
        long dayTime = raidDayTime(minecraft);
        float nightFactor;
        if (dayTime >= 13500L && dayTime <= 22500L) {
            nightFactor = 1.0F;
        } else if (dayTime >= 11800L && dayTime < 13500L) {
            nightFactor = (dayTime - 11800L) / 1700.0F;
        } else if (dayTime > 22500L) {
            nightFactor = (24000L - dayTime) / 1500.0F;
        } else {
            nightFactor = 0.0F;
        }
        boolean night = nightFactor > 0.35F;
        float pulse = 0.65F + 0.35F * (float) Math.sin((System.currentTimeMillis() % 4000L) * (Math.PI * 2.0 / 4000.0));

        // Hazy atmospheric blue-gray opaque silhouette RGB; smoothly darkens toward charcoal/midnight blue at night
        int bodyR = lerpInt(118, 12, nightFactor);
        int bodyG = lerpInt(128, 15, nightFactor);
        int bodyB = lerpInt(142, 22, nightFactor);
        int bodyA = 255;

        int accentR = lerpInt(134, 18, nightFactor);
        int accentG = lerpInt(144, 22, nightFactor);
        int accentB = lerpInt(158, 30, nightFactor);

        collector.submitCustomGeometry(poseStack, SILHOUETTE_RENDER_TYPE, (pose, buffer) -> {
            Matrix4f base = new Matrix4f(pose.pose());
            // Draw ambient per-map skyline ring behind landmarks (depth-tested)
            drawAmbientRing(base, buffer, mapId, night, nightFactor, pulse);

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

                // Fade slightly toward sky-blue horizon haze tint by distance during day; keep deep moody dark at night
                float distHaze = Math.min(0.45F, (float) view.distance() * 0.35F);
                int br = night ? bodyR : lerpInt(bodyR, 168, distHaze);
                int bg = night ? bodyG : lerpInt(bodyG, 184, distHaze);
                int bb = night ? bodyB : lerpInt(bodyB, 204, distHaze);

                drawLandmark(base, buffer, view.kind(), cx, baseY, cz, rx, rz, fx, fz, scale,
                    br, bg, bb, bodyA, accentR, accentG, accentB, night, pulse);
            }
        });
    }

    private static int lerpInt(int a, int b, float t) {
        return Math.round(a + (b - a) * Math.max(0.0F, Math.min(1.0F, t)));
    }

    private static void drawAmbientRing(Matrix4f m, VertexConsumer vc, String mapId, boolean night, float nightFactor, float pulse) {
        String id = mapId.contains(":") ? mapId.substring(mapId.indexOf(':') + 1) : mapId;
        AmbientRing ring = AMBIENT_RINGS.computeIfAbsent(id, HorizonLandmarks::buildAmbientRing);
        if (ring == AmbientRing.EMPTY) {
            return;
        }

        // Softer, slightly hazier opaque tint than the iconic landmarks so the 6 landmarks stand out unmistakably
        int baseR = lerpInt(138, 9, nightFactor);
        int baseG = lerpInt(150, 12, nightFactor);
        int baseB = lerpInt(164, 18, nightFactor);
        int baseA = 255;

        for (AmbientBox b : ring.boxes()) {
            box(m, vc, b.cx(), BASE_Y, b.cz(), b.rx(), b.rz(), b.fx(), b.fz(),
                b.u0(), b.u1(), b.y0(), b.y1(), b.halfDepth(),
                clampByte(baseR + b.dr()), clampByte(baseG + b.dg()), clampByte(baseB + b.db()), clampByte(baseA + b.da()));
        }
        for (AmbientPyramid p : ring.pyramids()) {
            pyramid(m, vc, p.cx(), BASE_Y, p.cz(), p.rx(), p.rz(),
                p.u0(), p.u1(), p.y0(), p.y1(),
                clampByte(baseR + p.dr()), clampByte(baseG + p.dg()), clampByte(baseB + p.db()), clampByte(baseA + p.da()));
        }
        if (night) {
            for (AmbientBeacon bc : ring.beacons()) {
                int a = (int) (bc.baseAlpha() * (bc.pulseBase() + bc.pulseScale() * pulse));
                beacon(m, vc, bc.cx(), BASE_Y, bc.cz(), bc.rx(), bc.rz(),
                    bc.u(), bc.y(), bc.halfSize(), bc.r(), bc.g(), bc.b(), a);
            }
        }
    }

    private static AmbientRing buildAmbientRing(String id) {
        Random rng = new Random(id.hashCode() * 31L + 0x5EEDL);
        List<AmbientBox> boxes = new ArrayList<>();
        List<AmbientPyramid> pyramids = new ArrayList<>();
        List<AmbientBeacon> beacons = new ArrayList<>();

        switch (id) {
            case "downtown", "old_town", "metro" -> {
                boolean tallCity = id.equals("downtown");
                boolean pitched = id.equals("old_town");
                int count = tallCity ? 54 : 46;
                for (int i = 0; i < count; i++) {
                    double angle = (Math.PI * 2.0 * i / count) + (rng.nextDouble() - 0.5) * 0.055;
                    float dist = AMBIENT_RADIUS + rng.nextFloat() * 14.0F;
                    float cx = (float) Math.sin(angle) * dist;
                    float cz = (float) Math.cos(angle) * dist;
                    float fx = (float) Math.sin(angle);
                    float fz = (float) Math.cos(angle);
                    float rx = fz;
                    float rz = -fx;

                    float halfW = (tallCity ? 5.5F : 6.0F) + rng.nextFloat() * 5.0F;
                    float h = tallCity
                        ? 10.0F + rng.nextFloat() * 20.0F
                        : (pitched ? 6.5F + rng.nextFloat() * 10.0F : 8.0F + rng.nextFloat() * 14.0F);
                    int shade = rng.nextInt(14) - 7;
                    int da = rng.nextInt(26) - 10;

                    boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -halfW, halfW, SKIRT_Y, h, 2.0F, shade, shade, shade, da));
                    if (pitched && rng.nextFloat() < 0.72F) {
                        pyramids.add(new AmbientPyramid(cx, cz, rx, rz, -halfW * 1.03F, halfW * 1.03F, h, h + 3.2F + rng.nextFloat() * 2.5F,
                            shade + 6, shade + 4, shade + 4, da));
                    } else if (rng.nextFloat() < 0.45F) {
                        float stepW = halfW * (0.45F + rng.nextFloat() * 0.35F);
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -stepW, stepW, h, h + 2.5F + rng.nextFloat() * 4.5F, 1.8F,
                            shade + 8, shade + 8, shade + 9, da));
                    }
                    // Subtle warm amber lit window specks at dusk/night
                    if (rng.nextFloat() < 0.65F) {
                        int specks = 1 + rng.nextInt(3);
                        for (int s = 0; s < specks; s++) {
                            float u = (rng.nextFloat() * 2.0F - 1.0F) * (halfW * 0.68F);
                            float wy = 2.5F + rng.nextFloat() * Math.max(2.0F, h - 4.0F);
                            int waBase = 110 + rng.nextInt(80);
                            beacons.add(new AmbientBeacon(cx, cz, rx, rz, u, wy, 0.42F, 244, 194, 114, waBase, 0.85F, 0.15F));
                        }
                    }
                }
            }
            case "factory" -> {
                int count = 38;
                for (int i = 0; i < count; i++) {
                    double angle = (Math.PI * 2.0 * i / count) + (rng.nextDouble() - 0.5) * 0.06;
                    float dist = AMBIENT_RADIUS + rng.nextFloat() * 14.0F;
                    float cx = (float) Math.sin(angle) * dist;
                    float cz = (float) Math.cos(angle) * dist;
                    float fx = (float) Math.sin(angle);
                    float fz = (float) Math.cos(angle);
                    float rx = fz;
                    float rz = -fx;
                    int shade = rng.nextInt(14) - 7;
                    int dr = shade;
                    int dg = shade - 2;
                    int db = shade - 4;
                    int da = 8;

                    int kind = rng.nextInt(4);
                    if (kind == 0 || kind == 1) {
                        // Wide low industrial warehouse hall
                        float hw = 8.0F + rng.nextFloat() * 6.5F;
                        float h = 6.5F + rng.nextFloat() * 5.5F;
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, hw, SKIRT_Y, h, 2.2F, dr, dg, db, da));
                        // Optional pipe bridge or low vent stack
                        if (rng.nextFloat() < 0.55F) {
                            float sx = (rng.nextFloat() - 0.5F) * hw;
                            boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, sx - 0.9F, sx + 0.9F, h, h + 6.0F + rng.nextFloat() * 7.0F, 1.0F,
                                dr - 4, dg - 4, db - 4, da));
                        }
                    } else if (kind == 2) {
                        // Fuel tank silhouette
                        float hw = 4.0F + rng.nextFloat() * 3.0F;
                        float h = 7.0F + rng.nextFloat() * 6.0F;
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, hw, SKIRT_Y, h, 2.0F, dr + 6, dg + 4, db + 2, da));
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw * 0.88F, hw * 0.88F, h, h + 1.0F, 1.8F, dr + 10, dg + 8, db + 6, da));
                    } else {
                        // Elevated pipe bridge connecting two piers
                        float hw = 7.0F + rng.nextFloat() * 4.0F;
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, -hw + 1.8F, SKIRT_Y, 9.0F, 1.6F, dr, dg, db, da));
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, hw - 1.8F, hw, SKIRT_Y, 9.0F, 1.6F, dr, dg, db, da));
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, hw, 7.2F, 8.8F, 1.2F, dr + 8, dg + 6, db + 5, da));
                    }
                    if (rng.nextFloat() < 0.35F) {
                        beacons.add(new AmbientBeacon(cx, cz, rx, rz, 0.0F, 4.5F, 0.40F, 240, 172, 92, 125, 0.0F, 1.0F));
                    }
                }
            }
            case "harbor" -> {
                int count = 40;
                for (int i = 0; i < count; i++) {
                    double angle = (Math.PI * 2.0 * i / count) + (rng.nextDouble() - 0.5) * 0.05;
                    // Keep the east sea horizon (+PI/2) open
                    if (angle > 0.95 && angle < 2.20) {
                        continue;
                    }
                    float dist = AMBIENT_RADIUS + rng.nextFloat() * 14.0F;
                    float cx = (float) Math.sin(angle) * dist;
                    float cz = (float) Math.cos(angle) * dist;
                    float fx = (float) Math.sin(angle);
                    float fz = (float) Math.cos(angle);
                    float rx = fz;
                    float rz = -fx;
                    int shade = rng.nextInt(14) - 7;
                    int dr = shade;
                    int dg = shade;
                    int db = shade + 4;
                    int da = 6;

                    int kind = rng.nextInt(3);
                    if (kind == 0) {
                        // Port shed
                        float hw = 8.0F + rng.nextFloat() * 5.0F;
                        float h = 6.0F + rng.nextFloat() * 4.5F;
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, hw, SKIRT_Y, h, 2.0F, dr, dg, db, da));
                    } else if (kind == 1) {
                        // Stepped container stack
                        float hw = 4.5F + rng.nextFloat() * 3.5F;
                        int tiers = 2 + rng.nextInt(3);
                        for (int t = 0; t < tiers; t++) {
                            float tw = hw * (1.0F - t * 0.14F);
                            boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -tw, tw, t == 0 ? SKIRT_Y : t * 2.4F, (t + 1) * 2.4F, 1.8F,
                                dr + (t % 2) * 8, dg + (t % 2) * 5, db + 2, da));
                        }
                    } else {
                        // Distant gantry frame
                        float hw = 5.5F;
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, -hw + 1.2F, SKIRT_Y, 15.0F, 1.2F, dr, dg, db, da));
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, hw - 1.2F, hw, SKIRT_Y, 15.0F, 1.2F, dr, dg, db, da));
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw - 3.0F, hw + 4.5F, 12.2F, 13.6F, 1.2F, dr + 8, dg + 8, db + 8, da));
                    }
                }
            }
            case "dam", "quarry" -> {
                int count = 34;
                for (int i = 0; i < count; i++) {
                    double angle = (Math.PI * 2.0 * i / count) + (rng.nextDouble() - 0.5) * 0.08;
                    float dist = AMBIENT_RADIUS + rng.nextFloat() * 18.0F;
                    float cx = (float) Math.sin(angle) * dist;
                    float cz = (float) Math.cos(angle) * dist;
                    float fx = (float) Math.sin(angle);
                    float fz = (float) Math.cos(angle);
                    float rx = fz;
                    float rz = -fx;
                    int shade = rng.nextInt(14) - 7;
                    int dr = shade;
                    int dg = shade + 2;
                    int db = shade;
                    int da = -6;

                    // Low rocky ridge / mountain silhouette
                    float hw = 14.0F + rng.nextFloat() * 10.0F;
                    float h = 8.0F + rng.nextFloat() * 11.0F;
                    boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, -hw, hw, SKIRT_Y, h * 0.45F, 2.5F, dr, dg, db, da));
                    pyramids.add(new AmbientPyramid(cx, cz, rx, rz, -hw * 0.92F, hw * 0.92F, h * 0.45F, h, dr + 5, dg + 5, db + 5, da));

                    // Sparse utility / transmission tower along the ridge
                    if (rng.nextFloat() < 0.24F) {
                        float u = (rng.nextFloat() - 0.5F) * hw * 0.8F;
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, u - 0.5F, u + 0.5F, h * 0.5F, h + 6.5F, 0.6F,
                            dr - 4, dg - 4, db - 4, da));
                        boxes.add(new AmbientBox(cx, cz, rx, rz, fx, fz, u - 2.6F, u + 2.6F, h + 4.8F, h + 5.5F, 0.5F,
                            dr - 4, dg - 4, db - 4, da));
                    }
                }
            }
            default -> {
                return AmbientRing.EMPTY;
            }
        }
        return new AmbientRing(
            boxes.toArray(new AmbientBox[0]),
            pyramids.toArray(new AmbientPyramid[0]),
            beacons.toArray(new AmbientBeacon[0])
        );
    }

    private static int clampByte(int value) {
        return Math.max(0, Math.min(255, value));
    }

    private static void drawLandmark(
        Matrix4f m, VertexConsumer vc, Landmarks.Kind kind,
        float cx, float by, float cz, float rx, float rz, float fx, float fz,
        float s, int r, int g, int b, int a, int ar, int ag, int ab, boolean night, float pulse
    ) {
        switch (kind) {
            case TWIN_SPIRE -> {
                // Podium lobby (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.62F * s, 0.62F * s, SKIRT_Y, 0.52F * s, 0.25F * s, r, g, b, a);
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
                // Wide nave base (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.78F * s, 0.78F * s, SKIRT_Y, 0.62F * s, 0.24F * s, r, g, b, a);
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
                // Wide concrete dam crest (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -1.55F * s, 1.55F * s, SKIRT_Y, 1.18F * s, 0.28F * s, r, g, b, a);
                // Spillway notch accent & side buttresses
                for (float o : DAM_BUTTRESS_OFFSETS) {
                    box(m, vc, cx, by, cz, rx, rz, fx, fz, (o - 0.10F) * s, (o + 0.10F) * s, SKIRT_Y, 1.12F * s, 0.34F * s, ar, ag, ab, a);
                }
                // Intake tower silhouette on crest
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.95F * s, -0.68F * s, 1.18F * s, 1.72F * s, 0.18F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, -0.81F * s, 1.76F * s, 0.06F * s, 255, 92, 60, (int) (210 * pulse));
                }
            }
            case SMOKESTACKS -> {
                // Broad industrial hall (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -1.10F * s, 0.90F * s, SKIRT_Y, 0.78F * s, 0.30F * s, r, g, b, a);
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
                // Heavy quarry rim base + gantry cab (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.82F * s, 0.42F * s, SKIRT_Y, 0.55F * s, 0.28F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.58F * s, -0.04F * s, 0.55F * s, 1.15F * s, 0.24F * s, ar, ag, ab, a);
                // Diagonal crane boom extending up-right (tip spans u = 0.90..1.02 at y = 2.38)
                diagQuad(m, vc, cx, by, cz, rx, rz, -0.10F * s, 0.90F * s, 1.15F * s, 2.38F * s, 0.12F * s, r, g, b, a);
                // Counterweight & continuous vertical cable dropping straight from boom tip into dragline bucket
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.88F * s, -0.56F * s, 0.75F * s, 1.05F * s, 0.18F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.94F * s, 0.98F * s, 0.28F * s, 2.38F * s, 0.04F * s, ar, ag, ab, a);
                // Suspended dragline bucket connected directly to cable end
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.80F * s, 1.10F * s, 0.0F, 0.34F * s, 0.16F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 0.96F * s, 2.42F * s, 0.06F * s, 255, 162, 56, (int) (220 * pulse));
                }
            }
            case TRANSIT_ARCH -> {
                // Flanking station headhouse piers (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -1.15F * s, -0.68F * s, SKIRT_Y, 0.88F * s, 0.26F * s, r, g, b, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, 0.68F * s, 1.15F * s, SKIRT_Y, 0.88F * s, 0.26F * s, r, g, b, a);
                // Wide arched canopy beam spanning portal
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.95F * s, 0.95F * s, 0.88F * s, 1.18F * s, 0.22F * s, ar, ag, ab, a);
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.60F * s, 0.60F * s, 1.18F * s, 1.38F * s, 0.20F * s, r, g, b, a);
                if (night) {
                    beacon(m, vc, cx, by, cz, rx, rz, 0.0F, 1.02F * s, 0.14F * s, 224, 184, 108, 195);
                }
            }
            case LIGHTHOUSE -> {
                // Coastal headland base (deep base skirt)
                box(m, vc, cx, by, cz, rx, rz, fx, fz, -0.72F * s, 0.72F * s, SKIRT_Y, 0.42F * s, 0.30F * s, r, g, b, a);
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
        // Front face facing the camera (-fx, -fz offset); pipeline uses .withCull(false)
        float dx = -fx * halfDepth;
        float dz = -fz * halfDepth;
        quad(m, vc,
            cx + rx * u0 + dx, by + y0, cz + rz * u0 + dz,
            cx + rx * u1 + dx, by + y0, cz + rz * u1 + dz,
            cx + rx * u1 + dx, by + y1, cz + rz * u1 + dz,
            cx + rx * u0 + dx, by + y1, cz + rz * u0 + dz,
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

    private static long raidDayTime(Minecraft minecraft) {
        return minecraft.level.registryAccess().lookupOrThrow(Registries.WORLD_CLOCK)
            .get(RAID_CLOCK_ID)
            .map(clock -> Math.floorMod(minecraft.level.clockManager().getInstance(clock).totalTicks(), 24000L))
            .orElseGet(() -> Math.floorMod(minecraft.level.getOverworldClockTime(), 24000L));
    }

    private static String activeMap(Minecraft minecraft) {
        String raidMap = RaidView.currentMap();
        if (!raidMap.isEmpty()) {
            return Identifier.parse(raidMap).getPath();
        }
        return minecraft.level.dimension().identifier().getPath();
    }
}
