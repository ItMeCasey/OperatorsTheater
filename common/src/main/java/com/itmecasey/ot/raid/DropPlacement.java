package com.itmecasey.ot.raid;

/** Pure placement math for Tarkov-style drop-to-ground in Raid worlds. */
public final class DropPlacement {
    /** How far ahead of the player's eyes to place a dropped item. */
    public static final double MAX_REACH = 2.0;
    /** Offset away from a hit block face so the dropped item never clips into a wall or floor. */
    public static final double WALL_BACKOFF = 0.25;
    /** How far below the candidate point to search for solid ground. */
    public static final double MAX_DROP_SEARCH = 8.0;
    /** Small upward lift above the solid surface so the resting item does not sink or z-fight. */
    public static final double SURFACE_OFFSET = 0.05;

    /** A world-space point where a dropped item should rest. */
    public record Point(double x, double y, double z) {
    }

    private DropPlacement() {
    }

    /**
     * Computes the starting point for the downward ground snap. If the look ray hit a block within reach, backs off slightly
     * along its normal; otherwise projects forward along the look vector.
     */
    public static Point candidate(
        double eyeX, double eyeY, double eyeZ,
        double lookX, double lookY, double lookZ,
        double maxReach,
        boolean hitBlock,
        double hitX, double hitY, double hitZ,
        double normalX, double normalY, double normalZ
    ) {
        if (hitBlock) {
            return new Point(
                hitX + normalX * WALL_BACKOFF,
                hitY + normalY * WALL_BACKOFF,
                hitZ + normalZ * WALL_BACKOFF
            );
        }
        double len = Math.sqrt(lookX * lookX + lookY * lookY + lookZ * lookZ);
        if (len <= 1e-6) {
            return new Point(eyeX, eyeY, eyeZ);
        }
        double scale = Math.max(0.0, maxReach) / len;
        return new Point(
            eyeX + lookX * scale,
            eyeY + lookY * scale,
            eyeZ + lookZ * scale
        );
    }

    /**
     * Resolves the final resting position for a dropped item. Uses the snapped ground surface when one was found; otherwise
     * falls back safely to the player's feet surface.
     */
    public static Point resolve(
        double candX, double candZ,
        boolean foundGround, double groundY,
        double feetX, double feetY, double feetZ
    ) {
        if (foundGround) {
            return new Point(candX, groundY + SURFACE_OFFSET, candZ);
        }
        return new Point(feetX, feetY + SURFACE_OFFSET, feetZ);
    }
}
