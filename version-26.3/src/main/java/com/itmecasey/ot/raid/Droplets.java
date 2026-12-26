package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;

/**
 * Rain on the eyes. The server keeps how wet each player's view is and puts on the picture ({@code assets/ot/post_effect}) for it, one of
 * eight strengths, with the drops all over or only at the edges for those with something over their eyes.
 */
public final class Droplets {
    private static final int EVERY = 4;
    private static final int STEPS = 8;
    private static final Map<UUID, Eyes> EYES = new HashMap<>();

    private static final class Eyes {
        float wet;
        Identifier picture;
    }

    private Droplets() {
    }

    public static void init() {
        BarelyCoreEvents.serverTick(Droplets::tick);
        BarelyCoreEvents.playerLeave(player -> EYES.remove(player.getUUID()));
        BarelyCoreEvents.serverStopping(server -> EYES.clear());
    }

    private static void tick(MinecraftServer server) {
        if (server.getTickCount() % EVERY != 0) {
            return;
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            Eyes eyes = EYES.get(player.getUUID());
            if (eyes == null) {
                eyes = new Eyes();
                EYES.put(player.getUUID(), eyes);
                // one saved with the player from before is taken off
                for (int step = 1; step <= STEPS; step++) {
                    player.removePostEffect(picture(step, false));
                    player.removePostEffect(picture(step, true));
                }
            }
            double rain = OtConfig.screenDroplets.get() && player.isAlive() && !player.isSpectator() ? rain(player) : 0;
            float passed = EVERY / 20F;
            if (rain > 0) {
                // faster into the face, slower looking at the ground
                float angle = player.getXRot() < -30 ? 3 : player.getXRot() > 45 ? .35F : 1;
                float most = (float) Math.min(1, .25 + .75 * rain);
                if (eyes.wet < most) {
                    eyes.wet = (float) Math.min(most, eyes.wet + passed * rain * angle / 14);
                }
            } else {
                eyes.wet = Math.max(0, eyes.wet - passed / 12);
            }
            int step = (int) Math.min(STEPS, Math.ceil(eyes.wet * OtConfig.dropletStrength.get() * STEPS));
            Identifier now = step <= 0 ? null : picture(step, covered(player));
            if (eyes.picture != null && !eyes.picture.equals(now)) {
                player.removePostEffect(eyes.picture);
            }
            if (now != null && !now.equals(eyes.picture)) {
                player.addPostEffect(now);
            }
            eyes.picture = now;
        }
    }

    private static Identifier picture(int step, boolean edges) {
        return Ids.id((edges ? "rain_edge_" : "rain_") + step);
    }

    /** How hard it rains onto this player's face, 0 under a roof. */
    private static double rain(ServerPlayer player) {
        ServerLevel level = (ServerLevel) player.level();
        BlockPos eyes = BlockPos.containing(player.getEyePosition());
        // a raid has its own weather, which the level knows nothing of
        if (RaidHost.inRaid(player.getUUID())) {
            Sky sky = RaidHost.sky(level, player.position());
            return sky.falls().isEmpty() && level.canSeeSky(eyes) ? sky.rain() : 0;
        }
        return level.isRainingAt(eyes) ? level.getRainLevel(1) : 0;
    }

    /** Whether Operator's Armory says something is over their eyes. */
    private static boolean covered(ServerPlayer player) {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return false;
        }
        try {
            Class<?> armory = Class.forName("com.itmecasey.oa.api.Armory");
            for (String name : new String[] {"coversEyes", "nightVision", "thermal"}) {
                try {
                    Method asks = armory.getMethod(name, LivingEntity.class);
                    if ((boolean) asks.invoke(null, player)) {
                        return true;
                    }
                } catch (NoSuchMethodException e) {
                    // an Armory without this question
                }
            }
        } catch (ReflectiveOperationException e) {
            return false;
        }
        return false;
    }
}
