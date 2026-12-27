package com.itmecasey.ot.neoforge.dev;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.map.MapFile;
import com.itmecasey.ot.map.MapSaver;
import com.itmecasey.ot.map.MapStore;
import com.itmecasey.ot.map.PlotBook;
import com.itmecasey.ot.map.Plots;
import com.itmecasey.ot.map.RaidPlots;
import com.itmecasey.ot.raid.EnemyTest;
import com.itmecasey.ot.raid.LoadTest;
import com.itmecasey.ot.raid.RaidTest;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.ArrayDeque;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.decoration.ItemFrame;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Headless self test: runs on a real server at startup, prints SELFTEST lines and stops the server. Add a check per feature. */
public final class SelfTest {
    private static final int SIDE = 3;
    private static final int LIMIT = 2400;
    private static final BlockPos CHEST = new BlockPos(20, 1, 20);
    private static final BlockPos LAMP = new BlockPos(24, 1, 24);
    private static final BlockPos FRAME = new BlockPos(28, 2, 29);
    private static final BlockPos BARREL = new BlockPos(5, 1, 5);
    private static final BlockPos MARK = new BlockPos(40, 1, 40);

    private static int failures;
    private static final Queue<Step> STEPS = new ArrayDeque<>();
    private static int waited;
    private static ServerLevel level;
    private static RaidPlots plots;
    private static final UUID A = UUID.randomUUID();
    private static final UUID B = UUID.randomUUID();
    private static final UUID C = UUID.randomUUID();
    private static int a;
    private static int b;
    private static int c;
    private static boolean saved;

    /** Runs once its condition holds. */
    private record Step(String name, BooleanSupplier ready, Runnable run) {
    }

    private SelfTest() {
    }

    public static void install() {
        BarelyCoreEvents.serverStarted(SelfTest::plan);
        BarelyCoreEvents.serverTick(SelfTest::tick);
    }

    public static void check(String name, boolean ok) {
        if (!ok) {
            failures++;
        }
        System.out.println("SELFTEST " + (ok ? "PASS " : "FAIL ") + name);
    }

    public static void then(String name, BooleanSupplier ready, Runnable run) {
        STEPS.add(new Step(name, ready, run));
    }

    private static void tick(MinecraftServer server) {
        Step step = STEPS.peek();
        if (step == null) {
            return;
        }
        try {
            if (step.ready.getAsBoolean()) {
                STEPS.remove();
                if (waited > 20) {
                    System.out.println("SELFTEST INFO " + step.name + " took " + waited + " ticks");
                }
                waited = 0;
                step.run.run();
            } else if (++waited > LIMIT) {
                check(step.name + " in time", false);
                STEPS.clear();
            }
        } catch (Throwable t) {
            t.printStackTrace();
            check(step.name + " threw " + t, false);
            STEPS.clear();
        }
        if (STEPS.isEmpty()) {
            System.out.println("SELFTEST DONE failures=" + failures);
            server.halt(false);
        }
    }

    private static void plan(MinecraftServer server) {
        level = server.getLevel(ResourceKey.create(Registries.DIMENSION, Ids.id("gray")));
        check("the map dimension exists", level != null);
        plots = RaidPlots.of(level);
        if (System.getenv("OT_SECOND_RUN") != null) {
            check("raids open at the last stop are over", plots.book().open().isEmpty() && !plots.book().dirty().isEmpty());
            then("plots of the last run cleaned", () -> plots.book().dirty().isEmpty(), () -> {
                a = plots.open(level, A).orElseThrow();
                check("a plot from the last run is used again", a == 1);
            });
            then("second run copy loaded", () -> loaded(a), () -> pristine("after a restart, the copy", a, Blocks.GOLD_BLOCK.defaultBlockState()));
            return;
        }
        if (System.getenv("OT_ENEMIES") != null) {
            // only the people on the maps, while working on them
            EnemyTest.plan(server);
            return;
        }
        if (System.getenv("OT_LOAD") != null) {
            LoadTest.plan(server, System.getenv("OT_LOAD"));
            return;
        }
        VoiceTest.plan(level);
        shippedMaps(server);
        check("a map without a file opens no raid", plots.open(level, A).isEmpty());
        try {
            MapStore.of(server).save(Ids.id("gray"), new MapFile(SIDE, SIDE, Map.of()));
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
        then("workshop loaded", () -> loaded(PlotBook.WORKSHOP), SelfTest::build);
        then("workshop saved", () -> saved, () -> {
            a = plots.open(level, A).orElseThrow();
            b = plots.open(level, B).orElseThrow();
            check("two raids get two plots", a == 1 && b == 2);
        });
        then("both copies loaded", () -> loaded(a) & loaded(b), () -> {
            pristine("the first copy", a, Blocks.STONE.defaultBlockState());
            pristine("the second copy", b, Blocks.STONE.defaultBlockState());
            wreck(a);
            check("the other raid does not notice", level.getBlockState(at(b, CHEST)).is(Blocks.CHEST) && frames(b).size() == 1 && pigs(b) == 0);
            check("the workshop does not notice", level.getBlockState(at(0, CHEST)).is(Blocks.CHEST) && pigs(0) == 0);
            level.setBlock(at(0, MARK), Blocks.GOLD_BLOCK.defaultBlockState(), Block.UPDATE_ALL);
            saved = false;
            check("a second save starts", MapSaver.start(level, SelfTest::savedMap));
            check("only one save runs at a time", !MapSaver.start(level, SelfTest::savedMap));
        });
        then("changed workshop saved", () -> loaded(0) & saved, () -> {
            check("closing works once", plots.close(level, A) && !plots.close(level, A));
        });
        then("first copy cleaned", () -> !plots.book().isDirty(a), () -> {
            c = plots.open(level, C).orElseThrow();
            check("the cleaned plot is used again", c == a);
        });
        then("new copy loaded", () -> loaded(c), () -> {
            pristine("the copy in a used plot", c, Blocks.GOLD_BLOCK.defaultBlockState());
            check("the running raid keeps the map it started with", level.getBlockState(at(b, MARK)).is(Blocks.STONE));
            wreck(c);
            RaidTest.plan(server);
            EnemyTest.plan(server);
        });
    }

    /** Asks for the chunks of a copy, and says whether they and their entities are there and lit. */
    private static boolean loaded(int plot) {
        boolean all = true;
        for (int i = 0; i < SIDE * SIDE; i++) {
            ChunkPos at = new ChunkPos(Plots.mapX(plot) + i % SIDE, Plots.mapZ(plot) + i / SIDE);
            level.getChunkSource().addTicketWithRadius(TicketType.ENDER_PEARL, at, 1);
            all &= level.getChunkSource().getChunkNow(at.x(), at.z()) != null && level.areEntitiesLoaded(at.pack());
        }
        return all;
    }

    private static BlockPos at(int plot, BlockPos local) {
        return local.offset(Plots.mapX(plot) * 16, 0, Plots.mapZ(plot) * 16);
    }

    /** Reads every chunk of the maps in the jar and of their scenery. A block state with a wrong property would load as the block's usual state, so each is compared. */
    private static void shippedMaps(MinecraftServer server) {
        for (Identifier file : server.getResourceManager().listResources("raid_map", id -> id.getPath().endsWith(".zip")).keySet()) {
            Identifier id = file.withPath(path -> path.substring("raid_map/".length(), path.length() - ".zip".length()));
            MapFile map = MapStore.of(server).get(id).orElseThrow();
            shipped("map " + id, map);
            MapFile scenery = MapStore.of(server).scenery(id).orElse(null);
            check("the map " + id + " has scenery on all sides", scenery != null && scenery.width() >= map.width() + 16 && scenery.length() >= map.length() + 16
                && (scenery.width() - map.width()) % 2 == 0 && (scenery.length() - map.length()) % 2 == 0);
            if (scenery != null) {
                shipped("scenery of " + id, scenery);
            }
        }
    }

    private static void shipped(String what, MapFile map) {
        var blocks = level.palettedContainerFactory().blockStatesContainerCodec();
        TreeSet<String> problems = new TreeSet<>();
        int chunks = 0;
        for (int i = 0; i < map.width() * map.length(); i++) {
            byte[] packed = map.chunk(i % map.width(), i / map.width());
            if (packed == null) {
                continue;
            }
            chunks++;
            try {
                CompoundTag all = NbtIo.readCompressed(new ByteArrayInputStream(packed), NbtAccounter.unlimitedHeap());
                for (CompoundTag section : all.getListOrEmpty("sections").compoundStream().toList()) {
                    CompoundTag tag = section.getCompoundOrEmpty("blocks");
                    com.itmecasey.ot.map.MapChunks.remapLegacyBlocks(tag);
                    blocks.parse(NbtOps.INSTANCE, tag).error().ifPresent(error -> problems.add(error.message()));
                    tag.getListOrEmpty("palette").compoundStream().forEach(entry -> state(entry, problems));
                }
            } catch (IOException e) {
                problems.add(e.toString());
            }
        }
        check("the " + what + " can be read, " + chunks + " chunks " + problems.stream().limit(8).toList(), chunks > 0 && problems.isEmpty());
    }

    private static void state(CompoundTag entry, Set<String> problems) {
        Block block = BuiltInRegistries.BLOCK.getValue(Identifier.parse(entry.getStringOr("id", "")));
        CompoundTag properties = entry.getCompoundOrEmpty("properties");
        if (block == Blocks.AIR && !entry.getStringOr("id", "").equals("minecraft:air") || properties.size() != block.getStateDefinition().getProperties().size()) {
            problems.add(entry.toString());
        }
        for (String name : properties.keySet()) {
            Property<?> property = block.getStateDefinition().getProperty(name);
            if (property == null || property.getValue(properties.getStringOr(name, "")).isEmpty()) {
                problems.add(entry.toString());
            }
        }
    }

    private static void build() {
        for (BlockPos pos : BlockPos.betweenClosed(0, 0, 0, SIDE * 16 - 1, 0, SIDE * 16 - 1)) {
            level.setBlock(at(0, pos), Blocks.CONCRETE.pick(DyeColor.GRAY).defaultBlockState(), Block.UPDATE_ALL);
        }
        level.setBlock(at(0, MARK), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(at(0, LAMP), Blocks.GLOWSTONE.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(at(0, BARREL), Blocks.BARREL.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(at(0, FRAME.north()), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(at(0, CHEST), Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL);
        ((ChestBlockEntity) level.getBlockEntity(at(0, CHEST))).setItem(4, new ItemStack(Items.DIAMOND, 7));
        ItemFrame frame = new ItemFrame(level, at(0, FRAME), Direction.SOUTH);
        frame.setItem(new ItemStack(Items.COMPASS));
        check("the frame hangs in the workshop", level.addFreshEntity(frame));
        check("the workshop is saved", MapSaver.start(level, SelfTest::savedMap));
    }

    private static void savedMap(Exception problem) {
        if (problem != null) {
            problem.printStackTrace();
        }
        check("saving has no problem", problem == null);
        saved = true;
    }

    private static List<? extends Entity> frames(int plot) {
        return level.getEntities((Entity) null, new AABB(at(plot, FRAME)).inflate(1), e -> e instanceof ItemFrame);
    }

    private static int pigs(int plot) {
        BlockPos corner = at(plot, BlockPos.ZERO);
        return level.getEntities((Entity) null, new AABB(corner).expandTowards(SIDE * 16, 100, SIDE * 16), e -> e.getType() == EntityTypes.PIG).size();
    }

    private static long barrels(int plot) {
        return level.getPoiManager().getInChunk(type -> type.is(PoiTypes.FISHERMAN), ChunkPos.containing(at(plot, BARREL)), PoiManager.Occupancy.ANY).count();
    }

    private static void pristine(String what, int plot, BlockState mark) {
        int wrong = 0;
        for (BlockPos pos : BlockPos.betweenClosed(-16, -1, -16, SIDE * 16 + 15, 4, SIDE * 16 + 15)) {
            boolean inside = pos.getX() >= 0 && pos.getZ() >= 0 && pos.getX() < SIDE * 16 && pos.getZ() < SIDE * 16;
            BlockState expected = Blocks.AIR.defaultBlockState();
            if (inside) {
                expected = pos.getY() == 0 ? Blocks.CONCRETE.pick(DyeColor.GRAY).defaultBlockState() : expected;
                expected = pos.equals(MARK) ? mark : pos.equals(LAMP) ? Blocks.GLOWSTONE.defaultBlockState() : pos.equals(BARREL) ? Blocks.BARREL.defaultBlockState()
                    : pos.equals(FRAME.north()) ? Blocks.STONE.defaultBlockState() : pos.equals(CHEST) ? Blocks.CHEST.defaultBlockState() : expected;
            }
            if (!level.getBlockState(at(plot, pos)).equals(expected)) {
                wrong++;
            }
        }
        check(what + " has every block, and nothing around it (" + wrong + " wrong)", wrong == 0);
        check(what + " has the chest's contents", level.getBlockEntity(at(plot, CHEST)) instanceof ChestBlockEntity chest
            && chest.getItem(4).is(Items.DIAMOND) && chest.getItem(4).getCount() == 7);
        List<? extends Entity> frames = frames(plot);
        check(what + " has the item frame (" + frames.size() + ")", frames.size() == 1 && ((ItemFrame) frames.getFirst()).getItem().is(Items.COMPASS)
            && frames.getFirst().blockPosition().equals(at(plot, FRAME)));
        check(what + " has no strays", pigs(plot) == 0);
        check(what + " is lit", level.getBrightness(LightLayer.BLOCK, at(plot, LAMP).above()) == 14 && level.getBrightness(LightLayer.SKY, at(plot, LAMP).above()) == 15);
        check(what + " knows its barrel (" + barrels(plot) + ")", barrels(plot) == 1);
    }

    private static void wreck(int plot) {
        ((ChestBlockEntity) level.getBlockEntity(at(plot, CHEST))).clearContent();
        level.removeBlock(at(plot, CHEST), false);
        level.removeBlock(at(plot, BARREL), false);
        level.setBlock(at(plot, new BlockPos(2, 1, 2)), Blocks.DIRT.defaultBlockState(), Block.UPDATE_ALL);
        frames(plot).forEach(Entity::discard);
        Entity pig = EntityTypes.PIG.create(level, EntitySpawnReason.COMMAND);
        pig.snapTo(Vec3.atBottomCenterOf(at(plot, new BlockPos(10, 1, 10))));
        check("a pig walks into the copy", level.addFreshEntity(pig) && pigs(plot) == 1);
        check("wrecking works", level.getBlockState(at(plot, CHEST)).isAir() && barrels(plot) == 0);
    }
}
