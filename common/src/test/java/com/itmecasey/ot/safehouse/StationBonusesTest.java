package com.itmecasey.ot.safehouse;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class StationBonusesTest {
    @Test
    void bedStaminaReturnCombinesRestedStaminaBackAndComfort() {
        assertEquals(1.0, StationBonuses.bedStaminaReturn(1.0, 1.0, 1.0), 1e-6);
        assertEquals(1.0, StationBonuses.bedStaminaReturn(0.0, 0.0, 1.5), 1e-6);
        assertEquals(1.05, StationBonuses.bedStaminaReturn(1.05, 1.0, 1.0), 1e-6);
        assertEquals(1.1 * 1.0, StationBonuses.bedStaminaReturn(1.1, 1.0, 1.0), 1e-6);
        assertEquals(1.15 * 1.1, StationBonuses.bedStaminaReturn(1.15, 1.1, 1.0), 1e-6);
        assertEquals((1.0 + 0.15 * 1.5) * 1.1, StationBonuses.bedStaminaReturn(1.15, 1.1, 1.5), 1e-6);
    }

    @Test
    void bedEnergyScalesWithComfortAndNeverNegative() {
        assertEquals(0.0, StationBonuses.bedEnergyPerMinute(0.0, 1.5), 1e-6);
        assertEquals(0.0, StationBonuses.bedEnergyPerMinute(-2.0, 1.5), 1e-6);
        assertEquals(1.25, StationBonuses.bedEnergyPerMinute(1.0, 1.25), 1e-6);
        assertEquals(3.0, StationBonuses.bedEnergyPerMinute(2.0, 1.5), 1e-6);
    }

    @Test
    void radioWorkSpeedAndMarks() {
        assertEquals(1.0, StationBonuses.radioWorkSpeed(0.5), 1e-6);
        assertEquals(1.1, StationBonuses.radioWorkSpeed(1.1), 1e-6);
        assertEquals(1.25, StationBonuses.radioWorkSpeed(1.25), 1e-6);
        assertEquals(0, StationBonuses.radioMarks(0));
        assertEquals(0, StationBonuses.radioMarks(-3));
        assertEquals(1, StationBonuses.radioMarks(1));
        assertEquals(9, StationBonuses.radioMarks(9));
    }

    @Test
    void kitchenMealAndRaidBuff() {
        assertEquals(1.0, StationBonuses.kitchenMealFactor(0.0), 1e-6);
        assertEquals(1.2, StationBonuses.kitchenMealFactor(1.2), 1e-6);
        assertEquals(1.4, StationBonuses.kitchenMealFactor(1.4), 1e-6);

        assertFalse(StationBonuses.kitchenRaidBuff(1.0, 20).active());
        assertFalse(StationBonuses.kitchenRaidBuff(1.1, 0).active());
        StationBonuses.RaidBuff buff = StationBonuses.kitchenRaidBuff(1.1, 20);
        assertTrue(buff.active());
        assertEquals(1.1f, buff.backMultiplier(), 1e-6f);
        assertEquals(20 * 60 * 20, buff.ticks());
    }

    @Test
    void rangeSteadyAndHitStreakBonus() {
        assertEquals(1.0, StationBonuses.rangeSteady(0.0), 1e-6);
        assertEquals(1.0, StationBonuses.rangeSteady(1.2), 1e-6);
        assertEquals(0.95, StationBonuses.rangeSteady(0.95), 1e-6);
        assertEquals(0.9, StationBonuses.rangeSteady(0.9), 1e-6);
        assertEquals(0.5, StationBonuses.rangeSteady(0.2), 1e-6);

        assertEquals(1.0, StationBonuses.rangeHitBonus(1, 3), 1e-6);
        assertEquals(1.0, StationBonuses.rangeHitBonus(2, 2), 1e-6);
        assertEquals(1.5, StationBonuses.rangeHitBonus(2, 3), 1e-6);
        assertEquals(1.5, StationBonuses.rangeHitBonus(3, 2), 1e-6);
        assertEquals(2.0, StationBonuses.rangeHitBonus(3, 4), 1e-6);
    }

    @Test
    void gymCostFactorAndCarryBonus() {
        assertEquals(1.0, StationBonuses.gymCostFactor(1.05, 0.005, 0), 1e-6);
        assertEquals(1.0, StationBonuses.gymCostFactor(1.0, 0.01, 5), 1e-6);
        assertEquals(1.0 / 1.025, StationBonuses.gymCostFactor(1.05, 0.005, 5), 1e-6);
        assertEquals(1.0 / 1.05, StationBonuses.gymCostFactor(1.05, 0.005, 20), 1e-6);
        assertEquals(1.0 / 1.15, StationBonuses.gymCostFactor(1.15, 0.01, 20), 1e-6);
        assertEquals(0.0, StationBonuses.gymCarryBonus(0), 1e-6);
        assertEquals(5.0, StationBonuses.gymCarryBonus(5), 1e-6);
    }

    @Test
    void waterHydrationPerMinute() {
        assertEquals(0.0, StationBonuses.waterHydrationPerMinute(-1.0), 1e-6);
        assertEquals(2.0, StationBonuses.waterHydrationPerMinute(2.0), 1e-6);
    }
}
