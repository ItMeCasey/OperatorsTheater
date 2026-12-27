package com.itmecasey.ot.safehouse;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class StarterPolicyTest {
    @Test
    void grantsOnlyToOwnerOnFirstRaidEntry() {
        assertTrue(StarterPolicy.shouldGrant(true, true, false));
        assertFalse(StarterPolicy.shouldGrant(true, true, true));
        assertFalse(StarterPolicy.shouldGrant(false, true, false));
        assertFalse(StarterPolicy.shouldGrant(true, false, false));
        assertFalse(StarterPolicy.shouldGrant(false, false, false));
    }

    @Test
    void starterEntriesAreWellFormed() {
        assertEquals("iw4_irons", StarterPolicy.PRIMARY_BUILD);
        assertTrue(StarterPolicy.PRIMARY_MAG.startsWith("oa:"));
        assertTrue(StarterPolicy.PRIMARY_ROUND.startsWith("oa:"));
        assertTrue(StarterPolicy.PRIMARY_MAG_COUNT >= 2);
        assertTrue(StarterPolicy.PRIMARY_AMMO_BOX_ROUNDS > 0);

        assertEquals("m9c", StarterPolicy.SIDEARM_BUILD);
        assertTrue(StarterPolicy.SIDEARM_MAG.startsWith("oa:"));
        assertTrue(StarterPolicy.SIDEARM_ROUND.startsWith("oa:"));
        assertTrue(StarterPolicy.AMMO_BOX.startsWith("oa:"));
        assertTrue(StarterPolicy.RIG.startsWith("oa:"));
        assertTrue(StarterPolicy.SIDEARM_MAG_COUNT > 0);
        assertTrue(StarterPolicy.AMMO_BOX_ROUNDS > 0);

        assertFalse(StarterPolicy.GEAR.isEmpty());
        for (StarterPolicy.Entry entry : StarterPolicy.GEAR) {
            assertTrue(entry.id().startsWith("oa:"), entry.id());
            assertTrue(entry.count() > 0, entry.id());
            assertFalse(entry.id().contains("radio"), "Starter kit must not include a radio: " + entry.id());
        }

        assertFalse(StarterPolicy.MEDICAL_AND_RATIONS.isEmpty());
        for (StarterPolicy.Entry entry : StarterPolicy.MEDICAL_AND_RATIONS) {
            assertTrue(entry.id().startsWith("oi:"), entry.id());
            assertTrue(entry.count() > 0, entry.id());
            assertFalse(entry.id().contains("radio"), "Starter kit must not include a radio: " + entry.id());
        }

        assertTrue(StarterPolicy.SCRIP.id().startsWith("oe:"));
        assertEquals(50, StarterPolicy.SCRIP.count());
        assertFalse(StarterPolicy.SCRIP.id().contains("radio"));
    }

    @Test
    void starterKitContainsNoRadio() {
        assertFalse(StarterPolicy.PRIMARY_BUILD.contains("radio"));
        assertFalse(StarterPolicy.SIDEARM_BUILD.contains("radio"));
        assertFalse(StarterPolicy.PRIMARY_MAG.contains("radio"));
        assertFalse(StarterPolicy.SIDEARM_MAG.contains("radio"));
        assertFalse(StarterPolicy.AMMO_BOX.contains("radio"));
        assertFalse(StarterPolicy.RIG.contains("radio"));
        assertTrue(StarterPolicy.GEAR.stream().noneMatch(e -> e.id().contains("radio")));
        assertTrue(StarterPolicy.MEDICAL_AND_RATIONS.stream().noneMatch(e -> e.id().contains("radio")));
    }
}
