package com.itmecasey.ot.raid;

/**
 * The time raids are played at, which has nothing to do with the world's day. Times are minutes of a day, 0 being midnight. A map can be entered
 * at one of two: the first goes from 06:00 to 18:00 and begins again, the other is twelve hours later. Once a raid runs, its time just goes on.
 */
public final class RaidClock {
    private static final int DAY = 24 * 60;
    private static final int MORNING = 6 * 60;
    private static final int EVENING = 18 * 60;

    private RaidClock() {
    }

    /** What a raid starting now starts at. {@code rate} is game minutes per real minute. */
    public static int offered(long gameTicks, int rate, boolean night) {
        int first = MORNING + (int) (gameTicks * rate / 1200 % (DAY / 2));
        return night ? (first + DAY / 2) % DAY : first;
    }

    public static int after(int start, long ticks, int rate) {
        return (int) ((start + ticks * rate / 1200) % DAY);
    }

    public static boolean night(int minute) {
        return minute < MORNING || minute >= EVENING;
    }

    /** The game's clock ticks for this time, where 0 is 06:00 and a day is 24000. */
    public static long dayTicks(int minute) {
        return Math.floorMod(minute - MORNING, DAY) * 1000L / 60;
    }

    /** How fast the game's clock runs at this rate, in its ticks per server tick. */
    public static float dayRate(int rate) {
        return rate * 1000F / 60 / 1200;
    }

    public static String text(int minute) {
        return String.format("%02d:%02d", minute / 60, minute % 60);
    }
}
