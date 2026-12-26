package com.itmecasey.ot.safehouse;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Optional reflection bridge from Safehouse station passive bonuses into Operator's Armory ({@code Armory.affect})
 * and Operator's Infirmary ({@code Medical.health} / {@code energy} / {@code hydration}). Safe no-op when absent.
 */
final class StationLinks {
    private static final Logger LOG = LogUtils.getLogger();
    private static final @Nullable Method OA_AFFECT;
    private static boolean oiBroken;
    private static @Nullable Method oiHealth;
    private static @Nullable Method oiSend;
    private static @Nullable Method oiEnergy;
    private static @Nullable Method oiHydration;

    static {
        Method affect = null;
        if (BarelyCoreMods.isLoaded("oa")) {
            try {
                Class<?> armory = Class.forName("com.itmecasey.oa.api.Armory");
                affect = armory.getMethod("affect", ServerPlayer.class, String.class, float.class, float.class, float.class, float.class, float.class, int.class);
            } catch (ReflectiveOperationException e) {
                LOG.warn("Operator's Armory does not expose Armory.affect; Safehouse stamina/aim bonuses skipped", e);
            }
        }
        OA_AFFECT = affect;
    }

    private StationLinks() {
    }

    /** Applies a named exertion/sway effect via OA's {@code Armory.affect}, if OA is present. */
    static void affect(ServerPlayer player, String name, float legs, float arms, float back, float sway, float shake, int ticks) {
        if (OA_AFFECT == null || ticks <= 0) {
            return;
        }
        try {
            OA_AFFECT.invoke(null, player, name, legs, arms, back, sway, shake, ticks);
        } catch (ReflectiveOperationException e) {
            LOG.warn("Failed to apply OA effect {}", name, e);
        }
    }

    /** Restores OI energy and/or hydration if OI is loaded; otherwise applies a gentle vanilla saturation nudge outside raids. */
    static void restoreNeeds(ServerPlayer player, double energy, double hydration) {
        if (energy <= 0.0 && hydration <= 0.0) {
            return;
        }
        if (BarelyCoreMods.isLoaded("oi") && !oiBroken) {
            try {
                if (oiHealth == null) {
                    Class<?> medical = Class.forName("com.itmecasey.oi.neoforge.Medical");
                    oiHealth = medical.getMethod("health", LivingEntity.class);
                    oiSend = medical.getMethod("send", LivingEntity.class);
                }
                Object health = oiHealth.invoke(null, player);
                if (oiEnergy == null || oiHydration == null) {
                    oiEnergy = health.getClass().getMethod("energy", double.class);
                    oiHydration = health.getClass().getMethod("hydration", double.class);
                }
                if (energy > 0.0) {
                    oiEnergy.invoke(health, energy);
                }
                if (hydration > 0.0) {
                    oiHydration.invoke(health, hydration);
                }
                if (oiSend != null) {
                    oiSend.invoke(null, player);
                }
                return;
            } catch (ReflectiveOperationException | ClassCastException e) {
                oiBroken = true;
                LOG.warn("Operator's Infirmary does not expose energy/hydration; Safehouse rest uses vanilla fallback", e);
            }
        }
        // Gentle vanilla food/saturation fallback only outside raids when OI is absent.
        if (energy >= 1.0 && !com.itmecasey.ot.raid.Raids.inRaid(player)) {
            int food = Math.max(1, (int) Math.floor(energy / 10.0));
            player.getFoodData().eat(food, (float) Math.min(2.0, energy * 0.05));
        }
    }
}
