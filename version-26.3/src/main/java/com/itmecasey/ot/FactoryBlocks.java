package com.itmecasey.ot;

import com.itmecasey.ot.block.BarbedWireBlock;
import com.itmecasey.ot.block.CatwalkBlock;
import com.itmecasey.ot.block.ConnectingBlock;
import com.itmecasey.ot.block.PlantBlock;
import com.itmecasey.ot.block.PropBlock;
import com.itmecasey.ot.block.RailingBlock;
import com.itmecasey.ot.block.RollingDoorBlock;
import com.itmecasey.ot.block.TrackBlock;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.IronBarsBlock;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.VineBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockBehaviour.Properties;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * What the factory is built from. Models, textures, names, tags and loot tables of the same names come from {@code scripts/factory.py}. The
 * names can be listed at any time; the blocks are made when the registry asks for them.
 */
public final class FactoryBlocks {
    private static final Map<String, Function<Properties, Block>> MAKERS = new LinkedHashMap<>();
    private static final Map<String, Block> MADE = new LinkedHashMap<>();

    private FactoryBlocks() {
    }

    static {
        for (String name : List.of("stained_concrete", "cracked_concrete", "mossy_concrete", "oily_concrete", "factory_brick", "cracked_factory_brick", "painted_brick", "whitewashed_brick",
            "wall_tiles", "floor_tiles", "cracked_floor_tiles", "asphalt", "cracked_asphalt", "roof_felt", "office_plaster", "ceiling_panel")) {
            add(name, p -> new Block(stone(p)));
        }
        for (String name : List.of("corrugated_metal", "blue_corrugated_metal", "rusted_corrugated_metal", "steel_plate", "rusted_plate", "diamond_plate")) {
            add(name, p -> new Block(metal(p)));
        }
        add("wood_floor", p -> new Block(wood(p)));
        add("packed_dirt", p -> new Block(p.strength(0.6F).sound(SoundType.GRAVEL)));
        add("dead_turf", p -> new Block(p.strength(0.6F).sound(SoundType.GRASS)));
        add("ballast", p -> new Block(p.strength(0.6F).sound(SoundType.GRAVEL)));
        for (String name : List.of("stained_concrete_slab", "factory_brick_slab", "roof_felt_slab")) {
            add(name, p -> new SlabBlock(stone(p)));
        }
        for (String name : List.of("corrugated_metal_slab", "rusted_corrugated_metal_slab", "steel_plate_slab")) {
            add(name, p -> new SlabBlock(metal(p)));
        }
        add("stained_concrete_stairs", p -> new StairBlock(get("stained_concrete").defaultBlockState(), stone(p)));
        add("factory_brick_stairs", p -> new StairBlock(get("factory_brick").defaultBlockState(), stone(p)));
        add("corrugated_metal_stairs", p -> new StairBlock(get("corrugated_metal").defaultBlockState(), metal(p)));
        add("rusted_corrugated_metal_stairs", p -> new StairBlock(get("rusted_corrugated_metal").defaultBlockState(), metal(p)));

        add("steel_beam", p -> new RotatedPillarBlock(metal(p).noOcclusion()));
        add("dead_log", p -> new RotatedPillarBlock(wood(p).noOcclusion()));
        add("railway_track", p -> new TrackBlock(metal(p).noOcclusion()));
        add("rusted_pipe", p -> new ConnectingBlock(6, metal(p).noOcclusion()));
        add("painted_pipe", p -> new ConnectingBlock(6, metal(p).noOcclusion()));
        add("thin_pipe", p -> new ConnectingBlock(3, metal(p).noOcclusion()));
        add("air_duct", p -> new ConnectingBlock(12, metal(p).noOcclusion()));
        add("dead_branch", p -> new ConnectingBlock(4, wood(p).noOcclusion()));

        add("catwalk", p -> new CatwalkBlock(metal(p).noOcclusion()));
        prop("catwalk_stairs", Shapes.or(Block.box(0, 0, 8, 16, 8, 16), Block.box(0, 8, 0, 16, 16, 8)), FactoryBlocks::metal);
        add("railing", p -> new RailingBlock(metal(p).noOcclusion()));
        add("steel_ladder", p -> new LadderBlock(metal(p).noOcclusion()));
        add("industrial_window", p -> new IronBarsBlock(p.strength(0.6F).sound(SoundType.GLASS).noOcclusion()));
        add("broken_industrial_window", p -> new IronBarsBlock(p.strength(0.6F).sound(SoundType.GLASS).noOcclusion()));
        add("chain_link_fence", p -> new IronBarsBlock(p.strength(3, 6).sound(SoundType.CHAIN).noOcclusion()));
        add("barbed_wire", p -> new BarbedWireBlock(p.strength(2, 6).sound(SoundType.CHAIN).noOcclusion()));
        // copper's set: a metal door that opens by hand
        add("steel_door", p -> new DoorBlock(BlockSetType.COPPER, metal(p).noOcclusion()));
        add("office_door", p -> new DoorBlock(BlockSetType.OAK, wood(p).noOcclusion()));
        add("rolling_door", p -> new RollingDoorBlock(metal(p).noOcclusion()));

        prop("pallet", Block.box(0, 0, 0, 16, 4, 16), FactoryBlocks::wood);
        prop("pallet_stack", Shapes.block(), FactoryBlocks::wood);
        prop("blue_drum", Block.box(2, 0, 2, 14, 16, 14), FactoryBlocks::metal);
        prop("rusted_drum", Block.box(2, 0, 2, 14, 16, 14), FactoryBlocks::metal);
        prop("fallen_drum", Block.box(0, 0, 2, 16, 12, 14), FactoryBlocks::metal);
        prop("metal_shelf", Block.box(0, 0, 4, 16, 16, 16), FactoryBlocks::metal);
        prop("workbench", Block.box(0, 0, 1, 16, 13, 16), FactoryBlocks::wood);
        prop("lathe", Block.box(0, 0, 2, 16, 15, 16), FactoryBlocks::metal);
        prop("press", Block.box(0, 0, 3, 16, 16, 16), FactoryBlocks::metal);
        prop("control_panel", Shapes.or(Block.box(0, 0, 3, 16, 10, 15), Block.box(1, 10, 9, 15, 16, 15)), FactoryBlocks::metal);
        prop("electrical_cabinet", Block.box(0, 0, 4, 16, 16, 16), FactoryBlocks::metal);
        prop("conveyor", Block.box(0, 0, 0, 16, 12, 16), FactoryBlocks::metal);
        prop("office_desk", Block.box(0, 0, 1, 16, 12, 15), FactoryBlocks::wood);
        prop("office_chair", Shapes.or(Block.box(2, 0, 2, 14, 9, 14), Block.box(2, 9, 11, 14, 16, 14)), FactoryBlocks::wood);
        prop("work_light", Block.box(2, 0, 4, 14, 16, 12), p -> metal(p).lightLevel(state -> 15));
        prop("tube_light", Block.box(5, 13, 0, 11, 16, 16), p -> metal(p).lightLevel(state -> 14).noCollision());
        prop("broken_tube_light", Block.box(5, 13, 0, 11, 16, 16), p -> metal(p).noCollision());
        prop("exit_sign", Block.box(1, 4, 14, 15, 12, 16), p -> metal(p).lightLevel(state -> 7).noCollision());
        prop("warning_sign", Block.box(2, 2, 15, 14, 14, 16), p -> metal(p).noCollision());
        prop("concrete_barrier", Block.box(0, 0, 3, 16, 14, 13), FactoryBlocks::stone);
        prop("cinder_blocks", Block.box(0, 0, 1, 16, 8, 15), FactoryBlocks::stone);
        prop("tire_stack", Block.box(1, 0, 1, 15, 13, 15), p -> p.strength(1).sound(SoundType.WOOL));
        prop("cable_reel", Shapes.block(), FactoryBlocks::wood);
        prop("gas_cylinders", Block.box(1, 0, 3, 15, 15, 16), FactoryBlocks::metal);
        prop("concrete_rubble", Block.box(0, 0, 0, 16, 7, 16), FactoryBlocks::stone);
        prop("brick_rubble", Block.box(0, 0, 0, 16, 7, 16), FactoryBlocks::stone);
        prop("metal_scrap", Block.box(0, 0, 0, 16, 6, 16), FactoryBlocks::metal);
        prop("radiator", Block.box(0, 0, 12, 16, 14, 16), FactoryBlocks::metal);
        prop("wooden_crate", Shapes.block(), FactoryBlocks::wood);
        prop("buffer_stop", Block.box(0, 0, 1, 16, 13, 16), FactoryBlocks::metal);
        prop("valve", Block.box(3, 3, 4, 13, 13, 16), p -> metal(p).noCollision());
        prop("bunk_bed", Block.box(0, 0, 0, 16, 16, 16), FactoryBlocks::wood);

        plant("dead_grass", 9, false);
        plant("tall_dead_grass", 15, false);
        plant("weeds", 8, false);
        plant("brambles", 14, true);
        plant("bare_shrub", 14, false);
        // without random ticks it never spreads
        add("ivy", p -> new VineBlock(p.replaceable().noCollision().strength(0.2F).sound(SoundType.VINE)));
    }

    private static void add(String name, Function<Properties, Block> maker) {
        MAKERS.put(name, maker);
    }

    private static void prop(String name, VoxelShape north, Function<Properties, Properties> material) {
        add(name, p -> new PropBlock(north, material.apply(p).noOcclusion()));
    }

    private static void plant(String name, double height, boolean thorns) {
        add(name, p -> new PlantBlock(height, thorns, p.replaceable().noCollision().instabreak().sound(SoundType.GRASS).offsetType(BlockBehaviour.OffsetType.XZ)));
    }

    private static Properties stone(Properties p) {
        return p.strength(2, 6).sound(SoundType.STONE).requiresCorrectToolForDrops();
    }

    private static Properties metal(Properties p) {
        return p.strength(3, 6).sound(SoundType.METAL).requiresCorrectToolForDrops();
    }

    private static Properties wood(Properties p) {
        return p.strength(2, 3).sound(SoundType.WOOD);
    }

    public static List<String> names() {
        return List.copyOf(MAKERS.keySet());
    }

    /** Only while the registries are open or after. */
    public static Block get(String name) {
        Block made = MADE.get(name);
        if (made == null) {
            made = MAKERS.get(name).apply(Properties.of().setId(ResourceKey.create(Registries.BLOCK, Ids.id(name))));
            MADE.put(name, made);
        }
        return made;
    }
}
