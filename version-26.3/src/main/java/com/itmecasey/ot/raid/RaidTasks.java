package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.ot.faction.Group;
import com.mojang.logging.LogUtils;
import java.util.Collections;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.ToLongFunction;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import org.slf4j.Logger;

/**
 * The quest task {@code ot_raid} for Barely Questing, found by name: get out of a raid, on a given map and having killed so many if asked. It counts raids
 * ended while the quest is open, up to {@code count}. {@code map} is a name such as factory; {@code group} is strays, wardens, crows,
 * black_guard, hunters or boss, and left out for any enemy; {@code kills} is how many in that one raid. Without Barely Questing nothing happens.
 */
public final class RaidTasks {
    private static final Logger LOG = LogUtils.getLogger();
    /** How long a way out is waiting to be seen by the quests, in milliseconds. */
    private static final long FRESH = 30_000;

    /** How somebody got out. */
    private record Result(UUID raid, String map, Map<String, Integer> kills, long time) {
    }

    /** What one player has killed in one raid. */
    private record Tally(UUID raid, Map<String, Integer> kills) {
    }

    private static final Map<UUID, Tally> KILLS = new HashMap<>();
    /** The tasks that have counted a raid, by raid and team: a team gets out of a raid once, however many of it do. */
    private static final Map<String, Set<Object>> COUNTED = new HashMap<>();
    private static Object questing;
    /** The raid each player was last seen in. */
    private static final Map<UUID, UUID> IN = new HashMap<>();
    private static final Map<UUID, Result> OUT = new HashMap<>();

    private RaidTasks() {
    }

    public static void init() {
        if (!BarelyCoreMods.isLoaded("barelyquesting")) {
            return;
        }
        try {
            questing = Class.forName("com.itmecasey.barelyquesting.core.script.Bridges").getField("API").get(null);
            questing.getClass().getMethod("newTaskType", String.class, long.class, ToLongFunction.class).invoke(questing, "ot_raid", 1L, (ToLongFunction<Object>) RaidTasks::poll);
        } catch (ReflectiveOperationException e) {
            LOG.warn("This Barely Questing takes no task types: {}", e.toString());
            return;
        }
        BarelyCoreEvents.serverTick(server -> server.getPlayerList().getPlayers().forEach(player -> {
            Raid raid = RaidHost.raidOf(player.getUUID());
            if (raid != null) {
                IN.put(player.getUUID(), raid.id);
            }
        }));
        BarelyCoreEvents.livingDeath((entity, source) -> {
            if (entity instanceof Fighter fighter && source.getEntity() instanceof ServerPlayer player && RaidHost.inRaid(player.getUUID())) {
                UUID raid = RaidHost.raidOf(player.getUUID()).id;
                // what was killed in another raid does not count here
                Map<String, Integer> kills = KILLS.compute(player.getUUID(), (id, tally) -> tally != null && tally.raid.equals(raid) ? tally : new Tally(raid, new HashMap<>())).kills;
                Group group = fighter.group();
                kills.merge(group.ordinal() >= Group.FOREMAN.ordinal() ? "boss" : group.id(), 1, Integer::sum);
                kills.merge("any", 1, Integer::sum);
            }
        });
        RaidEvents.onExtracted((player, map) -> {
            Tally tally = KILLS.remove(player);
            // whoever got out is already marked as done with the raid, so it is the one seen last
            UUID raid = IN.remove(player);
            if (raid != null) {
                OUT.put(player, new Result(raid, map.getPath(), tally != null && tally.raid.equals(raid) ? tally.kills : Map.of(), System.currentTimeMillis()));
            }
        });
        RaidEvents.onDied((player, map) -> KILLS.remove(player));
        BarelyCoreEvents.serverStopping(server -> {
            KILLS.clear();
            OUT.clear();
            COUNTED.clear();
            IN.clear();
        });
    }

    /** Barely Questing asks this now and then, only for quests that are open. The context is its own class. */
    private static long poll(Object context) {
        try {
            long current = (long) call(context, "current");
            Result result = OUT.get(UUID.fromString((String) call(context, "playerId")));
            if (result == null || System.currentTimeMillis() - result.time > FRESH) {
                return current;
            }
            String map = text(context, "map", "");
            double kills = (double) context.getClass().getMethod("number", String.class, double.class).invoke(context, "kills", 0D);
            if (!map.isEmpty() && !map.equals(result.map) || result.kills.getOrDefault(text(context, "group", "any"), 0) < kills) {
                return current;
            }
            String team = (String) questing.getClass().getMethod("teamName", String.class).invoke(questing, call(context, "playerId"));
            Set<Object> counted = COUNTED.computeIfAbsent(result.raid + " " + team, key -> Collections.newSetFromMap(new IdentityHashMap<>()));
            return counted.add(call(context, "params")) ? current + 1 : current;
        } catch (ReflectiveOperationException | IllegalArgumentException e) {
            LOG.warn("Barely Questing asked in a way this mod does not know: {}", e.toString());
            return 0;
        }
    }

    private static Object call(Object context, String method) throws ReflectiveOperationException {
        return context.getClass().getMethod(method).invoke(context);
    }

    private static String text(Object context, String key, String fallback) throws ReflectiveOperationException {
        return (String) context.getClass().getMethod("param", String.class, String.class).invoke(context, key, fallback);
    }
}
