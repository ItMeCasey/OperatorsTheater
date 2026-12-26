package com.itmecasey.ot.client;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.safehouse.Safehouse;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.SoundManager;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundSource;

/** Rotates through the Safehouse music tracks (1 -> 2 -> 4 -> 5) while the player is inside the Safehouse dimension. */
final class SafehouseMusic {
    private static final List<Identifier> TRACKS = List.of(
        Ids.id("music.safehouse.1"),
        Ids.id("music.safehouse.2"),
        Ids.id("music.safehouse.4"),
        Ids.id("music.safehouse.5")
    );
    private static final float VOLUME = 1.0F;

    private static int nextIndex;
    private static SoundInstance current;

    private SafehouseMusic() {
    }

    static void tick(Minecraft minecraft) {
        if (minecraft.level == null || minecraft.player == null || minecraft.level.dimension() != Safehouse.LEVEL) {
            stop(minecraft);
            return;
        }
        minecraft.getMusicManager().stopPlaying();
        SoundManager sounds = minecraft.getSoundManager();
        if (current != null && sounds.isActive(current)) {
            return;
        }
        Identifier track = TRACKS.get(nextIndex);
        nextIndex = (nextIndex + 1) % TRACKS.size();
        current = new SimpleSoundInstance(
            track,
            SoundSource.MUSIC,
            VOLUME,
            1.0F,
            SoundInstance.createUnseededRandom(),
            false,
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
        nextIndex = 0;
    }

    private static void stop(Minecraft minecraft) {
        if (current != null) {
            minecraft.getSoundManager().stop(current);
            current = null;
        }
    }
}
