package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.faction.Faction;
import com.itmecasey.ot.faction.Factions;
import com.itmecasey.ot.script.KubeJsBridge;
import com.itmecasey.ot.script.ModJsBridge;
import com.itmecasey.ot.script.OtApi;
import java.util.UUID;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.ItemStack;

/** The game behind the script global, and the bridges to ModJS and KubeJS, which do nothing without them. */
public final class ScriptGame implements OtApi.Game {
    private static MinecraftServer server;

    public static void init() {
        OtApi.install(new ScriptGame());
        BarelyCoreEvents.serverStarted(started -> server = started);
        BarelyCoreEvents.serverStopping(stopping -> server = null);
        RaidEvents.onStarted((raid, map) -> OtApi.fire(new OtApi.Event("raid_started", "", raid.toString(), map.toString())));
        RaidEvents.onEnded((raid, map) -> OtApi.fire(new OtApi.Event("raid_ended", "", raid.toString(), map.toString())));
        RaidEvents.onExtracted((player, map) -> OtApi.fire(new OtApi.Event("extracted", player.toString(), "", map.toString())));
        RaidEvents.onDied((player, map) -> OtApi.fire(new OtApi.Event("died", player.toString(), "", map.toString())));
        if (BarelyCoreMods.isLoaded("modjs")) {
            ModJsBridge.install();
        }
        if (BarelyCoreMods.isLoaded("kubejs")) {
            KubeJsBridge.install(BarelyCoreMods.gameDir());
        }
    }

    @Override
    public String faction(String player) {
        Faction faction = server == null ? null : Factions.get(server).of(UUID.fromString(player));
        return faction == null ? "" : faction.id();
    }

    @Override
    public boolean setFaction(String player, String faction) {
        Faction wanted = Faction.of(faction);
        if (server == null || wanted == null && !faction.isEmpty()) {
            return false;
        }
        Factions.get(server).set(UUID.fromString(player), wanted);
        return true;
    }

    @Override
    public boolean inRaid(String player) {
        return RaidHost.inRaid(UUID.fromString(player));
    }

    @Override
    public boolean foundInRaid(Object stack) {
        return stack instanceof ItemStack item && FoundInRaid.is(item);
    }
}
