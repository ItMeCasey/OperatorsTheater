package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

/** Operator's Armory's clothing, backpacks and grenades, looked up by name for the same reason as in {@link Arms}. */
final class Kit {
    /** The backpack's number in Armory's {@code Carry}. */
    private static final int BACK = 1;
    static final @Nullable Kit FOUND = find();

    private final MethodHandle clothingSlot;
    private final MethodHandle clothes;
    private final MethodHandle dress;
    private final MethodHandle undress;
    private final MethodHandle carryPlace;
    private final MethodHandle carried;
    private final MethodHandle seen;
    private final MethodHandle carry;
    private final MethodHandle thrown;
    private final MethodHandle sound;
    private final Class<?> grenade;

    private Kit() throws ReflectiveOperationException {
        MethodHandles.Lookup lookup = MethodHandles.publicLookup();
        String oa = "com.itmecasey.oa.";
        Class<?> wardrobe = Class.forName(oa + "item.Wardrobe");
        Class<?> bags = Class.forName(oa + "item.Carry");
        MethodType all = MethodType.methodType(List.class, LivingEntity.class);
        MethodType set = MethodType.methodType(void.class, LivingEntity.class, int.class, ItemStack.class);
        MethodType place = MethodType.methodType(int.class, ItemStack.class);
        clothingSlot = lookup.findStatic(Class.forName(oa + "item.ClothingItem"), "slot", place);
        clothes = lookup.findStatic(wardrobe, "all", all);
        dress = lookup.findStatic(wardrobe, "set", set);
        undress = lookup.findStatic(wardrobe, "clear", all);
        carryPlace = lookup.findStatic(Class.forName(oa + "item.CarryItem"), "place", place);
        carried = lookup.findStatic(bags, "all", all);
        seen = lookup.findStatic(bags, "seen", all);
        carry = lookup.findStatic(bags, "set", set);
        thrown = lookup.findConstructor(Class.forName(oa + "fire.ThrownGrenade"), MethodType.methodType(void.class, ServerLevel.class, LivingEntity.class, ItemStack.class));
        sound = lookup.findStatic(Class.forName(oa + "ModContent"), "sound", MethodType.methodType(SoundEvent.class, String.class));
        grenade = Class.forName(oa + "item.GrenadeItem");
    }

    private static @Nullable Kit find() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return null;
        }
        try {
            return new Kit();
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().warn("This Operator's Armory does not let mobs wear clothes or throw grenades: {}", e.toString());
            return null;
        }
    }

    boolean isGrenade(Item item) {
        return grenade.isInstance(item);
    }

    /** Whether it is something to wear besides armor; then it is on. */
    boolean wear(LivingEntity body, ItemStack stack) {
        try {
            int slot = (int) clothingSlot.invoke(stack);
            if (slot >= 0) {
                dress.invoke(body, slot, stack);
                return true;
            }
            int place = (int) carryPlace.invoke(stack);
            if (place == BACK) {
                carry.invoke(body, place, stack);
            }
            return place == BACK;
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }

    @SuppressWarnings("unchecked")
    List<ItemStack> strip(LivingEntity body) {
        try {
            List<ItemStack> off = new ArrayList<>((List<ItemStack>) undress.invoke(body));
            ItemStack pack = ((List<ItemStack>) carried.invoke(body)).get(BACK).copy();
            if (!pack.isEmpty()) {
                off.add(pack);
                carry.invoke(body, BACK, ItemStack.EMPTY);
            }
            return off;
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }

    /** What is seen of it, in the order Armory draws it. */
    @SuppressWarnings("unchecked")
    List<ItemStack> worn(LivingEntity body) {
        try {
            List<ItemStack> worn = new ArrayList<>((List<ItemStack>) clothes.invoke(body));
            worn.addAll((List<ItemStack>) seen.invoke(body));
            return worn;
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }

    Projectile thrown(ServerLevel level, LivingEntity by, ItemStack stack) {
        try {
            return (Projectile) thrown.invoke(level, by, stack);
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }

    SoundEvent sound(String name) {
        try {
            return (SoundEvent) sound.invoke(name);
        } catch (Throwable t) {
            throw Arms.failed(t);
        }
    }
}
