package com.itmecasey.ot.progress;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.server.level.ServerPlayer;
import org.slf4j.Logger;

/** The player's trader tasks in Operator's Exchange, for the Tasks tab, asked by name. */
public final class TaskLog {
    /** In the order they are shown. */
    public enum State {
        READY, OPEN, DONE
    }

    public record Goal(Component text, int have, int need) {
        static final StreamCodec<RegistryFriendlyByteBuf, Goal> CODEC = StreamCodec.composite(ComponentSerialization.TRUSTED_STREAM_CODEC, Goal::text,
            ByteBufCodecs.VAR_INT, Goal::have, ByteBufCodecs.VAR_INT, Goal::need, Goal::new);
    }

    public record Task(Component trader, String title, State state, List<Goal> goals) {
        private static final StreamCodec<ByteBuf, State> STATE = ByteBufCodecs.idMapper(i -> State.values()[Math.floorMod(i, State.values().length)], State::ordinal);
        static final StreamCodec<RegistryFriendlyByteBuf, Task> CODEC = StreamCodec.composite(ComponentSerialization.TRUSTED_STREAM_CODEC, Task::trader,
            ByteBufCodecs.STRING_UTF8, Task::title, STATE, Task::state, Goal.CODEC.apply(ByteBufCodecs.list()), Task::goals, Task::new);
    }

    private static final Logger LOG = LogUtils.getLogger();
    private static boolean broken;

    private TaskLog() {
    }

    /** The player's tasks as they stand, for the raid report too. */
    public static List<Task> tasks(ServerPlayer player) {
        return of(player);
    }

    static List<Task> of(ServerPlayer player) {
        List<Task> out = new ArrayList<>();
        if (broken || !BarelyCoreMods.isLoaded("oe")) {
            return out;
        }
        try {
            Object found = Class.forName("com.itmecasey.oe.deal.ExchangeTasks").getMethod("list", ServerPlayer.class).invoke(null, player);
            for (Object each : (List<?>) found) {
                Map<?, ?> task = (Map<?, ?>) each;
                List<Goal> goals = ((List<?>) task.get("goals")).stream().map(goal -> (Map<?, ?>) goal)
                    .map(goal -> new Goal((Component) goal.get("text"), (Integer) goal.get("have"), (Integer) goal.get("need"))).toList();
                State state = switch ((String) task.get("state")) {
                    case "ready" -> State.READY;
                    case "done" -> State.DONE;
                    default -> State.OPEN;
                };
                out.add(new Task((Component) task.get("trader_name"), (String) task.get("title"), state, goals));
            }
        } catch (ReflectiveOperationException | ClassCastException | NullPointerException e) {
            broken = true;
            LOG.warn("This Operator's Exchange cannot be read for the Tasks tab", e);
        }
        return out;
    }
}
