package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class PlaceStateTest {
    private static final double EPS = 1e-6;

    @Test
    void withinRadiusChecks3dDistance() {
        assertTrue(PlaceState.withinRadius(10, 64, 10, 10, 64, 10, PlaceState.DEFAULT_RADIUS));
        assertTrue(PlaceState.withinRadius(13.5, 64, 10, 10, 64, 10, PlaceState.DEFAULT_RADIUS));
        assertFalse(PlaceState.withinRadius(13.6, 64, 10, 10, 64, 10, PlaceState.DEFAULT_RADIUS));
        assertFalse(PlaceState.withinRadius(10, 68, 10, 10, 64, 10, PlaceState.DEFAULT_RADIUS));
        assertFalse(PlaceState.withinRadius(10, 64, 10, 10, 64, 10, 0));
    }

    @Test
    void shouldCancelOnDeathOrMovePastCancelDistance() {
        assertFalse(PlaceState.shouldCancel(12, 64, 10, 10, 64, 10, PlaceState.CANCEL_DISTANCE, true));
        assertFalse(PlaceState.shouldCancel(14.5, 64, 10, 10, 64, 10, PlaceState.CANCEL_DISTANCE, true));
        assertTrue(PlaceState.shouldCancel(14.6, 64, 10, 10, 64, 10, PlaceState.CANCEL_DISTANCE, true));
        assertTrue(PlaceState.shouldCancel(10, 64, 10, 10, 64, 10, PlaceState.CANCEL_DISTANCE, false));
    }

    @Test
    void stepTransitionsTickCancelAndComplete() {
        assertEquals(PlaceState.Step.TICKING, PlaceState.step(1, PlaceState.PLANT_TICKS, false));
        assertEquals(PlaceState.Step.TICKING, PlaceState.step(99, PlaceState.PLANT_TICKS, false));
        assertEquals(PlaceState.Step.COMPLETE, PlaceState.step(100, PlaceState.PLANT_TICKS, false));
        assertEquals(PlaceState.Step.COMPLETE, PlaceState.step(105, PlaceState.PLANT_TICKS, false));
        assertEquals(PlaceState.Step.CANCELLED, PlaceState.step(50, PlaceState.PLANT_TICKS, true));
        assertEquals(PlaceState.Step.CANCELLED, PlaceState.step(100, PlaceState.PLANT_TICKS, true));
    }

    @Test
    void progressAndSecondsLeftClampCleanly() {
        assertEquals(0.0, PlaceState.progress(0, 100), EPS);
        assertEquals(0.5, PlaceState.progress(50, 100), EPS);
        assertEquals(1.0, PlaceState.progress(100, 100), EPS);
        assertEquals(1.0, PlaceState.progress(150, 100), EPS);
        assertEquals(1.0, PlaceState.progress(0, 0), EPS);

        assertEquals(5.0, PlaceState.secondsLeft(0, 100), EPS);
        assertEquals(2.5, PlaceState.secondsLeft(50, 100), EPS);
        assertEquals(0.0, PlaceState.secondsLeft(100, 100), EPS);
        assertEquals(0.0, PlaceState.secondsLeft(120, 100), EPS);
    }

    @Test
    void placementKeyNormalizesCaseAndWhitespace() {
        assertEquals("valley_gate|minecraft:beacon", PlaceState.placementKey(" Valley_Gate ", "Minecraft:Beacon"));
        assertEquals(
            PlaceState.placementKey("NORTH_ROAD", "oe:marker"),
            PlaceState.placementKey("north_road", "oe:marker")
        );
    }

    @Test
    void progressBarAndLooksPlaceable() {
        assertEquals("[----------]", PlaceState.progressBar(0.0, 10));
        assertEquals("[=====-----]", PlaceState.progressBar(0.5, 10));
        assertEquals("[==========]", PlaceState.progressBar(1.0, 10));
        assertEquals("", PlaceState.progressBar(0.5, 0));

        assertTrue(PlaceState.looksPlaceable("beacon"));
        assertTrue(PlaceState.looksPlaceable("signal_marker"));
        assertTrue(PlaceState.looksPlaceable("wifi_jammer"));
        assertTrue(PlaceState.looksPlaceable("ms2000_tracker"));
        assertFalse(PlaceState.looksPlaceable("m4a1"));
        assertFalse(PlaceState.looksPlaceable("bandage"));
    }
}
