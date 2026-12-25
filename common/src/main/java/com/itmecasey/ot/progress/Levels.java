package com.itmecasey.ot.progress;

/** Level n of a skill takes n times its base on top of the level before. */
public final class Levels {
    private Levels() {
    }

    /** All the experience needed to stand at a level. */
    public static double total(int level, int base) {
        return base * level * (level + 1) / 2.0;
    }

    public static int level(double xp, int base, int max) {
        int level = 0;
        while (level < max && xp >= total(level + 1, base)) {
            level++;
        }
        return level;
    }
}
