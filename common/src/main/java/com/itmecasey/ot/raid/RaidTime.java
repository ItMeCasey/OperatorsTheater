package com.itmecasey.ot.raid;

import java.util.Locale;

/**
 * Tactical time-of-day presets selectable when deploying to a raid.
 * Each preset carries a display clock label, exact Minecraft dayTime tick, and minute-of-day.
 */
public enum RaidTime {
    DAWN("dawn", "06:00", 23000L, 6 * 60),
    DAY("day", "12:00", 6000L, 12 * 60),
    DUSK("dusk", "18:00", 12500L, 18 * 60),
    NIGHT("night", "00:00", 18000L, 0);

    private final String id;
    private final String clock;
    private final long dayTick;
    private final int minuteOfDay;

    RaidTime(String id, String clock, long dayTick, int minuteOfDay) {
        this.id = id;
        this.clock = clock;
        this.dayTick = dayTick;
        this.minuteOfDay = minuteOfDay;
    }

    public String id() {
        return id;
    }

    public String clock() {
        return clock;
    }

    public long dayTick() {
        return dayTick;
    }

    public int minuteOfDay() {
        return minuteOfDay;
    }

    public boolean night() {
        return RaidClock.night(minuteOfDay);
    }

    public String suffix() {
        return "@" + id;
    }

    public String label() {
        return name() + " " + clock;
    }

    public static RaidTime byId(String id) {
        if (id == null || id.isBlank()) {
            return DAY;
        }
        String clean = id.trim().toLowerCase(Locale.ROOT);
        for (RaidTime value : values()) {
            if (value.id.equals(clean)) {
                return value;
            }
        }
        return DAY;
    }

    public static RaidTime byOrdinal(int ordinal) {
        RaidTime[] all = values();
        if (ordinal < 0 || ordinal >= all.length) {
            return DAY;
        }
        return all[ordinal];
    }

    /** Strips any {@code @time} suffix from a lobby map key. */
    public static String stripSuffix(String key) {
        if (key == null) {
            return "";
        }
        int at = key.lastIndexOf('@');
        return at >= 0 ? key.substring(0, at) : key;
    }

    /** Parses the {@link RaidTime} encoded in a lobby map key, defaulting to {@link #DAY}. */
    public static RaidTime fromKey(String key) {
        if (key == null) {
            return DAY;
        }
        int at = key.lastIndexOf('@');
        if (at < 0 || at + 1 >= key.length()) {
            return DAY;
        }
        return byId(key.substring(at + 1));
    }

    /** Encodes a map id and chosen preset as a lobby map key. */
    public static String withTime(String mapId, RaidTime time) {
        return stripSuffix(mapId) + (time == null ? DAY : time).suffix();
    }
}
