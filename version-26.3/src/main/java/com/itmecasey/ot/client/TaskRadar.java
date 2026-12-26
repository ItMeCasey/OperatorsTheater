package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.progress.ProgressAsk;
import com.itmecasey.ot.progress.ProgressPayload;
import com.itmecasey.ot.progress.TaskLog;
import com.itmecasey.ot.raid.RadarMath;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.phys.AABB;

/**
 * Minimalist Departures amber proximity radar reticle shown when near an active OE task item
 * and NOT looking directly at an interactable target.
 */
public final class TaskRadar {
    private static final int SCAN_INTERVAL = 10;
    private static final int REFRESH_INTERVAL = 200;
    private static final double BASE_RADIUS = 13.0;
    private static final int AMBER_RGB = 0x00E8B45A;

    record PlaceTarget(String itemName, String spotName) {
    }

    private static Set<String> targetNames = Set.of();
    private static List<PlaceTarget> placeTargets = List.of();
    private static int scanTimer;
    private static int refreshTimer;
    private static boolean hasBlip;
    private static double nearestX;
    private static double nearestZ;
    private static double nearestDist;

    private TaskRadar() {
    }

    static List<PlaceTarget> placeTargets() {
        return placeTargets;
    }

    static void clear() {
        targetNames = Set.of();
        placeTargets = List.of();
        scanTimer = 0;
        refreshTimer = 0;
        hasBlip = false;
    }

    static void update(ProgressPayload payload) {
        if (!BarelyCoreMods.isLoaded("oe")) {
            targetNames = Set.of();
            placeTargets = List.of();
            return;
        }
        Set<String> names = new HashSet<>();
        List<PlaceTarget> places = new ArrayList<>();
        for (TaskLog.Task task : payload.tasks()) {
            if (task.state() == TaskLog.State.DONE) {
                continue;
            }
            for (TaskLog.Goal goal : task.goals()) {
                if (goal.have() >= goal.need()) {
                    continue;
                }
                extractGoal(goal.text(), names, places);
            }
        }
        targetNames = names;
        placeTargets = List.copyOf(places);
    }

    private static void extractGoal(Component text, Set<String> names, List<PlaceTarget> places) {
        if (!(text.getContents() instanceof TranslatableContents tc)) {
            return;
        }
        String key = tc.getKey();
        Object[] args = tc.getArgs();
        if (args.length == 0) {
            return;
        }
        // Unwrap night prefix ("gui.oe.goal.night", any)
        if (key.equals("gui.oe.goal.night") && args[0] instanceof Component inner) {
            extractGoal(inner, names, places);
            return;
        }
        if (key.equals("gui.oe.goal.hand") || key.equals("gui.oe.goal.hand_found") || key.equals("gui.oe.goal.have")) {
            String raw = args[0] instanceof Component c ? c.getString() : String.valueOf(args[0]);
            String norm = raw.trim().toLowerCase(Locale.ROOT);
            if (!norm.isEmpty()) {
                names.add(norm);
            }
            return;
        }
        if (key.equals("gui.oe.goal.place") || key.equals("gui.oe.goal.place_at")) {
            String rawItem = args[0] instanceof Component c ? c.getString() : String.valueOf(args[0]);
            String itemName = rawItem.trim().toLowerCase(Locale.ROOT);
            String spotName = "";
            if (key.equals("gui.oe.goal.place_at") && args.length >= 2) {
                String rawSpot = args[1] instanceof Component c ? c.getString() : String.valueOf(args[1]);
                spotName = rawSpot.trim().toLowerCase(Locale.ROOT);
            }
            if (!itemName.isEmpty()) {
                places.add(new PlaceTarget(itemName, spotName));
            }
        }
    }

    static void tick(Minecraft mc) {
        if (!RaidWorld.current() || mc.player == null || mc.level == null || !BarelyCoreMods.isLoaded("oe")) {
            hasBlip = false;
            return;
        }
        if (mc.isPaused()) {
            return;
        }
        if (--refreshTimer <= 0) {
            refreshTimer = REFRESH_INTERVAL;
            BarelyCorePayloads.sendToServer(new ProgressAsk());
        }
        if (--scanTimer > 0) {
            return;
        }
        scanTimer = SCAN_INTERVAL;
        scan(mc.player);
    }

    private static void scan(LocalPlayer player) {
        if (targetNames.isEmpty()) {
            hasBlip = false;
            return;
        }
        double range = RadarMath.MAX_RANGE;
        AABB box = player.getBoundingBox().inflate(range);
        ItemEntity best = null;
        double bestDistSqr = range * range;
        for (ItemEntity entity : player.level().getEntitiesOfClass(ItemEntity.class, box, ItemEntity::isAlive)) {
            String name = entity.getItem().getHoverName().getString().trim().toLowerCase(Locale.ROOT);
            if (!targetNames.contains(name)) {
                continue;
            }
            double d = player.distanceToSqr(entity);
            if (d <= bestDistSqr) {
                bestDistSqr = d;
                best = entity;
            }
        }
        if (best != null) {
            hasBlip = true;
            nearestX = best.getX();
            nearestZ = best.getZ();
            nearestDist = Math.sqrt(bestDistSqr);
        } else {
            hasBlip = false;
        }
    }

    static void draw(Canvas canvas, float partialTick) {
        if (!RaidWorld.current() || !hasBlip || RaidInteract.hasTarget()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || mc.gui.hud.isHidden()) {
            return;
        }
        double prox = RadarMath.proximity(nearestDist, RadarMath.MAX_RANGE);
        double timeSec = (player.level().getGameTime() + partialTick) / 20.0;
        int cx = canvas.raw().guiWidth() / 2;
        int cy = canvas.raw().guiHeight() / 2;

        // Thin base ring
        int ringAlpha = Math.clamp((int) Math.round(RadarMath.alpha(prox) * 140), 24, 170);
        int ringColor = (ringAlpha << 24) | AMBER_RGB;
        drawRing(canvas, cx, cy, BASE_RADIUS, ringColor, 28);

        // Gentle pulsing sweep ring that tightens & brightens closer
        double pulseR = RadarMath.pulseRadius(BASE_RADIUS, prox, timeSec);
        double pulseFade = 1.0 - Math.clamp((pulseR - BASE_RADIUS) / 8.0, 0.0, 1.0);
        int pulseAlpha = Math.clamp((int) Math.round(pulseFade * RadarMath.alpha(prox) * 180), 10, 210);
        drawRing(canvas, cx, cy, pulseR, (pulseAlpha << 24) | AMBER_RGB, 24);

        // Small directional arc/blip on the ring pointing toward the task item relative to yaw
        double dx = nearestX - player.getX();
        double dz = nearestZ - player.getZ();
        double bearing = RadarMath.relativeAngleRadians(player.getYRot(), dx, dz);
        int blipAlpha = Math.clamp((int) Math.round(RadarMath.alpha(prox) * 255), 80, 255);
        int blipColor = (blipAlpha << 24) | AMBER_RGB;
        for (int i = -2; i <= 2; i++) {
            double a = bearing + i * 0.14;
            int px = cx + (int) Math.round(Math.sin(a) * BASE_RADIUS);
            int py = cy - (int) Math.round(Math.cos(a) * BASE_RADIUS);
            int size = i == 0 ? 2 : 1;
            canvas.fill(px - (size - 1), py - (size - 1), px + 1, py + 1, blipColor);
        }
    }

    private static void drawRing(Canvas canvas, int cx, int cy, double radius, int color, int segments) {
        for (int i = 0; i < segments; i++) {
            double a = (Math.PI * 2.0 * i) / segments;
            int px = cx + (int) Math.round(Math.sin(a) * radius);
            int py = cy - (int) Math.round(Math.cos(a) * radius);
            canvas.fill(px, py, px + 1, py + 1, color);
        }
    }
}
