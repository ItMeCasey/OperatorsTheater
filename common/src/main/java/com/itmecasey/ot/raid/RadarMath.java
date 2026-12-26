package com.itmecasey.ot.raid;

/** Pure angle and proximity math for the task-item radar reticle. */
public final class RadarMath {
    public static final double MAX_RANGE = 14.0;

    private RadarMath() {
    }

    /**
     * Normalized proximity in {@code [0, 1]}: 0 at or beyond {@code maxRange}, 1 at distance 0.
     */
    public static double proximity(double distance, double maxRange) {
        if (maxRange <= 0) {
            return 0;
        }
        return Math.clamp(1.0 - distance / maxRange, 0.0, 1.0);
    }

    /**
     * Bearing from the player's facing direction to target delta {@code (dx, dz)}, in radians {@code [-PI, PI]}.
     * {@code 0} is straight ahead, {@code +PI/2} is right, {@code -PI/2} is left, and {@code +/-PI} is behind.
     * Follows Minecraft yaw convention (0 = +Z South, 90 = -X West, 180 = -Z North, -90 = +X East).
     */
    public static double relativeAngleRadians(double playerYawDeg, double dx, double dz) {
        double yaw = Math.toRadians(playerYawDeg);
        double fx = -Math.sin(yaw);
        double fz = Math.cos(yaw);
        double rx = -fz;
        double rz = fx;
        double forward = dx * fx + dz * fz;
        double right = dx * rx + dz * rz;
        return Math.atan2(right, forward);
    }

    /** Pulse frequency in cycles per second, tightening as the player gets closer. */
    public static double pulseSpeed(double proximity) {
        double p = Math.clamp(proximity, 0.0, 1.0);
        return 0.65 + p * 1.65;
    }

    /** Subtle expanding/tightening pulse ring radius around {@code baseRadius}. */
    public static double pulseRadius(double baseRadius, double proximity, double timeSec) {
        double p = Math.clamp(proximity, 0.0, 1.0);
        double phase = (timeSec * pulseSpeed(p)) % 1.0;
        if (phase < 0) {
            phase += 1.0;
        }
        double spread = 8.0 * (1.0 - p * 0.45);
        return baseRadius + phase * spread;
    }

    /** Subtle opacity in {@code [0.18, 0.90]} that brightens as distance decreases. */
    public static double alpha(double proximity) {
        double p = Math.clamp(proximity, 0.0, 1.0);
        return 0.18 + p * 0.72;
    }
}
