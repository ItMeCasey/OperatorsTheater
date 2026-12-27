package com.itmecasey.ot.safehouse;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.api.Theater;
import com.itmecasey.ot.safehouse.DeskPayload.Row;
import com.itmecasey.ot.safehouse.Home.Answer;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/** The screen of a station or of a boarded door, on the server. Only the owner builds, makes and takes; a friend looks. */
public final class Desk {
    /** Set by the client half. */
    public static Consumer<DeskPayload> onScreen = payload -> {
    };
    static final String FLAT = "flat";
    private static final double REACH = 8;
    /** What the player's skills can do for a station's work. */
    static final String CRAFT_TIME = "safehouse.craft_time";
    static final String YIELD = "safehouse.yield";

    private record Viewer(String station, BlockPos at, DeskPayload sent) {
    }

    private static final Map<UUID, Viewer> VIEWERS = new HashMap<>();
    private static final String GYM = "gym";
    private static final String RANGE = "range";
    private static final int REPS = 10;
    /** A repetition takes this long: quicker presses do not count. */
    private static final long REP = 2000;

    private record Set(int reps, long last) {
    }

    /** The workouts under way. One broken off by leaving the game starts again. */
    private static final Map<UUID, Set> SETS = new HashMap<>();

    private Desk() {
    }

    static void open(ServerPlayer player, String station, BlockPos at) {
        if (!Safehouse.inside(player)) {
            return;
        }
        Houses.House house = house(player, at);
        if (house == null) {
            return;
        }
        if (Safehouse.update(player.level().getServer(), house)) {
            Safehouse.rebuild(player.level().getServer(), house.plot);
        }
        if (station.equals(Home.STORAGE) && house.owner.equals(player.getUUID())) {
            openStash(player, house, at);
            return;
        }
        openDesk(player, house, station, at);
    }

    /** Opens the station's Desk screen directly without redirecting the owner of Storage into the Stash. */
    static void openDesk(ServerPlayer player, String station, BlockPos at) {
        if (!Safehouse.inside(player) || !near(player, at)) {
            return;
        }
        Houses.House house = house(player, at);
        if (house == null || !house.owner.equals(player.getUUID())) {
            return;
        }
        if (Safehouse.update(player.level().getServer(), house)) {
            Safehouse.rebuild(player.level().getServer(), house.plot);
        }
        openDesk(player, house, station, at);
    }

    private static void openDesk(ServerPlayer player, Houses.House house, String station, BlockPos at) {
        DeskPayload now = look(player, house, station, true);
        VIEWERS.put(player.getUUID(), new Viewer(station, at, now));
        BarelyCorePayloads.sendToPlayer(player, now);
    }

    static void left(ServerPlayer player) {
        SETS.remove(player.getUUID());
        VIEWERS.remove(player.getUUID());
    }

    private static Houses.House house(ServerPlayer player, BlockPos at) {
        return Houses.of(player.level().getServer()).atPlot(Safehouse.plotAt(at));
    }

    static void tick(MinecraftServer server) {
        for (UUID id : List.copyOf(VIEWERS.keySet())) {
            ServerPlayer player = server.getPlayerList().getPlayer(id);
            if (player == null || !near(player, VIEWERS.get(id).at())) {
                VIEWERS.remove(id);
            } else {
                refresh(player);
            }
        }
    }

    private static void refresh(ServerPlayer player) {
        Viewer viewer = VIEWERS.get(player.getUUID());
        Houses.House house = viewer == null ? null : house(player, viewer.at());
        if (house == null) {
            return;
        }
        DeskPayload now = look(player, house, viewer.station(), false);
        if (!now.equals(viewer.sent())) {
            VIEWERS.put(player.getUUID(), new Viewer(viewer.station(), viewer.at(), now));
            BarelyCorePayloads.sendToPlayer(player, now);
        }
    }

    private static boolean near(ServerPlayer player, BlockPos at) {
        return player.isAlive() && Safehouse.inside(player) && player.position().distanceToSqr(Vec3.atCenterOf(at)) < REACH * REACH;
    }

    private static double bonus(ServerPlayer player, String effect) {
        return Theater.bonus(player.level().getServer(), player.getUUID(), effect);
    }

    // ---- what is paid ----

    private static net.minecraft.world.item.Item item(String id) {
        return BuiltInRegistries.ITEM.getValue(Identifier.parse(id));
    }

    private static boolean fromStorage(Houses.House house) {
        return house.home.tier(Home.STORAGE) >= 3;
    }

    private static int have(ServerPlayer player, Houses.House house, String id) {
        if (id.equals("water")) {
            return (int) house.home.water();
        }
        net.minecraft.world.item.Item item = item(id);
        int found = player.getInventory().getNonEquipmentItems().stream().filter(s -> s.is(item)).mapToInt(ItemStack::getCount).sum();
        if (fromStorage(house)) {
            found += house.items.values().stream().filter(s -> s.is(item)).mapToInt(ItemStack::getCount).sum();
        }
        return found;
    }

    private static boolean affords(ServerPlayer player, Houses.House house, Map<String, Integer> cost) {
        return player.isCreative() || cost.entrySet().stream().allMatch(e -> have(player, house, e.getKey()) >= e.getValue());
    }

    private static void pay(ServerPlayer player, Houses.House house, Map<String, Integer> cost) {
        if (player.isCreative()) {
            return;
        }
        cost.forEach((id, count) -> {
            if (id.equals("water")) {
                house.home.drink(count);
                return;
            }
            net.minecraft.world.item.Item item = item(id);
            List<ItemStack> stacks = new ArrayList<>(player.getInventory().getNonEquipmentItems());
            if (fromStorage(house)) {
                stacks.addAll(house.items.values());
            }
            int left = count;
            for (ItemStack stack : stacks) {
                if (left > 0 && stack.is(item)) {
                    int taken = Math.min(left, stack.getCount());
                    stack.shrink(taken);
                    left -= taken;
                }
            }
        });
        house.items.values().removeIf(ItemStack::isEmpty);
    }

    // ---- what is shown ----

    private static Component text(String key, Object... with) {
        return Component.translatable("gui." + ModInfo.ID + ".desk." + key, with);
    }

    private static Component name(String id) {
        if (id.equals("water")) {
            return text("water");
        }
        net.minecraft.world.item.Item item = item(id);
        return new ItemStack(item).isEmpty() ? Component.literal(id) : new ItemStack(item).getHoverName();
    }

    private static Component station(String station) {
        return Component.translatable("safehouse.ot.station." + station);
    }

    private static Component time(long millis) {
        long minutes = Math.max(0, (millis + 59_999) / 60_000);
        return minutes >= 60 ? text("hours", minutes / 60, String.format("%02d", minutes % 60)) : text("minutes", minutes);
    }

    private static Row row(Component name, Component right, String action) {
        return new Row(name, right, action);
    }

    private static void costs(List<Row> rows, ServerPlayer player, Houses.House house, Map<String, Integer> cost) {
        cost.forEach((id, count) -> rows.add(row(name(id), Component.literal(Math.min(have(player, house, id), count) + "/" + count), "")));
    }

    private static DeskPayload look(ServerPlayer player, Houses.House house, String station, boolean open) {
        Catalog catalog = SafehouseData.catalog();
        Home home = house.home;
        boolean owner = house.owner.equals(player.getUUID());
        long now = System.currentTimeMillis();
        List<Row> rows = new ArrayList<>();
        if (station.equals(FLAT)) {
            Component title = text("flat", home.flats() + 1);
            if (home.flatDone() > 0) {
                rows.add(row(text("building"), time(home.flatDone() - now), ""));
            } else if (home.flats() < catalog.flats().size()) {
                Catalog.Flat flat = catalog.flats().get(home.flats());
                rows.add(row(text("tiers"), Component.literal(Math.min(home.built(), home.tiersNeeded(catalog)) + "/" + home.tiersNeeded(catalog)), ""));
                costs(rows, player, house, flat.cost());
                boolean can = owner && home.canOpen(catalog) == Answer.OK && affords(player, house, flat.cost());
                double radioSpeed = StationBonuses.radioWorkSpeed(home.effect(catalog, "radio", "work_speed", 1));
                rows.add(row(text("open"), time(Math.round(flat.minutes() * 60_000L * OtConfig.buildTime.get() / radioSpeed)), can ? "open" : ""));
            }
            return new DeskPayload(open, title, rows);
        }
        Catalog.Station s = catalog.stations().get(station);
        if (s == null) {
            return new DeskPayload(open, station(station), rows);
        }
        int tier = home.tier(station);
        Component title = tier == 0 ? station(station) : Component.translatable("safehouse.ot.station." + station + "." + tier);
        if (station.equals(Home.GENERATOR)) {
            rows.add(row(text("power"), Component.literal(home.draw(catalog) + "/" + home.capacity(catalog)), ""));
            rows.add(row(text("fuel"), time(home.fuel()), owner && have(player, house, "ot:fuel_can") > 0 ? "fuel" : ""));
        } else if (tier > 0 && s.tier(tier).power() > 0) {
            rows.add(row(text("power"), text(home.works(catalog, station) == tier ? "on" : "off"), ""));
        }
        if (station.equals(Home.HEATING) && tier > 0) {
            rows.add(row(text("coal"), time(home.coal()), owner && have(player, house, "ot:coal_sack") > 0 ? "coal" : ""));
        }
        if (station.equals(Home.WATER) && tier > 0) {
            rows.add(row(text("water"), Component.literal(Integer.toString((int) home.water())), ""));
        }
        if (station.equals(Home.STORAGE) && owner) {
            int slots = storageSlots(s, tier);
            rows.add(row(text("open"), Component.literal(usedSlots(house, slots) + "/" + slots), "open"));
        }
        if (station.equals(GYM) && tier > 0 && owner) {
            long rest = home.gymRest(now);
            if (rest > 0) {
                rows.add(row(text("rest"), time(rest), ""));
            } else {
                rows.add(row(text("workout"), Component.literal(SETS.getOrDefault(player.getUUID(), new Set(0, 0)).reps() + "/" + REPS), "rep"));
            }
        }
        if (station.equals(RANGE) && tier > 0 && owner) {
            rows.add(row(text("trained"), Component.literal((int) home.rangeToday(now) + "/" + (int) home.effect(catalog, station, "daily", 0)), ""));
        }
        Home.Work work = home.work().get(station);
        if (station.equals(Home.SCOUTS) && tier > 0) {
            if (work != null) {
                rows.add(row(text("trip"), work.done() <= now ? text("take") : time(work.done() - now), owner && work.done() <= now ? "take" : ""));
            } else {
                rows.add(row(text("send"), time(home.tripTime(catalog)), owner && affords(player, house, home.tripCost(catalog)) ? "send" : ""));
                costs(rows, player, house, home.tripCost(catalog));
            }
        } else if (work != null) {
            Catalog.Job job = s.job(work.job());
            if (job != null) {
                rows.add(row(name(job.makes()), work.done() <= now ? text("take") : time(work.done() - now), owner && work.done() <= now ? "take" : ""));
            }
        } else {
            for (Catalog.Job job : s.jobs()) {
                if (job.tier() <= home.works(catalog, station) && BuiltInRegistries.ITEM.containsKey(Identifier.parse(job.makes()))) {
                    Component made = job.count() > 1 ? text("count", name(job.makes()), job.count()) : name(job.makes());
                    boolean can = owner && affords(player, house, job.parts());
                    rows.add(row(made, time(Home.quickened(home.duration(catalog, station, job), bonus(player, CRAFT_TIME))), can ? "job:" + job.id() : ""));
                    costs(rows, player, house, job.parts());
                }
            }
        }
        Long building = home.building().get(station);
        if (building != null) {
            rows.add(row(Component.translatable("safehouse.ot.station." + station + "." + (tier + 1)), time(building - now), ""));
        } else if (tier < s.tiers().size()) {
            Catalog.Tier next = s.tier(tier + 1);
            Answer answer = home.canBuild(catalog, station);
            boolean can = owner && answer == Answer.OK && affords(player, house, next.cost());
            double radioSpeed = StationBonuses.radioWorkSpeed(home.effect(catalog, "radio", "work_speed", 1));
            rows.add(row(Component.translatable("safehouse.ot.station." + station + "." + (tier + 1)), time(Math.round(next.minutes() * 60_000L * OtConfig.buildTime.get() / radioSpeed)), can ? "build" : ""));
            if (!home.open(catalog, next.room())) {
                rows.add(row(text("room"), Component.translatable("safehouse.ot.room." + next.room()), ""));
            }
            next.needs().forEach((need, level) -> {
                if (!home.hidden(need) && home.tier(need) < level) {
                    rows.add(row(station(need), Component.literal(Integer.toString(level)), ""));
                }
            });
            costs(rows, player, house, next.cost());
        }
        return new DeskPayload(open, title, rows);
    }

    // ---- what is done ----

    static void act(DeskAction action, ServerPlayer player) {
        Viewer viewer = VIEWERS.get(player.getUUID());
        if (viewer == null) {
            return;
        }
        Houses.House house = near(player, viewer.at()) ? house(player, viewer.at()) : null;
        if (action.action().isEmpty() || house == null) {
            VIEWERS.remove(player.getUUID());
            return;
        }
        if (!house.owner.equals(player.getUUID())) {
            return;
        }
        MinecraftServer server = player.level().getServer();
        Catalog catalog = SafehouseData.catalog();
        Home home = house.home;
        String station = viewer.station();
        long now = System.currentTimeMillis();
        boolean changed = Safehouse.update(server, house);
        Catalog.Station s = catalog.stations().get(station);
        String what = action.action();
        if (what.equals("open") && station.equals(FLAT) && home.canOpen(catalog) == Answer.OK) {
            Catalog.Flat flat = catalog.flats().get(home.flats());
            if (affords(player, house, flat.cost())) {
                pay(player, house, flat.cost());
                home.openNext(catalog, now);
                changed = true;
            }
        } else if (s == null) {
            return;
        } else if (what.equals("build") && home.canBuild(catalog, station) == Answer.OK) {
            Catalog.Tier next = s.tier(home.tier(station) + 1);
            if (affords(player, house, next.cost())) {
                pay(player, house, next.cost());
                home.build(catalog, station, now);
                changed = true;
            }
        } else if (what.startsWith("job:")) {
            Catalog.Job job = s.job(what.substring(4));
            if (home.canStart(catalog, station, job) == Answer.OK && affords(player, house, job.parts())) {
                pay(player, house, job.parts());
                home.start(catalog, station, job, now, bonus(player, CRAFT_TIME));
            }
        } else if (what.equals("rep") && station.equals(GYM) && home.tier(station) > 0 && home.gymRest(now) == 0) {
            rep(player, home, catalog, now);
        } else if (what.equals("send") && station.equals(Home.SCOUTS) && home.tier(station) > 0 && !home.work().containsKey(station)) {
            Map<String, Integer> cost = home.tripCost(catalog);
            if (affords(player, house, cost)) {
                pay(player, house, cost);
                home.send(catalog, now);
            }
        } else if (what.equals("take") && station.equals(Home.SCOUTS)) {
            if (home.back(now)) {
                Scouts.bring(player, home.effect(catalog, station, "finds_min", 2), home.effect(catalog, station, "finds_max", 3), home.effect(catalog, station, "rare", 0),
                    home.works(catalog, station) >= 3);
            }
        } else if (what.equals("take")) {
            Catalog.Job job = home.take(catalog, station, now);
            if (job != null && BuiltInRegistries.ITEM.containsKey(Identifier.parse(job.makes()))) {
                // a share over the whole count is the chance of one more
                double count = job.count() * (1 + bonus(player, YIELD));
                ItemStack made = new ItemStack(item(job.makes()), (int) count + (player.getRandom().nextDouble() < count % 1 ? 1 : 0));
                Theater.addStat(player.getUUID(), "safehouse.crafted", 1);
                if (!player.getInventory().add(made)) {
                    // no room: it lies at their feet
                    player.spawnAtLocation(player.level(), made);
                }
                if (station.equals("kitchen")) {
                    double mealFactor = StationBonuses.kitchenMealFactor(home.effect(catalog, "kitchen", "meal", 1.0));
                    if (mealFactor > 1.0) {
                        double recover = 10.0 * mealFactor;
                        StationLinks.restoreNeeds(player, recover, recover * 0.5);
                    }
                    StationBonuses.RaidBuff buff = StationBonuses.kitchenRaidBuff(
                        home.effect(catalog, "kitchen", "raid_stamina", 1.0),
                        home.effect(catalog, "kitchen", "raid_minutes", 0.0));
                    if (buff.active()) {
                        StationLinks.affect(player, "ot:kitchen_meal", 1.0f, 1.0f, buff.backMultiplier(), 1.0f, 0.0f, buff.ticks());
                    }
                }
            }
        } else if (what.equals("fuel") && station.equals(Home.GENERATOR) && have(player, house, "ot:fuel_can") > 0 && home.addFuel(catalog) == Answer.OK) {
            pay(player, house, Map.of("ot:fuel_can", 1));
        } else if (what.equals("coal") && station.equals(Home.HEATING) && have(player, house, "ot:coal_sack") > 0 && home.addCoal(catalog) == Answer.OK) {
            pay(player, house, Map.of("ot:coal_sack", 1));
        } else if (what.equals("open") && station.equals(Home.STORAGE)) {
            openStash(player, house, viewer.at());
            return;
        }
        Houses.of(server).setDirty();
        if (changed) {
            Safehouse.rebuild(server, house.plot);
        }
        refresh(player);
    }

    /** One repetition; the last of a set trains legs and arms, once a day. */
    private static void rep(ServerPlayer player, Home home, Catalog catalog, long now) {
        Set set = SETS.getOrDefault(player.getUUID(), new Set(0, 0));
        if (now - set.last() < REP) {
            return;
        }
        if (set.reps() + 1 < REPS) {
            SETS.put(player.getUUID(), new Set(set.reps() + 1, now));
            return;
        }
        SETS.remove(player.getUUID());
        home.workedOut(now);
        double xp = home.effect(catalog, GYM, "xp", 0);
        Theater.train(player.level().getServer(), player.getUUID(), "endurance", xp);
        Theater.train(player.level().getServer(), player.getUUID(), "strength", xp);
        Safehouse.applyRaidBonuses(player);
    }

    private static int storageSlots(Catalog.Station station, int tier) {
        return StashSort.roundSlots((int) station.tier(Math.max(1, tier)).effect("slots", StashSort.DEFAULT_SLOTS));
    }

    private static int usedSlots(Houses.House house, int slots) {
        return (int) house.items.entrySet().stream().filter(e -> e.getKey() >= 0 && e.getKey() < slots && !e.getValue().isEmpty()).count();
    }

    /** Opens the Player/Gear view with the Safehouse Stash side panel when Operator's Armory is loaded, else the standalone Stash container. */
    private static void openStash(ServerPlayer player, Houses.House house, BlockPos at) {
        VIEWERS.remove(player.getUUID());
        if (com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oa")) {
            try {
                Class.forName("com.itmecasey.oa.bench.GearMenu")
                    .getMethod("open", ServerPlayer.class)
                    .invoke(null, player);
                return;
            } catch (ReflectiveOperationException | RuntimeException ignored) {
            }
        }
        Catalog.Station s = SafehouseData.catalog().stations().get(Home.STORAGE);
        int tier = house.home.tier(Home.STORAGE);
        int slots = storageSlots(s, tier);
        boolean canUpgrade = s != null && tier < s.tiers().size();
        StashMenu.MENU.open(player, Component.translatable("gui." + ModInfo.ID + ".stash.title"), slots,
            (id, inventory, who) -> new StashMenu(id, inventory, slots, house, player, at, canUpgrade));
    }
}
