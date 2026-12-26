package com.itmecasey.ot.progress;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.enemy.Boss;
import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.ot.raid.FoundInRaid;
import com.itmecasey.ot.raid.RaidHost;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

/**
 * Gathers the statistics, in Raid worlds only. Everything goes through {@link #add}, which also gives the skills their experience.
 */
public final class Tracker {
    /** The game's own counters that are carried over, as ours and by what to divide them. */
    private static final Object[][] GAME = {
        {Stats.WALK_ONE_CM, "distance.walk", 100}, {Stats.SPRINT_ONE_CM, "distance.sprint", 100}, {Stats.CROUCH_ONE_CM, "distance.crouch", 100},
        {Stats.SWIM_ONE_CM, "distance.swim", 100}, {Stats.CLIMB_ONE_CM, "distance.climb", 100}, {Stats.FALL_ONE_CM, "distance.fall", 100},
        {Stats.JUMP, "jumps", 1}, {Stats.DAMAGE_TAKEN, "damage.taken", 10}, {Stats.DAMAGE_BLOCKED_BY_SHIELD, "damage.blocked", 10}};

    private static final Map<UUID, int[]> GAME_LAST = new HashMap<>();
    private static final Map<UUID, Float> HEALTH = new HashMap<>();
    private static final Map<UUID, Set<Object>> SEARCHED = new HashMap<>();
    private static @Nullable MinecraftServer server;
    private static int ticks;

    private Tracker() {
    }

    static void init() {
        BarelyCoreEvents.serverStarted(started -> server = started);
        BarelyCoreEvents.serverStopping(stopping -> {
            server = null;
            GAME_LAST.clear();
            HEALTH.clear();
            SEARCHED.clear();
        });
        BarelyCoreEvents.serverTick(Tracker::tick);
        BarelyCoreEvents.livingDeath((entity, source) -> {
            if (source.getEntity() instanceof ServerPlayer player && entity != player) {
                killed(player, entity);
            }
        });
        BarelyCoreEvents.rightClickBlock((player, level, hand, hit) -> {
            if (player instanceof ServerPlayer one && RaidHost.inRaid(one.getUUID()) && level.getBlockEntity(hit.getBlockPos()) instanceof Container) {
                searched(one, hit.getBlockPos().immutable(), "searched.containers");
            }
            return InteractionResult.PASS;
        });
        BarelyCoreEvents.itemPickedUp((player, stack) -> {
            if (RaidHost.inRaid(player.getUUID()) && FoundInRaid.is(stack)) {
                add(player.getUUID(), "loot.picked_up", stack.getCount());
            }
        });
    }

    private static boolean counting() {
        return server != null && RaidWorld.current();
    }

    /** Adds to a statistic. Anybody may call it, for a player who is here or not. */
    public static void add(UUID player, String key, double amount) {
        if (amount > 0) {
            RaidHost.tally(player, key, amount);
        }
        if (counting() && amount > 0) {
            Records.get(server).add(player, key, amount);
            Skills.learn(server, player, key, amount * RaidHost.experience(player));
        }
    }

    public static void best(UUID player, String key, double value) {
        if (counting() && value > 0) {
            Records.get(server).best(player, key, value);
        }
    }

    /** Counts a container or body the first time a player looks into it in a raid. */
    public static void searched(ServerPlayer player, Object what, String key) {
        if (RaidHost.inRaid(player.getUUID()) && SEARCHED.computeIfAbsent(player.getUUID(), id -> new HashSet<>()).add(what)) {
            add(player.getUUID(), key, 1);
        }
    }

    /** The name of what somebody holds, as Armory's parts are named: {@code iw4_receiver}. Empty for empty hands. */
    static String held(ItemStack stack) {
        return stack.isEmpty() ? "" : BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
    }

    /** How a raid ended for somebody: {@code extracted}, {@code killed} or {@code missing}. */
    public static void raidOver(UUID player, String outcome, Identifier map, int seconds, int items, double value) {
        add(player, "raids.total", 1);
        add(player, "raids." + outcome, 1);
        add(player, "raids." + outcome + "." + map.getPath(), 1);
        best(player, "best.raid_seconds", seconds);
        if (outcome.equals("extracted")) {
            add(player, "loot.items_out", items);
            add(player, "loot.value_out", value);
            best(player, "best.loot_value", value);
        }
        SEARCHED.remove(player);
        if (counting()) {
            Records records = Records.get(server);
            double before = records.stat(player, "streak.now");
            records.add(player, "streak.now", outcome.equals("extracted") ? 1 : -before);
            best(player, "best.streak", records.stat(player, "streak.now"));
        }
    }

    private static void killed(ServerPlayer player, LivingEntity victim) {
        String group = victim instanceof Fighter fighter ? fighter.group().id() : victim instanceof ServerPlayer ? "players" : null;
        if (group == null) {
            return;
        }
        UUID id = player.getUUID();
        double distance = player.distanceTo(victim);
        ItemStack mainHand = player.getMainHandItem();
        Identifier weaponId = mainHand.isEmpty() ? null : BuiltInRegistries.ITEM.getKey(mainHand.getItem());
        Identifier entityId = BuiltInRegistries.ENTITY_TYPE.getKey(victim.getType());
        String exchangeGroup = victim instanceof Boss ? "boss" : group;
        add(id, "kills.total", 1);
        add(id, "kills." + group, 1);
        if (victim instanceof Boss) {
            add(id, "kills.bosses", 1);
        }
        best(id, "best.kill_distance", distance);
        String weapon = held(mainHand);
        if (!weapon.isEmpty()) {
            add(id, "weapon." + weapon + ".kills", 1);
        }
        GunKind.of(weapon).ifPresent(kind -> add(id, "class." + kind + ".kills", 1));
        if (GunKind.of(weapon).isEmpty()) {
            add(id, "kills.no_gun", 1);
        }
        ExchangeHooks.range(id, exchangeGroup, entityId, weaponId, distance);
        if (ArmoryHooks.headshot(victim)) {
            add(id, "kills.headshot", 1);
            ExchangeHooks.headshot(id, exchangeGroup, entityId, weaponId);
        }
    }

    private static void tick(MinecraftServer running) {
        if (++ticks % 20 != 0 || !counting()) {
            return;
        }
        for (ServerPlayer player : running.getPlayerList().getPlayers()) {
            UUID id = player.getUUID();
            boolean raid = RaidHost.inRaid(id);
            add(id, "time.played", 1);
            int[] now = new int[GAME.length];
            int[] last = GAME_LAST.put(id, now);
            for (int i = 0; i < GAME.length; i++) {
                now[i] = player.getStats().getValue(Stats.CUSTOM.get((Identifier) GAME[i][0]));
                if (last != null && raid) {
                    add(id, (String) GAME[i][1], (now[i] - last[i]) / (double) (int) GAME[i][2]);
                }
            }
            Float health = HEALTH.put(id, player.getHealth());
            if (!raid) {
                continue;
            }
            add(id, "time.raid", 1);
            if (player.isCrouching()) {
                add(id, "time.crouched", 1);
            }
            if (health != null && player.getHealth() > health && player.isAlive()) {
                add(id, "healing.health", player.getHealth() - health);
            }
        }
    }
}
