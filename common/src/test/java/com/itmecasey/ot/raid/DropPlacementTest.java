package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class DropPlacementTest {
    private static final double EPS = 1e-6;

    @Test
    void candidateBacksOffAlongHitNormal() {
        DropPlacement.Point wall = DropPlacement.candidate(
            0, 1.6, 0,
            1, 0, 0,
            DropPlacement.MAX_REACH,
            true,
            1.5, 1.6, 0,
            -1, 0, 0
        );
        assertEquals(1.25, wall.x(), EPS);
        assertEquals(1.6, wall.y(), EPS);
        assertEquals(0.0, wall.z(), EPS);

        DropPlacement.Point floor = DropPlacement.candidate(
            0, 1.6, 0,
            0, -1, 0,
            DropPlacement.MAX_REACH,
            true,
            0.5, 0.0, 0.5,
            0, 1, 0
        );
        assertEquals(0.5, floor.x(), EPS);
        assertEquals(DropPlacement.WALL_BACKOFF, floor.y(), EPS);
        assertEquals(0.5, floor.z(), EPS);
    }

    @Test
    void candidateProjectsAlongNormalizedLookWhenNoHit() {
        DropPlacement.Point point = DropPlacement.candidate(
            2, 1.6, 3,
            3, 0, 4,
            2.0,
            false,
            0, 0, 0,
            0, 0, 0
        );
        assertEquals(2.0 + 1.2, point.x(), EPS);
        assertEquals(1.6, point.y(), EPS);
        assertEquals(3.0 + 1.6, point.z(), EPS);
    }

    @Test
    void candidateFallsBackToEyeWhenLookVectorIsZero() {
        DropPlacement.Point point = DropPlacement.candidate(
            1, 2, 3,
            0, 0, 0,
            2.0,
            false,
            0, 0, 0,
            0, 0, 0
        );
        assertEquals(1.0, point.x(), EPS);
        assertEquals(2.0, point.y(), EPS);
        assertEquals(3.0, point.z(), EPS);
    }

    @Test
    void resolveUsesSnappedGroundWhenFound() {
        DropPlacement.Point placed = DropPlacement.resolve(1.2, 3.4, true, 64.0, 0.0, 65.0, 0.0);
        assertEquals(1.2, placed.x(), EPS);
        assertEquals(64.0 + DropPlacement.SURFACE_OFFSET, placed.y(), EPS);
        assertEquals(3.4, placed.z(), EPS);
    }

    @Test
    void resolveFallsBackToFeetWhenNoGroundFound() {
        DropPlacement.Point placed = DropPlacement.resolve(10.0, 20.0, false, -64.0, 4.0, 70.0, 5.0);
        assertEquals(4.0, placed.x(), EPS);
        assertEquals(70.0 + DropPlacement.SURFACE_OFFSET, placed.y(), EPS);
        assertEquals(5.0, placed.z(), EPS);
    }
}
