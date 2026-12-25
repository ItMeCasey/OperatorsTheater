package com.itmecasey.ot.raid;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Function;
import java.util.function.IntSupplier;

/**
 * Squads, and the raids they are waiting for. Squads that are ready for the same map while its countdown runs go into the same raid. It
 * belongs to the server players live on and knows nothing about where a raid runs: that is up to whoever gets the launch.
 */
public final class Lobby {
    /** What a map allows, and how many ticks a raid on it waits for more squads. {@code players} counts all squads together. */
    public record Limits(int squads, int squadSize, int players, int countdown) {
    }

    /** What is left of the countdown once no more squads fit. */
    static final int FULL_COUNTDOWN = 60;

    private static final class Waiting {
        final List<Squad> squads = new ArrayList<>();
        int ticks;
    }

    private final Map<UUID, Squad> squads = new HashMap<>();
    private final Map<String, Waiting> waiting = new LinkedHashMap<>();
    private final Function<String, Limits> limits;
    private final BiConsumer<String, List<List<UUID>>> launch;

    /** How many more players may go into raids now. */
    private final IntSupplier room;

    public Lobby(Function<String, Limits> limits, BiConsumer<String, List<List<UUID>>> launch) {
        this(limits, launch, () -> Integer.MAX_VALUE);
    }

    /** {@code limits} gives null for a map that cannot be played. */
    public Lobby(Function<String, Limits> limits, BiConsumer<String, List<List<UUID>>> launch, IntSupplier room) {
        this.room = room;
        this.limits = limits;
        this.launch = launch;
    }

    /** A player without a squad is a squad of one. */
    public Squad squad(UUID player) {
        return squads.computeIfAbsent(player, Squad::new);
    }

    public boolean pick(UUID player, String map) {
        Squad squad = squad(player);
        if (!squad.leader().equals(player) || limits.apply(map) == null || squad.map.equals(map)) {
            return false;
        }
        unqueue(squad);
        squad.map = map;
        return true;
    }

    public boolean invite(UUID player, UUID other) {
        Squad squad = squad(player);
        return squad.leader().equals(player) && !squad.members.contains(other) && squad.invited.add(other);
    }

    public boolean accept(UUID player, UUID leader) {
        Squad squad = squads.get(leader);
        if (squad == null || !squad.leader().equals(leader) || !squad.invited.contains(player)) {
            return false;
        }
        Limits limit = limits.apply(squad.map);
        if (limit != null && squad.members.size() >= limit.squadSize) {
            return false;
        }
        leave(player);
        unqueue(squad);
        squad.invited.remove(player);
        squad.members.add(player);
        squads.put(player, squad);
        return true;
    }

    /** Also when a player goes offline. The next member leads. */
    public void leave(UUID player) {
        Squad squad = squads.remove(player);
        if (squad != null) {
            unqueue(squad);
            squad.members.remove(player);
        }
    }

    public boolean fits(Squad squad) {
        Limits limit = limits.apply(squad.map);
        return limit != null && squad.members.size() <= Math.min(limit.squadSize, limit.players);
    }

    /** Once everybody in the squad is ready it waits for its raid; as soon as one is not, it does not. */
    public boolean ready(UUID player, boolean ready) {
        Squad squad = squad(player);
        if (!ready) {
            boolean was = squad.ready.contains(player);
            leaveQueue(squad);
            squad.ready.remove(player);
            return was;
        }
        if (!fits(squad) || !squad.ready.add(player)) {
            return false;
        }
        if (squad.ready.containsAll(squad.members)) {
            Limits limit = limits.apply(squad.map);
            Waiting raid = waiting.computeIfAbsent(squad.map, map -> new Waiting());
            if (raid.squads.isEmpty()) {
                raid.ticks = limit.countdown;
            }
            raid.squads.add(squad);
            if (raid.squads.size() >= limit.squads || players(raid.squads) >= limit.players) {
                raid.ticks = Math.min(raid.ticks, FULL_COUNTDOWN);
            }
        }
        return true;
    }

    /** Ticks until the player's squad deploys, or -1 when it is not waiting. */
    public int countdown(UUID player) {
        Squad squad = squad(player);
        Waiting raid = waiting.get(squad.map);
        return raid != null && raid.squads.contains(squad) ? raid.ticks : -1;
    }

    /** Whether the player's squad waits and would not get in now because the server's raids are full. */
    public boolean full(UUID player) {
        return countdown(player) >= 0 && squad(player).members.size() > room.getAsInt();
    }

    public int waiting(String map) {
        Waiting raid = waiting.get(map);
        return raid == null ? 0 : raid.squads.size();
    }

    public void tick() {
        for (Map.Entry<String, Waiting> entry : new LinkedHashMap<>(waiting).entrySet()) {
            Waiting raid = entry.getValue();
            if (raid.squads.isEmpty()) {
                waiting.remove(entry.getKey());
            } else if (--raid.ticks <= 0) {
                Limits limit = limits.apply(entry.getKey());
                int free = room.getAsInt();
                List<Squad> going = limit == null ? List.of() : fitting(raid.squads, limit, free);
                raid.squads.removeAll(going);
                if (limit == null) {
                    raid.squads.forEach(squad -> squad.ready.clear());
                    raid.squads.clear();
                } else {
                    // squads that did not fit wait for the next raid
                    // those held back because the raids are full go soon after there is room
                    raid.ticks = raid.squads.stream().anyMatch(squad -> squad.members.size() > free - players(going)) ? Math.min(limit.countdown, FULL_COUNTDOWN) : limit.countdown;
                }
                List<List<UUID>> players = going.stream().map(squad -> List.copyOf(squad.members)).toList();
                going.forEach(squad -> squad.ready.clear());
                if (!players.isEmpty()) {
                    launch.accept(entry.getKey(), players);
                }
            }
        }
    }

    private static int players(List<Squad> squads) {
        return squads.stream().mapToInt(squad -> squad.members.size()).sum();
    }

    /** The longest waiting go first; one that is too big for what is left lets smaller ones past. */
    private static List<Squad> fitting(List<Squad> waiting, Limits limit, int free) {
        List<Squad> going = new ArrayList<>();
        for (Squad squad : waiting) {
            if (going.size() < limit.squads && players(going) + squad.members.size() <= Math.min(limit.players, free)) {
                going.add(squad);
            }
        }
        return going;
    }

    private void leaveQueue(Squad squad) {
        Waiting raid = waiting.get(squad.map);
        if (raid != null) {
            raid.squads.remove(squad);
        }
    }

    private void unqueue(Squad squad) {
        leaveQueue(squad);
        squad.ready.clear();
    }
}
