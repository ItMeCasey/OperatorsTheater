package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.ModInfo;
import java.util.List;
import java.util.UUID;
import java.util.stream.Stream;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.StatFormatter;
import net.minecraft.stats.Stats;

/**
 * Counts raids in the game's own statistics, which quest mods read: {@code ot:raids_extracted}, {@code ot:raids_lost} and
 * {@code ot:extracted_<map>} for each map of this mod.
 */
public final class RaidStats {
    private static final List<Identifier> ALL = Stream.of("raids_extracted", "raids_lost", "extracted_factory", "extracted_harbor", "extracted_dam",
        "extracted_old_town", "extracted_quarry", "extracted_metro", "extracted_downtown").map(Ids::id).toList();

    private static MinecraftServer server;

    private RaidStats() {
    }

    public static void init() {
        BarelyCoreRegistrations.registerAll(Registries.CUSTOM_STAT, ALL.stream().map(id -> new Entry<Identifier>(ModInfo.ID, id.getPath(), key -> id)).toList());
        BarelyCoreEvents.serverStarted(started -> {
            server = started;
            ALL.forEach(id -> Stats.CUSTOM.get(id, StatFormatter.DEFAULT));
        });
        BarelyCoreEvents.serverStopping(stopping -> server = null);
        RaidEvents.onExtracted((player, map) -> {
            award(player, Ids.id("raids_extracted"));
            award(player, Ids.id("extracted_" + map.getPath()));
        });
        RaidEvents.onDied((player, map) -> award(player, Ids.id("raids_lost")));
    }

    /** Somebody who is away misses the count. A map of another pack has no count of its own. */
    private static void award(UUID id, Identifier stat) {
        ServerPlayer player = server == null ? null : server.getPlayerList().getPlayer(id);
        if (player != null && ALL.contains(stat)) {
            player.awardStat(ALL.get(ALL.indexOf(stat)));
        }
    }
}
