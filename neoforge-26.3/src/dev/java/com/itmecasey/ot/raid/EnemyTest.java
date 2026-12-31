package com.itmecasey.ot.raid;

import net.minecraft.world.item.Items;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.resources.Identifier;
import com.itmecasey.ot.enemy.Crow;
import static com.itmecasey.ot.neoforge.dev.SelfTest.check;
import static com.itmecasey.ot.neoforge.dev.SelfTest.then;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.enemy.Arms;
import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.ot.enemy.Stray;
import com.itmecasey.ot.enemy.Warden;
import com.itmecasey.ot.faction.Attitude;
import com.itmecasey.ot.faction.Faction;
import com.itmecasey.ot.faction.Factions;
import com.itmecasey.ot.faction.Group;
import com.mojang.authlib.GameProfile;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** The people on the maps: their gear, how they treat each faction, how they fight and run, and where a raid puts them. */
public final class EnemyTest {
    private static final int FAR = 3000;
    private static final Map<String, Stray> STRAYS = new HashMap<>();
    private static final Map<String, Float> LOST = new TreeMap<>();
    private static MinecraftServer server;
    private static ServerLevel level;
    private static int ground;
    private static Raid raid;
    private static int ticks;
    private static double start;
    private static boolean came;

    private EnemyTest() {
    }

    private static BooleanSupplier after(int wait) {
        int[] count = {0};
        return () -> ++count[0] > wait;
    }

    private static ServerPlayer who(String name) {
        return server.getPlayerList().getPlayerByName(name);
    }

    /** Fields 300 blocks apart, so that nobody of one sees anybody of another. */
    private static Vec3 at(int field, double x, double z) {
        return new Vec3(FAR + field * 300 + x, ground, FAR + z);
    }

    private static void put(String name, int field, double x, double z) {
        ServerPlayer player = who(name);
        Vec3 to = at(field, x, z);
        player.teleportTo(level, to.x, to.y, to.z, Set.of(), 180, 0, false);
        player.setGameMode(GameType.SURVIVAL);
        // nobody dies of one burst before their loss is counted
        player.getAttribute(Attributes.MAX_HEALTH).setBaseValue(500);
        player.setHealth(player.getMaxHealth());
        player.hasChangedDimension();
        player.connection.markClientLoaded();
    }

    /** Looks south, toward higher z. */
    private static Stray stray(String name, int field, double x, double z, float yaw) {
        Stray stray = OtContent.STRAY.create(level, EntitySpawnReason.EVENT);
        Vec3 to = at(field, x, z);
        stray.snapTo(to.x, to.y, to.z, yaw, 0);
        stray.setYHeadRot(yaw);
        stray.setYBodyRot(yaw);
        stray.finalizeSpawn(level, level.getCurrentDifficultyAt(stray.blockPosition()), EntitySpawnReason.EVENT, null);
        level.addFreshEntity(stray);
        STRAYS.put(name, stray);
        return stray;
    }

    private static boolean gone(String... names) {
        for (String name : names) {
            STRAYS.remove(name).discard();
        }
        return true;
    }

    /** Counts what somebody loses and keeps them alive. */
    private static void bleed(String name) {
        ServerPlayer player = who(name);
        if (player.getHealth() < player.getMaxHealth()) {
            LOST.merge(name, player.getMaxHealth() - player.getHealth(), Float::sum);
            player.setHealth(player.getMaxHealth());
        }
    }

    private static List<Mannequin> bodiesAt(Vec3 around) {
        return level.getEntitiesOfClass(Mannequin.class, AABB.ofSize(around, 16, 10, 16), one -> Bodies.of(one) != null);
    }

    private static List<ItemStack> onBodies(Vec3 around) {
        return bodiesAt(around).stream().flatMap(one -> Bodies.of(one).gear().stream()).map(ItemStackWithSlot::stack).toList();
    }

    private static void clearBodies(Vec3 around) {
        level.getEntitiesOfClass(Mannequin.class, AABB.ofSize(around, 60, 20, 60), one -> Bodies.of(one) != null).forEach(Entity::discard);
    }

    private static List<ItemStack> lying(Vec3 around) {
        return level.getEntitiesOfClass(ItemEntity.class, AABB.ofSize(around, 12, 8, 12)).stream().map(ItemEntity::getItem).toList();
    }

    /** For the client tour: into the factory, alone. */
    public static void begin(ServerPlayer player) {
        RaidHost.start(player.level().getServer(), new Ticket(UUID.randomUUID(), Ids.id("factory"), List.of(List.of(player.getUUID()))));
    }

    /** For the client tour: to a band of this group. */
    public static void meet(ServerPlayer player, EntityType<?> type) {
        Raid raid = RaidHost.raidOf(player.getUUID());
        RaidEnemies.Band band = raid.enemies.waiting.stream().filter(one -> BuiltInRegistries.ENTITY_TYPE.getKey(type).getPath().concat("s").equals(one.group().id())).findFirst().orElse(raid.enemies.waiting.getFirst());
        Vec3 at = raid.world(band.at());
        player.teleportTo(at.x, at.y + 1, at.z);
    }

    /** For the client tour: looks at the nearest of them from a few blocks away, wherever there is a free view. */
    public static void watch(ServerPlayer player) {
        Fighter fighter = player.level().getEntitiesOfClass(Fighter.class, player.getBoundingBox().inflate(64)).stream().min(Comparator.comparingDouble(player::distanceToSqr)).orElse(null);
        if (fighter == null) {
            System.out.println("OT-TOUR nobody here");
            return;
        }
        Vec3 eye = fighter.getEyePosition();
        for (int turn = 20; turn < 380; turn += 30) {
            Vec3 from = eye.add(Vec3.directionFromRotation(-12, fighter.getYRot() + turn).scale(3.6));
            if (player.level().clip(new ClipContext(eye, from, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, fighter)).getType() == HitResult.Type.MISS) {
                Vec3 look = eye.add(0, -.5, 0).subtract(from);
                float yaw = (float) Math.toDegrees(Math.atan2(-look.x, look.z));
                float pitch = (float) -Math.toDegrees(Math.atan2(look.y, look.horizontalDistance()));
                player.teleportTo(player.level(), from.x, from.y - player.getEyeHeight(), from.z, Set.of(), yaw, pitch, true);
                System.out.println("OT-TOUR watches one with " + fighter.getMainHandItem() + " at " + fighter.blockPosition().toShortString());
                return;
            }
        }
    }

    public static void plan(MinecraftServer s) {
        server = s;
        level = server.overworld();
        then("fields", after(1), () -> {
            server.setDifficulty(Difficulty.NORMAL, true);
            if (who("Ann") == null) {
                RaidTest.players(server);
            }
            for (int field = 0; field < 14; field++) {
                BlockPos middle = BlockPos.containing(at(field, 0, 0));
                for (int x = -3; x <= 3; x++) {
                    for (int z = -3; z <= 3; z++) {
                        level.setChunkForced((middle.getX() >> 4) + x, (middle.getZ() >> 4) + z, true);
                    }
                }
            }
            level.getChunk(FAR >> 4, FAR >> 4);
            ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING, FAR, FAR);
        });
        if ("measure".equals(System.getenv("OT_ENEMIES"))) {
            measure();
            return;
        }
        then("fields run", () -> IntStream.range(0, 14).allMatch(field -> level.isPositionEntityTicking(BlockPos.containing(at(field, 0, 0))) && level.isPositionEntityTicking(BlockPos.containing(at(field, 40, 40)))), () -> {
            gear();
            attitudes();
            fight();
        });
        then("first shots", () -> {
            bleed("Ann");
            return ++ticks > 700 || LOST.getOrDefault("Ann", 0F) > 0;
        }, () -> {
            Stray one = STRAYS.get("open");
            check("a Stray shoots or hits a Longstone player after " + ticks + " ticks", LOST.getOrDefault("Ann", 0F) > 0);
            check("the first hit does not come at once", ticks > 15);
            check("it points its weapon", one.isAggressive() && one.getTarget() == who("Ann"));
            check("it is wary of a Rubezh player, and holds fire", STRAYS.get("wary").getTarget() == null && !LOST.containsKey("Bob"));
            ticks = 0;
            LOST.clear();
        });
        then("a longer fight", () -> {
            bleed("Ann");
            bleed("Bob");
            bleed("Cal");
            came |= STRAYS.get("called").distanceTo(who("Cal")) < 36;
            return ++ticks > 600;
        }, () -> {
            System.out.println("SELFTEST INFO lost in 30 seconds: " + LOST);
            check("those who can be seen are hit", LOST.containsKey("Ann") && LOST.containsKey("Cal"));
            check("one who hunts calls the others", came);
            check("still wary, still holding fire", STRAYS.get("wary").getTarget() == null && !LOST.containsKey("Bob"));
            check("it faces who it warns", STRAYS.get("wary").isAggressive());
            put("Bob", 1, 0, 3);
            ticks = 0;
        });
        then("too close", () -> ++ticks > 200 || STRAYS.get("wary").getTarget() != null, () -> {
            check("coming close ends the patience after " + ticks + " ticks", STRAYS.get("wary").getTarget() == who("Bob") && ticks > 20);
            check("then it is hostile to Bob", STRAYS.get("wary").attitude(who("Bob")) == Attitude.HOSTILE);
            gone("wary", "open", "hunter", "called");
            put("Ann", 5, 40, 40);
            put("Cal", 5, 40, -40);
            put("Bob", 5, -40, 40);
            who("Bob").setGameMode(GameType.CREATIVE);
            who("Ann").setGameMode(GameType.CREATIVE);
            who("Cal").setGameMode(GameType.CREATIVE);
            fear();
        });
        then("running", () -> {
            start = Math.max(start, STRAYS.get("hurt").position().distanceTo(at(2, 0, 0)));
            return ++ticks > 100;
        }, () -> {
            check("a badly hurt Stray runs, " + Math.round(start) + " blocks", start > 7);
            if (Arms.there()) {
                check("a Stray runs from a grenade and lives", STRAYS.get("bombed").isAlive() && STRAYS.get("bombed").position().distanceTo(at(3, 0, 0)) > 6);
            }
            gone("hurt", "bombed");
            leftovers();
        });
        then("dropped", after(5), () -> {
            List<ItemStack> lies = onBodies(at(4, 0, 0));
            if (Arms.there() && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oe") && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oi")) {
                check("a dead Stray's body holds what it carried: " + lies, carried.stream().allMatch(item -> lies.stream().anyMatch(other -> ItemStack.isSameItemSameComponents(item, other))) && lies.size() <= carried.size());
                check("nothing lies on the ground, and no Stray is left", lying(at(4, 0, 0)).isEmpty() && level.getEntitiesOfClass(Stray.class, AABB.ofSize(at(4, 0, 0), 20, 10, 20)).isEmpty());
            }
            clearBodies(at(4, 0, 0));
        });
        then("Wardens and Crows", after(1), () -> {
            wardens();
            crows();
        });
        then("walked and fought", () -> {
            ticks++;
            follow();
            Warden first = squad.stream().min(Comparator.comparing(Entity::getUUID)).orElseThrow();
            for (BlockPos corner : first.route()) {
                if (first.position().distanceTo(Vec3.atBottomCenterOf(corner)) < 3) {
                    corners.add(corner);
                }
            }
            hurt |= duel.stream().anyMatch(one -> one.getHealth() < one.getMaxHealth());
            return ticks > 1100;
        }, () -> {
            Warden first = squad.stream().min(Comparator.comparing(Entity::getUUID)).orElseThrow();
            check("a squad walks its round, " + corners.size() + " corners", corners.size() >= 3);
            check("and stays together: " + squad.stream().map(one -> Math.round(one.distanceTo(first))).toList(), squad.stream().allMatch(one -> one.distanceTo(first) < 14));
            Vec3 post = Vec3.atBottomCenterOf(guard.getHomePosition());
            check("a guard goes back to the post (dist=" + Math.round(guard.position().distanceTo(post) * 100) / 100.0 + " alive=" + guard.isAlive() + " target=" + guard.getTarget() + ")", guard.position().distanceTo(post) < 2);
            check("Wardens and Strays fight: " + duel.stream().map(one -> one.group().id() + " " + one.getHealth()).toList(), hurt);
            squad.forEach(Entity::discard);
            duel.forEach(Entity::discard);
            guard.discard();
            crowsDone();
        });
        then("a Crow's things", after(5), EnemyTest::crowsThings);
        for (String map : List.of("factory", "harbor", "dam", "old_town", "quarry", "metro")) {
            raids(map);
        }
        then("done with enemies", after(1), () -> server.setDifficulty(Difficulty.EASY, true));
    }

    private static final List<Warden> squad = new ArrayList<>();
    private static final List<Fighter> duel = new ArrayList<>();
    private static final Set<BlockPos> corners = new HashSet<>();
    private static Warden guard;
    private static boolean hurt;

    private static <T extends Fighter> T fighter(EntityType<T> type, Vec3 to, float yaw) {
        T fighter = type.create(level, EntitySpawnReason.EVENT);
        fighter.snapTo(to.x, to.y, to.z, yaw, 0);
        fighter.setYHeadRot(yaw);
        fighter.setYBodyRot(yaw);
        fighter.finalizeSpawn(level, level.getCurrentDifficultyAt(fighter.blockPosition()), EntitySpawnReason.EVENT, null);
        fighter.setHomeTo(BlockPos.containing(to), 34);
        return fighter;
    }

    private static void wardens() {
        Map<String, Integer> held = new TreeMap<>();
        Map<String, Integer> worn = new TreeMap<>();
        boolean dressed = true;
        boolean loaded = true;
        for (int i = 0; i < 60; i++) {
            Warden one = fighter(OtContent.WARDEN, at(5, 0, 0), 0);
            one.join(UUID.randomUUID(), List.of(BlockPos.ZERO, new BlockPos(3, 4, 5)));
            held.merge(BuiltInRegistries.ITEM.getKey(one.getMainHandItem().getItem()).toString(), 1, Integer::sum);
            for (EquipmentSlot slot : List.of(EquipmentSlot.HEAD, EquipmentSlot.CHEST)) {
                worn.merge(BuiltInRegistries.ITEM.getKey(one.getItemBySlot(slot).getItem()).toString(), 1, Integer::sum);
                dressed &= one.getItemBySlot(slot).isEmpty() != Arms.there();
            }
            dressed &= Arms.isGun(one.getMainHandItem()) == Arms.there() && !one.getMainHandItem().isEmpty();
            TagValueOutput out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            one.saveWithoutId(out);
            Warden again = OtContent.WARDEN.create(level, EntitySpawnReason.LOAD);
            again.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), out.buildResult()));
            loaded &= one.squad().equals(again.squad()) && one.route().equals(again.route()) && ItemStack.matches(one.getItemBySlot(EquipmentSlot.HEAD), again.getItemBySlot(EquipmentSlot.HEAD));
        }
        if (Arms.there() && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oe") && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oi")) {
            check("Wardens are armed and armored: " + held + " " + worn, dressed);
        }
        check("a Warden is saved with squad, round and helmet", loaded);
        for (String name : List.of("Ann", "Bob", "Cal")) {
            who(name).setGameMode(GameType.SURVIVAL);
        }
        Warden judge = fighter(OtContent.WARDEN, at(5, 0, 0), 0);
        check("Wardens are wary of Longstone, hunt Rubezh and shoot Kuroshio", judge.attitude(who("Ann")) == Attitude.WARY && judge.attitude(who("Bob")) == Attitude.HUNTED && judge.attitude(who("Cal")) == Attitude.HOSTILE);
        for (String name : List.of("Ann", "Bob", "Cal")) {
            who(name).setGameMode(GameType.CREATIVE);
        }
        UUID id = UUID.randomUUID();
        List<BlockPos> round = Stream.of(at(6, 12, 12), at(6, -12, 12), at(6, -12, -12), at(6, 12, -12)).map(BlockPos::containing).toList();
        for (int i = 0; i < 4; i++) {
            Warden one = fighter(OtContent.WARDEN, at(6, i * 1.5, 0), 0);
            one.join(id, round);
            level.addFreshEntity(one);
            squad.add(one);
        }
        guard = fighter(OtContent.WARDEN, at(7, 0, 0), 0);
        guard.join(UUID.randomUUID(), List.of());
        level.addFreshEntity(guard);
        guard.teleportTo(guard.getX() + 9, guard.getY(), guard.getZ() + 5);
        for (int i = 0; i < 2; i++) {
            duel.add(fighter(OtContent.WARDEN, at(8, i * 4, 0), 0));
            duel.add(fighter(OtContent.STRAY, at(8, i * 4, 22), 180));
        }
        duel.forEach(level::addFreshEntity);
        ticks = 0;
    }

    private static final List<Crow> crows = new ArrayList<>();
    private static List<ItemStack> prey = List.of();
    private static Mannequin body;
    private static Crow thrower;
    private static Crow thief;
    private static boolean flown;
    private static double around;

    private static void crows() {
        Map<String, Integer> held = new TreeMap<>();
        boolean dressed = true;
        boolean loaded = true;
        int grenades = 0;
        for (int i = 0; i < 60; i++) {
            Crow one = fighter(OtContent.CROW, at(5, 0, 0), 0);
            one.join(UUID.randomUUID(), List.of(new BlockPos(3, 4, 5)));
            held.merge(BuiltInRegistries.ITEM.getKey(one.getMainHandItem().getItem()).toString(), 1, Integer::sum);
            dressed &= Arms.isGun(one.getMainHandItem()) == Arms.there() && one.getItemBySlot(EquipmentSlot.CHEST).isEmpty() != Arms.there();
            List<ItemStack> worn = Arms.worn(one).stream().filter(item -> !item.isEmpty()).toList();
            dressed &= worn.size() == (Arms.there() ? 2 : 0);
            grenades += one.getInventory().countItem(BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath("oa", "grenade_frag")));
            TagValueOutput out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            one.saveWithoutId(out);
            Crow again = OtContent.CROW.create(level, EntitySpawnReason.LOAD);
            again.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), out.buildResult()));
            loaded &= again.route().equals(one.route()) && ItemStack.listMatches(Arms.worn(one), Arms.worn(again)) && ItemStack.matches(one.getItemBySlot(EquipmentSlot.CHEST), again.getItemBySlot(EquipmentSlot.CHEST));
        }
        check("Crows have guns, plates, a shemagh and a pack, and " + grenades + " grenades: " + held, dressed && (grenades > 40 || !Arms.there()));
        check("a Crow is saved with its things", loaded);
        for (String name : List.of("Ann", "Bob", "Cal")) {
            who(name).setGameMode(GameType.SURVIVAL);
        }
        Crow judge = fighter(OtContent.CROW, at(5, 0, 0), 0);
        check("Crows hunt Longstone, shoot Rubezh and are wary of Kuroshio", judge.attitude(who("Ann")) == Attitude.HUNTED && judge.attitude(who("Bob")) == Attitude.HOSTILE && judge.attitude(who("Cal")) == Attitude.WARY);
        who("Cal").setGameMode(GameType.CREATIVE);
        // Bob behind a wall
        put("Bob", 10, 0, 18);
        for (BlockPos pos : BlockPos.betweenClosed(BlockPos.containing(at(10, -6, 14)), BlockPos.containing(at(10, 6, 14)).above(2))) {
            level.setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
        }
        thrower = fighter(OtContent.CROW, at(10, 0, 0), 0);
        if (Arms.there()) {
            thrower.getInventory().addItem(new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath("oa", "grenade_frag"))));
        }
        level.addFreshEntity(thrower);
        thrower.provoke(who("Bob"));
        // Ann in the open with two of them
        put("Ann", 11, 0, 24);
        UUID id = UUID.randomUUID();
        for (int i = 0; i < 3; i++) {
            Crow one = fighter(OtContent.CROW, at(11, i * 3 - 3, 0), 0);
            one.join(id, List.of());
            level.addFreshEntity(one);
            crows.add(one);
        }
        // a dead Stray and a dead player near one who has nothing to do
        Stray dead = fighter(OtContent.STRAY, at(12, 8, 6), 0);
        level.addFreshEntity(dead);
        List<ItemStack> things = new ArrayList<>(all(dead));
        dead.hurtServer(level, level.damageSources().genericKill(), 1000);
        ItemStack marked = new ItemStack(Items.NETHERITE_SCRAP, 3);
        things.add(marked);
        prey = things;
        dead.snapTo(at(12, -7, 5));
        body = Bodies.leave(level, dead, new GameProfile(UUID.randomUUID(), "Dan"), 20, false, List.of(new ItemStackWithSlot(4, marked.copy())));
        level.addFreshEntity(new ItemEntity(level, at(12, 3, 3).x, ground + .5, at(12, 3, 3).z, new ItemStack(Items.STICK)));
        thief = fighter(OtContent.CROW, at(12, 0, 0), 0);
        thief.join(UUID.randomUUID(), List.of());
        level.addFreshEntity(thief);
        LOST.clear();
    }

    private static void follow() {
        bleed("Ann");
        bleed("Bob");
        flown |= !level.getEntities(thrower, thrower.getBoundingBox().inflate(30), one -> BuiltInRegistries.ENTITY_TYPE.getKey(one.getType()).equals(Identifier.fromNamespaceAndPath("oa", "grenade"))).isEmpty();
        // how far apart two of them are, seen from Ann
        for (Crow one : crows) {
            for (Crow two : crows) {
                Vec3 a = one.position().subtract(who("Ann").position()).multiply(1, 0, 1).normalize();
                Vec3 b = two.position().subtract(who("Ann").position()).multiply(1, 0, 1).normalize();
                around = Math.max(around, Math.toDegrees(Math.acos(Math.clamp(a.dot(b), -1, 1))));
            }
        }
    }

    private static void crowsDone() {
        System.out.println("SELFTEST INFO lost to Crows: " + LOST);
        if (Arms.there()) {
            check("a Crow throws a grenade over the wall and hits Bob", flown && LOST.getOrDefault("Bob", 0F) > 0);
            check("Crows get around the side, " + Math.round(around) + " degrees apart", around > 60);
        }
        SimpleContainer has = thief.getInventory();
        List<ItemStack> missing = prey.stream().filter(item -> has.getItems().stream().noneMatch(other -> ItemStack.isSameItemSameComponents(item, other))).toList();
        check("a Crow took everything from the dead, missing " + missing, missing.isEmpty());
        check("the body is empty", Bodies.contents(body).isEmpty());
        check("it left what nobody died with", has.countItem(Items.STICK) == 0);
        body.discard();
        thrower.discard();
        crows.forEach(Entity::discard);
        who("Ann").setGameMode(GameType.CREATIVE);
        who("Bob").setGameMode(GameType.CREATIVE);
        level.getEntitiesOfClass(ItemEntity.class, AABB.ofSize(at(12, 0, 0), 60, 20, 60)).forEach(Entity::discard);
        clearBodies(at(12, 0, 0));
        List<ItemStack> things = new ArrayList<>(prey);
        Arms.worn(thief).stream().filter(item -> !item.isEmpty()).map(ItemStack::copy).forEach(things::add);
        prey = things;
        thief.hurtServer(level, level.damageSources().genericKill(), 1000);
    }

    private static void crowsThings() {
        List<ItemStack> lies = onBodies(thief.position());
        List<ItemStack> missing = prey.stream().filter(item -> lies.stream().noneMatch(other -> ItemStack.isSameItemSameComponents(item, other))).toList();
        if (Arms.there() && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oe") && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oi")) {
            check("a dead Crow's body holds all of it, with pack and shemagh, missing " + missing, missing.isEmpty());
        }
        clearBodies(at(12, 0, 0));
    }

    private static List<ItemStack> carried = new ArrayList<>();

    private static List<ItemStack> all(Fighter stray) {
        List<ItemStack> all = new ArrayList<>(List.of(stray.getMainHandItem().copy()));
        stray.getInventory().getItems().stream().filter(item -> !item.isEmpty()).map(ItemStack::copy).forEach(all::add);
        return all;
    }

    private static void gear() {
        Map<String, Integer> held = new TreeMap<>();
        Map<Integer, Integer> looks = new TreeMap<>();
        boolean armed = true;
        boolean loaded = true;
        for (int i = 0; i < 80; i++) {
            Stray stray = OtContent.STRAY.create(level, EntitySpawnReason.EVENT);
            stray.snapTo(at(5, 0, 0));
            stray.finalizeSpawn(level, level.getCurrentDifficultyAt(stray.blockPosition()), EntitySpawnReason.EVENT, null);
            held.merge(BuiltInRegistries.ITEM.getKey(stray.getMainHandItem().getItem()).toString(), 1, Integer::sum);
            looks.merge(stray.look(), 1, Integer::sum);
            armed &= !stray.getMainHandItem().isEmpty() && Arms.isGun(stray.getMainHandItem()) == Arms.there();
            TagValueOutput out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            stray.saveWithoutId(out);
            Stray again = OtContent.STRAY.create(level, EntitySpawnReason.LOAD);
            again.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), out.buildResult()));
            loaded &= again.look() == stray.look() && ItemStack.listMatches(all(again), all(stray));
        }
        if (Arms.there() && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oe") && com.itmecasey.barelycore.api.compat.BarelyCoreMods.isLoaded("oi")) {
            check("Strays are armed: " + held, armed && held.size() > 3);
        }
        check("Strays have all " + Stray.LOOKS + " looks " + looks, looks.size() == Stray.LOOKS);
        check("a Stray is saved with its look and gear", loaded);
    }

    private static void attitudes() {
        Factions factions = Factions.get(server);
        Stray stray = stray("judge", 5, 0, 0, 0);
        put("Ann", 0, 0, 0);
        put("Bob", 1, 0, 0);
        put("Cal", 2, 0, 0);
        check("somebody of no faction is shot at", stray.attitude(who("Ann")) == Attitude.HOSTILE);
        factions.set(who("Ann").getUUID(), Faction.LONGSTONE);
        factions.set(who("Bob").getUUID(), Faction.RUBEZH);
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(), "ot faction Cal kuroshio");
        check("the command sets a faction", factions.of(who("Cal").getUUID()) == Faction.KUROSHIO);
        check("Strays shoot Longstone, are wary of Rubezh and hunt Kuroshio", stray.attitude(who("Ann")) == Attitude.HOSTILE && stray.attitude(who("Bob")) == Attitude.WARY && stray.attitude(who("Cal")) == Attitude.HUNTED);
        who("Ann").setGameMode(GameType.CREATIVE);
        check("nobody in creative mode matters", stray.attitude(who("Ann")) == null);
        Stray friend = stray("friend", 5, 2, 0, 0);
        check("Strays stick together", stray.attitude(friend) == null);
        gone("judge", "friend");
    }

    private static void fight() {
        // Ann in the open, and somebody else behind a wall; Bob in front of a wary one; Cal hunted by one who can see and one who looks away
        put("Ann", 0, 0, 20);
        stray("open", 0, 0, 0, 0);
        for (BlockPos pos : BlockPos.betweenClosed(BlockPos.containing(at(0, -12, 30)), BlockPos.containing(at(0, 12, 30)).above(6))) {
            level.setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
        }
        Stray walled = stray("walled", 0, 0, 34, 180);
        check("a wall hides a player", !walled.notices(who("Ann")) && STRAYS.get("open").notices(who("Ann")));
        walled.snapTo(walled.getX(), walled.getY(), walled.getZ() - 8, 0, 0);
        walled.setYHeadRot(0);
        check("nobody sees behind their back", !walled.notices(who("Ann")));
        gone("walled");
        put("Bob", 1, 0, 11);
        stray("wary", 1, 0, 0, 0);
        put("Cal", 2, 0, 20);
        stray("hunter", 2, 0, 0, 0);
        stray("called", 2, 0, -24, 180);
        ticks = 0;
    }

    private static void fear() {
        Stray hurt = stray("hurt", 2, 0, 0, 0);
        hurt.hurtServer(level, level.damageSources().generic(), 14);
        Stray bombed = stray("bombed", 3, 0, 0, 0);
        Vec3 to = at(3, 0, 3);
        if (Arms.there()) {
            server.getCommands().performPrefixedCommand(server.createCommandSourceStack(), "summon oa:grenade " + to.x + " " + (to.y + .2) + " " + to.z + " {Item:{id:\"oa:grenade_frag\"}}");
        }
        ticks = 0;
        start = 0;
    }

    private static void leftovers() {
        Stray victim = stray("victim", 4, 0, 0, 0);
        carried = all(victim);
        victim.hurtServer(level, level.damageSources().generic(), 1000);
        STRAYS.remove("victim");
    }

    /** Every place a map can put somebody has room, and a player who comes near finds them there. */
    private static void raids(String map) {
        then(map + " opens with enemies", after(5), () -> {
            who("Bob").setGameMode(GameType.SURVIVAL);
            who("Cal").setGameMode(GameType.SURVIVAL);
            UUID id = UUID.randomUUID();
            RaidHost.start(server, new Ticket(id, Ids.id(map), List.of(List.of(who("Bob").getUUID()), List.of(who("Cal").getUUID()))));
            raid = RaidTest.now(RaidHost.raidOf(who("Bob").getUUID()));
            Map<String, RaidEnemies.Strength> strengths = RaidEnemies.Loader.all.get(Ids.id(map));
            for (Group group : List.of(Group.STRAYS, Group.WARDENS, Group.CROWS)) {
                RaidEnemies.Strength strength = strengths.get(group.id());
                int least = 999;
                int most = 0;
                int squads = 0;
                boolean apart = true;
                for (int i = 0; i < 40; i++) {
                    RaidEnemies drawn = new RaidEnemies(raid);
                    int count = drawn.left(group);
                    least = Math.min(least, count);
                    most = Math.max(most, count);
                    List<RaidEnemies.Band> bands = drawn.waiting.stream().filter(band -> band.group() == group).toList();
                    squads = Math.max(squads, bands.size());
                    apart &= bands.stream().allMatch(band -> band.count() >= Math.min(strength.small(), count));
                    apart &= bands.stream().allMatch(band -> raid.members.values().stream().allMatch(member -> member.start.distanceTo(band.at()) >= RaidEnemies.FROM_START));
                }
                check(map + " has " + least + " to " + most + " " + group.id() + " in up to " + squads + " whole bands, away from the squads", least >= strength.least() && most <= strength.most() && most > least && apart);
            }
            List<Vec3> full = raid.enemies.places(strengths.get("strays")).stream().filter(place -> {
                Vec3 there = raid.world(place);
                for (int x = -3; x <= 3; x += 6) {
                    for (int z = -3; z <= 3; z += 6) {
                        raid.level.getChunk((int) Math.floor(there.x + x) >> 4, (int) Math.floor(there.z + z) >> 4);
                    }
                }
                return RaidEnemies.stand(raid.level, there) == null;
            }).toList();
            check(map + " has room for people at all its places " + full.stream().limit(5).toList(), full.isEmpty());
            if (map.equals("factory")) {
                standIn();
            }
            // bosses wait ahead of ORDER, so pick the first Warden squad rather than getFirst()
            RaidEnemies.Band band = raid.enemies.waiting.stream().filter(one -> one.group() == Group.WARDENS).findFirst().orElse(null);
            check(map + " waits with its people", band != null);
            start = band.count();
            Vec3 near = raid.world(band.at());
            carriedTo = near;
            who("Bob").teleportTo(near.x, near.y + 1, near.z);
            // what the first step of a real client does
            raid.level.getChunkSource().move(who("Bob"));
            who("Bob").setGameMode(GameType.CREATIVE);
        });
        then(map + " wakes them", () -> raid.level.getEntitiesOfClass(Fighter.class, AABB.ofSize(carriedTo, 20, 10, 20)).size() >= start, () -> {
            // the first ones that come are always those who guard something
            List<Warden> guards = raid.level.getEntitiesOfClass(Warden.class, AABB.ofSize(carriedTo, 60, 40, 60));
            int before = raid.enemies.left(Group.WARDENS);
            check(map + " has a squad of Wardens at its post: " + guards.size() + ", on a round " + guards.stream().map(one -> one.route().size()).toList(), guards.size() >= start && guards.stream().allMatch(one -> guards.getFirst().squad().equals(one.squad())));
            guards.forEach(one -> one.hurtServer(raid.level, raid.level.damageSources().genericKill(), 1000));
            check(map + " knows who fell", raid.enemies.left(Group.WARDENS) == before - guards.size());
            raid.enemies.waiting.removeIf(band -> band.group() == Group.STRAYS);
            strays().forEach(Entity::discard);
            fallen = before - guards.size();
            known.clear();
            ticks = 0;
            fresh = 0;
        });
        // all of them on the first map; on the others one band is enough to see
        int wanted = map.equals("factory") ? 6 : 1;
        then(map + " sends others", () -> {
            ticks++;
            strays().stream().filter(stray -> known.add(stray.getUUID())).forEach(stray -> {
                fresh++;
                nearest = Math.min(nearest, stray.distanceTo(who("Bob")));
                seen |= RaidEnemies.sees(who("Bob"), stray.position());
            });
            return raid.enemies.around(Group.STRAYS, who("Bob")) >= wanted;
        }, () -> {
            check(map + " sends " + fresh + " others within " + ticks + " ticks, none closer than " + Math.round(nearest) + " blocks, none in sight", fresh >= wanted && nearest > 30 && !seen);
            start = raid.enemies.around(Group.STRAYS, who("Bob"));
            ticks = 0;
            fresh = 0;
            nearest = 999;
            seen = false;
        });
        if (map.equals("factory")) {
            then("no more than enough", () -> {
                ticks++;
                long newlySpawned = strays().stream().filter(stray -> known.add(stray.getUUID())).count();
                if (ticks > 1 && newlySpawned > 0 && start >= 6) {
                    fresh += (int) newlySpawned;
                }
                start = raid.level.players().stream()
                    .filter(p -> raid.members.containsKey(p.getUUID()) && !raid.members.get(p.getUUID()).done)
                    .mapToInt(p -> raid.enemies.around(Group.STRAYS, p))
                    .min()
                    .orElse(0);
                return ticks >= 620;
            }, () -> check("nobody comes while there are 6+ around (overSpawn=" + fresh + ", around=" + raid.enemies.around(Group.STRAYS, who("Bob")) + ")", fresh == 0));
        }
        then(map + " relieves them", after(1), () -> raid.ticksLeft = 480 * 20 + 1);
        then(map + " ends", after(3), () -> {
            int now = raid.enemies.left(Group.WARDENS);
            check(map + " sends a new squad for the one that fell, " + fallen + " and then " + now, now > fallen && raid.enemies.waiting.stream().anyMatch(band -> band.group() == Group.WARDENS));
            raid.ticksLeft = 3;
        });
    }

    /** Whoever loses their connection stays a target, their body does not. */
    private static void standIn() {
        Stray stray = OtContent.STRAY.create(raid.level, EntitySpawnReason.EVENT);
        UUID cal = who("Cal").getUUID();
        server.getPlayerList().remove(who("Cal"));
        Mannequin body = (Mannequin) raid.level.getEntity(raid.members.get(cal).standIn);
        check("a stand-in counts as its player", stray.attitude(body) == Attitude.HUNTED);
        Mannequin dead = Bodies.leave(raid.level, body, new GameProfile(UUID.randomUUID(), "Dan"), 20, false, List.of());
        check("a body does not matter", stray.attitude(dead) == null);
        dead.discard();
        RaidTest.join("Cal");
    }

    private static List<Stray> strays() {
        return raid.level.getEntitiesOfClass(Stray.class, who("Bob").getBoundingBox().inflate(400));
    }

    private static int fallen;
    private static final Set<UUID> known = new HashSet<>();
    private static int fresh;
    private static double nearest = 999;
    private static boolean seen;
    private static Vec3 carriedTo = Vec3.ZERO;

    /** How long somebody without armor lives who stands in the open, for each gun and distance. Only for balancing: OT_ENEMIES=measure. */
    private static void measure() {
        boolean soldiers = System.getenv("OT_WARDENS") != null;
        List<String> guns = soldiers ? List.of("oa:zk47_receiver", "oa:m9k_receiver", "oa:g12_receiver", "oa:ap30_action") : List.of("oa:r6_frame", "oa:m9c_frame", "oa:g12_receiver", "oa:zk47_receiver");
        Map<Integer, Fighter> shooters = new HashMap<>();
        int[] distances = {8, 18, 32};
        Map<Integer, Mannequin> targets = new HashMap<>();
        Map<Integer, List<Integer>> deaths = new TreeMap<>();
        Map<Integer, Integer> since = new HashMap<>();
        then("measuring fields", () -> {
            if (ticks++ == 0) {
                for (int field = 6; field < 6 + guns.size() * distances.length; field++) {
                    BlockPos middle = BlockPos.containing(at(field, 0, 0));
                    for (int x = -2; x <= 2; x++) {
                        for (int z = -2; z <= 4; z++) {
                            level.setChunkForced((middle.getX() >> 4) + x, (middle.getZ() >> 4) + z, true);
                        }
                    }
                }
            }
            return ticks > 100;
        }, () -> ticks = 0);
        then("measured", () -> {
            for (int i = 0; i < guns.size() * distances.length; i++) {
                int field = 6 + i;
                Fighter stray = shooters.get(i);
                Mannequin target = targets.get(i);
                if (target == null || !target.isAlive() || !stray.isAlive() || since.get(i) > 600 || !Arms.isGun(stray.getMainHandItem())) {
                    if (target != null) {
                        deaths.computeIfAbsent(i, x -> new ArrayList<>()).add(target.isAlive() ? 999 : since.get(i));
                        target.discard();
                        stray.discard();
                    }
                    Fighter next = soldiers ? fighter(OtContent.WARDEN, at(field, 0, 0), 0) : fighter(OtContent.STRAY, at(field, 0, 0), 0);
                    level.addFreshEntity(next);
                    shooters.put(i, next);
                    while (!BuiltInRegistries.ITEM.getKey(next.getMainHandItem().getItem()).toString().equals(guns.get(i / distances.length))) {
                        next.finalizeSpawn(level, level.getCurrentDifficultyAt(next.blockPosition()), EntitySpawnReason.EVENT, null);
                    }
                    Mannequin body = EntityTypes.MANNEQUIN.create(level, EntitySpawnReason.EVENT);
                    Vec3 to = at(field, 0, distances[i % distances.length]);
                    body.snapTo(to.x, to.y, to.z, 180, 0);
                    level.addFreshEntity(body);
                    next.provoke(body);
                    targets.put(i, body);
                    since.put(i, 0);
                }
                since.merge(i, 1, Integer::sum);
            }
            return ++ticks > 1600;
        }, () -> {
            for (int i = 0; i < guns.size() * distances.length; i++) {
                System.out.println("SELFTEST INFO " + guns.get(i / distances.length) + " at " + distances[i % distances.length] + ": ticks to kill " + deaths.get(i));
            }
        });
    }
}
