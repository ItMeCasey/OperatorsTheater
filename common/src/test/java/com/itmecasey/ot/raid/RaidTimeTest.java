package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RaidTimeTest {
    @Test
    void slotsAreAlwaysExactlyTwelveHoursApart() {
        long[] samples = {
            0L,
            1_000L,
            60_000L,
            1_700_000_000_000L,
            1_700_003_600_000L,
            1_766_752_607_000L,
            // Across midnight wraparound
            (23L * 3600L * 1000L) / RaidTime.SPEED,
            (23L * 3600L + 59L * 60L + 59L) * 1000L / RaidTime.SPEED
        };
        for (long ts : samples) {
            int a = RaidTime.slotMinute(0, ts);
            int b = RaidTime.slotMinute(1, ts);
            assertEquals(720, Math.floorMod(b - a, RaidTime.MINUTES_PER_DAY),
                "Slots must stay 720 minutes apart at epochMs=" + ts);
            assertEquals(a, RaidTime.SLOT_A.minuteOfDay(ts));
            assertEquals(b, RaidTime.SLOT_B.minuteOfDay(ts));

            int sa = RaidTime.slotSecond(0, ts);
            int sb = RaidTime.slotSecond(1, ts);
            assertEquals(43_200L, Math.floorMod(sb - sa, RaidTime.SECONDS_PER_DAY),
                "Slots must stay 43200 seconds apart at epochMs=" + ts);
        }
    }

    @Test
    void clockAdvancesForwardMonotonicallyOverShortIntervals() {
        long start = 1_766_752_600_000L;
        int prevSec = RaidTime.currentSecond(start);
        for (int i = 1; i <= 60; i++) {
            int nextSec = RaidTime.currentSecond(start + i * 1000L);
            int delta = (int) Math.floorMod(nextSec - prevSec, RaidTime.SECONDS_PER_DAY);
            assertEquals(RaidTime.SPEED, delta);
            prevSec = nextSec;
        }
        assertTrue(RaidTime.currentMinute(start + 60_000L) != RaidTime.currentMinute(start));
    }

    @Test
    void dayTickForMinuteMapsCardinalHours() {
        assertEquals(18000L, RaidTime.dayTickForMinute(0));
        assertEquals(0L, RaidTime.dayTickForMinute(6 * 60));
        assertEquals(6000L, RaidTime.dayTickForMinute(12 * 60));
        assertEquals(12000L, RaidTime.dayTickForMinute(18 * 60));
        assertEquals(RaidClock.dayTicks(9 * 60 + 30), RaidTime.dayTickForMinute(9 * 60 + 30));
    }

    @Test
    void formatClockAndPhase() {
        assertEquals("00:00", RaidTime.formatClock(0));
        assertEquals("06:05", RaidTime.formatClock(6 * 60 + 5));
        assertEquals("23:59", RaidTime.formatClock(23 * 60 + 59));
        assertEquals("00:00", RaidTime.formatClock(1440));
        assertEquals("14:23:05", RaidTime.formatClockWithSeconds(14 * 3600 + 23 * 60 + 5));

        assertEquals("DAWN", RaidTime.phase(6 * 60));
        assertEquals("DAY", RaidTime.phase(12 * 60));
        assertEquals("DUSK", RaidTime.phase(18 * 60));
        assertEquals("NIGHT", RaidTime.phase(0));
        assertFalse(RaidTime.night(12 * 60));
        assertTrue(RaidTime.night(0));
    }

    @Test
    void lookupAndKeyEncodingRoundTrip() {
        assertEquals(RaidTime.SLOT_A, RaidTime.byId("a"));
        assertEquals(RaidTime.SLOT_B, RaidTime.byId("b"));
        assertEquals(RaidTime.SLOT_A, RaidTime.byId("dawn"));
        assertEquals(RaidTime.SLOT_A, RaidTime.byId("day"));
        assertEquals(RaidTime.SLOT_B, RaidTime.byId("dusk"));
        assertEquals(RaidTime.SLOT_B, RaidTime.byId("NIGHT"));
        assertEquals(RaidTime.SLOT_A, RaidTime.byId("unknown"));
        assertEquals(RaidTime.SLOT_A, RaidTime.byId(""));
        assertEquals(RaidTime.SLOT_B, RaidTime.byOrdinal(1));
        assertEquals(RaidTime.SLOT_A, RaidTime.byOrdinal(-1));
        assertEquals(RaidTime.SLOT_A, RaidTime.byOrdinal(99));

        assertEquals("ot:quarry@a", RaidTime.withTime("ot:quarry", RaidTime.SLOT_A));
        assertEquals("ot:quarry@b", RaidTime.withTime("ot:quarry@a", RaidTime.SLOT_B));
        assertEquals("ot:quarry", RaidTime.stripSuffix("ot:quarry@b"));
        assertEquals("ot:quarry", RaidTime.stripSuffix("ot:quarry"));
        assertEquals(RaidTime.SLOT_B, RaidTime.fromKey("ot:harbor@b"));
        assertEquals(RaidTime.SLOT_B, RaidTime.fromKey("ot:harbor@night"));
        assertEquals(RaidTime.SLOT_A, RaidTime.fromKey("ot:harbor"));
    }
}
