package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import net.minecraft.world.entity.LivingEntity;
import org.slf4j.Logger;

/**
 * The limbs, wounds and bleeding of Operator's Infirmary, carried between a player and their stand-in. Looked up by name like {@code Worn}.
 * The mannequin is in Infirmary's tag of who has limbs, so a stand-in goes on bleeding and is wounded where it is hit.
 */
final class Limbs {
    private static final Logger LOG = LogUtils.getLogger();
    private static boolean broken;

    private Limbs() {
    }

    static void copy(LivingEntity from, LivingEntity to) {
        if (broken || !BarelyCoreMods.isLoaded("oi")) {
            return;
        }
        try {
            Class<?> medical = Class.forName("com.itmecasey.oi.neoforge.Medical");
            Method health = medical.getMethod("health", LivingEntity.class);
            Object source = health.invoke(null, from);
            Object target = health.invoke(null, to);
            Method save = source.getClass().getMethod("save");
            Method set = source.getClass().getMethod("set", String.class, double.class);
            Map<?, ?> now = (Map<?, ?>) save.invoke(source);
            Set<Object> keys = new HashSet<>(((Map<?, ?>) save.invoke(target)).keySet());
            keys.addAll(now.keySet());
            for (Object key : keys) {
                Object value = now.get(key);
                set.invoke(target, key, value == null ? 0.0 : value);
            }
            medical.getMethod("send", LivingEntity.class).invoke(null, to);
        } catch (ReflectiveOperationException | ClassCastException e) {
            broken = true;
            LOG.warn("This Operator's Infirmary does not let a stand-in keep its wounds", e);
        }
    }
}
