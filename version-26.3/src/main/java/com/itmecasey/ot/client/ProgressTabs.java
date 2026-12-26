package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.gui.Glyph;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.faction.Group;
import com.itmecasey.ot.progress.Progress;
import com.itmecasey.ot.progress.ProgressAsk;
import com.itmecasey.ot.progress.ProgressPayload;
import com.itmecasey.ot.progress.TaskLog;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Supplier;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import org.jspecify.annotations.Nullable;

/** The Tasks, Skills and Stats tabs on Operator's Armory's gear screen, added by name: this mod does not compile against it. */
final class ProgressTabs {
    private static final int LINE = 11;
    private static final int BAR = 40;

    /** A line of a tab: a heading, or a name with a value and, for a skill, how far its next level is (below 0 for none). */
    private record Row(Component name, @Nullable Component value, float next) {
    }

    private static ProgressPayload latest = new ProgressPayload(Map.of(), List.of(), List.of());
    private static long asked;

    private ProgressTabs() {
    }

    static void init() {
        Progress.onProgress = payload -> {
            latest = payload;
            TaskRadar.update(payload);
        };
        if (BarelyCoreMods.isLoaded("oa")) {
            if (BarelyCoreMods.isLoaded("oe")) {
                add("tasks", Glyph.LIST, 40, ProgressTabs::tasks);
            }
            add("skills", Glyph.STAR, 20, ProgressTabs::skills);
            add("stats", Glyph.GRAPH, 30, ProgressTabs::stats);
        }
    }

    private static void add(String name, Glyph glyph, int order, Supplier<List<Row>> rows) {
        try {
            Class<?> tabs = Class.forName("com.itmecasey.oa.api.client.GearTabs");
            Class<?> content = Class.forName("com.itmecasey.oa.api.client.GearTabs$Content");
            int[] scrolled = {0};
            Object shown = Proxy.newProxyInstance(content.getClassLoader(), new Class<?>[] {content}, (proxy, method, args) -> {
                switch (method.getName()) {
                    case "visible" -> {
                        return RaidWorld.current();
                    }
                    case "shown" -> ask(0);
                    case "draw" -> {
                        ask(2000);
                        draw((Canvas) args[0], args[1], rows.get(), scrolled);
                    }
                    case "scroll" -> scrolled[0] -= (int) Math.signum((double) args[3]) * LINE * 2;
                    case "hashCode" -> {
                        return System.identityHashCode(proxy);
                    }
                    case "equals" -> {
                        return proxy == args[0];
                    }
                    case "toString" -> {
                        return "ot " + name + " tab";
                    }
                    default -> {
                    }
                }
                return null;
            });
            tabs.getMethod("register", Identifier.class, Component.class, Glyph.class, int.class, content)
                .invoke(null, Ids.id(name), Component.translatable("gui.ot.tab." + name), glyph, order, shown);
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Operator's Armory has no place for the {} tab", name, e);
        }
    }

    private static void ask(int after) {
        long now = System.currentTimeMillis();
        if (now - asked >= after) {
            asked = now;
            BarelyCorePayloads.sendToServer(new ProgressAsk());
        }
    }

    private static int side(Object area, String name) {
        try {
            return (int) area.getClass().getMethod(name).invoke(area);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void draw(Canvas canvas, Object area, List<Row> rows, int[] scrolled) {
        int x = side(area, "x");
        int y = side(area, "y");
        int width = side(area, "width");
        int height = side(area, "height");
        scrolled[0] = Math.clamp(scrolled[0], 0, Math.max(0, rows.size() * LINE - height));
        canvas.enableScissor(x, y, x + width, y + height);
        int at = y - scrolled[0];
        for (Row row : rows) {
            if (row.value == null) {
                canvas.text(row.name, x + 2, at + 2, canvas.color(Color.ACCENT));
            } else {
                canvas.text(row.name, x + 6, at + 2, canvas.color(Color.TEXT));
                canvas.text(row.value, x + width - 4 - canvas.textWidth(row.value), at + 2, canvas.color(Color.TEXT));
                if (row.next >= 0) {
                    int left = x + width - 34 - BAR;
                    canvas.fill(left, at + 4, left + BAR, at + 7, canvas.color(Color.BUTTON));
                    canvas.fill(left, at + 4, left + Math.round(BAR * Math.clamp(row.next, 0, 1)), at + 7, canvas.color(Color.ACCENT));
                }
            }
            at += LINE;
        }
        canvas.disableScissor();
    }

    /** By trader, what can be handed in first. */
    private static List<Row> tasks() {
        List<Row> rows = new ArrayList<>();
        for (Component trader : latest.tasks().stream().map(TaskLog.Task::trader).distinct().toList()) {
            rows.add(new Row(trader, null, -1));
            latest.tasks().stream().filter(task -> task.trader().equals(trader)).sorted(Comparator.comparing(TaskLog.Task::state)).forEach(task -> {
                rows.add(new Row(Component.literal(task.title()), Component.translatable("gui.ot.task." + task.state().name().toLowerCase(Locale.ROOT)), -1));
                for (TaskLog.Goal goal : task.goals()) {
                    rows.add(new Row(Component.literal("  ").append(goal.text()), Component.literal(Math.min(goal.have(), goal.need()) + "/" + goal.need()), -1));
                }
            });
        }
        return rows;
    }

    private static List<Row> skills() {
        List<Row> rows = new ArrayList<>();
        String group = "";
        for (ProgressPayload.Line skill : latest.skills()) {
            if (!skill.group().equals(group)) {
                group = skill.group();
                rows.add(new Row(Component.translatable("skill_group.ot." + group), null, -1));
            }
            rows.add(new Row(Component.translatable("skill.ot." + skill.id()), Component.literal(skill.level() + "/" + skill.max()), skill.next()));
        }
        return rows;
    }

    private static List<Row> stats() {
        List<Row> rows = new ArrayList<>();
        heading(rows, "raids");
        number(rows, "raids.total");
        number(rows, "raids.extracted");
        number(rows, "raids.killed");
        number(rows, "raids.missing");
        value(rows, "survival_rate", percent(get("raids.extracted"), get("raids.total")));
        number(rows, "streak.now");
        number(rows, "best.streak");
        value(rows, "best.raid_seconds", time(get("best.raid_seconds")));

        heading(rows, "combat");
        number(rows, "kills.total");
        for (Group group : Group.values()) {
            if (get("kills." + group.id()) > 0) {
                rows.add(new Row(Component.translatable("group.ot." + group.id()), whole(get("kills." + group.id())), -1));
            }
        }
        number(rows, "kills.players");
        number(rows, "kills.bosses");
        number(rows, "kills.headshot");
        number(rows, "kills.no_gun");
        value(rows, "best.kill_distance", meters(get("best.kill_distance")));
        number(rows, "damage.dealt");
        number(rows, "damage.taken");
        number(rows, "damage.blocked");
        number(rows, "shots.fired");
        number(rows, "shots.hit");
        value(rows, "accuracy", percent(get("shots.hit"), get("shots.fired")));
        number(rows, "shots.headshot");
        value(rows, "headshot_rate", percent(get("shots.headshot"), get("shots.hit")));
        value(rows, "best.hit_distance", meters(get("best.hit_distance")));
        number(rows, "hits.taken");
        number(rows, "hits.stopped_by_armor");
        number(rows, "reloads");
        number(rows, "grenades.thrown");

        heading(rows, "weapons");
        List<String> weapons = latest.stats().keySet().stream().filter(key -> key.startsWith("weapon."))
            .map(key -> key.substring("weapon.".length(), key.lastIndexOf('.'))).filter(name -> !name.isEmpty()).distinct().sorted().toList();
        weapons.stream().filter(name -> get("weapon." + name + ".shots") > 0)
            .max((a, b) -> Double.compare(get("weapon." + a + ".shots"), get("weapon." + b + ".shots")))
            .ifPresent(name -> value(rows, "favorite_weapon", item(name)));
        for (String name : weapons) {
            rows.add(new Row(item(name), Component.literal(Math.round(get("weapon." + name + ".kills")) + " / " + Math.round(get("weapon." + name + ".shots"))), -1));
        }

        heading(rows, "movement");
        value(rows, "distance.total", meters(get("distance.walk") + get("distance.sprint") + get("distance.crouch") + get("distance.swim") + get("distance.climb")));
        for (String key : new String[] {"walk", "sprint", "crouch", "swim", "climb", "fall"}) {
            value(rows, "distance." + key, meters(get("distance." + key)));
        }
        number(rows, "jumps");
        value(rows, "time.played", time(get("time.played")));
        value(rows, "time.raid", time(get("time.raid")));
        value(rows, "time.crouched", time(get("time.crouched")));

        heading(rows, "loot");
        for (String key : new String[] {"searched.containers", "searched.bodies", "loot.picked_up", "loot.items_out", "loot.value_out", "best.loot_value", "money.spent", "money.earned", "doors.unlocked"}) {
            number(rows, key);
        }
        heading(rows, "health");
        number(rows, "healing.health");
        number(rows, "injuries.treated");
        number(rows, "medicine.used");
        return rows;
    }

    private static double get(String key) {
        return latest.stats().getOrDefault(key, 0.0);
    }

    private static void heading(List<Row> rows, String key) {
        rows.add(new Row(Component.translatable("gui.ot.stat.section." + key), null, -1));
    }

    private static void value(List<Row> rows, String key, Component value) {
        rows.add(new Row(Component.translatable("gui.ot.stat." + key), value, -1));
    }

    private static void number(List<Row> rows, String key) {
        value(rows, key, whole(get(key)));
    }

    private static Component whole(double value) {
        return Component.literal(Long.toString(Math.round(value)));
    }

    private static Component percent(double part, double whole) {
        return Component.literal(whole <= 0 ? "0%" : Math.round(Math.min(1, part / whole) * 100) + "%");
    }

    private static Component meters(double value) {
        return Component.literal(value < 1000 ? Math.round(value) + " m" : String.format(Locale.ROOT, "%.1f km", value / 1000));
    }

    private static Component time(double seconds) {
        long all = Math.round(seconds);
        return Component.literal(String.format(Locale.ROOT, "%d:%02d:%02d", all / 3600, all / 60 % 60, all % 60));
    }

    private static Component item(String path) {
        // a gun by its name, not by the part it is built on; anything else as the item it is
        int end = path.indexOf('_');
        return Component.translatableWithFallback("gun.oa." + (end < 0 ? path : path.substring(0, end)), path);
    }
}
