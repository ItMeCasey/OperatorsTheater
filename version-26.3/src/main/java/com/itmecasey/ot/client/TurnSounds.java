package com.itmecasey.ot.client;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;

/** Plays subtle gear rustle and boot scuff sounds when the player turns quickly inside a Raid world. */
final class TurnSounds {
    private static final SoundEvent TURN_GEAR = SoundEvent.createVariableRangeEvent(Ids.id("move.turn_gear"));
    private static final SoundEvent TURN_SCUFF = SoundEvent.createVariableRangeEvent(Ids.id("move.turn_scuff"));

    private static final float TURN_THRESHOLD_DEG = 28.0F;
    private static final float SCUFF_THRESHOLD_DEG = 38.0F;
    private static final float SLOW_WALK_THRESHOLD = 0.50F;
    private static final int GEAR_COOLDOWN_TICKS = 28;
    private static final int SCUFF_COOLDOWN_TICKS = 26;
    private static final int SHARED_COOLDOWN_TICKS = 14;

    private static final float GEAR_VOLUME = 0.16F;
    private static final float SCUFF_VOLUME = 0.24F;

    private static boolean hasYaw;
    private static float lastYaw;
    private static int gearCooldown;
    private static int scuffCooldown;
    private static int sharedCooldown;

    private TurnSounds() {
    }

    static void tick(Minecraft minecraft) {
        if (gearCooldown > 0) {
            gearCooldown--;
        }
        if (scuffCooldown > 0) {
            scuffCooldown--;
        }
        if (sharedCooldown > 0) {
            sharedCooldown--;
        }
        if (minecraft.isPaused() || minecraft.level == null || minecraft.player == null || !RaidWorld.current()
            || !minecraft.player.isAlive() || WatchView.watching() || minecraft.gui.screen() != null) {
            hasYaw = false;
            return;
        }
        float yaw = minecraft.player.getYRot();
        if (!hasYaw) {
            lastYaw = yaw;
            hasYaw = true;
            return;
        }
        float delta = Math.abs(Mth.wrapDegrees(yaw - lastYaw));
        lastYaw = yaw;
        if (minecraft.player.isShiftKeyDown()
            || minecraft.player.isCrouching()
            || RaidStanceHud.stanceIndex(minecraft.player) > 0
            || RaidStanceHud.walkSpeed(minecraft.player) <= SLOW_WALK_THRESHOLD) {
            return;
        }
        if (sharedCooldown > 0 || delta < TURN_THRESHOLD_DEG) {
            return;
        }
        RandomSource random = minecraft.level.getRandom();
        float pitch = 0.94F + random.nextFloat() * 0.12F;
        if (minecraft.player.onGround() && delta >= SCUFF_THRESHOLD_DEG && scuffCooldown == 0 && random.nextBoolean()) {
            play(minecraft, TURN_SCUFF, SCUFF_VOLUME, pitch);
            scuffCooldown = SCUFF_COOLDOWN_TICKS;
            sharedCooldown = SHARED_COOLDOWN_TICKS;
        } else if (gearCooldown == 0) {
            play(minecraft, TURN_GEAR, GEAR_VOLUME, pitch);
            gearCooldown = GEAR_COOLDOWN_TICKS;
            sharedCooldown = SHARED_COOLDOWN_TICKS;
        }
    }

    private static void play(Minecraft minecraft, SoundEvent sound, float volume, float pitch) {
        minecraft.getSoundManager().play(new SimpleSoundInstance(
            sound.location(),
            SoundSource.PLAYERS,
            volume,
            pitch,
            SoundInstance.createUnseededRandom(),
            false,
            0,
            SoundInstance.Attenuation.NONE,
            0.0,
            0.0,
            0.0,
            true
        ));
    }

    static void clear() {
        hasYaw = false;
        gearCooldown = 0;
        scuffCooldown = 0;
        sharedCooldown = 0;
    }
}
