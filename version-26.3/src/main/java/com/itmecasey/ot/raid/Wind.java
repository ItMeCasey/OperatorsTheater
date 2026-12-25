package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.OtConfig;
import com.mojang.logging.LogUtils;
import net.minecraft.server.level.ServerLevel;

/**
 * Tells Operator's Armory how a raid's weather blows. Armory has one wind for a whole level, so raids that share one share it: the last to
 * change its weather decides.
 */
final class Wind {
    private Wind() {
    }

    static void blow(ServerLevel level, Sky sky) {
        double least = sky.wind().get(0);
        double speed = (least + level.getRandom().nextDouble() * Math.max(0, sky.wind().get(1) - least)) * OtConfig.windStrength.get();
        call("setWind", new Class<?>[] {ServerLevel.class, double.class, double.class}, level, speed, level.getRandom().nextDouble() * 360);
    }

    static void calm(ServerLevel level) {
        call("clearWind", new Class<?>[] {ServerLevel.class}, level);
    }

    private static void call(String method, Class<?>[] types, Object... args) {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Class.forName("com.itmecasey.oa.api.Armory").getMethod(method, types).invoke(null, args);
        } catch (NoSuchMethodException e) {
            // an Armory from before it had wind
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("Operator's Armory would not take the wind", e);
        }
    }
}
