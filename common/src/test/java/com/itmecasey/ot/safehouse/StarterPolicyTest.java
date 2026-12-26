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
        assertEquals("m9c", StarterPolicy.SIDEARM_BUILD);
        assertTrue(StarterPolicy.SIDEARM_MAG.startsWith("oa:"));
        assertTrue(StarterPolicy.SIDEARM_ROUND.startsWith("oa:"));
        assertTrue(StarterPolicy.AMMO_BOX.startsWith("oa:"));
        assertTrue(StarterPolicy.RIG.startsWith("oa:"));
        assertTrue(StarterPolicy.SIDEARM_MAG_COUNT > 0);
        assertTrue(StarterPolicy.AMMO_BOX_ROUNDS > 0);
        assertFalse(StarterPolicy.MEDICAL_AND_RATIONS.isEmpty());
        for (StarterPolicy.Entry entry : StarterPolicy.MEDICAL_AND_RATIONS) {
            assertTrue(entry.id().startsWith("oi:"), entry.id());
            assertTrue(entry.count() > 0, entry.id());
        }
        assertTrue(StarterPolicy.SCRIP.id().startsWith("oe:"));
        assertEquals(5, StarterPolicy.SCRIP.count());
    }
}
