package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RaidTimeTest {
    @Test
    void presetsExposeExpectedTicksAndClockLabels() {
        assertEquals("06:00", RaidTime.DAWN.clock());
        assertEquals(23000L, RaidTime.DAWN.dayTick());
        assertEquals("12:00", RaidTime.DAY.clock());
        assertEquals(6000L, RaidTime.DAY.dayTick());
        assertEquals("18:00", RaidTime.DUSK.clock());
        assertEquals(12500L, RaidTime.DUSK.dayTick());
        assertEquals("00:00", RaidTime.NIGHT.clock());
        assertEquals(18000L, RaidTime.NIGHT.dayTick());
    }

    @Test
    void lookupAndKeyEncodingRoundTrip() {
        assertEquals(RaidTime.DAWN, RaidTime.byId("dawn"));
        assertEquals(RaidTime.NIGHT, RaidTime.byId("NIGHT"));
        assertEquals(RaidTime.DAY, RaidTime.byId("unknown"));
        assertEquals(RaidTime.DAY, RaidTime.byId(""));
        assertEquals(RaidTime.DUSK, RaidTime.byOrdinal(2));
        assertEquals(RaidTime.DAY, RaidTime.byOrdinal(-1));
        assertEquals(RaidTime.DAY, RaidTime.byOrdinal(99));

        assertEquals("ot:quarry@dawn", RaidTime.withTime("ot:quarry", RaidTime.DAWN));
        assertEquals("ot:quarry@night", RaidTime.withTime("ot:quarry@dusk", RaidTime.NIGHT));
        assertEquals("ot:quarry", RaidTime.stripSuffix("ot:quarry@dawn"));
        assertEquals("ot:quarry", RaidTime.stripSuffix("ot:quarry"));
        assertEquals(RaidTime.DUSK, RaidTime.fromKey("ot:harbor@dusk"));
        assertEquals(RaidTime.DAY, RaidTime.fromKey("ot:harbor"));
    }

    @Test
    void nightMatchesRaidClock() {
        assertFalse(RaidTime.DAWN.night());
        assertFalse(RaidTime.DAY.night());
        assertTrue(RaidTime.DUSK.night());
        assertTrue(RaidTime.NIGHT.night());
    }
}
