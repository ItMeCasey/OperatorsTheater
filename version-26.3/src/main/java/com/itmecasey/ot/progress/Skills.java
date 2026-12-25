package com.itmecasey.ot.progress;

import com.itmecasey.ot.OtConfig;
import com.google.gson.JsonElement;
import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;

/**
 * The skills, read from {@code data/<namespace>/raid_skills/<name>.json}. A skill shows and counts only while something answers for
 * its effect.
 */
public final class Skills {
    /**
     * {@code train} is experience for each unit added to a statistic. {@code effect} is what a level gives, {@code per_level} of it each.
     */
    public record Skill(String group, int order, String effect, double perLevel, int base, int max, Map<String, Double> train) {
        static final Codec<Skill> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("group").forGetter(Skill::group),
            Codec.INT.optionalFieldOf("order", 0).forGetter(Skill::order),
            Codec.STRING.fieldOf("effect").forGetter(Skill::effect),
            Codec.DOUBLE.fieldOf("per_level").forGetter(Skill::perLevel),
            Codec.INT.optionalFieldOf("base", 100).forGetter(Skill::base),
            Codec.INT.optionalFieldOf("max", 10).forGetter(Skill::max),
            Codec.unboundedMap(Codec.STRING, Codec.DOUBLE).fieldOf("train").forGetter(Skill::train)
        ).apply(i, Skill::new));
    }

    /** Effects that somebody carries out: those of this mod, and what others say they do. */
    private static final Set<String> PROVIDED = ConcurrentHashMap.newKeySet();
    private static volatile Map<String, Skill> all = Map.of();

    static {
        PROVIDED.addAll(List.of("attribute.max_health", "attribute.movement_speed", "attribute.jump_strength", "attribute.safe_fall_distance",
            "attribute.water_movement_efficiency", "attribute.oxygen_bonus", "attribute.knockback_resistance", "attribute.movement_efficiency",
            "attribute.attack_damage", "attribute.attack_speed", "attribute.armor_toughness", "attribute.explosion_knockback_resistance",
            "attribute.burning_time", "attribute.sneaking_speed", "attribute.block_interaction_range", "sight.crouching", "sight.still",
            "raid.intel", "raid.extract_time", "raid.extract_price", "raid.faction_price", "health.regen"));
    }

    private Skills() {
    }

    public static void provide(String effect) {
        PROVIDED.add(effect);
    }

    /** By id, only the ones that do something here. */
    public static Map<String, Skill> all() {
        Map<String, Skill> shown = new java.util.LinkedHashMap<>();
        all.entrySet().stream().filter(entry -> PROVIDED.contains(entry.getValue().effect()))
            .sorted(Comparator.<Map.Entry<String, Skill>>comparingInt(entry -> entry.getValue().order()).thenComparing(Map.Entry::getKey))
            .forEach(entry -> shown.put(entry.getKey(), entry.getValue()));
        return shown;
    }

    public static int level(MinecraftServer server, UUID player, String id) {
        Skill skill = all.get(id);
        return skill == null ? 0 : Levels.level(Records.get(server).xp(player, id), skill.base(), skill.max());
    }

    /** What all of a player's skills give of one effect: 0 without any. */
    public static double bonus(MinecraftServer server, UUID player, String effect) {
        double sum = 0;
        for (Map.Entry<String, Skill> entry : all.entrySet()) {
            if (entry.getValue().effect().equals(effect)) {
                sum += level(server, player, entry.getKey()) * entry.getValue().perLevel() * OtConfig.skillBonus.get();
            }
        }
        return sum;
    }

    /** Experience for one skill, told to the player when it brings a new level. */
    public static void train(MinecraftServer server, UUID player, String id, double amount) {
        Skill skill = all.get(id);
        if (skill == null || !PROVIDED.contains(skill.effect()) || !(amount > 0)) {
            return;
        }
        amount *= OtConfig.skillExperience.get();
        int before = level(server, player, id);
        Records.get(server).train(player, id, Math.min(amount, Levels.total(skill.max(), skill.base()) - Records.get(server).xp(player, id)));
        int now = level(server, player, id);
        ServerPlayer online = server.getPlayerList().getPlayer(player);
        if (now > before && online != null) {
            online.sendOverlayMessage(Component.translatable("ot.skill.up", Component.translatable("skill.ot." + id), now));
        }
    }

    /** A statistic grew: every skill that learns from it does. */
    static void learn(MinecraftServer server, UUID player, String stat, double amount) {
        List<Map.Entry<String, Skill>> learning = new ArrayList<>(all.entrySet());
        for (Map.Entry<String, Skill> entry : learning) {
            double each = entry.getValue().train().getOrDefault(stat, 0.0);
            if (each > 0) {
                train(server, player, entry.getKey(), each * amount);
            }
        }
    }

    /** For {@code armory.*} effects: there when Operator's Armory is. */
    static boolean armory() {
        return BarelyCoreMods.isLoaded("oa");
    }

    static final class Loader extends SimpleJsonResourceReloadListener<Skill> {
        Loader() {
            super(Skill.CODEC, FileToIdConverter.json("raid_skills"));
        }

        @Override
        protected void apply(Map<Identifier, Skill> found, ResourceManager manager, ProfilerFiller profiler) {
            Map<String, Skill> skills = new java.util.HashMap<>();
            found.forEach((id, skill) -> skills.put(id.getPath(), skill));
            all = Map.copyOf(skills);
        }
    }
}
