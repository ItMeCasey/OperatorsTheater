package com.itmecasey.ot.safehouse;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.api.Theater;
import com.mojang.brigadier.CommandDispatcher;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** Every player's own floor: going there and back, friends, and what happens while they are in it. */
public final class Safehouse {
    public static final ResourceKey<Level> LEVEL = ResourceKey.create(Registries.DIMENSION, Ids.id("safehouse"));

    private static final double RANGE_REACH = 40;
    /** 30 minutes: refreshed while inside the Safehouse and re-applied when deploying into a raid. */
    private static final int PASSIVE_BUFF_TICKS = 30 * 60 * 20;
    private static final Map<UUID, Integer> RANGE_STREAKS = new HashMap<>();
    private static final Map<UUID, Double> ENERGY_ACCUM = new HashMap<>();

    private Safehouse() {
    }

    public static void init() {
        Theater.provides(Desk.CRAFT_TIME);
        Theater.provides(Desk.YIELD);
        BarelyCoreEvents.reloadListener(Ids.id("safehouse"), new SafehouseData());
        BarelyCorePayloads.playToClient(DeskPayload.TYPE, DeskPayload.CODEC, (payload, player) -> Desk.onScreen.accept(payload));
        BarelyCorePayloads.playToServer(DeskAction.TYPE, DeskAction.CODEC, Desk::act);
        StashMenu.init();
        registerArmorySidePanel();
        BarelyCorePayloads.playToServer(StashSortAction.TYPE, StashSortAction.CODEC, StashMenu::handleSort);
        BarelyCorePayloads.playToServer(StashUpgradeAction.TYPE, StashUpgradeAction.CODEC, StashMenu::handleUpgrade);
        BarelyCoreEvents.serverTick(Safehouse::tick);
        BarelyCoreEvents.playerJoin(Safehouse::arrived);
        BarelyCoreEvents.playerLeave(Desk::left);
        BarelyCoreEvents.rightClickBlock((player, level, hand, hit) -> {
            if (level.dimension() != LEVEL || !level.getBlockState(hit.getBlockPos()).is(SafehouseBlocks.get("sh_boarded_door"))) {
                return InteractionResult.PASS;
            }
            if (player instanceof ServerPlayer server) {
                Desk.open(server, Desk.FLAT, hit.getBlockPos());
            }
            return InteractionResult.SUCCESS;
        });
        BarelyCoreEvents.commands((dispatcher, context) -> commands(dispatcher));
        registerFireGuard();
    }

    /** Prevents discharging firearms inside the Safehouse except on the firing range lane. */
    private static void registerFireGuard() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Class<?> armory = Class.forName("com.itmecasey.oa.api.Armory");
            java.util.function.Predicate<ServerPlayer> guard = Safehouse::canFire;
            armory.getMethod("onCanFire", java.util.function.Predicate.class).invoke(null, guard);
        } catch (ReflectiveOperationException ignored) {
            // OperatorsArmory absent or older version without firing guard hook
        }
    }

    static boolean canFire(ServerPlayer player) {
        if (!inside(player)) {
            return true;
        }
        BlockPos pos = player.blockPosition();
        BlockPos origin = FloorBuilder.origin(plotAt(pos));
        int dx = pos.getX() - origin.getX();
        int dz = pos.getZ() - origin.getZ();
        return dx >= 5 && dx <= 20 && dz >= 8 && dz <= 11;
    }

    public static boolean inside(ServerPlayer player) {
        return player.level().dimension() == LEVEL;
    }

    /** The floor one stands on, by where one is. */
    static int plotAt(BlockPos pos) {
        return pos.getZ() / 256 * 64 + pos.getX() / 256;
    }

    static @Nullable ServerLevel level(MinecraftServer server) {
        return server.getLevel(LEVEL);
    }

    private static void arrived(ServerPlayer player) {
        if (inside(player)) {
            rebuild(player.level().getServer(), plotAt(player.blockPosition()));
        }
    }

    static void rebuild(MinecraftServer server, int plot) {
        Houses.House house = Houses.of(server).atPlot(plot);
        ServerLevel level = level(server);
        if (house != null && level != null) {
            update(server, house);
            FloorBuilder.build(level, plot, SafehouseData.catalog(), house.home);
        }
    }

    /** Brings a home up to now. True when something was finished. */
    static boolean update(MinecraftServer server, Houses.House house) {
        house.home.hide(BarelyCoreMods.isLoaded("oi") ? Set.of() : Set.of("kitchen"));
        boolean changed = house.home.tick(SafehouseData.catalog(), System.currentTimeMillis());
        Houses.of(server).setDirty();
        return changed;
    }

    /** Takes a player into the Safehouse of {@code owner}, their own or a friend's. False when the server has none. */
    public static boolean enter(ServerPlayer player, UUID owner) {
        MinecraftServer server = player.level().getServer();
        ServerLevel level = level(server);
        if (level == null || !OtConfig.safehouse.get() || SafehouseData.catalog().stations().isEmpty()) {
            return false;
        }
        Houses houses = Houses.of(server);
        Houses.House house = houses.getOrMake(owner);
        if (!inside(player)) {
            houses.backs.put(player.getUUID(), new Houses.Back(player.level().dimension(), player.position(), player.getYRot(), player.getXRot(), player.gameMode()));
        }
        houses.setDirty();
        update(server, house);
        BlockPos start = FloorBuilder.start(house.plot);
        level.getChunkAt(start);
        FloorBuilder.build(level, house.plot, SafehouseData.catalog(), house.home);
        player.resetFallDistance();
        player.teleportTo(level, start.getX() + .5, start.getY(), start.getZ() + .5, Set.of(), 0, 0, true);
        if (player.gameMode() == GameType.SURVIVAL) {
            player.setGameMode(GameType.ADVENTURE);
        }
        if (StarterPolicy.shouldGrant(RaidWorld.is(server), owner.equals(player.getUUID()), house.starterGiven)) {
            house.starterGiven = true;
            houses.setDirty();
            StarterLoadout.grant(player, house);
        }
        return true;
    }

    public static void leave(ServerPlayer player) {
        MinecraftServer server = player.level().getServer();
        // a Raid world has nowhere else to be: leaving a friend's floor leads home
        if (RaidWorld.is(server)) {
            if (inside(player)) {
                enter(player, player.getUUID());
            }
            return;
        }
        Houses houses = Houses.of(server);
        Houses.Back back = houses.backs.get(player.getUUID());
        if (!inside(player) || back == null) {
            return;
        }
        ServerLevel to = server.getLevel(back.level());
        if (to == null) {
            return;
        }
        houses.backs.remove(player.getUUID());
        houses.setDirty();
        player.setGameMode(back.mode());
        player.resetFallDistance();
        player.teleportTo(to, back.pos().x, back.pos().y, back.pos().z, Set.of(), back.yaw(), back.pitch(), true);
    }

    /** A shot fired in a Safehouse: on the owner's own range, one that hits the target trains the kind of gun it came from, up to the day's allowance. */
    public static void shot(ServerPlayer player, String kind) {
        Houses houses = Houses.of(player.level().getServer());
        Houses.House house = houses.atPlot(plotAt(player.blockPosition()));
        if (house == null || !house.owner.equals(player.getUUID())) {
            return;
        }
        Vec3 eye = player.getEyePosition();
        BlockHitResult hit = player.level().clip(new ClipContext(eye, eye.add(player.getLookAngle().scale(RANGE_REACH)), ClipContext.Block.OUTLINE, ClipContext.Fluid.NONE, player));
        if (hit.getType() != HitResult.Type.BLOCK) {
            return;
        }
        String struck = BuiltInRegistries.BLOCK.getKey(player.level().getBlockState(hit.getBlockPos()).getBlock()).getPath();
        if (!struck.startsWith("safehouse_range_") || struck.equals("safehouse_range_bench")) {
            return;
        }
        double xp = house.home.effect(SafehouseData.catalog(), "range", "xp_per_hit", 0);
        double daily = house.home.effect(SafehouseData.catalog(), "range", "daily", 0);
        int rangeTier = house.home.works(SafehouseData.catalog(), "range");
        int streak = RANGE_STREAKS.merge(player.getUUID(), 1, Integer::sum);
        double hitMult = StationBonuses.rangeHitBonus(rangeTier, streak);
        double given = house.home.shoot(System.currentTimeMillis(), xp * hitMult, daily);
        if (given > 0) {
            houses.setDirty();
            Theater.train(player.level().getServer(), player.getUUID(), kind, given);
            if (hitMult > 1.0) {
                player.sendOverlayMessage(Component.translatable("ot.safehouse.range_streak", streak, String.format(java.util.Locale.ROOT, "%.1f", hitMult)));
            }
        }
    }

    /** Number of bonus raid intel markers revealed by the player's Radio station (T2: 1, T3: 9). */
    public static int radioMarks(ServerPlayer player) {
        Houses.House house = Houses.of(player.level().getServer()).get(player.getUUID());
        if (house == null) {
            return 0;
        }
        return StationBonuses.radioMarks(house.home.effect(SafehouseData.catalog(), "radio", "marks", 0));
    }

    /** Applies Bed, Gym, and Range passive bonuses from the player's Safehouse via OA's {@code Armory.affect}. */
    public static void applyRaidBonuses(ServerPlayer player) {
        Houses.House house = Houses.of(player.level().getServer()).get(player.getUUID());
        if (house == null) {
            return;
        }
        Catalog catalog = SafehouseData.catalog();
        Home home = house.home;
        applyStationEffects(player, home, catalog);
    }

    private static void applyStationEffects(ServerPlayer player, Home home, Catalog catalog) {
        double comfort = home.comfort(catalog);
        // Bed: stamina return bonus carried into the next raid
        if (home.works(catalog, "bed") > 0) {
            double rested = home.effect(catalog, "bed", "rested", 1.0);
            double staminaBack = home.effect(catalog, "bed", "stamina_back", 1.0);
            double back = StationBonuses.bedStaminaReturn(rested, staminaBack, comfort);
            if (back > 1.0) {
                StationLinks.affect(player, "ot:bed_rest", 1.0f, 1.0f, (float) back, 1.0f, 0.0f, PASSIVE_BUFF_TICKS);
            }
        }
        // Gym: daily training reduces leg/arm effort cost
        if (home.works(catalog, "gym") > 0) {
            double most = home.effect(catalog, "gym", "most", 1.0);
            double perDay = home.effect(catalog, "gym", "per_day", 0.0);
            double costFactor = StationBonuses.gymCostFactor(most, perDay, home.gymSessions());
            if (costFactor < 1.0) {
                StationLinks.affect(player, "ot:gym_bonus", (float) costFactor, (float) costFactor, 1.0f, 1.0f, 0.0f, PASSIVE_BUFF_TICKS);
            }
        }
        // Range: steadier aim sway
        if (home.works(catalog, "range") > 0) {
            double steady = StationBonuses.rangeSteady(home.effect(catalog, "range", "steady", 1.0));
            if (steady < 1.0) {
                StationLinks.affect(player, "ot:range_steady", 1.0f, 1.0f, 1.0f, (float) steady, 0.0f, PASSIVE_BUFF_TICKS);
            }
        }
    }

    private static void tick(MinecraftServer server) {
        if (server.getTickCount() % 20 != 0 || level(server) == null) {
            return;
        }
        Houses houses = Houses.of(server);
        for (ServerPlayer player : level(server).players()) {
            int plot = plotAt(player.blockPosition());
            Houses.House house = houses.atPlot(plot);
            if (house == null) {
                continue;
            }
            if (player.getY() < FloorBuilder.Y) {
                BlockPos start = FloorBuilder.start(plot);
                player.resetFallDistance();
                player.teleportTo(start.getX() + .5, start.getY(), start.getZ() + .5);
            }
            if (update(server, house)) {
                FloorBuilder.build(level(server), plot, SafehouseData.catalog(), house.home);
            }
            // the Sick Room heals, so many hearts a minute, faster when it is warm
            Catalog catalog = SafehouseData.catalog();
            double comfort = house.home.comfort(catalog);
            double hearts = house.home.effect(catalog, "sick", "heal_per_minute", 0) * comfort;
            if (hearts > 0 && player.getHealth() < player.getMaxHealth()) {
                player.heal((float) (hearts * 2 / 60));
            }
            // Bed passive energy and Water passive hydration (only for the owner inside their own Safehouse)
            if (house.owner.equals(player.getUUID())) {
                double energyPerMin = StationBonuses.bedEnergyPerMinute(house.home.effect(catalog, "bed", "energy_per_minute", 0), comfort);
                double hydrationPerMin = StationBonuses.waterHydrationPerMinute(house.home.effect(catalog, Home.WATER, "hydration_per_minute", 0));
                if (energyPerMin > 0 || hydrationPerMin > 0) {
                    if (BarelyCoreMods.isLoaded("oi")) {
                        StationLinks.restoreNeeds(player, energyPerMin / 60.0, hydrationPerMin / 60.0);
                    } else if (energyPerMin > 0) {
                        double acc = ENERGY_ACCUM.merge(player.getUUID(), energyPerMin / 60.0, Double::sum);
                        if (acc >= 1.0) {
                            ENERGY_ACCUM.put(player.getUUID(), acc - Math.floor(acc));
                            StationLinks.restoreNeeds(player, Math.floor(acc), 0.0);
                        }
                    }
                }
                applyStationEffects(player, house.home, catalog);
            }
        }
        Desk.tick(server);
    }

    private static void registerArmorySidePanel() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Class<?> gearMenu = Class.forName("com.itmecasey.oa.bench.GearMenu");
            Class<?> providerType = Class.forName("com.itmecasey.oa.bench.GearMenu$SidePanelProvider");
            Class<?> panelType = Class.forName("com.itmecasey.oa.bench.GearMenu$SidePanel");
            var panelCtor = panelType.getConstructor(Component.class, net.minecraft.world.inventory.AbstractContainerMenu.class);
            Object proxy = java.lang.reflect.Proxy.newProxyInstance(
                providerType.getClassLoader(),
                new Class<?>[] { providerType },
                (ignored, method, args) -> {
                    if (!"supply".equals(method.getName()) || args == null || args.length != 1 || !(args[0] instanceof ServerPlayer player)) {
                        return null;
                    }
                    if (!inside(player)) {
                        return null;
                    }
                    MinecraftServer server = player.level().getServer();
                    Houses.House house = Houses.of(server).get(player.getUUID());
                    if (house == null) {
                        house = Houses.of(server).atPlot(plotAt(player.blockPosition()));
                    }
                    if (house == null || !house.owner.equals(player.getUUID())) {
                        return null;
                    }
                    Catalog.Station storage = SafehouseData.catalog().stations().get(Home.STORAGE);
                    int tier = Math.max(1, house.home.tier(Home.STORAGE));
                    int slots = storage == null
                        ? StashSort.DEFAULT_SLOTS
                        : StashSort.roundSlots(Math.max(StashSort.DEFAULT_SLOTS, (int) storage.tier(tier).effect("slots", StashSort.DEFAULT_SLOTS)));
                    StashMenu menu = new StashMenu(0, player.getInventory(), slots, house, player, null, false);
                    return panelCtor.newInstance(Component.translatable("gui." + ModInfo.ID + ".stash.title"), menu);
                });
            gearMenu.getMethod("registerSidePanel", net.minecraft.resources.Identifier.class, providerType)
                .invoke(null, Ids.id("stash"), proxy);
        } catch (ReflectiveOperationException | RuntimeException e) {
            com.mojang.logging.LogUtils.getLogger().warn("Could not register Safehouse Stash side panel with Operator's Armory: {}", e.toString());
        }
    }

    private static void commands(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal("safehouse")
            .executes(context -> {
                ServerPlayer player = context.getSource().getPlayerOrException();
                if (inside(player)) {
                    leave(player);
                } else if (!com.itmecasey.ot.raid.Raids.inRaid(player)) {
                    enter(player, player.getUUID());
                }
                return 1;
            })
            .then(Commands.literal("invite").then(Commands.argument("player", EntityArgument.player()).executes(context -> {
                ServerPlayer player = context.getSource().getPlayerOrException();
                ServerPlayer friend = EntityArgument.getPlayer(context, "player");
                Houses houses = Houses.of(player.level().getServer());
                houses.getOrMake(player.getUUID()).invited.add(friend.getUUID());
                houses.setDirty();
                friend.sendSystemMessage(Component.translatable("ot.safehouse.invited", player.getDisplayName()));
                return 1;
            })))
            .then(Commands.literal("uninvite").then(Commands.argument("player", EntityArgument.player()).executes(context -> {
                ServerPlayer player = context.getSource().getPlayerOrException();
                Houses houses = Houses.of(player.level().getServer());
                houses.getOrMake(player.getUUID()).invited.remove(EntityArgument.getPlayer(context, "player").getUUID());
                houses.setDirty();
                return 1;
            })))
            .then(Commands.literal("visit").then(Commands.argument("player", EntityArgument.player()).executes(context -> {
                ServerPlayer player = context.getSource().getPlayerOrException();
                ServerPlayer owner = EntityArgument.getPlayer(context, "player");
                Houses.House house = Houses.of(player.level().getServer()).get(owner.getUUID());
                if (house == null || !house.invited.contains(player.getUUID()) || com.itmecasey.ot.raid.Raids.inRaid(player)) {
                    player.sendSystemMessage(Component.translatable("ot.safehouse.not_invited"));
                    return 0;
                }
                enter(player, owner.getUUID());
                return 1;
            }))));
    }
}
