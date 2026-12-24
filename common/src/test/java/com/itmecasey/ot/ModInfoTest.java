package com.itmecasey.ot;

import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class ModInfoTest {
    @Test
    void idIsValid() {
        assertTrue(ModInfo.ID.matches("[a-z][a-z0-9_]+"));
    }
}
