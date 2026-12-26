package com.itmecasey.ot.enemy;

import java.util.Locale;
import java.util.Random;

/**
 * Pure-Java helper assigning realistic per-item wear based on NPC faction.
 * {@code wear = 0.0} is pristine (100% durability); {@code wear = 1.0} is broken (0% durability).
 */
public final class GearWear {
    /** Inclusive wear bounds {@code [minWear, maxWear]} in {@code [0, 1]}. */
    public record Range(float minWear, float maxWear) {
        public Range {
            minWear = clamp(minWear);
            maxWear = clamp(maxWear);
            if (maxWear < minWear) {
                float swap = minWear;
                minWear = maxWear;
                maxWear = swap;
            }
        }

        public float minDurability() {
            return 1.0F - maxWear;
        }

        public float maxDurability() {
            return 1.0F - minWear;
        }
    }

    /** Civilian scavengers: 35%-65% durability (wear 0.35..0.65). */
    public static final Range SCAV = new Range(0.35F, 0.65F);
    /** Regulars (crow, warden, black_guard): 55%-85% durability (wear 0.15..0.45). */
    public static final Range REGULAR = new Range(0.15F, 0.45F);
    /** Elites (foreman_guard, varga_guard, operator, bosses): 70%-95% durability (wear 0.05..0.30). */
    public static final Range ELITE = new Range(0.05F, 0.30F);

    private GearWear() {
    }

    /** Clamps wear to {@code [0, 1]}. NaN becomes 0. */
    public static float clamp(float wear) {
        if (Float.isNaN(wear)) {
            return 0.0F;
        }
        return Math.max(0.0F, Math.min(1.0F, wear));
    }

    /** Returns the wear range for the given faction or NPC gear table id. */
    public static Range rangeFor(String factionId) {
        if (factionId == null || factionId.isBlank()) {
            return REGULAR;
        }
        return switch (factionId.trim().toLowerCase(Locale.ROOT)) {
            case "stray", "strays" -> SCAV;
            case "crow", "crows", "warden", "wardens", "black_guard" -> REGULAR;
            case "foreman_guard", "varga_guard", "operator", "operators",
                 "foreman", "varga", "jack", "ruth", "dean", "sexton",
                 "widow", "powderman", "conductor", "marlowes", "church",
                 "hunter", "hunters" -> ELITE;
            default -> REGULAR;
        };
    }

    /** Rolls a wear value within the faction's range using the supplied {@link Random}. */
    public static float roll(String factionId, Random random) {
        Range range = rangeFor(factionId);
        return clamp(range.minWear() + random.nextFloat() * (range.maxWear() - range.minWear()));
    }

    /** Deterministically rolls a wear value for a faction and seed. */
    public static float roll(String factionId, long seed) {
        return roll(factionId, new Random(seed));
    }
}
