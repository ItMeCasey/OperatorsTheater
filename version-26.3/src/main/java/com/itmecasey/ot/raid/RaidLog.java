package com.itmecasey.ot.raid;

import com.itmecasey.ot.progress.Records;
import com.itmecasey.ot.progress.Skills;
import com.itmecasey.ot.progress.TaskLog;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.LivingEntity;
import org.jspecify.annotations.Nullable;

/** What one player's raid report is made of: the bullets that struck them, what they did, and where their counters stood when they arrived. */
final class RaidLog {
    /** Older hits are forgotten past this. */
    private static final int HITS = 40;
    private static final Identifier[] MOVES = {Stats.WALK_ONE_CM, Stats.SPRINT_ONE_CM, Stats.CROUCH_ONE_CM, Stats.SWIM_ONE_CM, Stats.CLIMB_ONE_CM};

    final List<AfterPayload.Hit> hits = new ArrayList<>();
    private final Map<String, Double> counted = new HashMap<>();
    private int moved;
    private int hurt;
    private double experience;
    private List<TaskLog.Task> tasks = List.of();

    void start(ServerPlayer player) {
        hits.clear();
        counted.clear();
        moved = moved(player);
        hurt = hurt(player);
        experience = experience(player);
        tasks = TaskLog.tasks(player);
    }

    void count(String key, double amount) {
        counted.merge(key, amount, Double::sum);
    }

    void struck(LivingEntity victim, @Nullable LivingEntity shooter, String zone, double damage, boolean through, String gun, String round) {
        if (hits.size() >= HITS) {
            hits.removeFirst();
        }
        hits.add(new AfterPayload.Hit(zone, (float) damage, through, name(gun), name(round), shooter == null ? 0 : (int) Math.round(shooter.distanceTo(victim)),
            shooter == null ? Component.empty() : shooter.getDisplayName()));
    }

    void struckNonBullet(String zone, double damage, Component source, Component detail, int distance, Component attacker) {
        if (hits.size() >= HITS) {
            hits.removeFirst();
        }
        hits.add(new AfterPayload.Hit(zone, (float) damage, true, source, detail, distance, attacker));
    }

    /** The name of the item with this id, or the id itself when there is none. */
    private static Component name(String id) {
        Identifier at = Identifier.tryParse(id);
        return at == null || id.isEmpty() ? Component.literal(id)
            : BuiltInRegistries.ITEM.getOptional(at).<Component>map(item -> item.getDefaultInstance().getHoverName()).orElseGet(() -> Component.literal(at.getPath()));
    }

    /** Everything the report lists beside the hits, for a player at the end of their raid. */
    List<AfterPayload.Line> lines(ServerPlayer player) {
        List<AfterPayload.Line> lines = new ArrayList<>();
        double fired = got("shots.fired");
        double struck = got("shots.hit");
        add(lines, "shots", number(fired));
        add(lines, "hits", number(struck));
        add(lines, "accuracy", Component.literal(fired > 0 ? Math.min(100, Math.round(100 * struck / fired)) + "%" : "-"));
        add(lines, "headshots", number(got("shots.headshot")));
        add(lines, "damage_dealt", number(got("damage.dealt")));
        add(lines, "damage_taken", number((hurt(player) - hurt) / 10.0));
        add(lines, "distance", Component.literal((moved(player) - moved) / 100 + " m"));
        add(lines, "containers", number(got("searched.containers")));
        add(lines, "bodies", number(got("searched.bodies")));
        add(lines, "picked_up", number(got("loot.picked_up")));
        add(lines, "experience", number(experience(player) - experience));
        for (TaskLog.Task task : TaskLog.tasks(player)) {
            TaskLog.Task before = tasks.stream().filter(old -> old.title().equals(task.title()) && old.trader().equals(task.trader())).findFirst().orElse(null);
            for (int i = 0; i < task.goals().size(); i++) {
                TaskLog.Goal goal = task.goals().get(i);
                if (before != null && i < before.goals().size() && goal.have() > before.goals().get(i).have()) {
                    lines.add(new AfterPayload.Line(goal.text(), Component.literal(goal.have() + "/" + goal.need())));
                }
            }
        }
        return lines;
    }

    private double got(String key) {
        return counted.getOrDefault(key, 0.0);
    }

    private static void add(List<AfterPayload.Line> lines, String key, Component value) {
        lines.add(new AfterPayload.Line(Component.translatable("gui.ot.after." + key), value));
    }

    private static Component number(double value) {
        return Component.literal(value == Math.rint(value) ? Long.toString((long) value) : String.format(Locale.ROOT, "%.1f", value));
    }

    private static int moved(ServerPlayer player) {
        int cm = 0;
        for (Identifier move : MOVES) {
            cm += player.getStats().getValue(Stats.CUSTOM.get(move));
        }
        return cm;
    }

    private static int hurt(ServerPlayer player) {
        return player.getStats().getValue(Stats.CUSTOM.get(Stats.DAMAGE_TAKEN));
    }

    private static double experience(ServerPlayer player) {
        Records records = Records.get(player.level().getServer());
        return Math.round(Skills.all().keySet().stream().mapToDouble(skill -> records.xp(player.getUUID(), skill)).sum() * 10) / 10.0;
    }
}
