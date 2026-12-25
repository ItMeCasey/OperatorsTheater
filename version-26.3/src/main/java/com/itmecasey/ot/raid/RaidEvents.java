package com.itmecasey.ot.raid;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.BiConsumer;
import net.minecraft.resources.Identifier;

/**
 * For other mods: what happens in raids. Listeners are called on the server thread and are to be added while mods load. Only types of the game
 * and of Java are passed, so that a mod can listen without compiling against this one. A player may be offline.
 */
public final class RaidEvents {
    private static final List<BiConsumer<UUID, Identifier>> STARTED = new CopyOnWriteArrayList<>();
    private static final List<BiConsumer<UUID, Identifier>> ENDED = new CopyOnWriteArrayList<>();
    private static final List<BiConsumer<UUID, Identifier>> EXTRACTED = new CopyOnWriteArrayList<>();
    private static final List<BiConsumer<UUID, Identifier>> DIED = new CopyOnWriteArrayList<>();

    private RaidEvents() {
    }

    /** A raid opened: its id and map. */
    public static void onStarted(BiConsumer<UUID, Identifier> listener) {
        STARTED.add(listener);
    }

    /** A raid is over and its copy of the map goes: its id and map. A server that stops ends none. */
    public static void onEnded(BiConsumer<UUID, Identifier> listener) {
        ENDED.add(listener);
    }

    /** A player got out: their id and the map. */
    public static void onExtracted(BiConsumer<UUID, Identifier> listener) {
        EXTRACTED.add(listener);
    }

    /** A player was killed or went missing and lost their gear: their id and the map. */
    public static void onDied(BiConsumer<UUID, Identifier> listener) {
        DIED.add(listener);
    }

    static void started(UUID raid, Identifier map) {
        STARTED.forEach(listener -> listener.accept(raid, map));
    }

    static void ended(UUID raid, Identifier map) {
        ENDED.forEach(listener -> listener.accept(raid, map));
    }

    static void extracted(UUID player, Identifier map) {
        EXTRACTED.forEach(listener -> listener.accept(player, map));
    }

    static void died(UUID player, Identifier map) {
        DIED.forEach(listener -> listener.accept(player, map));
    }
}
