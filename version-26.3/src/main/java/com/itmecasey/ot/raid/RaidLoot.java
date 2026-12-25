package com.itmecasey.ot.raid;

import com.itmecasey.ot.raid.LootSpots.Container;
import com.itmecasey.ot.raid.LootSpots.Loose;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;

/**
 * For the mod that makes the loot. Every raid draws which of its map's places for loot it fills. They are handed over chunk by chunk, each place once in a
 * raid and as soon as its chunk is there, so that nothing has to load the whole map. What it puts there should go through {@link FoundInRaid#mark}.
 */
public final class RaidLoot {
    private static final List<Placer> PLACERS = new CopyOnWriteArrayList<>();

    private RaidLoot() {
    }

    @FunctionalInterface
    public interface Placer {
        /**
         * Called on the server thread. Positions are those in the level. All of it is in one chunk, which is loaded. When the raid ends its copy of the
         * map is thrown away with everything in it.
         */
        void place(ServerLevel level, UUID raid, Identifier map, List<Container> containers, List<Loose> loose);
    }

    /** To be called while mods load. */
    public static void onPlace(Placer placer) {
        PLACERS.add(placer);
    }

    static boolean wanted() {
        return !PLACERS.isEmpty();
    }

    static void place(ServerLevel level, UUID raid, Identifier map, List<Container> containers, List<Loose> loose) {
        PLACERS.forEach(placer -> placer.place(level, raid, map, containers, loose));
    }
}
