package com.itmecasey.ot.enemy;

/**
 * Pure-Java procedural hit-impact / flinch pose adjustments driven by {@code hurtTime} ({@code 0..10}).
 * Produces crisp torso/head recoil, shoulder twist, and brief arm dip, alternating direction per hit
 * using the entity seed and hurt cycle.
 *
 * <p>All angles are in radians (additive to {@code ModelPart} rotations).
 */
public final class ImpactAnim {
    public static final float MAX_HURT_TIME = 10.0F;
    public static final Pose NEUTRAL = new Pose(0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F);

    public record Pose(
        float torsoX,
        float torsoY,
        float headX,
        float headY,
        float leftArmX,
        float leftArmZ,
        float rightArmX,
        float rightArmZ
    ) {
    }

    private ImpactAnim() {
    }

    public static Pose sample(int seed, int hurtCycle, float hurtTime) {
        if (Float.isNaN(hurtTime) || hurtTime <= 0.0F) {
            return NEUTRAL;
        }
        float u = hurtTime / MAX_HURT_TIME;
        if (u > 1.0F) {
            u = 1.0F;
        }
        // Strong immediate snap decaying cleanly to 0 at hurtTime = 0
        float env = (float) Math.pow(u, 1.4);
        float dir = (Math.floorMod(seed + hurtCycle, 2) == 0) ? 1.0F : -1.0F;

        float torsoX = -0.18F * env;
        float torsoY = 0.22F * dir * env;
        float headX = -0.30F * env;
        float headY = 0.26F * dir * env;
        float leftArmX = -0.22F * env + 0.14F * dir * env;
        float leftArmZ = -0.16F * env;
        float rightArmX = -0.22F * env - 0.14F * dir * env;
        float rightArmZ = 0.16F * env;

        return new Pose(torsoX, torsoY, headX, headY, leftArmX, leftArmZ, rightArmX, rightArmZ);
    }
}
