package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.api.Insurance;
import com.itmecasey.ot.raid.TerminalPayload.MapInfo;
import com.itmecasey.ot.raid.TerminalPayload.Person;
import com.itmecasey.ot.safehouse.Safehouse;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** The lobby of this server, and the players who look at it on a terminal. */
public final class Terminals {
    private static final double REACH = 8;
    private static final String GEAR_OWN = "com.itmecasey.oa.bench.GearMenu$Own";
    private static @Nullable Lobby lobby;

    private static final class Viewer {
        final BlockPos at;
        TerminalPayload sent;

        Viewer(BlockPos at, TerminalPayload sent) {
            this.at = at;
            this.sent = sent;
        }
    }

    private static final Map<UUID, Viewer> VIEWERS = new HashMap<>();

    private Terminals() {
    }

    static void started(MinecraftServer server) {
        VIEWERS.clear();
        lobby = new Lobby(Terminals::limits, (map, squads) -> launch(server, map, squads), () -> Math.max(0, OtConfig.maxRaidPlayers.get() - RaidHost.players()));
    }

    static void stopping() {
        VIEWERS.clear();
        lobby = null;
    }

    private static Lobby.@Nullable Limits limits(String map) {
        Identifier id = Identifier.tryParse(Ticket.map(map));
        MapSettings settings = id == null ? null : SettingsLoader.all().get(id);
        return settings == null ? null : new Lobby.Limits(settings.squads(), settings.squadSize(), settings.players(), (int) Math.max(1, settings.countdown() * 20 * OtConfig.countdown.get()));
    }

    /** Where a raid runs is decided here. For now that is always this server. */
    private static void launch(MinecraftServer server, String map, List<List<UUID>> squads) {
        RaidTime time = RaidTime.fromKey(map);
        int startMinute = RaidTime.slotMinute(time.ordinal(), System.currentTimeMillis());
        if (!RaidHost.start(server, new Ticket(UUID.randomUUID(), Identifier.parse(Ticket.map(map)), squads, RaidTime.night(startMinute), false, time, startMinute))) {
            squads.stream().flatMap(List::stream).map(server.getPlayerList()::getPlayer).filter(Objects::nonNull)
                .forEach(player -> player.sendSystemMessage(Component.translatable("ot.raid.cannot_start")));
        }
    }

    public static void open(ServerPlayer player, BlockPos at) {
        if (lobby == null || RaidHost.inRaid(player.getUUID())) {
            return;
        }
        TerminalPayload now = look(player, true);
        VIEWERS.put(player.getUUID(), new Viewer(at, now));
        BarelyCorePayloads.sendToPlayer(player, now);
    }

    static void left(ServerPlayer player) {
        VIEWERS.remove(player.getUUID());
        if (lobby != null) {
            lobby.leave(player.getUUID());
        }
    }

    public static void act(TerminalAction action, ServerPlayer player) {
        Viewer viewer = VIEWERS.get(player.getUUID());
        if (lobby == null || viewer == null) {
            return;
        }
        if (action.kind() == TerminalAction.Kind.CLOSE || !near(player, viewer.at)) {
            VIEWERS.remove(player.getUUID());
            return;
        }
        UUID id = player.getUUID();
        ServerPlayer other = player.level().getServer().getPlayerList().getPlayer(action.other());
        switch (action.kind()) {
            case SAFEHOUSE -> {
                VIEWERS.remove(id);
                if (lobby.squad(id).members().size() > 1) {
                    lobby.leave(id);
                }
                if (Safehouse.inside(player)) {
                    Safehouse.leave(player);
                } else {
                    Safehouse.enter(player, id);
                }
                player.closeContainer();
            }
            case PICK -> lobby.pick(id, action.map());
            case READY -> lobby.ready(id, true);
            case NOT_READY -> lobby.ready(id, false);
            case LEAVE -> lobby.leave(id);
            case ACCEPT -> lobby.accept(id, action.other());
            case INSURE -> insure(player);
            case SCAV -> scav(player);
            case CLAIM -> {
                if (!Insurance.provided()) {
                    InsuranceBook.give(player);
                }
            }
            case INVITE -> {
                if (other != null && !RaidHost.inRaid(other.getUUID()) && lobby.invite(id, other.getUUID())) {
                    other.sendSystemMessage(Component.translatable("ot.raid.invited", player.getDisplayName()));
                }
            }
            default -> {
            }
        }
    }

    /** A run alone on the picked map, at once, when the player is free for one. */
    private static void scav(ServerPlayer player) {
        MinecraftServer server = player.level().getServer();
        UUID id = player.getUUID();
        Squad squad = lobby.squad(id);
        ScavRuns runs = ScavRuns.of(server);
        if (squad.members().size() > 1 || limits(squad.map()) == null || runs.wait(id) > 0 || Vault.of(server).get(id) != null
            || RaidHost.players() >= OtConfig.maxRaidPlayers.get()) {
            return;
        }
        lobby.ready(id, false);
        VIEWERS.remove(id);
        Identifier map = Identifier.parse(Ticket.map(squad.map()));
        RaidTime time = RaidTime.fromKey(squad.map());
        int startMinute = RaidTime.slotMinute(time.ordinal(), System.currentTimeMillis());
        if (!RaidHost.start(server, new Ticket(UUID.randomUUID(), map, List.of(List.of(id)), RaidTime.night(startMinute), true, time, startMinute))) {
            player.sendSystemMessage(Component.translatable("ot.raid.cannot_start"));
        }
    }

    private static int unitPrice() {
        return Scrip.there() ? OtConfig.insureScrip.get() : OtConfig.insureEmeralds.get();
    }

    private static boolean payInsurance(ServerPlayer player, int items) {
        int cost = items * unitPrice();
        return Scrip.there() ? Scrip.pay(player, cost) : emeralds(player, cost);
    }

    private static TerminalPayload.Cover cover(ServerPlayer player) {
        if (Insurance.provided()) {
            return new TerminalPayload.Cover(0, 0, false, 0);
        }
        int items = InsuranceBook.uninsured(player);
        return new TerminalPayload.Cover(items, items * unitPrice(), Scrip.there(),
            InsuranceBook.of(player.level().getServer()).ready(player.getUUID()).size());
    }

    /** Everything carried and worn, or nothing when it cannot be paid. */
    private static void insure(ServerPlayer player) {
        TerminalPayload.Cover cover = cover(player);
        if (cover.items() > 0 && payInsurance(player, cover.items())) {
            InsuranceBook.insureAll(player);
        }
    }

    /** Insures one slot in the player's currently open GearMenu, when standalone and outside a raid. */
    public static void insureSlot(InsureAction action, ServerPlayer player) {
        if (Insurance.provided() || !player.isAlive() || player.isSpectator() || RaidHost.inRaid(player.getUUID())) {
            return;
        }
        if (player.containerMenu == null || player.containerMenu.containerId != action.containerId()) {
            return;
        }
        if (action.slotIndex() < 0 || action.slotIndex() >= player.containerMenu.slots.size()) {
            return;
        }
        Slot slot = player.containerMenu.getSlot(action.slotIndex());
        boolean gearOwn = slot.getClass().getName().equals(GEAR_OWN);
        if (!(slot.container instanceof Inventory) && !gearOwn) {
            return;
        }
        int carrying = gearOwn ? carrying(slot) : -1;
        if (carrying == Worn.SECURE) {
            return;
        }
        if (carrying >= 0) {
            List<ItemStack> worn = InsuranceBook.worn(player);
            if (carrying >= worn.size() || !InsuranceBook.insurable(worn.get(carrying))) {
                return;
            }
            if (!payInsurance(player, 1)) {
                player.sendSystemMessage(Component.translatable("gui.ot.menu.insure_short"));
                return;
            }
            if (InsuranceBook.insureWorn(player, carrying)) {
                player.containerMenu.broadcastChanges();
                player.sendSystemMessage(Component.translatable("gui.ot.menu.insured"));
            }
            return;
        }
        ItemStack stack = slot.getItem();
        if (!InsuranceBook.insurable(stack)) {
            return;
        }
        if (!payInsurance(player, 1)) {
            player.sendSystemMessage(Component.translatable("gui.ot.menu.insure_short"));
            return;
        }
        ItemStack marked = stack.copy();
        InsuranceBook.mark(marked, player.getUUID());
        slot.set(marked);
        slot.setChanged();
        player.containerMenu.broadcastChanges();
        player.sendSystemMessage(Component.translatable("gui.ot.menu.insured"));
    }

    private static int carrying(Slot slot) {
        try {
            return (int) slot.getClass().getMethod("carrying").invoke(slot);
        } catch (ReflectiveOperationException e) {
            return -1;
        }
    }

    private static boolean emeralds(ServerPlayer player, int due) {
        Inventory inventory = player.getInventory();
        if (inventory.countItem(Items.EMERALD) < due) {
            return false;
        }
        for (int slot = 0; slot < inventory.getContainerSize() && due > 0; slot++) {
            if (inventory.getItem(slot).is(Items.EMERALD)) {
                due -= inventory.removeItem(slot, due).getCount();
            }
        }
        return true;
    }

    private static boolean near(ServerPlayer player, BlockPos at) {
        return player.isAlive() && player.level().isLoaded(at) && player.level().getBlockState(at).is(OtContent.TERMINAL)
            && player.position().distanceToSqr(Vec3.atCenterOf(at)) < REACH * REACH;
    }

    static void tick(MinecraftServer server) {
        if (lobby == null) {
            return;
        }
        lobby.tick();
        if (server.getTickCount() % 5 != 0) {
            return;
        }
        for (Map.Entry<UUID, Viewer> entry : Map.copyOf(VIEWERS).entrySet()) {
            ServerPlayer player = server.getPlayerList().getPlayer(entry.getKey());
            if (player == null || !near(player, entry.getValue().at)) {
                VIEWERS.remove(entry.getKey());
                continue;
            }
            TerminalPayload now = look(player, false);
            if (!now.equals(entry.getValue().sent)) {
                entry.getValue().sent = now;
                BarelyCorePayloads.sendToPlayer(player, now);
            }
        }
    }

    private static TerminalPayload look(ServerPlayer player, boolean open) {
        MinecraftServer server = player.level().getServer();
        UUID me = player.getUUID();
        Squad squad = lobby.squad(me);
        List<MapInfo> maps = SettingsLoader.all().entrySet().stream().filter(map -> RaidHost.level(server, map.getKey()) != null).map(map -> {
            int waiting = lobby.waiting(map.getKey().toString());
            for (RaidTime preset : RaidTime.values()) {
                waiting += lobby.waiting(map.getKey() + preset.suffix());
            }
            return new MapInfo(map.getKey().toString(),
                (int) Math.max(1, Math.round(map.getValue().minutes() * OtConfig.raidLength.get())), Math.min(map.getValue().players(), map.getValue().squads() * map.getValue().squadSize()), map.getValue().squadSize(), map.getValue().pvp(), RaidHost.running(map.getKey()), waiting,
                Mood.forecast(map.getKey(), server.overworld().getGameTime()));
        }).toList();
        List<Person> members = squad.members().stream().map(id -> new Person(id, name(server, id), squad.isReady(id), false)).toList();
        List<Person> others = server.getPlayerList().getPlayers().stream().filter(other -> !squad.members().contains(other.getUUID()) && !RaidHost.inRaid(other.getUUID()))
            .map(other -> new Person(other.getUUID(), other.getGameProfile().name(), lobby.squad(other.getUUID()).leader().equals(other.getUUID())
                && lobby.squad(other.getUUID()).invited(me), squad.invited(other.getUUID())))
            .sorted(Comparator.comparing((Person other) -> !other.flag()).thenComparing(Person::name, String.CASE_INSENSITIVE_ORDER)).limit(100).toList();
        // whole seconds, so that a countdown does not send every time
        int countdown = lobby.countdown(me);
        return new TerminalPayload(open, maps, squad.map(), members, others, lobby.full(me) ? TerminalPayload.FULL : countdown < 0 ? -1 : (countdown + 19) / 20,
            RaidClock.offered(server.overworld().getGameTime(), OtConfig.raidClockRate.get(), false), cover(player), ScavRuns.of(server).wait(me));
    }

    private static String name(MinecraftServer server, UUID id) {
        ServerPlayer player = server.getPlayerList().getPlayer(id);
        return player == null ? "" : player.getGameProfile().name();
    }
}
