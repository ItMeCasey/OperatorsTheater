package com.itmecasey.ot.enemy;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ImpactAnimTest {
    @Test
    void zeroHurtTimeIsNeutral() {
        assertEquals(ImpactAnim.NEUTRAL, ImpactAnim.sample(0, 0, 0.0F));
        assertEquals(ImpactAnim.NEUTRAL, ImpactAnim.sample(42, 7, -1.0F));
        assertEquals(ImpactAnim.NEUTRAL, ImpactAnim.sample(42, 7, Float.NaN));
    }

    @Test
    void nonZeroFlinchWhenHurtAndDecaysSmoothly() {
        ImpactAnim.Pose peak = ImpactAnim.sample(1, 0, ImpactAnim.MAX_HURT_TIME);
        ImpactAnim.Pose mid = ImpactAnim.sample(1, 0, 5.0F);
        ImpactAnim.Pose end = ImpactAnim.sample(1, 0, 0.0F);

        assertNotEquals(ImpactAnim.NEUTRAL, peak);
        assertNotEquals(ImpactAnim.NEUTRAL, mid);
        assertEquals(ImpactAnim.NEUTRAL, end);
        assertTrue(Math.abs(peak.headX()) > Math.abs(mid.headX()));
        assertTrue(Math.abs(peak.torsoX()) > Math.abs(mid.torsoX()));
    }

    @Test
    void alternatesDirectionBySeedAndCycle() {
        ImpactAnim.Pose a = ImpactAnim.sample(0, 0, 8.0F);
        ImpactAnim.Pose b = ImpactAnim.sample(1, 0, 8.0F);
        ImpactAnim.Pose c = ImpactAnim.sample(0, 1, 8.0F);

        assertTrue(a.torsoY() * b.torsoY() < 0.0F, "opposite seeds should twist opposite ways");
        assertTrue(a.torsoY() * c.torsoY() < 0.0F, "consecutive hurt cycles should alternate twist");
        assertTrue(a.headY() * b.headY() < 0.0F);
    }
}
