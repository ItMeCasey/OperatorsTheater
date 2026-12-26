package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.ot.map.MapGenerator;
import com.itmecasey.ot.map.Maps;
import com.itmecasey.ot.map.PlotBook;
import com.itmecasey.ot.map.Plots;
import com.itmecasey.ot.map.RaidPlots;
import com.itmecasey.ot.raid.Raid.Member;
import com.mojang.logging.LogUtils;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.OptionalInt;
import java.util.Set;
import java.util.UUID;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.util.Prediction;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Runs raids. It starts them from tickets, and everything it knows about a player's life outside the raid is their entry in the
 * {@link Vault}, so the lobby that wrote the ticket can be on another server one day.
 */
public final class RaidHost {
    private static final Logger LOG = LogUtils.getLogger();
    private static final Map<UUID, Raid> RAIDS = new LinkedHashMap<>();
    /** Players whose entry has to be looked at on the next tick: they just joined or came back to life. */
    private static final Set<UUID> UNSETTLED = new HashSet<>();

    /** The player whose stand-in is being made. */
    private static UUID leaving = new UUID(0, 0);

    private RaidHost() {
    }

    static @Nullable ServerLevel level(MinecraftServer server, Identifier map) {
        return Maps.levels(server).stream().filter(level -> map.equals(MapGenerator.mapOf(level))).findFirst().orElse(null);
    }

    public static int running(Identifier map) {
        return (int) RAIDS.values().stream().filter(raid -> raid.map.equals(map)).count();
    }

    static @Nullable Raid raidOf(UUID player) {
        for (Raid raid : RAIDS.values()) {
            Member member = raid.members.get(player);
            if (member != null && !member.done) {
                return raid;
            }
        }
        return null;
    }

    public static boolean inRaid(UUID player) {
        return raidOf(player) != null;
    }

    /** The player and whoever is in a raid with them as one squad, also those who left it already. */
    public static Set<UUID> squad(UUID player) {
        Raid raid = raidOf(player);
        Set<UUID> squad = new HashSet<>(Set.of(player));
        if (raid != null) {
            raid.members.values().stream().filter(member -> member.squad == raid.members.get(player).squad).forEach(member -> squad.add(member.id));
        }
        return squad;
    }

    /** What the night changes where this is, or null where it is not night or no raid is. */
    public static @Nullable Night night(Level level, Vec3 at) {
        Raid raid = at(level, at);
        return raid != null && raid.dark() ? raid.night : null;
    }

    /** The weather where this is, clear where no raid is. */
    public static Sky sky(Level level, Vec3 at) {
        Raid raid = at(level, at);
        return raid == null ? Sky.CLEAR : raid.sky;
    }

    /** Whether lightning lights the raid this is in right now. */
    public static boolean flash(Level level, Vec3 at) {
        Raid raid = at(level, at);
        return raid != null && raid.flash > 0;
    }

    private static @Nullable Raid at(Level level, Vec3 at) {
        for (Raid raid : RAIDS.values()) {
            if (raid.level == level && at.x >= raid.cornerX && at.x < raid.cornerX + raid.width && at.z >= raid.cornerZ && at.z < raid.cornerZ + raid.length) {
                return raid;
            }
        }
        return null;
    }

    /** Whether these two places are not in different raids. */
    public static boolean together(Level level, Vec3 one, Vec3 other) {
        return at(level, one) == at(level, other);
    }

    /** The minute of the day in the raid this player is in, or -1. */
    public static int minute(UUID player) {
        Raid raid = raidOf(player);
        return raid == null ? -1 : raid.minute();
    }

    /** What this player's skills learn by, more in a raid at night. */
    public static double experience(UUID player) {
        Raid raid = raidOf(player);
        return raid != null && raid.dark() ? raid.night.experience() * OtConfig.nightExperience.get() : 1;
    }

    /** How many are in raids or about to be: everybody whose raid is not over for them. */
    static int players() {
        return (int) RAIDS.values().stream().flatMap(raid -> raid.members.values().stream()).filter(member -> !member.done).count();
    }

    /** False when the raid cannot run here. Players who cannot come along are left out. */
    public static boolean start(MinecraftServer server, Ticket ticket) {
        ServerLevel level = level(server, ticket.map());
        MapSettings settings = Markers.settings(server, ticket.map());
        OptionalInt plot = level == null || settings == null ? OptionalInt.empty() : RaidPlots.of(level).open(level, ticket.raid());
        if (plot.isEmpty()) {
            LOG.warn("A raid on {} could not start", ticket.map());
            return false;
        }
        Raid raid = new Raid(ticket, level, settings, plot.getAsInt());
        for (UUID id : List.copyOf(raid.members.keySet())) {
            ServerPlayer player = server.getPlayerList().getPlayer(id);
            if (player == null || !player.isAlive() || raidOf(id) != null || Vault.of(server).get(id) != null) {
                raid.members.remove(id);
            }
        }
        raid.initDeploySync();
        RAIDS.put(raid.id, raid);
        RaidEvents.started(raid.id, raid.map);
        raid.bring();
        return true;
    }

    static void tick(MinecraftServer server) {
        for (UUID id : List.copyOf(UNSETTLED)) {
            ServerPlayer player = server.getPlayerList().getPlayer(id);
            if (player == null) {
                UNSETTLED.remove(id);
            } else if (player.isAlive()) {
                UNSETTLED.remove(id);
                if (!watch(player)) {
                    settle(player);
                    report(player);
                }
            }
        }
        for (Raid raid : List.copyOf(RAIDS.values())) {
            raid.tick();
            for (Member member : raid.members.values()) {
                ServerPlayer watcher = member.watches ? server.getPlayerList().getPlayer(member.id) : null;
                if (watcher != null && !Watch.tick(raid, member, watcher)) {
                    stopWatching(member, watcher);
                }
            }
            if (raid.over()) {
                end(raid);
            }
        }
    }

    /** Reports that wait until their player is done watching. */
    private static final Map<UUID, AfterPayload> REPORTS = new java.util.HashMap<>();

    private static void report(ServerPlayer player) {
        AfterPayload report = REPORTS.remove(player.getUUID());
        if (report != null) {
            BarelyCorePayloads.sendToPlayer(player, report);
        }
    }

    /** Starts a fallen player watching their squad. False when they are not to. */
    private static boolean watch(ServerPlayer player) {
        for (Raid raid : RAIDS.values()) {
            Member member = raid.members.get(player.getUUID());
            if (member != null && member.watching && !member.watches) {
                member.watches = Watch.begin(raid, member, player);
                member.watching = member.watches;
                return member.watches;
            }
        }
        return false;
    }

    private static void stopWatching(Member member, ServerPlayer player) {
        member.watching = false;
        member.watches = false;
        Watch.end(player);
        // home, as after any death
        UNSETTLED.add(player.getUUID());
    }

    static void ready(RaidReadyPayload payload, ServerPlayer player) {
        Raid raid = raidOf(player.getUUID());
        if (raid != null && player.level() == raid.level) {
            raid.memberReady(player);
        }
    }

    static void watchAction(WatchAction action, ServerPlayer player) {
        for (Raid raid : RAIDS.values()) {
            Member member = raid.members.get(player.getUUID());
            if (member != null && member.watches) {
                if (action.step() == 0) {
                    stopWatching(member, player);
                } else {
                    Watch.step(raid, member, player, action.step());
                }
                return;
            }
        }
    }

    /** A bullet struck a player, for their report. */
    public static void struck(UUID owner, LivingEntity victim, @Nullable LivingEntity shooter, String zone, double damage, boolean through, String gun, String round) {
        Raid raid = raidOf(owner);
        if (raid != null && victim.level() == raid.level) {
            raid.members.get(owner).log.struck(victim, shooter, zone, damage, through, gun, round);
        }
    }

    /** Records non-bullet damage (falls, explosions, melee, bleeding, environmental) on the raid death-report diagram. */
    public static void damaged(LivingEntity victim, DamageSource source, float amount) {
        if (amount <= 0 || victim.level().isClientSide()) {
            return;
        }
        UUID owner;
        if (victim instanceof ServerPlayer player) {
            owner = player.getUUID();
        } else if (Bodies.of(victim) instanceof Bodies.Body body && body.alive()) {
            owner = body.owner();
        } else {
            return;
        }
        Raid raid = raidOf(owner);
        if (raid == null || victim.level() != raid.level) {
            return;
        }
        Member member = raid.members.get(owner);
        if (member == null || !member.there) {
            return;
        }
        if (com.itmecasey.ot.progress.ArmoryHooks.isBulletHit(victim)) {
            return;
        }
        Entity attacker = source.getEntity();
        boolean hasAttacker = attacker != null && attacker != victim;
        DamageReport.Classified info = DamageReport.classify(source.type().msgId(), hasAttacker);
        Component sourceLabel = Component.translatable(info.sourceKey());
        if (info.sourceKey().equals("gui.ot.after.damage.melee") && attacker instanceof LivingEntity living && !living.getMainHandItem().isEmpty()) {
            sourceLabel = living.getMainHandItem().getHoverName();
        }
        Component detailLabel = info.detailKey().isEmpty() ? Component.empty() : Component.translatable(info.detailKey());
        int distance = hasAttacker ? (int) Math.round(attacker.distanceTo(victim)) : 0;
        Component attackerName = hasAttacker ? attacker.getDisplayName() : Component.empty();
        member.log.struckNonBullet(info.zone(), amount, sourceLabel, detailLabel, distance, attackerName);
    }

    /** Something a player did that their report counts. */
    public static void tally(UUID player, String key, double amount) {
        Raid raid = raidOf(player);
        if (raid != null) {
            raid.members.get(player).log.count(key, amount);
        }
    }

    /** Whoever is still inside is missing in action. */
    private static void end(Raid raid) {
        MinecraftServer server = raid.level.getServer();
        for (Member member : raid.members.values()) {
            if (member.done) {
                continue;
            }
            missing(raid, member);
        }
        insurance(raid);
        RAIDS.remove(raid.id);
        if (RAIDS.values().stream().noneMatch(other -> other.level == raid.level)) {
            Wind.calm(raid.level);
        }
        RaidPlots.of(raid.level).close(raid.level, raid.id);
        RaidEvents.ended(raid.id, raid.map);
    }

    /** Missing in action: all they carried is gone, and no body is left to take it from. */
    private static void missing(Raid raid, Member member) {
        MinecraftServer server = raid.level.getServer();
        ServerPlayer player = member.there ? server.getPlayerList().getPlayer(member.id) : null;
        if (player != null) {
            raid.bodies.remove(member.id);
            claim(raid, member.id, Vault.lootable(player));
        }
        member.done = true;
        member.fate = SquadPayload.State.DOWN;
        if (!member.there) {
            return;
        }
        if (player != null) {
            BarelyCorePayloads.sendToPlayer(player, after(raid, member, player, AfterPayload.Outcome.MISSING, Component.empty(), Component.empty()));
        } else {
            gone(raid, member, "missing");
            REPORTS.put(member.id, away(raid, member, AfterPayload.Outcome.MISSING, Component.empty(), Component.empty()));
        }
        Vault.of(server).lose(server, member.id);
        RaidEvents.died(member.id, raid.map);
        if (player != null) {
            clearFrozenState(player);
            player.closeContainer();
            UNSETTLED.add(member.id);
        }
    }

    /** The report of somebody who is not connected, from what they had done when they were last there. */
    private static AfterPayload away(Raid raid, Member member, AfterPayload.Outcome outcome, Component killer, Component cause) {
        return new AfterPayload(raid.map.toString(), outcome, (member.arrived - raid.ticksLeft) / 20, member.kills, 0, -1, killer, cause, List.copyOf(member.log.hits), member.lines);
    }

    /** A player gave the raid up from its menu. */
    static void abandon(LeaveRaid action, ServerPlayer player) {
        Raid raid = raidOf(player.getUUID());
        if (raid != null && raid.frozen()) {
            clearFrozenState(player);
            raid.memberDisconnected(player.getUUID());
            return;
        }
        if (raid != null && player.level() == raid.level && player.isAlive() && raid.members.get(player.getUUID()).there) {
            missing(raid, raid.members.get(player.getUUID()));
            BarelyCorePayloads.sendToPlayer(player, RaidPayload.OVER);
        }
    }

    /** What was insured and still lies on its owner's body goes back to them. */
    private static void insurance(Raid raid) {
        raid.bodies.forEach((owner, mannequin) -> {
            Bodies.Body body = Bodies.of(mannequin);
            if (body != null) {
                claim(raid, owner, body.gear());
            }
        });
        raid.bodies.clear();
    }

    private static void claim(Raid raid, UUID owner, List<ItemStackWithSlot> gear) {
        // what is in the secure container went home with them
        InsuranceBook.of(raid.level.getServer()).claim(owner,
            gear.stream().filter(item -> item.slot() != Vault.WORN + Worn.SECURE).map(ItemStackWithSlot::stack).toList(),
            System.currentTimeMillis(), OtConfig.insuranceMinutes.get());
    }

    /** Those whose last way out of a raid was taken at night. */
    private static final Set<UUID> LEFT_AT_NIGHT = new HashSet<>();

    public static boolean leftAtNight(UUID player) {
        return LEFT_AT_NIGHT.contains(player);
    }

    static void extracted(Raid raid, Member member, ServerPlayer player) {
        if (raid.dark()) {
            LEFT_AT_NIGHT.add(member.id);
        } else {
            LEFT_AT_NIGHT.remove(member.id);
        }
        member.done = true;
        member.fate = SquadPayload.State.OUT;
        clearFrozenState(player);
        player.closeContainer();
        Vault vault = Vault.of(raid.level.getServer());
        BarelyCorePayloads.sendToPlayer(player, after(raid, member, player, AfterPayload.Outcome.EXTRACTED, Component.empty(), Component.empty()));
        InsuranceBook.clear(player);
        Vault.Entry entry = vault.get(member.id);
        List<ItemStackWithSlot> found = entry.scav() ? Vault.carried(player) : List.of();
        if (entry.scav()) {
            Vault.equip(player, entry.gear());
        }
        Vault.sendHome(player, entry.home());
        found.forEach(item -> player.getInventory().placeItemBackInInventory(item.stack(), Prediction.SERVER_ONLY));
        vault.close(player);
        BarelyCorePayloads.sendToPlayer(player, RaidPayload.OVER);
        player.sendSystemMessage(Component.translatable("ot.raid.extracted", Raid.name(raid.map)));
        if (member.in != null) {
            com.itmecasey.ot.progress.ExchangeHooks.exited(member.id, raid.map, member.in.extract.id());
        }
        RaidEvents.extracted(member.id, raid.map);
    }

    /** Brings a player's entry to its end, unless their raid is still going. */
    private static void settle(ServerPlayer player) {
        MinecraftServer server = player.level().getServer();
        Vault vault = Vault.of(server);
        Vault.Entry entry = vault.get(player.getUUID());
        if (entry == null) {
            // the server went down after they left the raid but before that was on disk
            Integer plot = MapGenerator.mapOf(player.level()) == null ? null : Plots.at(player.getBlockX() >> 4, player.getBlockZ() >> 4);
            if (plot != null && plot != PlotBook.WORKSHOP && !Commands.LEVEL_GAMEMASTERS.check(player.permissions())) {
                Vault.sendToSpawn(player);
            }
            return;
        }
        Raid raid = RAIDS.get(entry.raid());
        Member member = raid == null ? null : raid.members.get(player.getUUID());
        if (entry.fate() == Vault.Fate.AWAY && member != null && !member.done && member.there) {
            rejoin(raid, member, player);
            return;
        }
        // in one's own world, closing the game is how one would get out of dying: it counts as never coming back
        if (raid == null && entry.fate() == Vault.Fate.AWAY && !entry.scav() && owner(player)) {
            InsuranceBook.of(server).claim(player.getUUID(), Vault.lootable(player).stream().map(ItemStackWithSlot::stack).toList(),
                System.currentTimeMillis(), OtConfig.insuranceMinutes.get());
            vault.lose(server, player.getUUID());
            entry = vault.get(player.getUUID());
        }
        String message;
        if (entry.fate() == Vault.Fate.LOST) {
            player.getInventory().clearContent();
            Worn.strip(player);
            message = "ot.raid.lost";
        } else {
            Vault.equip(player, entry.gear());
            message = "ot.raid.returned";
        }
        Vault.sendHome(player, entry.home());
        vault.close(player);
        BarelyCorePayloads.sendToPlayer(player, RaidPayload.OVER);
        player.sendSystemMessage(Component.translatable(message));
    }

    /** Whether this world is this player's own, run by their game. */
    private static boolean owner(ServerPlayer player) {
        return player.level().getServer().isSingleplayerOwner(player.nameAndId());
    }

    private static void rejoin(Raid raid, Member member, ServerPlayer player) {
        // held by the raid, so that it is known also when its chunk is away
        Mannequin body = member.standIn == null ? null : raid.bodies.get(member.id);
        member.standIn = null;
        raid.bodies.remove(member.id);
        member.sent = RaidPayload.OVER;
        raid.sendMap(player);
        // when its chunk is not loaded nobody moved it, and it goes as soon as it is
        if (body != null) {
            Limbs.copy(body, player);
            player.setHealth(body.getHealth());
            player.teleportTo(raid.level, body.getX(), body.getY(), body.getZ(), Set.of(), player.getYRot(), player.getXRot(), true);
            body.discard();
        }
    }

    static void joined(ServerPlayer player) {
        UNSETTLED.add(player.getUUID());
    }

    static void left(ServerPlayer player) {
        for (Raid each : RAIDS.values()) {
            Member fallen = each.members.get(player.getUUID());
            if (fallen != null && fallen.watching) {
                fallen.watching = false;
                fallen.watches = false;
                player.setCamera(player);
            }
        }
        Raid raid = raidOf(player.getUUID());
        if (raid != null && raid.frozen()) {
            clearFrozenState(player);
            raid.memberDisconnected(player.getUUID());
            return;
        }
        if (raid != null && player.level() == raid.level && player.isAlive() && raid.members.get(player.getUUID()).there) {
            Member member = raid.members.get(player.getUUID());
            member.in = null;
            member.planting = null;
            leaving = player.getUUID();
            member.lines = member.log.lines(player);
            var standIn = Bodies.leave(raid.level, player, player.getGameProfile(), player.getHealth(), true, Vault.lootable(player));
            var max = standIn.getAttribute(Attributes.MAX_HEALTH);
            if (max != null) {
                max.setBaseValue(player.getMaxHealth());
                standIn.setHealth(player.getHealth());
            }
            standIn.setItemSlot(EquipmentSlot.MAINHAND, player.getMainHandItem().copy());
            Limbs.copy(player, standIn);
            member.standIn = standIn.getUUID();
            raid.bodies.put(member.id, standIn);
            leaving = new UUID(0, 0);
        }
    }

    /** Taken out of the raid by a command: they keep what they have and stay where they were put. */
    static void changedDimension(ServerPlayer player) {
        Raid raid = raidOf(player.getUUID());
        if (raid != null && raid.members.get(player.getUUID()).there && player.level() != raid.level) {
            raid.members.get(player.getUUID()).done = true;
            Vault vault = Vault.of(raid.level.getServer());
            Vault.Entry entry = vault.get(player.getUUID());
            if (entry.scav()) {
                Vault.equip(player, entry.gear());
            }
            player.setGameMode(entry.home().mode());
            vault.close(player);
            BarelyCorePayloads.sendToPlayer(player, RaidPayload.OVER);
        }
    }

    /** Counts a raid that ended for somebody who is not here. */
    private static void gone(Raid raid, Member member, String outcome) {
        com.itmecasey.ot.progress.Tracker.raidOver(member.id, outcome, raid.map, (member.arrived - raid.ticksLeft) / 20, 0, 0);
    }

    /** Tells a player how it went, while the vault still knows what they took in. */
    private static AfterPayload after(Raid raid, Member member, ServerPlayer player, AfterPayload.Outcome outcome, Component killer, Component cause) {
        MinecraftServer server = raid.level.getServer();
        Vault.Entry entry = Vault.of(server).get(member.id);
        int items = 0;
        double value = -1;
        if (outcome == AfterPayload.Outcome.EXTRACTED && entry != null) {
            List<ItemStackWithSlot> now = Vault.carried(player);
            List<ItemStackWithSlot> before = raid.scav ? member.kit : entry.gear();
            items = Worth.gained(server.registryAccess(), before, now);
            value = Worth.of(server, now);
            if (value >= 0) {
                value = Math.max(0, value - Worth.of(server, before));
            }
        }
        com.itmecasey.ot.progress.Tracker.raidOver(member.id, outcome.name().toLowerCase(java.util.Locale.ROOT), raid.map, (member.arrived - raid.ticksLeft) / 20, items, value);
        return new AfterPayload(raid.map.toString(), outcome, (member.arrived - raid.ticksLeft) / 20, member.kills, items, (int) Math.round(value), killer, cause,
            List.copyOf(member.log.hits), member.log.lines(player));
    }

    /** Counts a kill for the player who did it, when both are in the same raid. */
    private static void credit(@Nullable Entity attacker, LivingEntity victim) {
        if (attacker instanceof ServerPlayer player && attacker != victim && (victim instanceof Fighter || victim instanceof ServerPlayer)) {
            Raid raid = raidOf(player.getUUID());
            if (raid != null && victim.level() == raid.level) {
                raid.members.get(player.getUUID()).kills++;
            }
        }
    }

    static void died(LivingEntity entity, DamageSource source) {
        Entity attacker = source.getEntity();
        credit(attacker, entity);
        if (entity instanceof Fighter) {
            RAIDS.values().stream().filter(raid -> raid.level == entity.level()).forEach(raid -> raid.enemies.fell(entity.getUUID()));
        } else if (entity instanceof ServerPlayer player) {
            Raid raid = raidOf(player.getUUID());
            if (raid != null && player.level() == raid.level && raid.members.get(player.getUUID()).there) {
                raid.members.get(player.getUUID()).seen = player.position();
                player.closeContainer();
                raid.bodies.put(player.getUUID(), Bodies.leave(raid.level, player, player.getGameProfile(), 20, false, Vault.lootable(player)));
                player.getInventory().clearContent();
                // before Armory would drop the rig and the backpack: the body has them
                Worn.strip(player);
                Member member = raid.members.get(player.getUUID());
                member.planting = null;
                // the bullet that killed is only told about after the death, so it is asked for now
                Component cause = com.itmecasey.ot.progress.ArmoryHooks.killing(player.getUUID(), player) && !member.log.hits.isEmpty() ? member.log.hits.getLast().weapon() : null;
                AfterPayload report = after(raid, member, player, AfterPayload.Outcome.KILLED, attacker == null || attacker == player ? Component.empty() : attacker.getDisplayName(),
                    cause != null ? cause : source.getLocalizedDeathMessage(player));
                lost(raid, player.getUUID());
                if (Watch.mates(raid, member).isEmpty()) {
                    BarelyCorePayloads.sendToPlayer(player, report);
                } else {
                    member.watching = true;
                    REPORTS.put(player.getUUID(), report);
                }
                BarelyCorePayloads.sendToPlayer(player, RaidPayload.OVER);
            }
        } else if (entity instanceof Mannequin standIn && Bodies.of(standIn) instanceof Bodies.Body body && body.alive()) {
            Raid raid = raidOf(body.owner());
            if (raid != null && standIn.getUUID().equals(raid.members.get(body.owner()).standIn)) {
                Member member = raid.members.get(body.owner());
                Component cause = com.itmecasey.ot.progress.ArmoryHooks.killing(body.owner(), standIn) && !member.log.hits.isEmpty() ? member.log.hits.getLast().weapon() : source.getLocalizedDeathMessage(standIn);
                REPORTS.put(body.owner(), away(raid, member, AfterPayload.Outcome.KILLED, attacker == null ? Component.empty() : attacker.getDisplayName(), cause));
                raid.bodies.put(body.owner(), Bodies.leave(raid.level, standIn, standIn.getProfile().partialProfile(), 20, false, body.gear()));
                Bodies.undress(standIn);
                standIn.discard();
                lost(raid, body.owner());
            }
        }
    }

    /** Stand-ins of players who are back, or whose raid is over. */
    static void appeared(Entity entity) {
        // a body whose chunk was away is a new object when it comes back
        if (entity instanceof Mannequin mannequin && Bodies.of(mannequin) instanceof Bodies.Body found) {
            RAIDS.values().stream().filter(raid -> raid.level == entity.level()).forEach(raid -> raid.bodies.computeIfPresent(found.owner(), (owner, old) -> mannequin));
        }
        if (Bodies.of(entity) instanceof Bodies.Body body && body.alive()) {
            Raid raid = raidOf(body.owner());
            if (raid == null || raid.members.get(body.owner()).standIn != null && !entity.getUUID().equals(raid.members.get(body.owner()).standIn)
                || raid.members.get(body.owner()).standIn == null && raid.level.getServer().getPlayerList().getPlayer(body.owner()) != null && !leaving.equals(body.owner())) {
                entity.discard();
            }
        }
    }

    private static void lost(Raid raid, UUID player) {
        // a stand-in was killed: their player is away and is told nothing now
        if (raid.level.getServer().getPlayerList().getPlayer(player) == null) {
            gone(raid, raid.members.get(player), "killed");
        }
        raid.members.get(player).done = true;
        raid.members.get(player).fate = SquadPayload.State.DOWN;
        raid.members.get(player).standIn = null;
        Vault.of(raid.level.getServer()).lose(raid.level.getServer(), player);
        RaidEvents.died(player, raid.map);
    }

    static boolean used(ServerPlayer player, ItemStack held) {
        Raid raid = raidOf(player.getUUID());
        return raid != null && player.level() == raid.level && raid.pay(player, held);
    }

    static void startPlace(ServerPlayer player, String spotId, String itemId) {
        Raid raid = raidOf(player.getUUID());
        if (raid != null && player.level() == raid.level) {
            raid.startPlace(player, spotId, itemId);
        }
    }

    /** Whether the map lets one player hurt another. A body that stands in for a player counts as them. */
    public static boolean mayHurt(@Nullable Entity attacker, Entity target) {
        if (attacker instanceof ServerPlayer fromPlayer) {
            Raid attackerRaid = raidOf(fromPlayer.getUUID());
            if (attackerRaid != null && attackerRaid.frozen()) {
                return false;
            }
        }
        UUID other = target instanceof ServerPlayer player ? player.getUUID() : Bodies.of(target) instanceof Bodies.Body body ? body.owner() : null;
        if (other != null) {
            Raid targetRaid = raidOf(other);
            if (targetRaid != null && targetRaid.frozen()) {
                return false;
            }
        }
        if (other == null || !(attacker instanceof ServerPlayer from) || from.getUUID().equals(other)) {
            return true;
        }
        Raid raid = raidOf(other);
        Member a = raid == null ? null : raid.members.get(from.getUUID());
        if (a == null) {
            return true;
        }
        return a.squad == raid.members.get(other).squad ? raid.settings.friendlyFire() : raid.settings.pvp();
    }

    private static void clearFrozenState(ServerPlayer player) {
        if (player.getAbilities().invulnerable && !player.isCreative() && !player.isSpectator()) {
            player.getAbilities().invulnerable = false;
            player.onUpdateAbilities();
        }
    }

    /** As if the server had crashed. For tests. */
    static void forget() {
        RAIDS.clear();
    }

    /** The server stops: everybody gets back what they came with. Who is offline gets it when they join again. */
    static void stopping(MinecraftServer server) {
        List<Raid> raids = List.copyOf(RAIDS.values());
        RAIDS.clear();
        for (Raid raid : raids) {
            for (Member member : raid.members.values()) {
                ServerPlayer watcher = member.watches ? server.getPlayerList().getPlayer(member.id) : null;
                if (watcher != null) {
                    Watch.end(watcher);
                    settle(watcher);
                }
            }
            // those who fell lost their gear already; the others get theirs back
            raid.members.values().stream().filter(member -> !member.done).forEach(member -> raid.bodies.remove(member.id));
            insurance(raid);
            for (Member member : raid.members.values()) {
                ServerPlayer player = member.done ? null : server.getPlayerList().getPlayer(member.id);
                // the owner of their own world stays in the raid on disk, and is missing when they open it again
                if (player != null && player.isAlive() && !owner(player)) {
                    clearFrozenState(player);
                    player.closeContainer();
                    settle(player);
                }
            }
        }
        UNSETTLED.clear();
        REPORTS.clear();
    }
}
