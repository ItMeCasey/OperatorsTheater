package com.itmecasey.ot.client;

import com.itmecasey.ot.Ids;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.SoundManager;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundSource;

/** Plays the looping ambient bed for the active raid map when an ambience track is picked. */
final class MapAmbience {
    private static final Map<String, Identifier> TRACKS = Map.of(
        "factory", Ids.id("ambience.factory"),
        "harbor", Ids.id("ambience.harbor"),
        "metro", Ids.id("ambience.metro"),
        "old_town", Ids.id("ambience.old_town"),
        "quarry", Ids.id("ambience.quarry")
    );
    private static final float VOLUME = 0.5F;

    private static String currentMap = "";
    private static SoundInstance current;

    private MapAmbience() {
    }

    static void tick(Minecraft minecraft) {
        if (minecraft.level == null || minecraft.player == null || !(RaidView.inRaid() || WatchView.watching())) {
            stop(minecraft);
            return;
        }
        String map = activeMap(minecraft);
        Identifier track = TRACKS.get(map);
        if (track == null) {
            stop(minecraft);
            return;
        }
        SoundManager sounds = minecraft.getSoundManager();
        if (map.equals(currentMap) && current != null && sounds.isActive(current)) {
            return;
        }
        stop(minecraft);
        currentMap = map;
        current = new SimpleSoundInstance(
            track,
            SoundSource.AMBIENT,
            VOLUME,
            1.0F,
            SoundInstance.createUnseededRandom(),
            true,
            0,
            SoundInstance.Attenuation.NONE,
            0.0,
            0.0,
            0.0,
            true
        );
        sounds.play(current);
    }

    static void clear() {
        stop(Minecraft.getInstance());
    }

    private static String activeMap(Minecraft minecraft) {
        String raidMap = RaidView.currentMap();
        if (!raidMap.isEmpty()) {
            return Identifier.parse(raidMap).getPath();
        }
        return minecraft.level.dimension().identifier().getPath();
    }

    private static void stop(Minecraft minecraft) {
        if (current != null) {
            minecraft.getSoundManager().stop(current);
            current = null;
        }
        currentMap = "";
    }
}
