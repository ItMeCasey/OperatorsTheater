package com.itmecasey.ot.script;

import java.util.List;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Consumer;
import java.util.logging.Logger;

/**
 * What scripts see as {@code OperatorsTheater}: raid events, the faction of a player and whether somebody is in a raid. Maps, loot, gear and the
 * people in raids are datapack JSON, so scripts change those with their own events.
 */
public final class OtApi {
    public static final Set<String> EVENTS = Set.of("raid_started", "raid_ended", "extracted", "died");
    private static final Logger LOG = Logger.getLogger("ot");
    private static final List<Listener> LISTENERS = new CopyOnWriteArrayList<>();
    private static volatile Game game;

    /** The half that needs the game; the mod installs it when it starts. */
    public interface Game {
        /** Empty for a player of no faction. */
        String faction(String player);

        /** False for a faction there is none of, or with no server. An empty name takes it away. */
        boolean setFaction(String player, String faction);

        boolean inRaid(String player);

        /** Takes an item stack, whatever the script engine calls one. */
        boolean foundInRaid(Object stack);
    }

    /** {@code player} is empty when a raid starts or ends, {@code raid} when a player gets out or dies. */
    public record Event(String name, String player, String raid, String map) {
    }

    private record Listener(String owner, String name, Consumer<Event> call) {
    }

    /** Which scripts this object was handed to; what they registered is dropped together on reload. */
    private final String owner;

    OtApi(String owner) {
        this.owner = owner;
    }

    public static void install(Game installed) {
        game = installed;
    }

    public void on(String event, Consumer<Event> listener) {
        if (!EVENTS.contains(event)) {
            throw new IllegalArgumentException("OperatorsTheater: unknown event " + event + ", use one of raid_started, raid_ended, extracted, died");
        }
        LISTENERS.add(new Listener(owner, event, listener));
    }

    /** Call it first in a server script that listens, so that a reload replaces the old listeners instead of adding to them. */
    public void clearListeners() {
        clear(owner);
    }

    public String faction(String player) {
        return game == null ? "" : game.faction(player);
    }

    public boolean setFaction(String player, String faction) {
        return game != null && game.setFaction(player, faction);
    }

    public boolean inRaid(String player) {
        return game != null && game.inRaid(player);
    }

    public boolean foundInRaid(Object stack) {
        return game != null && game.foundInRaid(stack);
    }

    /** Drops the listeners one kind of script registered, so that a reload does not stack them. */
    public static void clear(String owner) {
        LISTENERS.removeIf(listener -> listener.owner().equals(owner));
    }

    /** A listener that throws is logged as one line and skipped. */
    public static void fire(Event event) {
        for (Listener listener : LISTENERS) {
            if (listener.name().equals(event.name())) {
                try {
                    listener.call().accept(event);
                } catch (RuntimeException | LinkageError e) {
                    LOG.warning("Operator's Theater: a script listener for " + event.name() + " failed: " + e);
                }
            }
        }
    }
}
