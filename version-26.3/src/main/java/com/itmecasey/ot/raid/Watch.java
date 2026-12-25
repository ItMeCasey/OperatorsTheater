package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.Raid.Member;
import java.util.List;
import net.minecraft.network.protocol.game.ClientboundSetCameraPacket;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;

/**
 * A fallen player sees through the eyes of their living squad mates, and nothing else: the camera is put back on a mate every tick, so
 * there is no flying around and no looking at anybody else.
 */
final class Watch {
    private Watch() {
    }

    /** The squad mates of one who fell that are alive, on the map and connected. */
    static List<ServerPlayer> mates(Raid raid, Member fallen) {
        return raid.members.values().stream().filter(other -> other != fallen && other.squad == fallen.squad && other.there && !other.done)
            .map(other -> raid.level.getServer().getPlayerList().getPlayer(other.id))
            .filter(player -> player != null && player.level() == raid.level && player.isAlive()).toList();
    }

    /** False when there is nobody to watch. */
    static boolean begin(Raid raid, Member member, ServerPlayer player) {
        if (mates(raid, member).isEmpty()) {
            return false;
        }
        member.watched = 0;
        member.watchFor = 0;
        player.setGameMode(GameType.SPECTATOR);
        tick(raid, member, player);
        return true;
    }

    /** False once it is over. */
    static boolean tick(Raid raid, Member member, ServerPlayer player) {
        List<ServerPlayer> mates = mates(raid, member);
        if (mates.isEmpty() || !player.isAlive()) {
            return false;
        }
        int at = mates.stream().map(ServerPlayer::getUUID).toList().indexOf(member.watchedId);
        // the one who was watched is gone: whoever stands at their place in the list
        member.watched = at >= 0 ? at : Math.floorMod(member.watched, mates.size());
        ServerPlayer mate = mates.get(member.watched);
        member.watchedId = mate.getUUID();
        if (!player.isSpectator()) {
            player.setGameMode(GameType.SPECTATOR);
        }
        if (player.getCamera() != mate) {
            player.setCamera(mate);
        }
        // again and again: the client ignores it while it does not know the mate yet
        if (member.watchFor++ % 10 == 0) {
            player.connection.send(new ClientboundSetCameraPacket(mate));
            BarelyCorePayloads.sendToPlayer(player, new WatchPayload(member.name(mate), member.watched + 1, mates.size()));
            raid.sendWeather(player);
        }
        return true;
    }

    static void step(Raid raid, Member member, ServerPlayer player, int step) {
        List<ServerPlayer> mates = mates(raid, member);
        if (!mates.isEmpty()) {
            member.watched = Math.floorMod(member.watched + Integer.signum(step), mates.size());
            member.watchedId = mates.get(member.watched).getUUID();
            member.watchFor = 0;
        }
    }

    static void end(ServerPlayer player) {
        player.setCamera(player);
        BarelyCorePayloads.sendToPlayer(player, WatchPayload.OVER);
    }
}
