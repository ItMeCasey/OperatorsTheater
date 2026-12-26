package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

final class DamageReportTest {
    @Test
    void fallsHitShins() {
        var c = DamageReport.classify("fall", false);
        assertEquals("shins", c.zone());
        assertEquals("gui.ot.after.damage.fall", c.sourceKey());
        assertEquals("", c.detailKey());
    }

    @Test
    void explosionsHitChestWithBlastDetail() {
        var c = DamageReport.classify("explosion.player", true);
        assertEquals("chest", c.zone());
        assertEquals("gui.ot.after.damage.explosion", c.sourceKey());
        assertEquals("gui.ot.after.detail.blast", c.detailKey());

        var direct = DamageReport.classify("player_explosion", true);
        assertEquals("chest", direct.zone());
        assertEquals("gui.ot.after.damage.explosion", direct.sourceKey());
    }

    @Test
    void meleeUsesMeleeLabelAndAttackerFallback() {
        assertEquals("gui.ot.after.damage.melee", DamageReport.classify("mob_attack", true).sourceKey());
        assertEquals("gui.ot.after.damage.melee", DamageReport.classify("player_attack", true).sourceKey());
        assertEquals("gui.ot.after.damage.melee", DamageReport.classify("custom_strike", true).sourceKey());
    }

    @Test
    void environmentalAndDotSourcesMapCleanly() {
        assertEquals("neck", DamageReport.classify("drown", false).zone());
        assertEquals("gui.ot.after.damage.drowning", DamageReport.classify("drown", false).sourceKey());

        assertEquals("chest", DamageReport.classify("in_fire", false).zone());
        assertEquals("gui.ot.after.damage.fire", DamageReport.classify("on_fire", false).sourceKey());

        assertEquals("gui.ot.after.damage.bleed", DamageReport.classify("oa:bleeding", false).sourceKey());
        assertEquals("gui.ot.after.damage.dot", DamageReport.classify("wither", false).sourceKey());
        assertEquals("gui.ot.after.damage.other", DamageReport.classify("generic_unknown", false).sourceKey());
    }
}
