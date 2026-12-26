package com.itmecasey.ot.safehouse;

import java.util.List;

/** Pure policy and verified item definitions for the one-time Day-1 Raid starter loadout. */
public final class StarterPolicy {
    public record Entry(String id, int count) {
    }

    public static final String SIDEARM_BUILD = "m9c";
    public static final String SIDEARM_MAG = "oa:m9c_magazine";
    public static final int SIDEARM_MAG_COUNT = 2;
    public static final String SIDEARM_ROUND = "oa:round_9_fmj";
    public static final String AMMO_BOX = "oa:ammo_box";
    public static final int AMMO_BOX_ROUNDS = 50;
    public static final String RIG = "oa:light_rig";

    public static final List<Entry> MEDICAL_AND_RATIONS = List.of(
        new Entry("oi:bandage", 2),
        new Entry("oi:painkillers", 1),
        new Entry("oi:water_bottle", 2),
        new Entry("oi:field_ration", 2)
    );

    /** Five Banded Notes (5 x 100 = 500 scrip). */
    public static final Entry SCRIP = new Entry("oe:notes", 5);

    private StarterPolicy() {
    }

    /** True only when entering the player's own Safehouse for the first time in a Raid world. */
    public static boolean shouldGrant(boolean raidWorld, boolean isOwner, boolean starterGiven) {
        return raidWorld && isOwner && !starterGiven;
    }
}
