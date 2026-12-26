package com.itmecasey.ot.enemy;

/**
 * Pure-Java procedural death animation poses for {@code Fighter} entities.
 * Produces 4 deterministic fall variations keyed by entity seed, smoothly easing
 * from neutral ({@code t=0}, moment of death) to a settled corpse ({@code t=1}).
 *
 * <p>Body rotations are in degrees; limb rotations are in radians; {@code bodyDrop} is in blocks.
 */
public final class DeathAnim {
    public static final int VARIANT_COUNT = 4;
    /** Number of death ticks until the corpse is fully settled. */
    public static final float SETTLE_TICKS = 18.0F;

    public static final Pose NEUTRAL = new Pose(0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 0.0F);

    public record Pose(
        float bodyPitchDeg,
        float bodyYawDeg,
        float bodyRollDeg,
        float bodyDrop,
        float headX,
        float headY,
        float leftArmX,
        float leftArmZ,
        float rightArmX,
        float rightArmZ,
        float leftLegX,
        float leftLegZ,
        float rightLegX,
        float rightLegZ
    ) {
    }

    private DeathAnim() {
    }

    public static int variant(int seed) {
        return Math.floorMod(seed, VARIANT_COUNT);
    }

    /** Normalized progress {@code [0, 1]} from entity {@code deathTime} ticks. */
    public static float progress(float deathTime) {
        if (Float.isNaN(deathTime) || deathTime <= 0.0F) {
            return 0.0F;
        }
        return clamp01(deathTime / SETTLE_TICKS);
    }

    public static Pose sample(int seed, float progress) {
        if (Float.isNaN(progress) || progress <= 0.0F) {
            return NEUTRAL;
        }
        float t = clamp01(progress);
        float side = ((seed & 4) == 0) ? 1.0F : -1.0F;
        return switch (variant(seed)) {
            case 0 -> staggerBackCollapse(t, side);
            case 1 -> kneelFaceplant(t, side);
            case 2 -> spinSideFold(t, side);
            default -> heavySnapBack(t, side);
        };
    }

    /** Variant 0: recoil backward, arms fling open, drop onto back with head/legs splayed. */
    private static Pose staggerBackCollapse(float t, float side) {
        float recoil = easeOutCubic(sub(t, 0.0F, 0.42F));
        float fall = easeInQuad(sub(t, 0.25F, 1.0F));
        float settle = smoothstep(sub(t, 0.45F, 1.0F));
        float pitch = -16.0F * recoil - 74.0F * fall;
        float yaw = 14.0F * side * recoil;
        float roll = 6.0F * side * settle;
        float drop = -0.10F * recoil - 0.72F * fall;
        return new Pose(
            pitch, yaw, roll, drop,
            -0.38F * recoil + 0.12F * settle, 0.18F * side * recoil,
            -0.85F * recoil + 0.35F * settle, -0.78F * settle - 0.25F * recoil,
            -0.75F * recoil + 0.40F * settle, 0.82F * settle + 0.28F * recoil,
            0.22F * recoil - 0.08F * settle, -0.24F * settle,
            -0.18F * recoil + 0.10F * settle, 0.26F * settle
        );
    }

    /** Variant 1: brief knee-drop pause (0..0.32), then torso pitches forward onto face/chest. */
    private static Pose kneelFaceplant(float t, float side) {
        float kneel = smoothstep(sub(t, 0.0F, 0.32F));
        float pitchPhase = easeInQuad(sub(t, 0.32F, 0.92F));
        float splay = smoothstep(sub(t, 0.65F, 1.0F));
        float pitch = 10.0F * kneel + 80.0F * pitchPhase;
        float yaw = 6.0F * side * pitchPhase;
        float roll = 4.0F * side * splay;
        float drop = -0.26F * kneel - 0.56F * pitchPhase;
        return new Pose(
            pitch, yaw, roll, drop,
            0.34F * kneel - 0.58F * pitchPhase, 0.24F * side * splay,
            -0.45F * kneel - 1.15F * pitchPhase, -0.46F * pitchPhase - 0.18F * splay,
            -0.42F * kneel - 1.05F * pitchPhase, 0.52F * pitchPhase + 0.20F * splay,
            0.62F * kneel - 0.52F * pitchPhase, -0.14F * splay,
            0.58F * kneel - 0.48F * pitchPhase, 0.16F * splay
        );
    }

    /** Variant 2: sideways torque twist (left or right from seed), crumple onto shoulder with bent knees. */
    private static Pose spinSideFold(float t, float side) {
        float twist = easeOutCubic(sub(t, 0.0F, 0.48F));
        float crumple = easeInQuad(sub(t, 0.22F, 1.0F));
        float bend = smoothstep(sub(t, 0.18F, 0.85F));
        float pitch = 12.0F * crumple;
        float yaw = 68.0F * side * twist + 16.0F * side * crumple;
        float roll = 86.0F * side * crumple;
        float drop = -0.16F * twist - 0.68F * crumple;
        return new Pose(
            pitch, yaw, roll, drop,
            0.22F * crumple, -0.36F * side * twist,
            -0.62F * twist - 0.22F * crumple, -0.58F * side * crumple - 0.20F * twist,
            -0.55F * twist + 0.28F * crumple, 0.62F * side * crumple + 0.18F * twist,
            0.78F * bend, -0.22F * side * bend,
            0.52F * bend, 0.14F * side * bend
        );
    }

    /** Variant 3: crisp head/chest whip back, fast slump downward. */
    private static Pose heavySnapBack(float t, float side) {
        float snap = easeOutCubic(sub(t, 0.0F, 0.28F));
        float slump = easeInQuad(sub(t, 0.20F, 0.82F));
        float settle = smoothstep(sub(t, 0.70F, 1.0F));
        float pitch = -34.0F * snap - 56.0F * slump;
        float yaw = -18.0F * side * snap;
        float roll = -10.0F * side * slump;
        float drop = -0.06F * snap - 0.78F * slump;
        return new Pose(
            pitch, yaw, roll, drop,
            -0.68F * snap + 0.28F * settle, -0.28F * side * snap,
            -0.95F * snap + 0.72F * slump, -0.62F * slump,
            -0.88F * snap + 0.66F * slump, 0.58F * slump,
            -0.30F * snap + 0.34F * slump, -0.16F * settle,
            0.24F * snap - 0.14F * slump, 0.18F * settle
        );
    }

    private static float sub(float t, float a, float b) {
        if (t <= a) {
            return 0.0F;
        }
        if (t >= b) {
            return 1.0F;
        }
        return (t - a) / (b - a);
    }

    private static float clamp01(float v) {
        return v < 0.0F ? 0.0F : (v > 1.0F ? 1.0F : v);
    }

    private static float smoothstep(float x) {
        return x * x * (3.0F - 2.0F * x);
    }

    private static float easeOutCubic(float x) {
        float inv = 1.0F - x;
        return 1.0F - inv * inv * inv;
    }

    private static float easeInQuad(float x) {
        return x * x;
    }
}
