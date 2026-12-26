package com.itmecasey.ot.raid;

import java.util.Locale;

/**
 * Dual-slot live raid clock anchored to wall-clock epoch milliseconds, so client and server
 * stay naturally synchronized with zero polling packets.
 * The two slots always tick forward continuously at {@link #SPEED}x real time (matching Tarkov's
 * 7x clock) and remain strictly 12 hours ({@link #HALF_DAY_MINUTES} minutes) apart.
 */
public enum RaidTime {
    SLOT_A("a", 0),
    SLOT_B("b", RaidTime.HALF_DAY_MINUTES);

    /** Accelerated clock rate: 7 game seconds per real second (7 game minutes per real minute). */
    public static final int SPEED = 7;
    public static final int MINUTES_PER_DAY = 24 * 60;
    public static final int HALF_DAY_MINUTES = MINUTES_PER_DAY / 2;
    public static final long SECONDS_PER_DAY = 24L * 60L * 60L;
    public static final long HALF_DAY_SECONDS = SECONDS_PER_DAY / 2L;

    private final String id;
    private final int offsetMinutes;

    RaidTime(String id, int offsetMinutes) {
        this.id = id;
        this.offsetMinutes = offsetMinutes;
    }

    public String id() {
        return id;
    }

    public int offsetMinutes() {
        return offsetMinutes;
    }

    public String suffix() {
        return "@" + id;
    }

    /** Current base game second of day (0..86399) at the given wall-clock epoch ms. */
    public static int currentSecond(long epochMs) {
        long gameSeconds = Math.floorDiv(epochMs * SPEED, 1000L);
        return (int) Math.floorMod(gameSeconds, SECONDS_PER_DAY);
    }

    /** Game second of day (0..86399) for slot 0 (+0h) or slot 1 (+12h). */
    public static int slotSecond(int slot, long epochMs) {
        int base = currentSecond(epochMs);
        return slot == 1 ? (int) ((base + HALF_DAY_SECONDS) % SECONDS_PER_DAY) : base;
    }

    /** Current base game minute of day (0..1439) at the given wall-clock epoch ms. */
    public static int currentMinute(long epochMs) {
        return currentSecond(epochMs) / 60;
    }

    /** Game minute of day (0..1439) for slot 0 (+0h) or slot 1 (+12h), always exactly 12 hours apart. */
    public static int slotMinute(int slot, long epochMs) {
        int base = currentMinute(epochMs);
        return slot == 1 ? (base + HALF_DAY_MINUTES) % MINUTES_PER_DAY : base;
    }

    /** Game second of day (0..86399) for this slot at the given wall-clock epoch ms. */
    public int secondOfDay(long epochMs) {
        return slotSecond(ordinal(), epochMs);
    }

    /** Game minute of day (0..1439) for this slot at the given wall-clock epoch ms. */
    public int minuteOfDay(long epochMs) {
        return slotMinute(ordinal(), epochMs);
    }

    /** Converts a minute-of-day (0..1439) to Minecraft dayTime tick (00:00 -> 18000, 06:00 -> 0, 12:00 -> 6000, 18:00 -> 12000). */
    public static long dayTickForMinute(int minuteOfDay) {
        return Math.floorMod(minuteOfDay - 360, MINUTES_PER_DAY) * 1000L / 60L;
    }

    /** Returns the Minecraft dayTime tick for this slot at the given wall-clock epoch ms. */
    public long dayTick(long epochMs) {
        return dayTickForMinute(minuteOfDay(epochMs));
    }

    /** Whether the given minute-of-day is considered night by {@link RaidClock}. */
    public static boolean night(int minuteOfDay) {
        return RaidClock.night(Math.floorMod(minuteOfDay, MINUTES_PER_DAY));
    }

    /** Whether this slot is currently in night time. */
    public boolean night(long epochMs) {
        return night(minuteOfDay(epochMs));
    }

    /** Short phase label ({@code DAWN}, {@code DAY}, {@code DUSK}, or {@code NIGHT}) for the given minute-of-day. */
    public static String phase(int minuteOfDay) {
        int m = Math.floorMod(minuteOfDay, MINUTES_PER_DAY);
        if (m >= 5 * 60 && m < 8 * 60) {
            return "DAWN";
        }
        if (m >= 8 * 60 && m < 17 * 60) {
            return "DAY";
        }
        if (m >= 17 * 60 && m < 20 * 60) {
            return "DUSK";
        }
        return "NIGHT";
    }

    /** Formats a minute-of-day (0..1439) as {@code HH:mm}. */
    public static String formatClock(int minuteOfDay) {
        int m = Math.floorMod(minuteOfDay, MINUTES_PER_DAY);
        return String.format(Locale.ROOT, "%02d:%02d", m / 60, m % 60);
    }

    /** Formats a second-of-day (0..86399) as {@code HH:mm:ss}. */
    public static String formatClockWithSeconds(int secondOfDay) {
        int s = (int) Math.floorMod(secondOfDay, SECONDS_PER_DAY);
        int h = s / 3600;
        int m = (s % 3600) / 60;
        int sec = s % 60;
        return String.format(Locale.ROOT, "%02d:%02d:%02d", h, m, sec);
    }

    /** Looks up a slot by id, supporting legacy preset ids ({@code dawn}/{@code day}/{@code dusk}/{@code night}). */
    public static RaidTime byId(String id) {
        if (id == null || id.isBlank()) {
            return SLOT_A;
        }
        return switch (id.trim().toLowerCase(Locale.ROOT)) {
            case "b", "slot_b", "alt", "night", "dusk" -> SLOT_B;
            default -> SLOT_A;
        };
    }

    public static RaidTime byOrdinal(int ordinal) {
        return ordinal == 1 ? SLOT_B : SLOT_A;
    }

    /** Strips any {@code @time} suffix from a lobby map key. */
    public static String stripSuffix(String key) {
        if (key == null) {
            return "";
        }
        int at = key.lastIndexOf('@');
        return at >= 0 ? key.substring(0, at) : key;
    }

    /** Parses the {@link RaidTime} slot encoded in a lobby map key, defaulting to {@link #SLOT_A}. */
    public static RaidTime fromKey(String key) {
        if (key == null) {
            return SLOT_A;
        }
        int at = key.lastIndexOf('@');
        if (at < 0 || at + 1 >= key.length()) {
            return SLOT_A;
        }
        return byId(key.substring(at + 1));
    }

    /** Encodes a map id and chosen slot as a lobby map key. */
    public static String withTime(String mapId, RaidTime time) {
        return stripSuffix(mapId) + (time == null ? SLOT_A : time).suffix();
    }
}
