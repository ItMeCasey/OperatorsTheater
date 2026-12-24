package com.itmecasey.ot.map;

/**
 * Where the copies of a map sit in its dimension: square plots on a spiral around the middle, so that the ones in use stay close to
 * it. All numbers are in chunks.
 */
public final class Plots {
    /** Side of a plot. */
    public static final int SIZE = 256;
    /** Side of the largest map: 2048 blocks. */
    public static final int LARGEST_MAP = 128;
    /** From the edge of a plot to the map in it. Two maps are never closer than twice this. */
    public static final int MARGIN = 64;

    private Plots() {
    }

    /** Lowest chunk x of the map in this plot. */
    public static int mapX(int plot) {
        return cell(plot)[0] * SIZE + MARGIN;
    }

    /** Lowest chunk z of the map in this plot. */
    public static int mapZ(int plot) {
        return cell(plot)[1] * SIZE + MARGIN;
    }

    /** The plot a chunk is in. */
    public static int at(int chunkX, int chunkZ) {
        return index(Math.floorDiv(chunkX, SIZE), Math.floorDiv(chunkZ, SIZE));
    }

    static int[] cell(int plot) {
        if (plot < 0) {
            throw new IllegalArgumentException("Plot " + plot);
        }
        if (plot == 0) {
            return new int[] {0, 0};
        }
        int ring = (int) Math.ceil((Math.sqrt(plot + 1.0) - 1) / 2);
        int inRing = plot - (2 * ring - 1) * (2 * ring - 1);
        int along = inRing % (2 * ring);
        return switch (inRing / (2 * ring)) {
            case 0 -> new int[] {ring, along - ring + 1};
            case 1 -> new int[] {ring - 1 - along, ring};
            case 2 -> new int[] {-ring, ring - 1 - along};
            default -> new int[] {along - ring + 1, -ring};
        };
    }

    static int index(int x, int z) {
        int ring = Math.max(Math.abs(x), Math.abs(z));
        if (ring == 0) {
            return 0;
        }
        int first = (2 * ring - 1) * (2 * ring - 1);
        if (x == ring && z > -ring) {
            return first + z + ring - 1;
        }
        if (z == ring) {
            return first + 2 * ring + ring - 1 - x;
        }
        if (x == -ring) {
            return first + 4 * ring + ring - 1 - z;
        }
        return first + 6 * ring + x + ring - 1;
    }
}
