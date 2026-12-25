package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.SwingAnimation;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Operator's Armory's {@code MobGuns}. Looked up by name because no released Armory has it yet; without it nobody has a gun.
 * Plain calls take its place once Armory is on the Maven.
 */
public final class Arms {
    private static final Logger LOG = LogUtils.getLogger();
    private static final @Nullable MethodHandle IS_GUN;
    private static final @Nullable MethodHandle PULL;
    private static final @Nullable MethodHandle RELOAD;
    private static final @Nullable MethodHandle DOING;
    private static final @Nullable MethodHandle OUT;

    static {
        MethodHandle[] found = new MethodHandle[5];
        if (BarelyCoreMods.isLoaded("oa")) {
            try {
                MethodHandles.Lookup lookup = MethodHandles.publicLookup();
                Class<?> guns = Class.forName("com.itmecasey.oa.fire.MobGuns");
                found[0] = lookup.findStatic(Class.forName("com.itmecasey.oa.GunItem"), "isGun", MethodType.methodType(boolean.class, ItemStack.class));
                found[1] = lookup.findStatic(guns, "pull", MethodType.methodType(boolean.class, Mob.class, Vec3.class, boolean.class));
                found[2] = lookup.findStatic(guns, "reload", MethodType.methodType(boolean.class, Mob.class));
                found[3] = lookup.findStatic(guns, "doing", MethodType.methodType(Class.forName("com.itmecasey.oa.fire.Shooters$Doing"), Mob.class))
                    .asType(MethodType.methodType(Object.class, Mob.class));
                found[4] = lookup.findStatic(guns, "out", MethodType.methodType(boolean.class, Mob.class));
            } catch (ReflectiveOperationException e) {
                LOG.warn("This Operator's Armory does not let mobs fire guns: {}", e.toString());
                found = new MethodHandle[5];
            }
        }
        IS_GUN = found[0];
        PULL = found[1];
        RELOAD = found[2];
        DOING = found[3];
        OUT = found[4];
    }

    private Arms() {
    }

    static RuntimeException failed(Throwable t) {
        return t instanceof RuntimeException e ? e : new IllegalStateException("Operator's Armory", t);
    }

    /** Whether there are guns a mob can fire. */
    public static boolean there() {
        return OUT != null;
    }

    public static boolean isGun(ItemStack stack) {
        try {
            return IS_GUN != null && (boolean) IS_GUN.invokeExact(stack);
        } catch (Throwable t) {
            throw failed(t);
        }
    }

    /** Holds the trigger for this tick. */
    static void pull(Mob mob, Vec3 at, boolean aiming) {
        try {
            boolean ignored = PULL != null && (boolean) PULL.invokeExact(mob, at, aiming);
        } catch (Throwable t) {
            throw failed(t);
        }
    }

    static void reload(Mob mob) {
        try {
            boolean ignored = RELOAD != null && (boolean) RELOAD.invokeExact(mob);
        } catch (Throwable t) {
            throw failed(t);
        }
    }

    /** Whether it is loading, and cannot shoot meanwhile. */
    static boolean reloading(Mob mob) {
        try {
            String doing = DOING == null ? "" : ((Object) DOING.invokeExact(mob)).toString();
            return doing.equals("RELOAD") || doing.equals("LOAD");
        } catch (Throwable t) {
            throw failed(t);
        }
    }

    /** Whether it holds a gun and something to fire from it. */
    static boolean ready(Mob mob) {
        try {
            return OUT != null && !(boolean) OUT.invokeExact(mob);
        } catch (Throwable t) {
            throw failed(t);
        }
    }

    // clothes, backpacks and grenades

    /** Puts on clothing or a backpack. False when it is neither. */
    static boolean wear(LivingEntity body, ItemStack stack) {
        return Kit.FOUND != null && Kit.FOUND.wear(body, stack);
    }

    /** Takes clothing and backpack off. */
    static List<ItemStack> strip(LivingEntity body) {
        return Kit.FOUND == null ? List.of() : Kit.FOUND.strip(body);
    }

    /** Clothing and backpack as they are drawn. */
    public static List<ItemStack> worn(LivingEntity body) {
        return Kit.FOUND == null ? List.of() : Kit.FOUND.worn(body);
    }

    /** A grenade that hurts, from what they carry, or an empty stack. */
    static ItemStack grenade(Fighter fighter) {
        return Kit.FOUND == null ? ItemStack.EMPTY : fighter.getInventory().getItems().stream()
            .filter(stack -> Kit.FOUND.isGrenade(stack.getItem()) && !BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath().contains("smoke") && !BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath().contains("flare")).findFirst().orElse(ItemStack.EMPTY);
    }

    static void sound(Mob mob, String name) {
        if (Kit.FOUND != null) {
            mob.level().playSound(null, mob, Kit.FOUND.sound(name), SoundSource.HOSTILE, .7F, .95F + mob.getRandom().nextFloat() * .1F);
        }
    }

    /** Throws one of them. */
    static void toss(Mob mob, ItemStack grenade, Vec3 way) {
        if (Kit.FOUND != null && !grenade.isEmpty() && mob.level() instanceof ServerLevel level) {
            Projectile thrown = Kit.FOUND.thrown(level, mob, grenade.copyWithCount(1));
            thrown.setPos(mob.getEyePosition());
            thrown.setDeltaMovement(way);
            thrown.setYRot(mob.getYHeadRot());
            level.addFreshEntity(thrown);
            grenade.shrink(1);
            mob.swing(InteractionHand.MAIN_HAND, SwingAnimation.DEFAULT, false);
            sound(mob, "throw");
        }
    }
}
