package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RadarMathTest {
    private static final double EPS = 1e-6;

    @Test
    void relativeAngleMatchesMinecraftYawConvention() {
        // yaw 0 faces +Z (South): straight ahead is +Z, right is -X (West), left is +X (East), behind is -Z
        assertEquals(0.0, RadarMath.relativeAngleRadians(0, 0, 5), EPS);
        assertEquals(Math.PI / 2, RadarMath.relativeAngleRadians(0, -5, 0), EPS);
        assertEquals(-Math.PI / 2, RadarMath.relativeAngleRadians(0, 5, 0), EPS);
        assertEquals(Math.PI, Math.abs(RadarMath.relativeAngleRadians(0, 0, -5)), EPS);

        // yaw 90 faces -X (West): straight ahead is -X, right is -Z (North)
        assertEquals(0.0, RadarMath.relativeAngleRadians(90, -4, 0), EPS);
        assertEquals(Math.PI / 2, RadarMath.relativeAngleRadians(90, 0, -4), EPS);

        // yaw 180 faces -Z (North): straight ahead is -Z, right is +X (East)
        assertEquals(0.0, RadarMath.relativeAngleRadians(180, 0, -6), EPS);
        assertEquals(Math.PI / 2, RadarMath.relativeAngleRadians(180, 6, 0), EPS);
    }

    @Test
    void proximityClampsToUnitInterval() {
        assertEquals(1.0, RadarMath.proximity(0, 14), EPS);
        assertEquals(0.5, RadarMath.proximity(7, 14), EPS);
        assertEquals(0.0, RadarMath.proximity(14, 14), EPS);
        assertEquals(0.0, RadarMath.proximity(25, 14), EPS);
        assertEquals(1.0, RadarMath.proximity(-2, 14), EPS);
        assertEquals(0.0, RadarMath.proximity(5, 0), EPS);
    }

    @Test
    void pulseAndAlphaTightenAndBrightenWhenCloser() {
        assertTrue(RadarMath.pulseSpeed(0.9) > RadarMath.pulseSpeed(0.1));
        assertTrue(RadarMath.alpha(0.9) > RadarMath.alpha(0.1));
        assertTrue(RadarMath.pulseRadius(14, 0.2, 0.5) >= 14.0);
        assertTrue(RadarMath.pulseRadius(14, 0.9, 0.0) == 14.0);
    }
}
