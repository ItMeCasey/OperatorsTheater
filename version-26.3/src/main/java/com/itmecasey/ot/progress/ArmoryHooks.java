package com.itmecasey.ot.progress;

import com.itmecasey.ot.raid.Bodies;
import com.itmecasey.ot.raid.RaidHost;
import com.itmecasey.ot.safehouse.Safehouse;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.slf4j.Logger;

/** What is heard from and told to Operator's Armory, by name: this mod does not compile against it. */
public final class ArmoryHooks {
    private static final Logger LOG = LogUtils.getLogger();
    /** Who was last hit in the head, and when. */
    private static final Map<UUID, Long> HEADS = new HashMap<>();
    /** The tick a shooter last landed a hit, so that the pellets of a shell count as one. */
    private static final Map<UUID, Long> LANDED = new HashMap<>();
    private static Method affect;
    private static Method current;

    private ArmoryHooks() {
    }

    static void init() {
        if (!Skills.armory()) {
            return;
        }
        try {
            Class<?> armory = Class.forName("com.itmecasey.oa.api.Armory");
            affect = armory.getMethod("affect", ServerPlayer.class, String.class, float.class, float.class, float.class, float.class, float.class, int.class);
            Skills.provide("armory.legs");
            Skills.provide("armory.arms");
            Skills.provide("armory.back");
            Skills.provide("armory.sway");
            GunKindSway.provide();
            current = armory.getMethod("current");
            Consumer<Object> hit = ArmoryHooks::hit;
            armory.getMethod("onHit", Consumer.class).invoke(null, hit);
        } catch (ReflectiveOperationException e) {
            LOG.warn("This Operator's Armory cannot be listened to for hits", e);
        }
        try {
            Method on = Class.forName("com.itmecasey.oa.script.ScriptEvents").getDeclaredMethod("on", String.class, String.class, Consumer.class);
            on.setAccessible(true);
            for (String name : new String[] {"shot", "reload", "throw"}) {
                Consumer<Object> heard = event -> fired(name, event);
                on.invoke(null, "ot", name, heard);
            }
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("This Operator's Armory cannot be listened to for shots", e);
        }
    }

    static void affect(ServerPlayer player, float legs, float arms, float back, float sway, int ticks) {
        if (affect != null) {
            try {
                affect.invoke(null, player, "ot_skills", legs, arms, back, sway, 0f, ticks);
            } catch (ReflectiveOperationException e) {
                LOG.warn("Operator's Armory would not take the skills", e);
                affect = null;
            }
        }
    }

    static boolean headshot(Entity victim) {
        Long at = HEADS.get(victim.getUUID());
        return at != null && victim.level().getGameTime() - at <= 1;
    }

    /** True when Operator's Armory is currently applying a bullet hit to this victim. */
    public static boolean isBulletHit(LivingEntity victim) {
        try {
            Object hit = current == null ? null : current.invoke(null);
            return hit != null && read(hit, "target") == victim;
        } catch (ReflectiveOperationException e) {
            LOG.warn("Operator's Armory would not say what hit", e);
            current = null;
            return false;
        }
    }

    /**
     * Puts the bullet that is killing this player into their report, since Armory tells of it only afterwards. False when no bullet
     * is.
     */
    public static boolean killing(UUID owner, LivingEntity victim) {
        try {
            Object hit = current == null ? null : current.invoke(null);
            if (hit == null || read(hit, "target") != victim) {
                return false;
            }
            struck(owner, victim, hit);
            return true;
        } catch (ReflectiveOperationException e) {
            LOG.warn("Operator's Armory would not say what hit", e);
            current = null;
            return false;
        }
    }

    private static void struck(UUID owner, LivingEntity victim, Object hit) throws ReflectiveOperationException {
        RaidHost.struck(owner, victim, (LivingEntity) read(hit, "shooter"), (String) read(hit, "zone"), (Double) read(hit, "damage"), (Boolean) read(hit, "through"),
            String.valueOf(read(hit, "gun")), String.valueOf(read(hit, "round")));
    }

    private static Object read(Object record, String name) throws ReflectiveOperationException {
        return record.getClass().getMethod(name).invoke(record);
    }

    private static void hit(Object hit) {
        try {
            LivingEntity target = (LivingEntity) read(hit, "target");
            Object shooter = read(hit, "shooter");
            String zone = (String) read(hit, "zone");
            double damage = (Double) read(hit, "damage");
            boolean head = zone.equals("head") || zone.equals("face");
            long now = target.level().getGameTime();
            if (head) {
                HEADS.put(target.getUUID(), now);
            }
            if (target instanceof ServerPlayer victim) {
                struck(victim.getUUID(), victim, hit);
                Tracker.add(victim.getUUID(), "hits.taken", 1);
                Tracker.add(victim.getUUID(), "hits.taken." + zone, 1);
            }
            if (Bodies.of(target) instanceof Bodies.Body body && body.alive()) {
                struck(body.owner(), target, hit);
            }
            if (!(shooter instanceof ServerPlayer player) || shooter == target) {
                return;
            }
            UUID id = player.getUUID();
            Tracker.add(id, "damage.dealt", damage);
            Long last = LANDED.put(id, now);
            if (last != null && last == now) {
                return;
            }
            Tracker.add(id, "shots.hit", 1);
            Tracker.add(id, "hits." + zone, 1);
            if (head) {
                Tracker.add(id, "shots.headshot", 1);
            }
            if (!(boolean) (Boolean) read(hit, "through")) {
                Tracker.add(id, "hits.stopped_by_armor", 1);
            }
            Tracker.best(id, "best.hit_distance", player.distanceTo(target));
            GunKind.of(Tracker.held(player.getMainHandItem())).ifPresent(kind -> Tracker.add(id, "class." + kind + ".hits", 1));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void fired(String name, Object event) {
        try {
            MinecraftServer server = Progress.server();
            String who = (String) read(event, "player");
            ServerPlayer player = server == null || who.isEmpty() ? null : server.getPlayerList().getPlayerByName(who);
            if (player == null) {
                return;
            }
            UUID id = player.getUUID();
            // a Safehouse has its own range, with a day's allowance: nothing done there counts as raiding
            if (Safehouse.inside(player)) {
                if (name.equals("shot")) {
                    GunKind.of(Tracker.held(player.getMainHandItem())).ifPresent(kind -> Safehouse.shot(player, String.valueOf(kind)));
                }
                return;
            }
            if (name.equals("shot")) {
                Tracker.add(id, "shots.fired", 1);
                String weapon = Tracker.held(player.getMainHandItem());
                Tracker.add(id, "weapon." + weapon + ".shots", 1);
                GunKind.of(weapon).ifPresent(kind -> Tracker.add(id, "class." + kind + ".shots", 1));
            } else {
                Tracker.add(id, name.equals("reload") ? "reloads" : "grenades.thrown", 1);
            }
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }
}
