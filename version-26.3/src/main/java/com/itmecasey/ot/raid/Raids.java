package com.itmecasey.ot.raid;

import net.minecraft.core.BlockPos;
import com.itmecasey.barelycore.api.entity.BarelyCoreEntities;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import java.util.function.Consumer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;

/** Ties raids and terminals to the game. */
public final class Raids {
    /** Set by the client half. */
    public static Consumer<TerminalPayload> onTerminal = payload -> {
    };
    public static Consumer<RaidPayload> onRaid = payload -> {
    };

    public static Consumer<SquadPayload> onSquad = payload -> {
    };

    public static Consumer<WatchPayload> onWatch = payload -> {
    };

    public static Consumer<MapPayload> onMap = payload -> {
    };

    public static Consumer<AfterPayload> onAfter = payload -> {
    };

    public static Consumer<MarkerPayload> onMarkers = payload -> {
    };

    public static Consumer<SkyPayload> onSky = payload -> {
    };

    public static Consumer<RaidSyncPayload> onSync = payload -> {
    };

    private Raids() {
    }

    /** Whether the player may open or shut the locked door whose lower half is here. */
    public static boolean opens(ServerPlayer player, BlockPos lower) {
        Raid raid = RaidHost.raidOf(player.getUUID());
        if (raid != null && raid.level == player.level()) {
            return raid.opens(player, lower);
        }
        return player.isCreative();
    }

    public static boolean inRaid(ServerPlayer player) {
        return RaidHost.inRaid(player.getUUID());
    }

    public static void init() {
        Bodies.init();
        BarelyCorePayloads.playToClient(TerminalPayload.TYPE, TerminalPayload.CODEC, (payload, player) -> onTerminal.accept(payload));
        BarelyCorePayloads.playToClient(SkyPayload.TYPE, SkyPayload.CODEC, (payload, player) -> onSky.accept(payload));
        BarelyCorePayloads.playToClient(RaidPayload.TYPE, RaidPayload.CODEC, (payload, player) -> onRaid.accept(payload));
        BarelyCorePayloads.playToClient(RaidSyncPayload.TYPE, RaidSyncPayload.CODEC, (payload, player) -> onSync.accept(payload));
        BarelyCorePayloads.playToServer(RaidReadyPayload.TYPE, RaidReadyPayload.CODEC, RaidHost::ready);
        BarelyCorePayloads.playToClient(SquadPayload.TYPE, SquadPayload.CODEC, (payload, player) -> onSquad.accept(payload));
        BarelyCorePayloads.playToClient(WatchPayload.TYPE, WatchPayload.CODEC, (payload, player) -> onWatch.accept(payload));
        BarelyCorePayloads.playToServer(WatchAction.TYPE, WatchAction.CODEC, RaidHost::watchAction);
        BarelyCorePayloads.playToServer(LeaveRaid.TYPE, LeaveRaid.CODEC, RaidHost::abandon);
        BarelyCorePayloads.playToClient(MapPayload.TYPE, MapPayload.CODEC, (payload, player) -> onMap.accept(payload));
        BarelyCorePayloads.playToClient(AfterPayload.TYPE, AfterPayload.CODEC, (payload, player) -> onAfter.accept(payload));
        BarelyCorePayloads.playToServer(PostRaidHealPayload.TYPE, PostRaidHealPayload.CODEC, PostRaidHealPayload::handle);
        BarelyCorePayloads.playToServer(TerminalAction.TYPE, TerminalAction.CODEC, Terminals::act);
        BarelyCorePayloads.playToServer(InsureAction.TYPE, InsureAction.CODEC, Terminals::insureSlot);
        BarelyCorePayloads.playToClient(MarkerPayload.TYPE, MarkerPayload.CODEC, (payload, player) -> onMarkers.accept(payload));
        BarelyCorePayloads.playToServer(MarkerAction.TYPE, MarkerAction.CODEC, Markers::chosen);
        BarelyCoreEvents.serverTick(Markers::tick);
        BarelyCoreEvents.rightClickBlock(Markers::clicked);
        BarelyCoreEvents.reloadListener(Ids.id("raid_settings"), new SettingsLoader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_loot"), new LootSpots.Loader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_enemies"), new RaidEnemies.Loader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_mood"), new Mood.Loader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_weather"), new Sky.Loader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_night"), new Night.Loader());
        BarelyCoreEvents.serverStarted(Terminals::started);
        BarelyCoreEvents.serverTick(server -> {
            Terminals.tick(server);
            RaidHost.tick(server);
        });
        // before the maps let go of their plots
        BarelyCoreEvents.serverStopping(server -> {
            Terminals.stopping();
            RaidHost.stopping(server);
        });
        BarelyCoreEvents.playerJoin(RaidHost::joined);
        BarelyCoreEvents.playerRespawn((player, end) -> RaidHost.joined(player));
        BarelyCoreEvents.playerLeave(player -> {
            Terminals.left(player);
            RaidHost.left(player);
        });
        BarelyCoreEvents.playerChangeDimension(RaidHost::changedDimension);
        BarelyCoreEvents.livingDeath((entity, source) -> RaidHost.died(entity, source));
        BarelyCoreEvents.rightClickItem((player, level, hand) ->
            player instanceof ServerPlayer server && RaidHost.used(server, player.getItemInHand(hand)) ? InteractionResult.SUCCESS : InteractionResult.PASS);
        BarelyCoreEntities.onJoin(RaidHost::appeared);
    }
}
