package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class InsurancePolicyTest {
    private static final long NOW = 1_700_000_000_000L;

    @Test
    void customReturnMinutesOverrideDefault() {
        assertEquals(NOW + 35L * 60_000L, InsurancePolicy.dueAt(NOW, 35, 10));
        assertEquals(NOW + 75L * 60_000L, InsurancePolicy.dueAt(NOW, 75, 10));
        assertEquals(NOW + 120L * 60_000L, InsurancePolicy.dueAt(NOW, 120, 10));
    }

    @Test
    void nonPositiveCustomMinutesFallBackToDefault() {
        assertEquals(NOW + 10L * 60_000L, InsurancePolicy.dueAt(NOW, 0, 10));
        assertEquals(NOW + 10L * 60_000L, InsurancePolicy.dueAt(NOW, -15, 10));
        assertEquals(NOW, InsurancePolicy.dueAt(NOW, 0, 0));
        assertEquals(NOW, InsurancePolicy.dueAt(NOW, 0, -5));
    }
}
