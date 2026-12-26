package com.itmecasey.ot;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.raid.RaidHost;
import com.itmecasey.ot.safehouse.Safehouse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.storage.LevelData;
import net.minecraft.world.level.storage.LevelResource;

/**
 * A player of a Raid world starts in their Safehouse. Whoever plays is in adventure mode, so nothing is mined, and nothing of vanilla's comes by.
 * The overworld holds only a bare sealed room with the raid terminal, for a server whose Safehouses are turned off.
 */
final class RaidStart {
    private static final int FLOOR = 64;
    private static final int HALF = 3;
    private static final int HIGH = 4;
    private static final BlockPos TERMINAL = new BlockPos(0, FLOOR + 1, -HALF);

    private RaidStart() {
    }

    /** After the raids' own listeners, which first bring back whoever belongs elsewhere. */
    static void init() {
        BarelyCoreEvents.serverStarted(RaidStart::started);
        BarelyCoreEvents.playerJoin(RaidStart::arrived);
        BarelyCoreEvents.playerRespawn((player, end) -> arrived(player));
    }

    private static void started(MinecraftServer server) {
        if (!RaidWorld.is(server)) {
            return;
        }
        try {
            Path marker = server.getWorldPath(LevelResource.ROOT).resolve(RaidWorld.MARKER_FILE);
            if (!Files.exists(marker)) {
                Files.writeString(marker, "ot:raid\n", StandardCharsets.UTF_8);
            }
        } catch (IOException ignored) {
        }
        ServerLevel level = server.overworld();
        if (!level.getBlockState(TERMINAL).is(OtContent.TERMINAL)) {
            build(level);
        }
        level.setRespawnData(LevelData.RespawnData.of(Level.OVERWORLD, new BlockPos(0, FLOOR + 1, 1), 180, 0));
        level.getGameRules().set(GameRules.RESPAWN_RADIUS, 0, server);
        level.getGameRules().set(GameRules.SPAWN_WANDERING_TRADERS, false, server);
        level.getGameRules().set(GameRules.SPAWN_PHANTOMS, false, server);
        level.getGameRules().set(GameRules.SPAWN_PATROLS, false, server);
    }

    private static void build(ServerLevel level) {
        for (int x = -HALF - 1; x <= HALF + 1; x++) {
            for (int z = -HALF - 1; z <= HALF + 1; z++) {
                for (int y = 0; y <= HIGH + 1; y++) {
                    boolean shell = y == 0 || y == HIGH + 1 || Math.abs(x) > HALF || Math.abs(z) > HALF;
                    boolean lamp = y == HIGH + 1 && Math.abs(x) == 2 && Math.abs(z) == 2;
                    Block block = lamp ? Blocks.SEA_LANTERN : shell ? Blocks.SMOOTH_STONE : Blocks.AIR;
                    level.setBlock(new BlockPos(x, FLOOR + y, z), block.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
        level.setBlock(TERMINAL, OtContent.TERMINAL.defaultBlockState().setValue(RaidTerminalBlock.FACING, Direction.SOUTH), Block.UPDATE_CLIENTS);
    }

    /** Anyone who plays and is in the overworld goes to their Safehouse, or without one to the room: the first time, after dying, after a fall. */
    private static void arrived(ServerPlayer player) {
        MinecraftServer server = player.level().getServer();
        if (!RaidWorld.is(server) || RaidHost.inRaid(player.getUUID()) || player.isCreative() || player.isSpectator()) {
            return;
        }
        player.setGameMode(GameType.ADVENTURE);
        if (player.level() == server.overworld() && Safehouse.enter(player, player.getUUID())) {
            return;
        }
        boolean inside = player.level() == server.overworld() && Math.abs(player.getX()) <= HALF + 1 && Math.abs(player.getZ()) <= HALF + 1
            && player.getY() > FLOOR && player.getY() < FLOOR + HIGH;
        if (!inside && player.level() == server.overworld()) {
            player.teleportTo(server.overworld(), 0.5, FLOOR + 1, 1.5, Set.of(), 180, 0, true);
        }
    }
}
