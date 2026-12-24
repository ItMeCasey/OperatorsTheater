package com.itmecasey.ot.map;

import java.util.List;
import java.util.stream.StreamSupport;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.chunk.LevelChunk;

/** What the server's events do for the map dimensions. */
public final class Maps {
    private Maps() {
    }

    public static List<ServerLevel> levels(MinecraftServer server) {
        return StreamSupport.stream(server.getAllLevels().spliterator(), false).filter(level -> MapGenerator.mapOf(level) != null).toList();
    }

    public static void started(MinecraftServer server) {
        levels(server).forEach(level -> RaidPlots.of(level).started(level));
    }

    public static void stopping() {
        MapSaver.stop();
        MapStore.stop();
    }

    public static void tick(MinecraftServer server) {
        MapSaver.tickAll();
        for (ServerLevel level : levels(server)) {
            RaidPlots.of(level).tick(level);
        }
    }

    public static void chunkLoaded(ServerLevel level, LevelChunk chunk) {
        RaidPlots.loaded(level, chunk);
    }
}
