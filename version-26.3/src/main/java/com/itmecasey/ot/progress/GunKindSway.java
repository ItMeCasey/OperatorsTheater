package com.itmecasey.ot.progress;

/** The effects of the weapon skills: steadier sights while such a gun is in hand. */
final class GunKindSway {
    static final String PREFIX = "armory.sway.";

    private GunKindSway() {
    }

    static void provide() {
        for (String kind : new String[] {"pistol", "smg", "rifle", "marksman", "sniper", "shotgun", "machine_gun"}) {
            Skills.provide(PREFIX + kind);
        }
    }
}
