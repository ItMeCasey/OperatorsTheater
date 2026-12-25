package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** What Operator's Armory says about seeing in the dark, looked up by name. A call its version does not have answers no. */
public final class NightKit {
    private static final MethodType BODY = MethodType.methodType(boolean.class, LivingEntity.class);
    private static final @Nullable MethodHandle NIGHT_VISION = find("nightVision", BODY);
    private static final @Nullable MethodHandle THERMAL = find("thermal", BODY);
    private static final @Nullable MethodHandle INFRARED = find("infraredLight", BODY);
    private static final @Nullable MethodHandle HIDDEN = find("thermalHidden", BODY);
    private static final @Nullable MethodHandle FLARE = find("flareLit", MethodType.methodType(boolean.class, Level.class, Vec3.class, boolean.class));

    private NightKit() {
    }

    private static @Nullable MethodHandle find(String name, MethodType type) {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return null;
        }
        try {
            return MethodHandles.publicLookup().findStatic(Class.forName("com.itmecasey.oa.api.Armory"), name, type);
        } catch (ReflectiveOperationException e) {
            return null;
        }
    }

    private static boolean ask(@Nullable MethodHandle call, LivingEntity body) {
        try {
            return call != null && (boolean) call.invokeExact(body);
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }

    public static boolean nightVision(LivingEntity body) {
        return ask(NIGHT_VISION, body);
    }

    static boolean thermal(LivingEntity body) {
        return ask(THERMAL, body);
    }

    /** Whether their light or laser is one that only night vision shows. */
    static boolean infraredLight(LivingEntity body) {
        return ask(INFRARED, body);
    }

    /** Whether thermal sight does not pick them up, as in an anti-thermal poncho. */
    static boolean thermalHidden(LivingEntity body) {
        return ask(HIDDEN, body);
    }

    /** Whether a burning flare lights this place for eyes with or without night vision. */
    static boolean flareLit(Level level, Vec3 at, boolean nightVision) {
        try {
            return FLARE != null && (boolean) FLARE.invokeExact(level, at, nightVision);
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }
}
