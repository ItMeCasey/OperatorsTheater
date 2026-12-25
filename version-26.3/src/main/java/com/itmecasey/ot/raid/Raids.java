package com.itmecasey.ot.raid;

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

    public static Consumer<MapPayload> onMap = payload -> {
    };

    public static Consumer<AfterPayload> onAfter = payload -> {
    };

    private Raids() {
    }

    public static void init() {
        Bodies.init();
        BarelyCorePayloads.playToClient(TerminalPayload.TYPE, TerminalPayload.CODEC, (payload, player) -> onTerminal.accept(payload));
        BarelyCorePayloads.playToClient(RaidPayload.TYPE, RaidPayload.CODEC, (payload, player) -> onRaid.accept(payload));
        BarelyCorePayloads.playToClient(MapPayload.TYPE, MapPayload.CODEC, (payload, player) -> onMap.accept(payload));
        BarelyCorePayloads.playToClient(AfterPayload.TYPE, AfterPayload.CODEC, (payload, player) -> onAfter.accept(payload));
        BarelyCorePayloads.playToServer(TerminalAction.TYPE, TerminalAction.CODEC, Terminals::act);
        BarelyCoreEvents.reloadListener(Ids.id("raid_settings"), new SettingsLoader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_loot"), new LootSpots.Loader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_enemies"), new RaidEnemies.Loader());
        BarelyCoreEvents.reloadListener(Ids.id("raid_mood"), new Mood.Loader());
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
        BarelyCoreEvents.livingDeath((entity, source) -> RaidHost.died(entity, source.getEntity()));
        BarelyCoreEvents.rightClickItem((player, level, hand) ->
            player instanceof ServerPlayer server && RaidHost.used(server, player.getItemInHand(hand)) ? InteractionResult.SUCCESS : InteractionResult.PASS);
        BarelyCoreEntities.onJoin(RaidHost::appeared);
    }
}
