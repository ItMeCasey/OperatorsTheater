package com.itmecasey.ot.enemy;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DeathAnimTest {
    @Test
    void zeroProgressIsNeutral() {
        for (int seed = 0; seed < 8; seed++) {
            assertEquals(DeathAnim.NEUTRAL, DeathAnim.sample(seed, 0.0F));
            assertEquals(DeathAnim.NEUTRAL, DeathAnim.sample(seed, -0.5F));
            assertEquals(DeathAnim.NEUTRAL, DeathAnim.sample(seed, Float.NaN));
        }
    }

    @Test
    void progressClampsCleanly() {
        assertEquals(0.0F, DeathAnim.progress(0.0F));
        assertEquals(0.0F, DeathAnim.progress(-2.0F));
        assertTrue(DeathAnim.progress(9.0F) > 0.4F && DeathAnim.progress(9.0F) < 0.6F);
        assertEquals(1.0F, DeathAnim.progress(DeathAnim.SETTLE_TICKS));
        assertEquals(1.0F, DeathAnim.progress(100.0F));
    }

    @Test
    void deterministicPerSeed() {
        for (int seed = -5; seed < 12; seed++) {
            assertEquals(DeathAnim.sample(seed, 0.37F), DeathAnim.sample(seed, 0.37F));
            assertEquals(DeathAnim.sample(seed, 1.0F), DeathAnim.sample(seed, 1.0F));
        }
    }

    @Test
    void allFourVariantsAreDistinctAndFinite() {
        DeathAnim.Pose[] mid = new DeathAnim.Pose[DeathAnim.VARIANT_COUNT];
        DeathAnim.Pose[] end = new DeathAnim.Pose[DeathAnim.VARIANT_COUNT];
        for (int v = 0; v < DeathAnim.VARIANT_COUNT; v++) {
            mid[v] = DeathAnim.sample(v, 0.5F);
            end[v] = DeathAnim.sample(v, 1.0F);
            assertFiniteAndBounded(mid[v]);
            assertFiniteAndBounded(end[v]);
        }
        for (int a = 0; a < DeathAnim.VARIANT_COUNT; a++) {
            for (int b = a + 1; b < DeathAnim.VARIANT_COUNT; b++) {
                assertNotEquals(mid[a], mid[b], "mid poses should differ for variants " + a + " and " + b);
                assertNotEquals(end[a], end[b], "end poses should differ for variants " + a + " and " + b);
            }
        }
    }

    private static void assertFiniteAndBounded(DeathAnim.Pose p) {
        float[] degs = {p.bodyPitchDeg(), p.bodyYawDeg(), p.bodyRollDeg()};
        for (float d : degs) {
            assertTrue(Float.isFinite(d) && Math.abs(d) <= 180.0F, "bad angle deg: " + d);
        }
        assertTrue(Float.isFinite(p.bodyDrop()) && p.bodyDrop() <= 0.05F && p.bodyDrop() >= -1.5F, "bad drop: " + p.bodyDrop());
        float[] rads = {
            p.headX(), p.headY(),
            p.leftArmX(), p.leftArmZ(), p.rightArmX(), p.rightArmZ(),
            p.leftLegX(), p.leftLegZ(), p.rightLegX(), p.rightLegZ()
        };
        for (float r : rads) {
            assertTrue(Float.isFinite(r) && Math.abs(r) <= (float) Math.PI, "bad limb rad: " + r);
        }
    }
}
