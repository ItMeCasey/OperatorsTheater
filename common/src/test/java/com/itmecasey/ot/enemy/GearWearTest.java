package com.itmecasey.ot.enemy;

import java.util.List;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class GearWearTest {
    @Test
    void strayDurabilityIsWithin35To65Percent() {
        for (String id : List.of("stray", "strays", "STRAY")) {
            GearWear.Range range = GearWear.rangeFor(id);
            assertEquals(0.35F, range.minWear(), 1e-6F);
            assertEquals(0.65F, range.maxWear(), 1e-6F);
            for (long seed = 0; seed < 200; seed++) {
                float wear = GearWear.roll(id, seed);
                float durability = 1.0F - wear;
                assertTrue(wear >= 0.35F && wear <= 0.65F, id + " wear out of range: " + wear);
                assertTrue(durability >= 0.35F && durability <= 0.65F, id + " durability out of range: " + durability);
            }
        }
    }

    @Test
    void regularDurabilityIsWithin55To85Percent() {
        for (String id : List.of("crow", "crows", "warden", "wardens", "black_guard")) {
            GearWear.Range range = GearWear.rangeFor(id);
            assertEquals(0.15F, range.minWear(), 1e-6F);
            assertEquals(0.45F, range.maxWear(), 1e-6F);
            for (long seed = 0; seed < 200; seed++) {
                float wear = GearWear.roll(id, seed);
                float durability = 1.0F - wear;
                assertTrue(wear >= 0.15F && wear <= 0.45F, id + " wear out of range: " + wear);
                assertTrue(durability >= 0.55F && durability <= 0.85F, id + " durability out of range: " + durability);
            }
        }
    }

    @Test
    void eliteAndBossDurabilityIsWithin70To95Percent() {
        for (String id : List.of("foreman_guard", "varga_guard", "operator", "operators", "foreman", "varga", "jack", "ruth", "dean", "sexton", "widow", "powderman", "conductor")) {
            GearWear.Range range = GearWear.rangeFor(id);
            assertEquals(0.05F, range.minWear(), 1e-6F);
            assertEquals(0.30F, range.maxWear(), 1e-6F);
            for (long seed = 0; seed < 200; seed++) {
                float wear = GearWear.roll(id, seed);
                float durability = 1.0F - wear;
                assertTrue(wear >= 0.05F && wear <= 0.30F, id + " wear out of range: " + wear);
                assertTrue(durability >= 0.70F && durability <= 0.95F, id + " durability out of range: " + durability);
            }
        }
    }

    @Test
    void deterministicForSameSeedAndVariesAcrossSeeds() {
        float first = GearWear.roll("stray", 123456L);
        float second = GearWear.roll("stray", 123456L);
        float different = GearWear.roll("stray", 654321L);
        assertEquals(first, second, 0.0F);
        assertNotEquals(first, different);
    }

    @Test
    void clampBoundsToUnitInterval() {
        assertEquals(0.0F, GearWear.clamp(-0.5F), 1e-6F);
        assertEquals(0.0F, GearWear.clamp(Float.NaN), 1e-6F);
        assertEquals(0.42F, GearWear.clamp(0.42F), 1e-6F);
        assertEquals(1.0F, GearWear.clamp(1.75F), 1e-6F);
    }
}
