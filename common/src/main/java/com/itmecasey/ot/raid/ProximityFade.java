package com.itmecasey.ot.raid;

/** Pure distance-to-volume fade math for dynamic proximity ambience beds. */
public final class ProximityFade {
    private ProximityFade() {
    }

    /**
     * Smoothly maps a distance to a volume in {@code [0, maxVolume]} using a smoothstep ramp
     * between {@code fullRadius} (full volume) and {@code maxDistance} (silence).
     */
    public static float targetVolume(double distance, double fullRadius, double maxDistance, float maxVolume) {
        if (Double.isNaN(distance) || Float.isNaN(maxVolume) || maxVolume <= 0.0F || maxDistance <= 0.0) {
            return 0.0F;
        }
        if (maxDistance <= fullRadius) {
            return distance <= maxDistance ? maxVolume : 0.0F;
        }
        if (distance <= fullRadius) {
            return maxVolume;
        }
        if (distance >= maxDistance) {
            return 0.0F;
        }
        double t = 1.0 - (distance - fullRadius) / (maxDistance - fullRadius);
        double smooth = t * t * (3.0 - 2.0 * t);
        return clamp((float) (maxVolume * smooth), 0.0F, maxVolume);
    }

    /** Moves {@code current} toward {@code target} by at most {@code maxDelta} without NaN or overshoot. */
    public static float smoothStep(float current, float target, float maxDelta) {
        float safeCurrent = Float.isFinite(current) ? current : 0.0F;
        float safeTarget = Float.isFinite(target) ? target : 0.0F;
        if (!Float.isFinite(maxDelta) || maxDelta <= 0.0F) {
            return safeCurrent;
        }
        float diff = safeTarget - safeCurrent;
        if (Math.abs(diff) <= maxDelta) {
            return safeTarget;
        }
        return safeCurrent + Math.copySign(maxDelta, diff);
    }

    /** Minimum Euclidean distance from {@code (x, y, z)} to any {@code {px, py, pz}} entry, or +Infinity if empty. */
    public static double nearestPointDistance(double x, double y, double z, double[][] points) {
        if (points == null || points.length == 0) {
            return Double.POSITIVE_INFINITY;
        }
        double bestSq = Double.POSITIVE_INFINITY;
        for (double[] p : points) {
            double dx = x - p[0];
            double dy = y - p[1];
            double dz = z - p[2];
            double sq = dx * dx + dy * dy + dz * dz;
            if (sq < bestSq) {
                bestSq = sq;
            }
        }
        return Math.sqrt(bestSq);
    }

    private static float clamp(float value, float min, float max) {
        if (Float.isNaN(value)) {
            return min;
        }
        return Math.max(min, Math.min(max, value));
    }
}
