package com.itmecasey.ot.safehouse;

import java.util.List;

/** Pure policy and verified item definitions for the one-time Day-1 Raid starter loadout (placed in Stash, no radio). */
public final class StarterPolicy {
    public record Entry(String id, int count) {
    }

    public static final String PRIMARY_BUILD = "iw4_irons";
    public static final String PRIMARY_MAG = "oa:iw4_magazine";
    public static final int PRIMARY_MAG_COUNT = 3;
    public static final String PRIMARY_ROUND = "oa:round_556_fmj";
    public static final int PRIMARY_AMMO_BOX_ROUNDS = 60;

    public static final String SECONDARY_PRIMARY_BUILD = "m9k";
    public static final String SECONDARY_PRIMARY_MAG = "oa:m9k_magazine";
    public static final int SECONDARY_PRIMARY_MAG_COUNT = 2;
    public static final String SECONDARY_PRIMARY_ROUND = "oa:round_9_fmj";
    public static final int SECONDARY_PRIMARY_AMMO_BOX_ROUNDS = 60;

    public static final String SIDEARM_BUILD = "m9c";
    public static final String SIDEARM_MAG = "oa:m9c_magazine";
    public static final int SIDEARM_MAG_COUNT = 2;
    public static final String SIDEARM_ROUND = "oa:round_9_fmj";
    public static final int AMMO_BOX_ROUNDS = 50;

    public static final String AMMO_BOX = "oa:ammo_box";
    public static final String RIG = "oa:light_rig";

    public static final List<Entry> GEAR = List.of(
        new Entry("oa:bump_helmet", 1),
        new Entry("oa:flak_vest", 2),
        new Entry("oa:ear_protection", 1),
        new Entry(RIG, 1),
        new Entry("oa:day_pack", 1),
        new Entry("oa:grenade_flash", 2)
    );

    public static final List<Entry> MEDICAL_AND_RATIONS = List.of(
        new Entry("oi:bandage", 4),
        new Entry("oi:pressure_bandage", 2),
        new Entry("oi:clotting_gauze", 2),
        new Entry("oi:splint", 2),
        new Entry("oi:painkillers", 2),
        new Entry("oi:salve", 1),
        new Entry("oi:water_bottle", 3),
        new Entry("oi:field_ration", 3)
    );

    /** Fifty Banded Notes (50 x 100 = 5,000 Draks). */
    public static final Entry SCRIP = new Entry("oe:notes", 50);

    private StarterPolicy() {
    }

    /** True only when entering the player's own Safehouse for the first time in a Raid world. */
    public static boolean shouldGrant(boolean raidWorld, boolean isOwner, boolean starterGiven) {
        return raidWorld && isOwner && !starterGiven;
    }
}
