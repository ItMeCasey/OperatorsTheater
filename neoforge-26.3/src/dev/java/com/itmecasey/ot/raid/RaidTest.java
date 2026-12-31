package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.block.VehicleBlock;
import com.itmecasey.ot.map.RaidPlots;
import com.mojang.authlib.GameProfile;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.server.level.TicketType;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.locale.Language;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
import net.minecraft.network.protocol.game.ServerboundClientCommandPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import static com.itmecasey.ot.neoforge.dev.SelfTest.check;
import static com.itmecasey.ot.neoforge.dev.SelfTest.then;
import net.neoforged.neoforge.network.registration.ChannelAttributes; // core-bypass: for the test client above

/** Raids from the terminal to the way home, with players that have no client. In this package to reach what players cannot. */
public final class RaidTest {
    private static final BlockPos TERMINAL = new BlockPos(0, 100, 0);
    private static final Vec3 HOME = new Vec3(1.5, 101, 1.5);
    private static final Map<String, UUID> IDS = new HashMap<>();
    private static final Map<String, RaidPayload> TOLD = new HashMap<>();
    private static MinecraftServer server;
    private static ServerLevel gray;
    private static ServerLevel place;
    private static Raid raid;

    private RaidTest() {
    }

    /** For tests that run without this one. */
    static void players(MinecraftServer s) {
        server = s;
        List.of("Ann", "Bob", "Cal").forEach(RaidTest::join);
    }

    static ServerPlayer join(String name) {
        GameProfile profile = new GameProfile(IDS.computeIfAbsent(name, n -> UUID.randomUUID()), name);
        CommonListenerCookie cookie = CommonListenerCookie.createInitial(profile, false);
        ServerPlayer player = new ServerPlayer(server, server.overworld(), profile, cookie.clientInformation());
        Connection connection = new Connection(PacketFlow.SERVERBOUND);
        // core-bypass: a client that has every mod, so that other mods in the test may greet it
        new EmbeddedChannel(connection).attr(ChannelAttributes.ADHOC_CHANNELS).set(new HashSet<>() {
            @Override
            public boolean contains(Object channel) {
                return channel instanceof Identifier id && !id.getNamespace().equals("neoforge");
            }
        });
        server.getPlayerList().placeNewPlayer(connection, player, cookie);
        // it takes the old one's place and keeps what would go to a client
        new ServerGamePacketListenerImpl(server, connection, player, cookie) {
            @Override
            public void send(Packet<?> packet) {
                if (packet instanceof ClientboundCustomPayloadPacket(var payload) && payload instanceof RaidPayload told) {
                    TOLD.put(name, told);
                }
            }
        };
        player.connection.markClientLoaded();
        return player;
    }

    private static ServerPlayer who(String name) {
        return server.getPlayerList().getPlayer(IDS.get(name));
    }

    private static RaidPayload.State told(String name, String way) {
        return TOLD.get(name).ways().stream().filter(w -> w.id().equals(way)).findFirst().orElseThrow().state();
    }

    private static void put(String name, double x, double z) {
        who(name).teleportTo(raid.cornerX + x, 1, raid.cornerZ + z);
    }

    private static int has(ServerPlayer player, Item item) {
        return player.getInventory().countItem(item);
    }

    private static boolean home(String name) {
        ServerPlayer player = who(name);
        return player.level() == server.overworld() && player.position().distanceTo(HOME) < 2 && player.gameMode() == GameType.SURVIVAL
            && Vault.of(server).get(player.getUUID()) == null && !RaidHost.inRaid(player.getUUID());
    }

    private static void act(String name, TerminalAction.Kind kind, String map, String other) {
        Terminals.act(new TerminalAction(kind, map, IDS.getOrDefault(other, new UUID(0, 0))), who(name));
    }

    private static Raid begin(String... names) {
        return beginOn("gray", names);
    }

    private static Raid beginOn(String map, String... names) {
        UUID id = UUID.randomUUID();
        RaidHost.start(server, new Ticket(id, Ids.id(map), Arrays.stream(names).map(name -> List.of(IDS.get(name))).toList()));
        return now(RaidHost.raidOf(IDS.get(names[0])));
    }

    /** Waits for the starts, which a running game does not, so that a check can follow at once. */
    static Raid now(Raid raid) {
        if (raid != null) {
            raid.members.values().forEach(member -> raid.level.getChunk(BlockPos.containing(raid.world(member.start))));
            raid.bring();
            readyAll(raid);
        }
        return raid;
    }

    /** Fake test players never send client ot:raid_ready, so mark them ready to release DeploySync. */
    private static void readyAll(Raid raid) {
        if (raid == null) {
            return;
        }
        for (UUID id : raid.members.keySet()) {
            ServerPlayer player = server.getPlayerList().getPlayer(id);
            if (player != null) {
                raid.memberReady(player);
            }
        }
    }

    private static List<Mannequin> bodies() {
        return gray.getEntitiesOfClass(Mannequin.class, new AABB(raid.cornerX, -10, raid.cornerZ, raid.cornerX + 48, 50, raid.cornerZ + 48));
    }

    /** Two players start on a map from the jar, look at every start and exit of it, and leave by its first two sure ways out. */
    private static void shipped(String map) {
        then(map + " begins", after(1), () -> {
            place = RaidHost.level(server, Ids.id(map));
            handed.clear();
            raid = beginOn(map, "Bob", "Cal");
            check("a raid on " + map + " starts", raid != null && who("Bob").level() == place && who("Bob").distanceTo(who("Cal")) > 15);
        });
        then(map + " entered", after(20), () -> {
            MapSettings settings = SettingsLoader.all().get(Ids.id(map));
            BlockPos corner = new BlockPos(raid.cornerX, 0, raid.cornerZ);
            List<Vec3> bad = settings.spawns().stream().map(MapSettings.Spawn::pos).filter(pos -> {
                BlockPos feet = BlockPos.containing(pos).offset(corner);
                return !free(feet) || !free(feet.above()) || free(feet.below());
            }).toList();
            check(map + " has room at all its " + settings.spawns().size() + " starts " + bad, bad.isEmpty() && settings.spawns().size() >= settings.squads());
            check(map + " has names", Language.getInstance().has("raid_map.ot." + map) && settings.extracts().stream().allMatch(way -> Language.getInstance().has("raid_map.ot." + map + ".way." + way.id())));
            LootSpots loot = LootSpots.all().get(Ids.id(map));
            check(map + " has places for loot", loot != null && loot.containers().size() > 40 && loot.loose().size() > 40
                && loot.containers().stream().map(LootSpots.Container::kind).distinct().count() > 9);
            Map<String, Integer> filled = new HashMap<>();
            raid.loot.containers().forEach(spot -> filled.merge(spot.area(), 1, Integer::sum));
            Map<String, Integer> lying = new HashMap<>();
            raid.loot.loose().forEach(spot -> lying.merge(spot.area(), 1, Integer::sum));
            double more = OtConfig.lootAmount.get() * (RaidClock.night(raid.started) ? Night.of(Ids.id(map)).loot() * OtConfig.nightLoot.get() : 1);
            check(map + " fills " + raid.loot.containers().size() + " of " + loot.containers().size() + " containers and " + raid.loot.loose().size() + " of " + loot.loose().size()
                + " loose spots, no area over or under its limits", loot.areas().entrySet().stream().allMatch(area -> within(area.getValue().containers(), filled.getOrDefault(area.getKey(), 0), more)
                && within(area.getValue().loose(), lying.getOrDefault(area.getKey(), 0), more)) && raid.loot.containers().size() < loot.containers().size()
                && loot.containers().stream().allMatch(spot -> loot.areas().containsKey(spot.area()) || spot.area().startsWith("locked_"))
                && loot.loose().stream().allMatch(spot -> loot.areas().containsKey(spot.area()) || spot.area().startsWith("locked_")));
            check(map + " fills other spots in another raid", !loot.pick(new Random(1)).containers().equals(loot.pick(new Random(2)).containers()));
            LootSpots.Container far = raid.loot.containers().getLast();
            place.getChunk(far.pos().offset(corner));
            raid.placeLoot();
            List<BlockPos> drawn = raid.loot.containers().stream().map(spot -> spot.pos().offset(corner)).toList();
            check(map + " hands over " + handed.size() + " containers in loaded chunks, each once", handed.contains(far.pos().offset(corner)) && drawn.containsAll(handed)
                && handed.stream().distinct().count() == handed.size() && handed.size() + raid.waiting.values().stream().mapToInt(spots -> spots.containers().size()).sum() == drawn.size());
            List<LootSpots.Container> shut = loot.containers().stream().filter(spot -> free(spot.pos().offset(corner)) == spot.block()).limit(5).toList();
            check(map + " has its containers where there is furniture or room " + shut, shut.isEmpty());
            List<Vec3> buried = loot.loose().stream().map(LootSpots.Loose::pos).filter(pos -> {
                BlockPos at = BlockPos.containing(pos.x, pos.y + 0.01, pos.z).offset(corner);
                return !free(pos.y == Math.floor(pos.y) ? at : at.above());
            }).limit(5).toList();
            check(map + " has room for loose loot " + buried, buried.isEmpty());
            check(map + " goes on outside", !place.getChunk(corner.offset(-20, 0, 100)).getSection(3).hasOnlyAir());
            for (MapSettings.Extract way : settings.extracts()) {
                way.lever().ifPresent(at -> {
                    BlockPos lever = at.offset(corner);
                    boolean there = place.getBlockState(lever).is(Blocks.LEVER);
                    if (there) {
                        place.setBlockAndUpdate(lever, place.getBlockState(lever).setValue(LeverBlock.POWERED, true));
                        // whoever pulls a lever stands by it, so it is there when the raid looks: here nobody is
                        place.getChunkSource().addTicketWithRadius(TicketType.ENDER_PEARL, ChunkPos.containing(lever), 1);
                    }
                    check(map + " has a switch for " + way.id() + " that stays on its wall", there && place.getBlockState(lever).is(Blocks.LEVER));
                });
            }
            List<MapSettings.Extract> sure = settings.extracts().stream().filter(way -> way.chance() >= 1 && way.price().isEmpty()).sorted(Comparator.comparing(way -> way.lever().isEmpty())).toList();
            if (map.equals("factory")) {
                wrecks(who("Bob").blockPosition().atY(150));
            }
            leave("Bob", sure.get(0), corner);
            leave("Cal", sure.get(1), corner);
            // this is about the ways out, not about who shoots at somebody standing in one
            who("Bob").getAbilities().invulnerable = true;
            who("Cal").getAbilities().invulnerable = true;
        });
        then(map + " left", after(225), () -> check(map + " lets both out, one of them with the power on; Bob " + home("Bob") + " " + who("Bob").getHealth() + ", Cal " + home("Cal") + " " + who("Cal").getHealth(), home("Bob") && home("Cal")));
    }

    /** Every wreck stands whole, whichever way it faces, and goes as a whole when any part of it is broken. */
    private static void wrecks(BlockPos pos) {
        for (Block block : BuiltInRegistries.BLOCK) {
            if (!(block instanceof VehicleBlock)) {
                continue;
            }
            boolean good = true;
            int parts = 0;
            for (Direction facing : Direction.Plane.HORIZONTAL) {
                BlockState first = block.defaultBlockState().setValue(VehicleBlock.FACING, facing);
                place.setBlockAndUpdate(pos, first);
                block.setPlacedBy(place, pos, first, null, ItemStack.EMPTY);
                List<BlockPos> all = around(pos);
                parts = all.size();
                BlockPos last = all.getLast();
                block.playerWillDestroy(place, last, place.getBlockState(last), who("Bob"));
                place.removeBlock(last, false);
                good &= parts > 1 && around(pos).isEmpty();
            }
            check("a " + BuiltInRegistries.BLOCK.getKey(block).getPath() + " of " + parts + " blocks comes and goes as one", good);
        }
    }

    private static List<BlockPos> around(BlockPos pos) {
        return BlockPos.betweenClosedStream(pos.offset(-8, 0, -8), pos.offset(8, 3, 8)).filter(at -> !place.getBlockState(at).isAir()).map(BlockPos::immutable).toList();
    }

    /** Puts somebody on the ground in the middle of a way out. */
    private static void leave(String name, MapSettings.Extract way, BlockPos corner) {
        BlockPos at = BlockPos.containing(way.middle()).offset(corner);
        while (!free(at) && at.getY() < way.to().getY()) {
            at = at.above();
        }
        who(name).teleportTo(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
    }

    /** What the loot mod was given in this raid. */
    private static final List<BlockPos> handed = new ArrayList<>();

    static {
        RaidLoot.onPlace((level, id, map, containers, loose) -> containers.forEach(spot -> handed.add(spot.pos())));
    }

    private static ItemStack of(String item) {
        return BuiltInRegistries.ITEM.getValue(Identifier.parse(item)).getDefaultInstance();
    }

    private static boolean within(LootSpots.Range range, int n, double more) {
        return n >= Math.round(range.least() * more) && n <= Math.round(range.most() * more);
    }

    private static boolean free(BlockPos pos) {
        return place.getBlockState(pos).getCollisionShape(place, pos).isEmpty();
    }

    /** Lets a few ticks pass. */
    private static BooleanSupplier after(int ticks) {
        int[] count = {0};
        return () -> ++count[0] > ticks;
    }

    private static void hurt(Entity entity) {
        if (entity instanceof ServerPlayer player) {
            // what a client says once it has arrived; until then nothing hurts a player
            player.hasChangedDimension();
            player.connection.markClientLoaded();
        }
        ((LivingEntity) entity).hurtServer(gray, gray.damageSources().genericKill(), 1000);
    }

    /** For the client tour: somebody's body with a few things on it. */
    public static void body(ServerPlayer near) {
        List<ItemStackWithSlot> gear = List.of(new ItemStackWithSlot(0, new ItemStack(Items.IRON_SWORD)), new ItemStackWithSlot(1, new ItemStack(Items.BREAD, 7)),
            new ItemStackWithSlot(38, new ItemStack(Items.IRON_CHESTPLATE)), new ItemStackWithSlot(39, new ItemStack(Items.IRON_HELMET)));
        Mannequin body = Bodies.leave(near.level(), near, new GameProfile(UUID.randomUUID(), "Bob"), 20, false, gear);
        body.snapTo(near.getX(), near.getY(), near.getZ() - 2.5, 90, 0);
    }

    public static void plan(MinecraftServer s) {
        server = s;
        gray = RaidHost.level(server, Ids.id("gray"));
        check("the map's settings are read", SettingsLoader.all().containsKey(Ids.id("gray")));
        for (BlockPos pos : BlockPos.betweenClosed(-3, 100, -3, 3, 100, 3)) {
            server.overworld().setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
        }
        server.overworld().setBlockAndUpdate(TERMINAL, OtContent.TERMINAL.defaultBlockState());
        for (String name : List.of("Ann", "Bob", "Cal")) {
            ServerPlayer player = join(name);
            player.setGameMode(GameType.SURVIVAL);
            player.teleportTo(HOME.x, HOME.y, HOME.z);
        }
        who("Ann").getInventory().setItem(0, new ItemStack(Items.DIAMOND, 3));
        who("Ann").setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
        who("Bob").getInventory().setItem(5, new ItemStack(Items.EMERALD, 5));
        who("Cal").getInventory().setItem(0, new ItemStack(Items.STICK, 3));
        then("players settled", after(3), () -> {
            act("Ann", TerminalAction.Kind.PICK, "ot:gray", "");
            act("Ann", TerminalAction.Kind.READY, "", "");
            for (String name : List.of("Ann", "Bob", "Cal")) {
                Terminals.open(who(name), TERMINAL);
            }
            act("Ann", TerminalAction.Kind.PICK, "ot:nowhere", "");
            act("Ann", TerminalAction.Kind.PICK, "ot:gray", "");
            act("Ann", TerminalAction.Kind.INVITE, "", "Bob");
            act("Bob", TerminalAction.Kind.ACCEPT, "", "Ann");
            act("Cal", TerminalAction.Kind.PICK, "ot:gray", "");
            for (String name : List.of("Ann", "Bob", "Cal")) {
                act(name, TerminalAction.Kind.READY, "", "");
            }
            check("nobody is in a raid before the countdown", !RaidHost.inRaid(IDS.get("Ann")));
        });
        then("the terminal launches the raid", () -> RaidHost.inRaid(IDS.get("Ann")) && List.of("Ann", "Bob", "Cal").stream().allMatch(name -> who(name).level() == gray), () -> {
            raid = RaidHost.raidOf(IDS.get("Ann"));
            readyAll(raid);
            check("both squads are in one raid", RaidHost.raidOf(IDS.get("Bob")) == raid && RaidHost.raidOf(IDS.get("Cal")) == raid);
            check("they are on the map, in adventure mode", List.of("Ann", "Bob", "Cal").stream().allMatch(name -> who(name).level() == gray && who(name).gameMode() == GameType.ADVENTURE));
            check("squads start apart, a squad together", who("Ann").distanceTo(who("Bob")) < 2 && who("Ann").distanceTo(who("Cal")) > 20);
            check("gear is in the vault", Vault.of(server).get(IDS.get("Ann")).gear().size() == 2);
            check("friendly fire is off, PvP is on", !RaidHost.mayHurt(who("Ann"), who("Bob")) && RaidHost.mayHurt(who("Ann"), who("Cal")));
            put("Bob", 2, 2);
            put("Ann", 12, 2);
            who("Cal").teleportTo(raid.cornerX - 30, 1, raid.cornerZ + 10);
        });
        then("extracted", after(15), () -> {
            check("not out before the time is up", RaidHost.inRaid(IDS.get("Bob")));
            check("nobody leaves the map's edge", who("Cal").getX() >= raid.cornerX);
        });
        then("extracted", after(15), () -> {
            check("the gate takes Bob home with his gear", home("Bob") && has(who("Bob"), Items.EMERALD) == 5);
            check("a way out that is not there takes nobody", RaidHost.inRaid(IDS.get("Ann")));
            check("Bob's client is told it is over", TOLD.get("Bob").ticksLeft() < 0);
            check("Ann's client knows the ways out", told("Ann", "gate") == RaidPayload.State.OPEN && told("Ann", "flare") == RaidPayload.State.UNKNOWN
                && told("Ann", "elevator") == RaidPayload.State.NO_POWER && told("Ann", "cellar") == RaidPayload.State.NEEDS_KEY && told("Ann", "van") == RaidPayload.State.NEEDS_PRICE);
            put("Ann", 22, 2);
        });
        then("no power", after(30), () -> {
            check("no power, no elevator", RaidHost.inRaid(IDS.get("Ann")));
            put("Ann", 32, 2);
        });
        then("no key", after(30), () -> {
            check("no key, no cellar", RaidHost.inRaid(IDS.get("Ann")));
            put("Ann", 30, 30);
            server.getPlayerList().remove(who("Ann"));
        });
        then("disconnected", after(5), () -> {
            check("Ann's body stands in for her", bodies().size() == 1 && Bodies.of(bodies().getFirst()).alive() && RaidHost.inRaid(IDS.get("Ann")));
            check("it wears her helmet", bodies().getFirst().getItemBySlot(EquipmentSlot.HEAD).is(Items.IRON_HELMET));
            bodies().getFirst().setHealth(7);
            join("Ann");
        });
        then("rejoined", after(5), () -> {
            check("Ann is back where she was", bodies().isEmpty() && who("Ann").level() == gray && Math.abs(who("Ann").getX() - raid.cornerX - 30) < 2);
            check("with the health her body had", who("Ann").getHealth() == 7);
            who("Ann").getInventory().clearContent();
            Vault.equip(who("Ann"), Vault.of(server).get(IDS.get("Ann")).gear());
            server.getPlayerList().remove(who("Ann"));
        });
        then("disconnected again", after(5), () -> {
            hurt(bodies().getFirst());
            check("a stand-in can be killed and leaves a body", bodies().size() == 1 && !Bodies.of(bodies().getFirst()).alive() && !RaidHost.inRaid(IDS.get("Ann")));
            var contents = Bodies.contents(bodies().getFirst());
            check("the body holds all her gear", contents.countItem(Items.DIAMOND) == 3 && contents.countItem(Items.IRON_HELMET) == 1);
            who("Cal").getInventory().add(contents.removeItem(0, 3));
            check("taking from a body is remembered", Bodies.of(bodies().getFirst()).gear().size() == 1);
            join("Ann");
        });
        then("Ann joins after her death", after(5), () -> {
            check("Ann is home with nothing", home("Ann") && who("Ann").getInventory().isEmpty());
            put("Cal", 42, 2);
            check("the van is not paid with the wrong thing", !RaidHost.used(who("Cal"), new ItemStack(Items.DIRT)));
            check("the van takes its price", RaidHost.used(who("Cal"), who("Cal").getInventory().getItem(0)) && has(who("Cal"), Items.STICK) == 1);
        });
        then("van waiting", after(25), () -> check("the van waits", RaidHost.inRaid(IDS.get("Cal")) && told("Cal", "van") == RaidPayload.State.WAITING && TOLD.get("Cal").leaving().equals("van")));
        then("van gone", after(25), () -> {
            check("the van takes Cal home with what was found", home("Cal") && has(who("Cal"), Items.DIAMOND) == 3 && has(who("Cal"), Items.STICK) == 1);
            check("the raid is over and its plot is being cleared", RaidHost.running(Ids.id("gray")) == 0 && RaidPlots.of(gray).book().plotOf(raid.id).isEmpty());
            who("Bob").getInventory().add(new ItemStack(Items.TRIPWIRE_HOOK));
            raid = begin("Bob", "Cal");
            gray.setBlockAndUpdate(new BlockPos(raid.cornerX + 24, 1, raid.cornerZ + 40), Blocks.LEVER.defaultBlockState().setValue(LeverBlock.POWERED, true));
            put("Bob", 32, 2);
            put("Cal", 22, 2);
        });
        then("key and lever", after(50), () -> {
            check("the key opens the cellar and is kept", home("Bob") && has(who("Bob"), Items.TRIPWIRE_HOOK) == 1);
            check("the lever starts the elevator", home("Cal"));
        });
        then("loot without a loot mod", after(1), () -> {
            raid = begin("Bob");
            BlockPos corner = new BlockPos(raid.cornerX, 0, raid.cornerZ);
            BlockPos barrel = corner.offset(8, 1, 20);
            Vec3 floor = new Vec3(corner.getX() + 8.5, 1, corner.getZ() + 24.5);
            SimpleLoot.place(gray, List.of(new LootSpots.Container("toolbox", "house", "a", barrel, Direction.SOUTH, false)), List.of(new LootSpots.Loose("house", "a", floor)));
            // SimpleLoot unpacks barrels immediately so every item can be marked found-in-raid.
            // Without oe/oi loaded, loot/general.json is skipped and safehouse/house.json rolls 0..3 items.
            boolean placed = gray.getBlockEntity(barrel) instanceof BarrelBlockEntity found
                    && (!found.isEmpty() || !com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oe") || !com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oi"));
            check("a free spot gets a barrel with something in it", placed);
        });
        // what has just been dropped into a chunk that has just been loaded is not to be found yet
        then("something lies there", after(20), () -> {
            Vec3 floor = new Vec3(raid.cornerX + 8.5, 1, raid.cornerZ + 24.5);
            if (com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oe") && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oi")) {
                check("something lies at a loose spot", !gray.getEntitiesOfClass(ItemEntity.class, new AABB(floor, floor).inflate(1)).isEmpty());
            }
            RaidHost.stopping(server);
        });
        for (String map : List.of("factory", "harbor", "dam", "old_town", "quarry", "metro")) {
            shipped(map);
        }
        then("back to the gray map", after(1), () -> {
            raid = begin("Bob", "Cal");
            raid.ticksLeft = 3;
        });
        then("out of time", after(8), () -> {
            check("out of time is missing in action", home("Bob") && home("Cal") && who("Bob").getInventory().isEmpty() && who("Cal").getInventory().isEmpty());
            who("Bob").getInventory().add(new ItemStack(Items.EMERALD, 5));
            who("Cal").getInventory().add(new ItemStack(Items.GOLD_INGOT, 4));
            if (Worn.there()) {
                Worn.set(who("Bob"), Worn.BACK, of("oa:day_pack"));
                Worn.set(who("Bob"), Worn.SECURE, of("oa:secure_pouch"));
                Worn.set(who("Cal"), Worn.RIG, of("oa:light_rig"));
            }
            if (Scrip.there()) {
                Item hundred = BuiltInRegistries.ITEM.getValue(Identifier.parse("oe:notes"));
                who("Cal").getInventory().setItem(8, new ItemStack(hundred, 4));
                check("scrip pays a way out and leaves the rest", Scrip.pay(who("Cal"), 300) && has(who("Cal"), hundred) == 1);
                check("too little scrip pays nothing", !Scrip.pay(who("Cal"), 300) && has(who("Cal"), hundred) == 1);
                who("Cal").getInventory().setItem(8, ItemStack.EMPTY);
            }
            raid = begin("Bob", "Cal");
            hurt(who("Bob"));
        });
        then("Bob lies dead", after(20), () -> {
            if (Worn.there()) {
                var body = Bodies.contents(bodies().getFirst());
                check("death leaves the backpack on the body and keeps the secure container", body.getItem(Vault.WORN + Worn.BACK).is(of("oa:day_pack").getItem())
                    && body.getItem(Vault.WORN + Worn.SECURE).isEmpty() && Worn.get(who("Bob")).get(Worn.BACK).isEmpty() && !Worn.get(who("Bob")).get(Worn.SECURE).isEmpty());
            }
            check("the dead leave their gear in the raid", bodies().size() == 1 && Bodies.contents(bodies().getFirst()).countItem(Items.EMERALD) == 5);
            who("Bob").connection.handleClientCommand(new ServerboundClientCommandPacket(ServerboundClientCommandPacket.Action.PERFORM_RESPAWN));
        });
        then("respawned", after(5), () -> {
            check("the dead wake up at home with nothing", home("Bob") && who("Bob").getInventory().isEmpty());
            // the server goes down without a word: raids are only in memory
            who("Cal").getInventory().clearContent();
            who("Cal").getInventory().add(new ItemStack(Items.NETHERITE_INGOT, 9));
            Worn.set(who("Cal"), Worn.RIG, ItemStack.EMPTY);
            RaidHost.forget();
            RaidHost.joined(who("Cal"));
        });
        then("after a crash", after(5), () -> {
            check("after a crash the rig is back too", !Worn.there() || Worn.get(who("Cal")).get(Worn.RIG).is(of("oa:light_rig").getItem()));
            check("after a crash Cal has what they came with", home("Cal") && has(who("Cal"), Items.GOLD_INGOT) == 4 && has(who("Cal"), Items.NETHERITE_INGOT) == 0);
            raid = begin("Cal");
            RaidHost.stopping(server);
            check("a stopping server sends everybody home", home("Cal") && has(who("Cal"), Items.GOLD_INGOT) == 4);
        });
    }
}
