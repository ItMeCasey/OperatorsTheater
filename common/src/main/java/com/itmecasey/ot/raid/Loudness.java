package com.itmecasey.ot.raid;

/** How a shot is classed by its caliber, and what a distance does to it. */
public final class Loudness {
    public enum Kind {
        PISTOL, RIFLE, SHOTGUN, HEAVY
    }

    /** What somebody does who hears something: go and fight, turn alert, or only take note. */
    public enum Band {
        NEAR, MIDDLE, FAR
    }

    private Loudness() {
    }

    /** By the caliber as Operator's Armory writes it. An unknown one is a rifle's. */
    public static Kind kind(String caliber) {
        if (caliber.startsWith(".338") || caliber.startsWith("12.7") || caliber.startsWith(".408") || caliber.startsWith(".50")) {
            return Kind.HEAVY;
        }
        if (caliber.contains("gauge")) {
            return Kind.SHOTGUN;
        }
        return switch (caliber) {
            case ".357 Magnum", ".45", "4.6x30", "5.8x21", "9x19" -> Kind.PISTOL;
            default -> Kind.RIFLE;
        };
    }

    public static Band band(double distance, double range, double near, double middle) {
        return distance <= range * near ? Band.NEAR : distance <= range * middle ? Band.MIDDLE : Band.FAR;
    }

    /** Ticks a sound needs over this many blocks, each a meter, at 343 meters a second. */
    public static int delay(double distance) {
        return (int) (distance * 20 / 343);
    }
}
