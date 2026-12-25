package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.enemy.Fighter;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Constructor;
import java.util.function.Function;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/** Has Operator's Armory light the world with the enemies' flashlights, looked up by name. */
final class ArmoryLights {
    private ArmoryLights() {
    }

    static void init() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Class<?> lights = Class.forName("com.itmecasey.oa.api.client.WorldLights");
            Constructor<?> light = Class.forName(lights.getName() + "$Light").getConstructor(Vec3.class, Vec3.class, float.class, boolean.class);
            Function<Entity, Object> source = entity -> {
                if (!(entity instanceof Fighter fighter) || !fighter.flashlight()) {
                    return null;
                }
                try {
                    return light.newInstance(fighter.getEyePosition(), Vec3.directionFromRotation(fighter.getXRot(), fighter.getYHeadRot()), 24F, false);
                } catch (ReflectiveOperationException e) {
                    throw new IllegalStateException("Operator's Armory", e);
                }
            };
            lights.getMethod("register", Function.class).invoke(null, source);
            Fighter.realLight = true;
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Operator's Armory does not light the world for others: {}", e.toString());
        }
    }
}
