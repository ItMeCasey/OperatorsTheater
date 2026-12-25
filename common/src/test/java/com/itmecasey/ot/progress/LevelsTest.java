package com.itmecasey.ot.progress;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class LevelsTest {
    @Test
    void eachLevelAsksForMore() {
        assertEquals(0, Levels.level(99, 100, 10));
        assertEquals(1, Levels.level(100, 100, 10));
        assertEquals(1, Levels.level(299, 100, 10));
        assertEquals(2, Levels.level(300, 100, 10));
        assertEquals(10, Levels.level(1e9, 100, 10));
    }
}
