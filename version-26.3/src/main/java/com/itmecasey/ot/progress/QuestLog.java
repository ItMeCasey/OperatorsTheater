package com.itmecasey.ot.progress;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import io.netty.buffer.ByteBuf;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import org.slf4j.Logger;

/**
 * The player's quests in Barely Questing, for the Tasks tab, read by name. A chapter is a trader. Locked and hidden quests are left out.
 * Barely Questing's script API says neither what state a quest is in nor what is in the book in a usable form, so this reads its engine.
 */
public final class QuestLog {
    public enum State {
        ACTIVE, AVAILABLE, UNCLAIMED, DONE
    }

    public record Goal(Component text, long have, long need) {
        static final StreamCodec<RegistryFriendlyByteBuf, Goal> CODEC = StreamCodec.composite(ComponentSerialization.TRUSTED_STREAM_CODEC, Goal::text,
            ByteBufCodecs.VAR_LONG, Goal::have, ByteBufCodecs.VAR_LONG, Goal::need, Goal::new);
    }

    public record Quest(String trader, String title, State state, List<Goal> goals) {
        private static final StreamCodec<ByteBuf, State> STATE = ByteBufCodecs.idMapper(i -> State.values()[Math.floorMod(i, State.values().length)], State::ordinal);
        static final StreamCodec<RegistryFriendlyByteBuf, Quest> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, Quest::trader,
            ByteBufCodecs.STRING_UTF8, Quest::title, STATE, Quest::state, Goal.CODEC.apply(ByteBufCodecs.list()), Quest::goals, Quest::new);
    }

    private static final Logger LOG = LogUtils.getLogger();
    private static boolean broken;

    private QuestLog() {
    }

    static List<Quest> of(UUID player) {
        List<Quest> out = new ArrayList<>();
        if (broken || !BarelyCoreMods.isLoaded("barelyquesting")) {
            return out;
        }
        try {
            Field held = Class.forName("com.itmecasey.barelyquesting.core.script.QuestApi").getDeclaredField("server");
            held.setAccessible(true);
            Object server = held.get(null);
            if (server == null) {
                return out;
            }
            Object engine = call(server, "engine");
            Object teams = call(engine, "teams");
            String team = (String) field(teams.getClass().getMethod("teamOf", UUID.class).invoke(teams, player), "id");
            Class<?> quest = Class.forName("com.itmecasey.barelyquesting.core.model.Quest");
            Class<?> def = Class.forName("com.itmecasey.barelyquesting.core.model.Def");
            var visible = engine.getClass().getMethod("isVisible", String.class, quest);
            var status = engine.getClass().getMethod("status", String.class, UUID.class, quest);
            var progress = engine.getClass().getMethod("taskProgress", String.class, String.class, String.class);
            var target = engine.getClass().getMethod("targetOf", def);
            var type = Class.forName("com.itmecasey.barelyquesting.core.task.TaskTypes").getMethod("get", String.class);
            var describe = Class.forName("com.itmecasey.barelyquesting.core.task.TaskType").getMethod("describe", def);
            for (Object chapter : (List<?>) field(call(engine, "book"), "chapters")) {
                String trader = (String) field(chapter, "title");
                for (Object each : (List<?>) field(chapter, "quests")) {
                    State state = switch (((Enum<?>) status.invoke(engine, team, player, each)).name()) {
                        case "IN_PROGRESS" -> State.ACTIVE;
                        case "AVAILABLE" -> State.AVAILABLE;
                        case "COMPLETE" -> State.UNCLAIMED;
                        case "CLAIMED" -> State.DONE;
                        default -> null;
                    };
                    if (state == null || !(boolean) visible.invoke(engine, team, each)) {
                        continue;
                    }
                    List<Goal> goals = new ArrayList<>();
                    if (state == State.ACTIVE || state == State.AVAILABLE) {
                        for (Object task : (List<?>) field(each, "tasks")) {
                            String kind = (String) field(task, "type");
                            Object known = type.invoke(null, kind);
                            Component text = kind.equals("ot_raid") ? raid(task)
                                : Component.literal(known == null ? kind : (String) describe.invoke(known, task));
                            goals.add(new Goal(text, (long) progress.invoke(engine, team, field(each, "id"), field(task, "id")), (long) target.invoke(null, task)));
                        }
                    }
                    out.add(new Quest(trader, (String) field(each, "title"), state, goals));
                }
            }
        } catch (ReflectiveOperationException | ClassCastException | IllegalArgumentException e) {
            broken = true;
            LOG.warn("This Barely Questing cannot be read for the Tasks tab", e);
        }
        return out;
    }

    /** Barely Questing has no words for this mod's own task. */
    private static Component raid(Object task) throws ReflectiveOperationException {
        var text = task.getClass().getMethod("str", String.class, String.class);
        String map = (String) text.invoke(task, "map", "");
        String group = (String) text.invoke(task, "group", "any");
        long kills = (long) task.getClass().getMethod("num", String.class, long.class).invoke(task, "kills", 0L);
        Component where = map.isEmpty() ? Component.translatable("gui.ot.task.any_map") : Component.translatable("raid_map.ot." + map);
        if (kills <= 0) {
            return Component.translatable("gui.ot.task.extract", where);
        }
        Component who = group.equals("any") || group.equals("boss") ? Component.translatable("gui.ot.task." + group) : Component.translatable("group.ot." + group);
        return Component.translatable("gui.ot.task.extract_kills", where, kills, who);
    }

    private static Object call(Object on, String method) throws ReflectiveOperationException {
        return on.getClass().getMethod(method).invoke(on);
    }

    private static Object field(Object on, String name) throws ReflectiveOperationException {
        return on.getClass().getField(name).get(on);
    }
}
