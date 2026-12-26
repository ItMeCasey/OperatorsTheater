package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class ProximityFadeTest {
    @Test
    void fullVolumeInsideRadiusAndZeroAtOrBeyondMaxDistance() {
        assertEquals(0.6F, ProximityFade.targetVolume(0.0, 10.0, 60.0, 0.6F), 1e-6F);
        assertEquals(0.6F, ProximityFade.targetVolume(10.0, 10.0, 60.0, 0.6F), 1e-6F);
        assertEquals(0.0F, ProximityFade.targetVolume(60.0, 10.0, 60.0, 0.6F), 1e-6F);
        assertEquals(0.0F, ProximityFade.targetVolume(120.0, 10.0, 60.0, 0.6F), 1e-6F);
        assertEquals(0.0F, ProximityFade.targetVolume(Double.POSITIVE_INFINITY, 10.0, 60.0, 0.6F), 1e-6F);
    }

    @Test
    void rampIsSmoothMonotonicAndClamped() {
        float prev = 0.6F;
        for (int d = 10; d <= 60; d += 5) {
            float v = ProximityFade.targetVolume(d, 10.0, 60.0, 0.6F);
            assertFalse(Float.isNaN(v));
            assertTrue(v >= 0.0F && v <= 0.6F);
            assertTrue(v <= prev + 1e-6F);
            prev = v;
        }
        assertEquals(0.3F, ProximityFade.targetVolume(35.0, 10.0, 60.0, 0.6F), 1e-6F);
    }

    @Test
    void handlesNanAndDegenerateRanges() {
        assertEquals(0.0F, ProximityFade.targetVolume(Double.NaN, 10.0, 60.0, 0.6F), 1e-6F);
        assertEquals(0.0F, ProximityFade.targetVolume(5.0, 10.0, 60.0, Float.NaN), 1e-6F);
        assertEquals(0.0F, ProximityFade.targetVolume(5.0, 10.0, 60.0, 0.0F), 1e-6F);
        assertEquals(0.6F, ProximityFade.targetVolume(5.0, 10.0, 10.0, 0.6F), 1e-6F);
        assertEquals(0.0F, ProximityFade.targetVolume(11.0, 10.0, 10.0, 0.6F), 1e-6F);
    }

    @Test
    void smoothStepApproachesTargetWithoutOvershoot() {
        assertEquals(0.025F, ProximityFade.smoothStep(0.0F, 0.6F, 0.025F), 1e-6F);
        assertEquals(0.6F, ProximityFade.smoothStep(0.59F, 0.6F, 0.025F), 1e-6F);
        assertEquals(0.0F, ProximityFade.smoothStep(0.01F, 0.0F, 0.025F), 1e-6F);
        assertEquals(0.025F, ProximityFade.smoothStep(Float.NaN, 0.5F, 0.025F), 1e-6F);
        assertEquals(0.2F, ProximityFade.smoothStep(0.2F, 0.6F, 0.0F), 1e-6F);
    }

    @Test
    void nearestPointDistanceFindsClosestTurbine() {
        double[][] turbines = {{90.5, 66.0, 258.5}, {108.5, 66.0, 258.5}, {126.5, 66.0, 258.5}};
        assertEquals(0.0, ProximityFade.nearestPointDistance(108.5, 66.0, 258.5, turbines), 1e-6);
        assertEquals(5.0, ProximityFade.nearestPointDistance(90.5, 66.0, 263.5, turbines), 1e-6);
        assertTrue(Double.isInfinite(ProximityFade.nearestPointDistance(0, 0, 0, new double[0][0])));
    }
}
