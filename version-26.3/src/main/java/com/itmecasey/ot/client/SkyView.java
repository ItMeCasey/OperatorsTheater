package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.raid.SkyPayload;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;

/** The weather of the raid as this client draws it: Arc Effects' clouds, snow or dust in the air, and how far the fog lets one see. */
public final class SkyView {
    private static final SkyPayload NONE = new SkyPayload("off", 0, "", 0, 0);
    private static final ParticleOptions DUST = new DustParticleOptions(0xB89A6A, 1.2F);
    private static final float OPEN = 512;
    private static SkyPayload now = NONE;
    private static String clouds = "off";
    private static float fog = OPEN;

    private SkyView() {
    }

    static void update(SkyPayload payload) {
        now = payload;
    }

    static void clear() {
        now = NONE;
        fog = OPEN;
        show("off");
    }

    /** How far the fog lets one see right now, or 0 where there is none. */
    public static float fog() {
        return fog < OPEN ? fog : 0;
    }

    static void tick(Minecraft minecraft) {
        if (!(RaidView.inRaid() || WatchView.watching()) || minecraft.level == null || minecraft.player == null) {
            if (now != NONE || !clouds.equals("off")) {
                clear();
            }
            return;
        }
        show(now.clouds());
        // Pin client rain/thunder to the raid's sky every tick so vanilla weather packets
        // (START_RAINING/STOP_RAINING/RAIN_LEVEL_CHANGE from the server or overworld) cannot reset it.
        minecraft.level.setRainLevel(now.rain());
        minecraft.level.setThunderLevel(now.thunder());
        // under a roof the weather is outside
        boolean open = minecraft.level.canSeeSky(BlockPos.containing(minecraft.player.getEyePosition()));
        float want = open && now.fog() > 0 ? now.fog() : OPEN;
        fog += (want - fog) * .05F;
        if (want == OPEN && fog > OPEN - 8) {
            fog = OPEN;
        }
        if (now.falls().isEmpty()) {
            return;
        }
        RandomSource random = minecraft.level.getRandom();
        boolean snow = now.falls().equals("snow");
        for (int i = 0; i < 40; i++) {
            double x = minecraft.player.getX() + (random.nextDouble() - .5) * 24;
            double y = minecraft.player.getY() + random.nextDouble() * 8;
            double z = minecraft.player.getZ() + (random.nextDouble() - .5) * 24;
            if (minecraft.level.canSeeSky(BlockPos.containing(x, y, z))) {
                minecraft.level.addParticle(snow ? ParticleTypes.SNOWFLAKE : DUST, x, y, z, snow ? 0 : .15, snow ? -.08 : 0, 0);
            }
        }
    }

    private static void show(String style) {
        if (style.equals(clouds)) {
            return;
        }
        clouds = style;
        if (!BarelyCoreMods.isLoaded("arceffects")) {
            return;
        }
        try {
            Class.forName("com.itmecasey.arceffects.client.ArcClouds").getMethod("fromServer", String.class).invoke(null, style);
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Arc Effects has no clouds to set: {}", e.toString());
        }
    }
}
