package com.itmecasey.ot;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.ot.enemy.Enemies;
import com.itmecasey.ot.map.MapCommands;
import com.itmecasey.ot.map.MapGenerator;
import com.itmecasey.ot.map.Maps;
import com.itmecasey.ot.raid.FactionDesk;
import com.itmecasey.ot.raid.RaidStats;
import com.itmecasey.ot.raid.ScriptGame;
import com.itmecasey.ot.raid.Raids;
import com.itmecasey.ot.safehouse.Safehouse;
import com.itmecasey.ot.safehouse.SafehouseBlocks;
import com.itmecasey.ot.voice.Voices;
import com.mojang.serialization.MapCodec;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.chunk.ChunkGenerator;

/** Everything the mod registers, through Barely Core. */
public final class OperatorsTheater {
    private OperatorsTheater() {
    }

    public static void init() {
        OtConfig.register();
        Registration.init();
        SafehouseBlocks.init();
        Voices.init();
        Enemies.init();
        FactionDesk.init();
        RaidStats.init();
        com.itmecasey.ot.progress.Progress.init();
        ScriptGame.init();
        // before the maps, which let go of their plots when the server stops
        Raids.init();
        com.itmecasey.ot.raid.RaidDrops.init();
        com.itmecasey.ot.raid.TakeLootPayload.init();
        com.itmecasey.ot.raid.PlaceItemPayload.init();
        com.itmecasey.ot.enemy.Hearing.init();
        com.itmecasey.ot.raid.Droplets.init();
        Safehouse.init();
        RaidWorld.init();
        RaidStart.init();
        BarelyCoreRegistrations.registerAll(Registries.CHUNK_GENERATOR, List.of(new Entry<MapCodec<? extends ChunkGenerator>>(ModInfo.ID, "map", key -> MapGenerator.CODEC)));
        BarelyCoreEvents.serverStarted(Maps::started);
        BarelyCoreEvents.serverStopping(server -> Maps.stopping());
        BarelyCoreEvents.serverTick(Maps::tick);
        BarelyCoreEvents.chunkLoaded(Maps::chunkLoaded);
        BarelyCoreEvents.commands((dispatcher, context) -> MapCommands.register(dispatcher));
    }
}
