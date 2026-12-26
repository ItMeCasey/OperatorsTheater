package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.api.Insurance;
import com.itmecasey.ot.raid.InsuranceBook;
import com.itmecasey.ot.raid.InsureAction;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.slf4j.Logger;

/** Adds the Insure action to Operator's Armory's right-click item menu by name: this mod does not compile against it. */
final class InsuranceMenu {
    private static final Logger LOG = LogUtils.getLogger();
    private static final String GEAR_OWN = "com.itmecasey.oa.bench.GearMenu$Own";
    private static final int SECURE_PLACE = 2;

    private InsuranceMenu() {
    }

    static void init() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Class<?> itemMenus = Class.forName("com.itmecasey.oa.api.client.ItemMenus");
            Class<?> contextType = Class.forName("com.itmecasey.oa.api.client.ItemMenus$Context");
            Class<?> providerType = Class.forName("com.itmecasey.oa.api.client.ItemMenus$Provider");
            Class<?> actionType = Class.forName("com.itmecasey.oa.api.client.ItemMenus$Action");
            Method getSlot = contextType.getMethod("slot");
            Method getStack = contextType.getMethod("stack");
            Method getContainerId = contextType.getMethod("containerId");
            Method getSlotIndex = contextType.getMethod("slotIndex");
            Constructor<?> actionCtor = actionType.getConstructor(Identifier.class, Component.class, boolean.class, Consumer.class);
            Identifier id = Ids.id("insure");

            Object provider = Proxy.newProxyInstance(providerType.getClassLoader(), new Class<?>[] {providerType}, (proxy, method, args) -> {
                switch (method.getName()) {
                    case "actions" -> {
                        Object ctx = args[0];
                        return actions(ctx, getSlot, getStack, getContainerId, getSlotIndex, actionCtor, id);
                    }
                    case "hashCode" -> {
                        return System.identityHashCode(proxy);
                    }
                    case "equals" -> {
                        return proxy == args[0];
                    }
                    case "toString" -> {
                        return "ot insure menu";
                    }
                    default -> {
                        return null;
                    }
                }
            });
            itemMenus.getMethod("register", Identifier.class, int.class, providerType)
                .invoke(null, id, 100, provider);
        } catch (ReflectiveOperationException e) {
            LOG.warn("This Operator's Armory has no item context menu for Insure", e);
        }
    }

    private static List<Object> actions(
        Object ctx,
        Method getSlot,
        Method getStack,
        Method getContainerId,
        Method getSlotIndex,
        Constructor<?> actionCtor,
        Identifier id
    ) {
        if (RaidView.inRaid()) {
            return List.of();
        }
        try {
            Slot slot = (Slot) getSlot.invoke(ctx);
            ItemStack stack = (ItemStack) getStack.invoke(ctx);
            if (!InsuranceBook.insurable(stack) || !owned(slot)) {
                return List.of();
            }
            if (carrying(slot) == SECURE_PLACE) {
                return List.of();
            }
            if (Insurance.provided()) {
                Component label = Component.translatable("gui.ot.menu.insure_at_trader");
                Consumer<Object> noop = ignored -> {
                };
                return List.of(actionCtor.newInstance(id, label, false, noop));
            }
            boolean scrip = BarelyCoreMods.isLoaded("oe");
            int cost = scrip ? OtConfig.insureScrip.get() : OtConfig.insureEmeralds.get();
            Component label = Component.translatable(scrip ? "gui.ot.menu.insure_scrip" : "gui.ot.menu.insure_emeralds", cost);
            int containerId = (int) getContainerId.invoke(ctx);
            int slotIndex = (int) getSlotIndex.invoke(ctx);
            Consumer<Object> onClick = ignored -> BarelyCorePayloads.sendToServer(new InsureAction(containerId, slotIndex));
            return List.of(actionCtor.newInstance(id, label, true, onClick));
        } catch (ReflectiveOperationException e) {
            LOG.warn("Failed to build Insure context menu action", e);
            return List.of();
        }
    }

    private static boolean owned(Slot slot) {
        return slot.container instanceof Inventory || slot.getClass().getName().equals(GEAR_OWN);
    }

    private static int carrying(Slot slot) {
        if (!slot.getClass().getName().equals(GEAR_OWN)) {
            return -1;
        }
        try {
            return (int) slot.getClass().getMethod("carrying").invoke(slot);
        } catch (ReflectiveOperationException e) {
            return -1;
        }
    }
}
