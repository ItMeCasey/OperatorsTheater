package com.itmecasey.ot.safehouse;

/**
 * Pure bonus math for Safehouse stations, derived from {@code data/ot/safehouse_station/*.json} {@code effect} values.
 */
public final class StationBonuses {
    /** Timed stamina buff granted to a player (for example after claiming a Tier 3 Kitchen meal). */
    public record RaidBuff(float backMultiplier, int ticks) {
        public static final RaidBuff NONE = new RaidBuff(1.0f, 0);

        public boolean active() {
            return ticks > 0 && backMultiplier > 1.0f;
        }
    }

    private StationBonuses() {
    }

    /**
     * Bed stamina-return multiplier from {@code rested} (1.05 / 1.1 / 1.15), Tier 3 {@code stamina_back} (1.1),
     * and active Heating {@code comfort} multiplier. Never drops below {@code 1.0}.
     */
    public static double bedStaminaReturn(double rested, double staminaBack, double comfort) {
        double safeRested = Math.max(1.0, rested);
        double safeBack = Math.max(1.0, staminaBack);
        double safeComfort = Math.max(1.0, comfort);
        if (safeRested <= 1.0 && safeBack <= 1.0) {
            return 1.0;
        }
        return (1.0 + (safeRested - 1.0) * safeComfort) * safeBack;
    }

    /** Bed passive energy restored per minute inside the Safehouse, scaled by Heating {@code comfort}. */
    public static double bedEnergyPerMinute(double energyPerMinute, double comfort) {
        return Math.max(0.0, energyPerMinute) * Math.max(1.0, comfort);
    }

    /** Radio speed multiplier for Safehouse jobs and build timers. Always at least {@code 1.0}. */
    public static double radioWorkSpeed(double workSpeed) {
        return Math.max(1.0, workSpeed);
    }

    /** Number of bonus intel markers revealed on the raid map by the Radio station (T2: 1, T3: 9). */
    public static int radioMarks(double marks) {
        return Math.max(0, (int) Math.round(marks));
    }

    /** Kitchen meal recovery multiplier (T1: 1.2, T2/T3: 1.4). Always at least {@code 1.0}. */
    public static double kitchenMealFactor(double meal) {
        return Math.max(1.0, meal);
    }

    /** Timed raid stamina-return boost granted when collecting a Kitchen meal (T3: 1.1x for 20 minutes). */
    public static RaidBuff kitchenRaidBuff(double raidStamina, double raidMinutes) {
        if (raidStamina <= 1.0 || raidMinutes <= 0.0) {
            return RaidBuff.NONE;
        }
        int ticks = Math.max(0, (int) Math.round(raidMinutes * 60.0 * 20.0));
        return ticks == 0 ? RaidBuff.NONE : new RaidBuff((float) raidStamina, ticks);
    }

    /** Range aim sway multiplier (1.0 / 0.95 / 0.9). Values {@code <= 0} default to {@code 1.0}; clamped to {@code [0.5, 1.0]}. */
    public static double rangeSteady(double steady) {
        if (steady <= 0.0) {
            return 1.0;
        }
        return Math.clamp(steady, 0.5, 1.0);
    }

    /**
     * Deterministic bonus XP multiplier for Range target hits at higher tiers:
     * Tier 1 (Paper Target) is always {@code 1.0}; Tier 2 (Running Target) awards {@code 1.5x} on every 3rd hit;
     * Tier 3 (Moving Targets) awards {@code 1.5x} on every 2nd hit and {@code 2.0x} on every 4th hit.
     */
    public static double rangeHitBonus(int tier, int streak) {
        if (tier < 2 || streak <= 0) {
            return 1.0;
        }
        if (tier >= 3) {
            if (streak % 4 == 0) {
                return 2.0;
            }
            return streak % 2 == 0 ? 1.5 : 1.0;
        }
        return streak % 3 == 0 ? 1.5 : 1.0;
    }

    /**
     * Gym effort cost multiplier for {@code legs} and {@code arms} (lower is better, for OA {@code Armory.affect}).
     * Grows by {@code perDay} per completed session up to {@code most - 1.0}, then converts to {@code 1.0 / (1.0 + bonus)}.
     */
    public static double gymCostFactor(double most, double perDay, int sessions) {
        double cap = Math.max(0.0, most - 1.0);
        if (cap <= 0.0 || perDay <= 0.0 || sessions <= 0) {
            return 1.0;
        }
        double bonus = Math.min(cap, perDay * sessions);
        return 1.0 / (1.0 + bonus);
    }

    /** Extra carry weight bonus in kilograms from the Gym (T3: +5). */
    public static double gymCarryBonus(double carry) {
        return Math.max(0.0, carry);
    }

    /** Water station passive hydration restored per minute inside the Safehouse (T3: 2). */
    public static double waterHydrationPerMinute(double hydrationPerMinute) {
        return Math.max(0.0, hydrationPerMinute);
    }
}
