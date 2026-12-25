package com.itmecasey.ot.progress;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import net.minecraft.core.Holder;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import org.jspecify.annotations.Nullable;

/** Starts statistics and skills and carries out what this mod itself does for the skills. */
public final class Progress {
    /** By effect: the attribute, and whether a level is a share of its base or an amount. */
    private record Boost(Holder<Attribute> attribute, AttributeModifier.Operation operation) {
    }

    private static final AttributeModifier.Operation ADD = AttributeModifier.Operation.ADD_VALUE;
    private static final AttributeModifier.Operation SHARE = AttributeModifier.Operation.ADD_MULTIPLIED_BASE;
    private static final Map<String, Boost> BOOSTS = Map.ofEntries(
        Map.entry("max_health", new Boost(Attributes.MAX_HEALTH, ADD)), Map.entry("movement_speed", new Boost(Attributes.MOVEMENT_SPEED, SHARE)),
        Map.entry("jump_strength", new Boost(Attributes.JUMP_STRENGTH, SHARE)), Map.entry("safe_fall_distance", new Boost(Attributes.SAFE_FALL_DISTANCE, ADD)),
        Map.entry("water_movement_efficiency", new Boost(Attributes.WATER_MOVEMENT_EFFICIENCY, ADD)), Map.entry("oxygen_bonus", new Boost(Attributes.OXYGEN_BONUS, ADD)),
        Map.entry("knockback_resistance", new Boost(Attributes.KNOCKBACK_RESISTANCE, ADD)), Map.entry("movement_efficiency", new Boost(Attributes.MOVEMENT_EFFICIENCY, ADD)),
        Map.entry("attack_damage", new Boost(Attributes.ATTACK_DAMAGE, SHARE)), Map.entry("attack_speed", new Boost(Attributes.ATTACK_SPEED, SHARE)),
        Map.entry("armor_toughness", new Boost(Attributes.ARMOR_TOUGHNESS, ADD)), Map.entry("explosion_knockback_resistance", new Boost(Attributes.EXPLOSION_KNOCKBACK_RESISTANCE, ADD)),
        Map.entry("burning_time", new Boost(Attributes.BURNING_TIME, SHARE)), Map.entry("sneaking_speed", new Boost(Attributes.SNEAKING_SPEED, ADD)),
        Map.entry("block_interaction_range", new Boost(Attributes.BLOCK_INTERACTION_RANGE, ADD)));

    /** Health has to have been left alone this long before first aid works. */
    private static final int CALM = 200;
    private static final Map<UUID, long[]> HURT = new HashMap<>();
    private static @Nullable MinecraftServer server;
    private static int ticks;
    /** Set by the client half. */
    public static Consumer<ProgressPayload> onProgress = payload -> {
    };

    private Progress() {
    }

    public static void init() {
        BarelyCoreEvents.reloadListener(Ids.id("raid_skills"), new Skills.Loader());
        BarelyCoreEvents.serverStarted(started -> server = started);
        BarelyCoreEvents.serverStopping(stopping -> {
            server = null;
            HURT.clear();
        });
        BarelyCorePayloads.playToClient(ProgressPayload.TYPE, ProgressPayload.CODEC, (payload, player) -> onProgress.accept(payload));
        BarelyCorePayloads.playToServer(ProgressAsk.TYPE, ProgressAsk.CODEC, (payload, player) -> send((ServerPlayer) player));
        BarelyCoreEvents.serverTick(Progress::tick);
        Tracker.init();
        // after every mod is there
        BarelyCoreEvents.serverStarted(new Consumer<>() {
            private boolean done;

            @Override
            public void accept(MinecraftServer started) {
                if (!done) {
                    done = true;
                    ArmoryHooks.init();
                }
            }
        });
    }

    private static void send(ServerPlayer player) {
        MinecraftServer running = player.level().getServer();
        Records records = Records.get(running);
        UUID id = player.getUUID();
        List<ProgressPayload.Line> lines = Skills.all().entrySet().stream().map(entry -> {
            Skills.Skill skill = entry.getValue();
            int level = Skills.level(running, id, entry.getKey());
            double from = Levels.total(level, skill.base());
            double next = level >= skill.max() ? 1 : (records.xp(id, entry.getKey()) - from) / (Levels.total(level + 1, skill.base()) - from);
            return new ProgressPayload.Line(entry.getKey(), skill.group(), level, skill.max(), (float) next);
        }).toList();
        BarelyCorePayloads.sendToPlayer(player, new ProgressPayload(records.stats(id), lines, TaskLog.of(player)));
    }

    static @Nullable MinecraftServer server() {
        return server;
    }

    /** What skills give a player of one effect, 0 outside a Raid world. */
    public static double bonus(MinecraftServer running, UUID player, String effect) {
        return RaidWorld.current() ? Skills.bonus(running, player, effect) : 0;
    }

    /** How much of their usual sight somebody has for this player. */
    public static double seen(ServerPlayer player) {
        MinecraftServer running = player.level().getServer();
        double hidden = player.isCrouching() ? bonus(running, player.getUUID(), "sight.crouching") : 0;
        if (player.getKnownMovement().horizontalDistanceSqr() < 0.001) {
            hidden += bonus(running, player.getUUID(), "sight.still");
        }
        return Math.max(0.4, 1 - hidden);
    }

    private static void tick(MinecraftServer running) {
        if (++ticks % 20 != 0 || !RaidWorld.current()) {
            return;
        }
        for (ServerPlayer player : running.getPlayerList().getPlayers()) {
            UUID id = player.getUUID();
            BOOSTS.forEach((name, boost) -> apply(player, name, boost, Skills.bonus(running, id, "attribute." + name)));
            String kind = GunKind.of(Tracker.held(player.getMainHandItem())).orElse(null);
            double sway = Skills.bonus(running, id, "armory.sway") + (kind == null ? 0 : Skills.bonus(running, id, GunKindSway.PREFIX + kind));
            double legs = Skills.bonus(running, id, "armory.legs");
            double arms = Skills.bonus(running, id, "armory.arms");
            double back = Skills.bonus(running, id, "armory.back");
            if (sway + legs + arms + back > 0) {
                ArmoryHooks.affect(player, (float) Math.max(0.3, 1 - legs), (float) Math.max(0.3, 1 - arms), (float) (1 + back), (float) Math.max(0.3, 1 - sway), 40);
            }
            firstAid(running, player);
        }
    }

    private static void apply(LivingEntity player, String name, Boost boost, double amount) {
        AttributeInstance attribute = player.getAttribute(boost.attribute);
        if (attribute == null) {
            return;
        }
        if (amount == 0) {
            attribute.removeModifier(Ids.id("skill/" + name));
        } else {
            // time on fire is the one that a skill makes smaller
            double signed = name.equals("burning_time") ? -amount : amount;
            attribute.addOrUpdateTransientModifier(new AttributeModifier(Ids.id("skill/" + name), signed, boost.operation));
        }
    }

    private static void firstAid(MinecraftServer running, ServerPlayer player) {
        long now = player.level().getGameTime();
        // the health last seen, and when it last went down
        long[] last = HURT.computeIfAbsent(player.getUUID(), id -> new long[] {Float.floatToIntBits(player.getHealth()), now});
        if (player.getHealth() < Float.intBitsToFloat((int) last[0]) - 0.01f) {
            last[1] = now;
        }
        double heal = Skills.bonus(running, player.getUUID(), "health.regen");
        if (heal > 0 && player.isAlive() && now - last[1] >= CALM && player.getHealth() < player.getMaxHealth() && now % 100 < 20) {
            player.heal((float) heal);
        }
        last[0] = Float.floatToIntBits(player.getHealth());
    }
}
