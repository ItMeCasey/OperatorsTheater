package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RaidClockTest {
    @Test
    void theOfferedTimesLoopOverTheirHalfOfTheDay() {
        assertEquals("06:00", RaidClock.text(RaidClock.offered(0, 7, false)));
        assertEquals("18:00", RaidClock.text(RaidClock.offered(0, 7, true)));
        assertEquals("06:07", RaidClock.text(RaidClock.offered(1200, 7, false)));
        // twelve game hours later the first is at the start again
        assertEquals(RaidClock.offered(0, 12, false), RaidClock.offered(60 * 1200, 12, false));
        assertFalse(RaidClock.night(RaidClock.offered(1200 * 100, 7, false)));
        assertTrue(RaidClock.night(RaidClock.offered(1200 * 100, 7, true)));
    }

    @Test
    void aRunningRaidGoesPastItsHalf() {
        assertEquals("18:04", RaidClock.text(RaidClock.after(17 * 60 + 50, 2400, 7)));
        assertTrue(RaidClock.night(RaidClock.after(17 * 60 + 50, 2400, 7)));
        assertEquals("00:04", RaidClock.text(RaidClock.after(23 * 60 + 50, 2400, 7)));
        assertEquals(0, RaidClock.dayTicks(6 * 60));
        assertEquals(12000, RaidClock.dayTicks(18 * 60));
    }
}
