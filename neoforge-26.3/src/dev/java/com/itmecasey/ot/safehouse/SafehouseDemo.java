package com.itmecasey.ot.safehouse;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/** Development-only: {@code /shdemo} opens flats and sets station tiers without parts or waiting. */
public final class SafehouseDemo {
    private static final long DAY = 86_400_000;

    private SafehouseDemo() {
    }

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal("shdemo")
            .then(Commands.literal("flats").then(Commands.argument("count", IntegerArgumentType.integer(1, 4)).executes(context ->
                set(context.getSource().getPlayerOrException(), IntegerArgumentType.getInteger(context, "count"), -1))))
            .then(Commands.literal("tier").then(Commands.argument("tier", IntegerArgumentType.integer(0, 3)).executes(context ->
                set(context.getSource().getPlayerOrException(), -1, IntegerArgumentType.getInteger(context, "tier")))))
            .then(Commands.literal("finish").executes(context -> set(context.getSource().getPlayerOrException(), -1, -1))));
    }

    /** -1 leaves a number as it is. Running work is finished, and the Generator and Heating are filled. */
    public static int set(ServerPlayer player, int flats, int tier) {
        MinecraftServer server = player.level().getServer();
        Houses.House house = Houses.of(server).getOrMake(player.getUUID());
        Catalog catalog = SafehouseData.catalog();
        Home home = house.home;
        long now = System.currentTimeMillis();
        if (tier >= 0) {
            // the stations of a tier need the rooms they stand in
            flats = 4;
        }
        while (flats > home.flats() && home.flats() < catalog.flats().size()) {
            home.openNext(catalog, now - DAY);
            home.tick(catalog, now);
        }
        home.building().keySet().forEach(station -> home.building().put(station, now));
        home.work().replaceAll((station, work) -> new Home.Work(work.job(), now));
        if (tier >= 0) {
            catalog.stations().keySet().forEach(station -> home.tiers().put(station, station.equals(Home.STORAGE) ? Math.max(1, tier) : tier));
        }
        home.tick(catalog, now);
        while (home.addFuel(catalog) == Home.Answer.OK) {
        }
        while (home.addCoal(catalog) == Home.Answer.OK) {
        }
        Houses.of(server).setDirty();
        Safehouse.rebuild(server, house.plot);
        return 1;
    }
}
