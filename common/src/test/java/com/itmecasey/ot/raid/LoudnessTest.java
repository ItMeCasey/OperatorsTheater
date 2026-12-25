package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class LoudnessTest {
    @Test
    void calibersBandsAndDelay() {
        assertEquals(Loudness.Kind.HEAVY, Loudness.kind(".338"));
        assertEquals(Loudness.Kind.SHOTGUN, Loudness.kind("12 gauge"));
        assertEquals(Loudness.Kind.PISTOL, Loudness.kind("9x19"));
        assertEquals(Loudness.Kind.RIFLE, Loudness.kind("9x39"));
        assertEquals(Loudness.Band.NEAR, Loudness.band(300, 1500, .25, .6));
        assertEquals(Loudness.Band.MIDDLE, Loudness.band(800, 1500, .25, .6));
        assertEquals(Loudness.Band.FAR, Loudness.band(1200, 1500, .25, .6));
        assertEquals(20, Loudness.delay(343));
    }
}
