package com.itmecasey.ot.raid;

import java.util.Locale;

/** Pure timing, distance, and deduplication rules for in-raid task-item / beacon placement. */
public final class PlaceState {
    /** Planting duration in server ticks (5 seconds at 20 TPS). */
    public static final int PLANT_TICKS = 100;
    /** Default interaction radius around a placement spot in blocks. */
    public static final double DEFAULT_RADIUS = 3.5;
    /** Maximum distance in blocks from the spot center before an active placement cancels. */
    public static final double CANCEL_DISTANCE = 4.5;

    /** Result of advancing an active placement timer by one tick. */
    public enum Step {
        TICKING,
        CANCELLED,
        COMPLETE
    }

    private PlaceState() {
    }

    /** True when player coordinates {@code (px, py, pz)} are within {@code radius} blocks of spot {@code (sx, sy, sz)}. */
    public static boolean withinRadius(double px, double py, double pz, double sx, double sy, double sz, double radius) {
        if (radius <= 0) {
            return false;
        }
        double dx = px - sx;
        double dy = py - sy;
        double dz = pz - sz;
        return dx * dx + dy * dy + dz * dz <= radius * radius;
    }

    /** True when an active placement must cancel because the player died or moved beyond {@code cancelDistance}. */
    public static boolean shouldCancel(double px, double py, double pz, double sx, double sy, double sz, double cancelDistance, boolean alive) {
        return !alive || !withinRadius(px, py, pz, sx, sy, sz, cancelDistance);
    }

    /** Advances the timer by checking cancellation first, then completion against {@code totalTicks}. */
    public static Step step(int nextElapsed, int totalTicks, boolean cancelled) {
        if (cancelled) {
            return Step.CANCELLED;
        }
        return nextElapsed >= totalTicks ? Step.COMPLETE : Step.TICKING;
    }

    /** Normalized progress in {@code [0, 1]}. */
    public static double progress(int elapsedTicks, int totalTicks) {
        if (totalTicks <= 0) {
            return 1.0;
        }
        return Math.clamp((double) elapsedTicks / totalTicks, 0.0, 1.0);
    }

    /** Remaining time in seconds, clamped at {@code 0}. */
    public static double secondsLeft(int elapsedTicks, int totalTicks) {
        return Math.max(0, totalTicks - elapsedTicks) / 20.0;
    }

    /** Stable deduplication key for a {@code (spotId, itemId)} placement within a single raid. */
    public static String placementKey(String spotId, String itemId) {
        String spot = spotId == null ? "" : spotId.trim().toLowerCase(Locale.ROOT);
        String item = itemId == null ? "" : itemId.trim().toLowerCase(Locale.ROOT);
        return spot + "|" + item;
    }

    /** Compact ASCII/block progress bar for action-bar feedback. */
    public static String progressBar(double progress, int width) {
        if (width <= 0) {
            return "";
        }
        int filled = (int) Math.round(Math.clamp(progress, 0.0, 1.0) * width);
        StringBuilder bar = new StringBuilder(width + 2);
        bar.append('[');
        for (int i = 0; i < width; i++) {
            bar.append(i < filled ? '=' : '-');
        }
        bar.append(']');
        return bar.toString();
    }

    /** True when an item path looks like a deployable marker, beacon, or radio task device. */
    public static boolean looksPlaceable(String itemPath) {
        if (itemPath == null || itemPath.isEmpty()) {
            return false;
        }
        String p = itemPath.toLowerCase(Locale.ROOT);
        return p.contains("beacon") || p.contains("marker") || p.contains("transmitter")
            || p.contains("tracker") || p.contains("flare") || p.contains("jammer")
            || p.contains("gps") || p.contains("radio");
    }
}
