package com.itmecasey.ot.raid;

import java.util.Locale;

/** Classifies non-bullet damage sources into body-diagram zones and translation keys for the raid report. */
public final class DamageReport {
    /**
     * {@code zone} matches one of Armory's body-diagram zones ({@code head}, {@code face}, {@code neck}, {@code chest},
     * {@code back}, {@code sides}, {@code groin}, {@code thighs}, {@code shins}).
     * {@code sourceKey} is a translation key for the damage source label.
     * {@code detailKey} is an optional translation key for the secondary line (empty when none applies).
     */
    public record Classified(String zone, String sourceKey, String detailKey) {
    }

    private DamageReport() {
    }

    /** Maps a Minecraft damage type {@code msgId} (and whether an attacker dealt it) to a report zone and label. */
    public static Classified classify(String msgId, boolean hasAttacker) {
        String id = msgId == null ? "" : msgId.toLowerCase(Locale.ROOT);
        // Strip namespace prefix if a full ResourceLocation string was passed.
        int colon = id.indexOf(':');
        if (colon >= 0 && colon + 1 < id.length()) {
            id = id.substring(colon + 1);
        }
        return switch (id) {
            case "fall", "stalagmite" -> new Classified("shins", "gui.ot.after.damage.fall", "");
            case "explosion", "player_explosion", "bad_respawn_point", "fireworks" ->
                new Classified("chest", "gui.ot.after.damage.explosion", "gui.ot.after.detail.blast");
            case "in_fire", "on_fire", "lava", "hot_floor", "campfire" ->
                new Classified("chest", "gui.ot.after.damage.fire", "");
            case "drown" -> new Classified("neck", "gui.ot.after.damage.drowning", "");
            case "in_wall", "cramming" -> new Classified("chest", "gui.ot.after.damage.suffocation", "");
            case "starve" -> new Classified("groin", "gui.ot.after.damage.starvation", "");
            case "freeze" -> new Classified("chest", "gui.ot.after.damage.freeze", "");
            case "cactus", "sweet_berry_bush", "thorns" -> new Classified("shins", "gui.ot.after.damage.thorns", "");
            case "fly_into_wall", "falling_block", "anvil", "falling_stalactite" ->
                new Classified("head", "gui.ot.after.damage.impact", "");
            case "wither", "poison" -> new Classified("chest", "gui.ot.after.damage.dot", "");
            case "magic", "indirect_magic" -> new Classified("chest", "gui.ot.after.damage.magic", "");
            case "mob_attack", "mob_attack_no_aggro", "player_attack" ->
                new Classified("chest", "gui.ot.after.damage.melee", "");
            default -> {
                if (id.contains("bleed")) {
                    yield new Classified("chest", "gui.ot.after.damage.bleed", "");
                }
                if (id.contains("explosion") || id.contains("grenade") || id.contains("blast")) {
                    yield new Classified("chest", "gui.ot.after.damage.explosion", "gui.ot.after.detail.blast");
                }
                if (id.contains("fall")) {
                    yield new Classified("shins", "gui.ot.after.damage.fall", "");
                }
                if (id.contains("fire") || id.contains("burn")) {
                    yield new Classified("chest", "gui.ot.after.damage.fire", "");
                }
                if (id.contains("drown")) {
                    yield new Classified("neck", "gui.ot.after.damage.drowning", "");
                }
                if (hasAttacker) {
                    yield new Classified("chest", "gui.ot.after.damage.melee", "");
                }
                yield new Classified("chest", "gui.ot.after.damage.other", "");
            }
        };
    }
}
