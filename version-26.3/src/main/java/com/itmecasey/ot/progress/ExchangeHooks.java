package com.itmecasey.ot.progress;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import net.minecraft.resources.Identifier;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/** Cached reflection bridge to Operator's Exchange's {@code ExchangeTasks} hooks, with no compile-time dependency. */
public final class ExchangeHooks {
    private static final Logger LOG = LogUtils.getLogger();
    private static final String CLASS = "com.itmecasey.oe.deal.ExchangeTasks";
    private static final Set<String> WARNED = new HashSet<>();
    private static boolean resolved;
    private static @Nullable Method placed;
    private static @Nullable Method reached;
    private static @Nullable Method headshot;
    private static @Nullable Method range;
    private static @Nullable Method exited;

    private ExchangeHooks() {
    }

    private static void resolve() {
        if (resolved) {
            return;
        }
        resolved = true;
        if (!BarelyCoreMods.isLoaded("oe")) {
            return;
        }
        try {
            Class<?> tasks = Class.forName(CLASS);
            placed = lookup(tasks, "placed", UUID.class, Identifier.class, String.class, Identifier.class);
            reached = lookup(tasks, "reached", UUID.class, String.class, Identifier.class);
            headshot = lookup(tasks, "headshot", UUID.class, String.class, Identifier.class, Identifier.class);
            range = lookup(tasks, "range", UUID.class, String.class, Identifier.class, Identifier.class, double.class);
            exited = lookup(tasks, "exited", UUID.class, Identifier.class, String.class);
        } catch (ReflectiveOperationException e) {
            LOG.warn("This Operator's Exchange has no ExchangeTasks hooks", e);
        }
    }

    private static @Nullable Method lookup(Class<?> owner, String name, Class<?>... params) {
        try {
            return owner.getMethod(name, params);
        } catch (NoSuchMethodException e) {
            LOG.warn("This Operator's Exchange has no ExchangeTasks.{}", name);
            return null;
        }
    }

    public static void placed(UUID player, Identifier item, String spot, @Nullable Identifier map) {
        resolve();
        call(placed, player, item, spot, map);
    }

    public static void reached(UUID player, String spot, @Nullable Identifier map) {
        resolve();
        call(reached, player, spot, map);
    }

    public static void headshot(UUID player, @Nullable String group, @Nullable Identifier entity, @Nullable Identifier weapon) {
        resolve();
        call(headshot, player, group, entity, weapon);
    }

    public static void range(UUID player, @Nullable String group, @Nullable Identifier entity, @Nullable Identifier weapon, double meters) {
        resolve();
        call(range, player, group, entity, weapon, meters);
    }

    public static void exited(UUID player, Identifier map, String extract) {
        resolve();
        call(exited, player, map, extract);
    }

    private static void call(@Nullable Method method, Object... args) {
        if (method == null) {
            return;
        }
        try {
            method.invoke(null, args);
        } catch (ReflectiveOperationException | RuntimeException e) {
            if (WARNED.add(method.getName())) {
                LOG.warn("Failed to call ExchangeTasks.{}", method.getName(), e);
            }
        }
    }
}
