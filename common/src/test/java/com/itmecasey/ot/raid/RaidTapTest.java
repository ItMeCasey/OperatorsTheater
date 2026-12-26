package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RaidTapTest {
    @Test
    void singleTapShowsTimeOnlyAndExpires() {
        RaidTap tap = new RaidTap();
        assertFalse(tap.showing());

        tap.press();
        assertTrue(tap.showing());
        assertEquals(RaidTap.Mode.TIME, tap.mode());
        assertFalse(tap.showExtracts());
        assertTrue(tap.isDoubleTapWindow());

        for (int i = 0; i < RaidTap.SHOW_TICKS - 1; i++) {
            tap.tick();
        }
        assertTrue(tap.showing());
        tap.tick();
        assertFalse(tap.showing());
        assertEquals(RaidTap.Mode.NONE, tap.mode());
    }

    @Test
    void doubleTapWithinWindowShowsExtracts() {
        RaidTap tap = new RaidTap();
        tap.press();
        for (int i = 0; i < RaidTap.DOUBLE_TAP_TICKS - 1; i++) {
            tap.tick();
        }
        assertTrue(tap.isDoubleTapWindow());

        tap.press();
        assertEquals(RaidTap.Mode.EXTRACTS, tap.mode());
        assertTrue(tap.showExtracts());
        assertFalse(tap.isDoubleTapWindow());
        assertEquals(RaidTap.SHOW_TICKS, tap.showTicks());
    }

    @Test
    void secondTapAfterWindowStaysOnTimeOnly() {
        RaidTap tap = new RaidTap();
        tap.press();
        for (int i = 0; i < RaidTap.DOUBLE_TAP_TICKS; i++) {
            tap.tick();
        }
        assertFalse(tap.isDoubleTapWindow());

        tap.press();
        assertEquals(RaidTap.Mode.TIME, tap.mode());
        assertFalse(tap.showExtracts());
        assertEquals(RaidTap.SHOW_TICKS, tap.showTicks());
    }

    @Test
    void enterRaidShowsCompactTimeAndClearResets() {
        RaidTap tap = new RaidTap();
        tap.enterRaid();
        assertTrue(tap.showing());
        assertEquals(RaidTap.Mode.TIME, tap.mode());
        assertFalse(tap.showExtracts());
        assertFalse(tap.isDoubleTapWindow());

        tap.clear();
        assertFalse(tap.showing());
        assertEquals(0, tap.showTicks());
    }
}
