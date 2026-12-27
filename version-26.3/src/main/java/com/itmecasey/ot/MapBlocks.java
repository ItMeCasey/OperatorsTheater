package com.itmecasey.ot;

import com.itmecasey.ot.block.LockedDoorBlock;
import com.itmecasey.ot.block.BarbedWireBlock;
import com.itmecasey.ot.block.CatwalkBlock;
import com.itmecasey.ot.block.ConnectingBlock;
import com.itmecasey.ot.block.PlantBlock;
import com.itmecasey.ot.block.PropBlock;
import com.itmecasey.ot.block.RailingBlock;
import com.itmecasey.ot.block.RollingDoorBlock;
import com.itmecasey.ot.block.RoundBlock;
import com.itmecasey.ot.block.TrackBlock;
import com.itmecasey.ot.block.VehicleBlock;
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
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.block.state.BlockBehaviour.Properties;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * What the maps are built from. Models, textures, names, tags and loot tables of the same names come from {@code scripts/blocks.py}. The
 * names can be listed at any time; the blocks are made when the registry asks for them.
 */
public final class MapBlocks {
    private static final Map<String, Function<Properties, Block>> MAKERS = new LinkedHashMap<>();
    private static final Map<String, Block> MADE = new LinkedHashMap<>();

    private MapBlocks() {
    }

    static {
        for (String name : List.of("stained_concrete", "cracked_concrete", "mossy_concrete", "oily_concrete", "factory_brick", "cracked_factory_brick", "painted_brick", "whitewashed_brick",
            "wall_tiles", "floor_tiles", "cracked_floor_tiles", "asphalt", "cracked_asphalt", "roof_felt", "office_plaster", "ceiling_panel",
            "cliff_rock", "mossy_cliff_rock", "cut_stone", "cobbled_street", "town_stone", "ochre_plaster", "rose_plaster", "roof_tiles", "metro_tiles", "green_metro_tiles", "platform_edge",
            "granite_paver", "limestone_curb", "dark_asphalt", "lane_stripe", "yellow_stripe", "architectural_white", "limestone_panel", "sandstone_panel", "roof_gravel")) {
            add(name, p -> new Block(stone(p)));
        }
        for (String name : List.of("curtain_glass_teal", "curtain_glass_blue", "curtain_glass_smoke")) {
            add(name, p -> new Block(p.strength(0.8F).sound(SoundType.GLASS)));
        }
        for (String name : List.of("corrugated_metal", "blue_corrugated_metal", "rusted_corrugated_metal", "steel_plate", "rusted_plate", "diamond_plate", "hull_plate",
            "red_conex", "red_conex_door", "blue_conex", "blue_conex_door", "green_conex", "green_conex_door", "gray_conex", "gray_conex_door",
            "charcoal_cladding", "slate_panel", "accent_teal", "accent_navy", "accent_amber", "accent_coral")) {
            add(name, p -> new Block(metal(p)));
        }
        add("wood_floor", p -> new Block(wood(p)));
        add("weathered_planks", p -> new Block(wood(p)));
        add("timber_slats", p -> new Block(wood(p)));
        add("timber_slats_slab", p -> new SlabBlock(wood(p)));
        add("pine_needles", p -> new Block(p.strength(0.2F).sound(SoundType.GRASS).noOcclusion()));
        for (String name : List.of("bush", "hedge", "autumn_leaves", "green_leaves", "lush_leaves", "maple_leaves", "lush_hedge")) {
            add(name, p -> new Block(p.strength(0.2F).sound(SoundType.GRASS).noOcclusion()));
        }
        add("shingle", p -> new Block(p.strength(0.6F).sound(SoundType.GRAVEL)));
        add("mud", p -> new Block(p.strength(0.6F).sound(SoundType.MUD)));
        add("packed_dirt", p -> new Block(p.strength(0.6F).sound(SoundType.GRAVEL)));
        add("dead_turf", p -> new Block(p.strength(0.6F).sound(SoundType.GRASS)));
        add("ornamental_grass", p -> new Block(p.strength(0.6F).sound(SoundType.GRASS)));
        add("ballast", p -> new Block(p.strength(0.6F).sound(SoundType.GRAVEL)));
        for (String name : List.of("stained_concrete_slab", "factory_brick_slab", "roof_felt_slab", "roof_tiles_slab", "town_stone_slab", "cliff_rock_slab", "cobbled_street_slab", "asphalt_slab", "cracked_asphalt_slab",
            "granite_paver_slab", "limestone_curb_slab", "architectural_white_slab", "limestone_panel_slab")) {
            add(name, p -> new SlabBlock(stone(p)));
        }
        add("dead_turf_slab", p -> new SlabBlock(p.strength(0.6F).sound(SoundType.GRASS)));
        add("packed_dirt_slab", p -> new SlabBlock(p.strength(0.6F).sound(SoundType.GRAVEL)));
        for (String name : List.of("corrugated_metal_slab", "rusted_corrugated_metal_slab", "steel_plate_slab", "charcoal_cladding_slab")) {
            add(name, p -> new SlabBlock(metal(p)));
        }
        add("weathered_planks_slab", p -> new SlabBlock(wood(p)));
        add("weathered_planks_stairs", p -> new StairBlock(get("weathered_planks").defaultBlockState(), wood(p)));
        add("roof_tiles_stairs", p -> new StairBlock(get("roof_tiles").defaultBlockState(), stone(p)));
        add("town_stone_stairs", p -> new StairBlock(get("town_stone").defaultBlockState(), stone(p)));
        add("cliff_rock_stairs", p -> new StairBlock(get("cliff_rock").defaultBlockState(), stone(p)));
        add("stained_concrete_stairs", p -> new StairBlock(get("stained_concrete").defaultBlockState(), stone(p)));
        add("factory_brick_stairs", p -> new StairBlock(get("factory_brick").defaultBlockState(), stone(p)));
        add("corrugated_metal_stairs", p -> new StairBlock(get("corrugated_metal").defaultBlockState(), metal(p)));
        add("rusted_corrugated_metal_stairs", p -> new StairBlock(get("rusted_corrugated_metal").defaultBlockState(), metal(p)));
        add("granite_paver_stairs", p -> new StairBlock(get("granite_paver").defaultBlockState(), stone(p)));
        add("limestone_curb_stairs", p -> new StairBlock(get("limestone_curb").defaultBlockState(), stone(p)));

        add("steel_beam", p -> new RotatedPillarBlock(metal(p).noOcclusion()));
        add("dead_log", p -> new RotatedPillarBlock(wood(p).noOcclusion()));
        add("timber_beam", p -> new RotatedPillarBlock(wood(p).noOcclusion()));
        add("railway_track", p -> new TrackBlock(metal(p).noOcclusion()));
        add("rusted_pipe", p -> new ConnectingBlock(6, metal(p).noOcclusion()));
        add("painted_pipe", p -> new ConnectingBlock(6, metal(p).noOcclusion()));
        add("thin_pipe", p -> new ConnectingBlock(3, metal(p).noOcclusion()));
        add("air_duct", p -> new ConnectingBlock(12, metal(p).noOcclusion()));
        add("dead_branch", p -> new ConnectingBlock(4, wood(p).noOcclusion()));

        add("catwalk", p -> new CatwalkBlock(metal(p).noOcclusion()));
        prop("catwalk_stairs", Shapes.or(Block.box(0, 0, 8, 16, 8, 16), Block.box(0, 8, 0, 16, 16, 8)), MapBlocks::metal);
        add("railing", p -> new RailingBlock(metal(p).noOcclusion()));
        add("steel_ladder", p -> new LadderBlock(metal(p).noOcclusion()));
        add("industrial_window", p -> new IronBarsBlock(p.strength(0.6F).sound(SoundType.GLASS).noOcclusion()));
        add("broken_industrial_window", p -> new IronBarsBlock(p.strength(0.6F).sound(SoundType.GLASS).noOcclusion()));
        add("chain_link_fence", p -> new IronBarsBlock(p.strength(3, 6).sound(SoundType.METAL).noOcclusion()));
        add("torn_chain_link_fence", p -> new IronBarsBlock(p.strength(3, 6).sound(SoundType.METAL).noOcclusion()));
        add("chain_link_post", p -> new IronBarsBlock(p.strength(3, 6).sound(SoundType.METAL).noOcclusion()));
        add("razor_wire", p -> new BarbedWireBlock(p.strength(2, 6).sound(SoundType.METAL).noOcclusion()));
        add("concrete_fence", p -> new IronBarsBlock(stone(p).noOcclusion()));
        add("sheet_metal_fence", p -> new IronBarsBlock(metal(p).noOcclusion()));
        add("board_fence", p -> new IronBarsBlock(wood(p).noOcclusion()));
        add("barbed_wire", p -> new BarbedWireBlock(p.strength(2, 6).sound(SoundType.METAL).noOcclusion()));
        // copper's set: a metal door that opens by hand
        add("steel_door", p -> new DoorBlock(BlockSetType.COPPER, metal(p).noOcclusion()));
        add("office_door", p -> new DoorBlock(BlockSetType.OAK, wood(p).noOcclusion()));
        add("locked_door", p -> new LockedDoorBlock(metal(p).noOcclusion().strength(-1, 3600000)));
        add("rolling_door", p -> new RollingDoorBlock(metal(p).noOcclusion()));

        prop("pallet", Block.box(0, 0, 0, 16, 4, 16), MapBlocks::wood);
        prop("pallet_stack", Shapes.block(), MapBlocks::wood);
        prop("blue_drum", Block.box(2, 0, 2, 14, 16, 14), MapBlocks::metal);
        prop("rusted_drum", Block.box(2, 0, 2, 14, 16, 14), MapBlocks::metal);
        prop("fallen_drum", Block.box(0, 0, 2, 16, 12, 14), MapBlocks::metal);
        prop("metal_shelf", Block.box(0, 0, 4, 16, 16, 16), MapBlocks::metal);
        prop("workbench", Block.box(0, 0, 1, 16, 13, 16), MapBlocks::wood);
        prop("lathe", Block.box(0, 0, 2, 16, 15, 16), MapBlocks::metal);
        prop("press", Block.box(0, 0, 3, 16, 16, 16), MapBlocks::metal);
        prop("control_panel", Shapes.or(Block.box(0, 0, 3, 16, 10, 15), Block.box(1, 10, 9, 15, 16, 15)), MapBlocks::metal);
        prop("electrical_cabinet", Block.box(0, 0, 4, 16, 16, 16), MapBlocks::metal);
        prop("conveyor", Block.box(0, 0, 0, 16, 12, 16), MapBlocks::metal);
        prop("office_desk", Block.box(0, 0, 1, 16, 12, 15), MapBlocks::wood);
        prop("office_chair", Shapes.or(Block.box(2, 0, 2, 14, 9, 14), Block.box(2, 9, 11, 14, 16, 14)), MapBlocks::wood);
        prop("work_light", Block.box(2, 0, 4, 14, 16, 12), p -> metal(p).lightLevel(state -> 15));
        prop("tube_light", Block.box(5, 13, 0, 11, 16, 16), p -> metal(p).lightLevel(state -> 14).noCollision());
        prop("broken_tube_light", Block.box(5, 13, 0, 11, 16, 16), p -> metal(p).noCollision());
        prop("exit_sign", Block.box(1, 4, 14, 15, 12, 16), p -> metal(p).lightLevel(state -> 7).noCollision());
        prop("warning_sign", Block.box(2, 2, 15, 14, 14, 16), p -> metal(p).noCollision());
        prop("concrete_barrier", Block.box(0, 0, 3, 16, 14, 13), MapBlocks::stone);
        prop("cinder_blocks", Block.box(0, 0, 1, 16, 8, 15), MapBlocks::stone);
        prop("tire_stack", Block.box(1, 0, 1, 15, 13, 15), p -> p.strength(1).sound(SoundType.WOOL));
        prop("cable_reel", Shapes.block(), MapBlocks::wood);
        prop("gas_cylinders", Block.box(1, 0, 3, 15, 15, 16), MapBlocks::metal);
        prop("concrete_rubble", Block.box(0, 0, 0, 16, 7, 16), MapBlocks::stone);
        prop("brick_rubble", Block.box(0, 0, 0, 16, 7, 16), MapBlocks::stone);
        prop("metal_scrap", Block.box(0, 0, 0, 16, 6, 16), MapBlocks::metal);
        prop("radiator", Block.box(0, 0, 12, 16, 14, 16), MapBlocks::metal);
        prop("wooden_crate", Shapes.block(), MapBlocks::wood);
        prop("buffer_stop", Block.box(0, 0, 1, 16, 13, 16), MapBlocks::metal);
        prop("valve", Block.box(3, 3, 4, 13, 13, 16), p -> metal(p).noCollision());
        vehicle("bunk_bed", 2, 1, 2, new double[][] {{1, 0, 1, 31, 30, 15}});

        prop("trash_bin", Block.box(3, 0, 3, 13, 16, 13), MapBlocks::metal);
        prop("wheelie_bin", Block.box(2, 0, 2, 14, 16, 15), MapBlocks::soft);
        prop("trash_bags", Block.box(1, 0, 1, 15, 7, 15), MapBlocks::soft);
        prop("litter", Block.box(0, 0, 0, 16, 1, 16), p -> soft(p).noCollision());
        prop("cardboard_boxes", Block.box(1, 0, 1, 15, 13, 15), MapBlocks::soft);
        prop("firewood_pile", Block.box(0, 0, 1, 16, 14, 15), MapBlocks::wood);
        prop("plank_stack", Block.box(0, 0, 2, 16, 10, 14), MapBlocks::wood);
        prop("old_tire", Block.box(1, 0, 1, 15, 4, 15), MapBlocks::soft);
        prop("tire_pile", Block.box(0, 0, 0, 16, 11, 16), MapBlocks::soft);
        prop("burn_barrel", Block.box(2, 0, 2, 14, 14, 14), MapBlocks::metal);
        prop("shopping_cart", Block.box(3, 0, 0, 13, 15, 16), MapBlocks::metal);
        prop("mattress", Block.box(0, 0, 1, 16, 5, 15), MapBlocks::soft);
        prop("jerry_cans", Block.box(1, 0, 3, 15, 9, 13), MapBlocks::metal);
        prop("traffic_cone", Block.box(3, 0, 3, 13, 12, 13), MapBlocks::soft);
        prop("washing_machine", Block.box(1, 0, 1, 15, 15, 15), MapBlocks::metal);
        prop("paint_buckets", Block.box(1, 0, 2, 15, 7, 14), MapBlocks::metal);
        prop("brick_pallet", Block.box(0, 0, 0, 16, 13, 16), MapBlocks::stone);
        prop("lamp_post", Block.box(6, 0, 6, 10, 16, 10), MapBlocks::metal);
        prop("street_lamp", Block.box(4, 0, 0, 12, 12, 16), p -> metal(p).lightLevel(state -> 15));
        prop("broken_street_lamp", Block.box(4, 0, 0, 12, 12, 16), MapBlocks::metal);
        prop("flood_light", Block.box(0, 0, 4, 16, 14, 12), p -> metal(p).lightLevel(state -> 15));
        prop("broken_flood_light", Block.box(0, 0, 4, 16, 14, 12), MapBlocks::metal);
        prop("wall_lamp", Block.box(4, 3, 9, 12, 13, 16), p -> metal(p).lightLevel(state -> 12).noCollision());
        prop("broken_wall_lamp", Block.box(4, 3, 9, 12, 13, 16), p -> metal(p).noCollision());
        prop("hanging_lamp", Block.box(2, 4, 2, 14, 16, 14), p -> metal(p).lightLevel(state -> 14).noCollision());
        prop("broken_hanging_lamp", Block.box(2, 4, 2, 14, 16, 14), p -> metal(p).noCollision());
        prop("emergency_light", Block.box(4, 5, 11, 12, 11, 16), p -> metal(p).lightLevel(state -> 6).noCollision());
        prop("broken_emergency_light", Block.box(4, 5, 11, 12, 11, 16), p -> metal(p).noCollision());
        prop("floor_lamp", Block.box(4, 0, 4, 12, 16, 12), p -> metal(p).lightLevel(state -> 11));
        prop("broken_floor_lamp", Block.box(4, 0, 4, 12, 16, 12), MapBlocks::metal);
        prop("ibc_tote", Shapes.block(), MapBlocks::metal);
        prop("dirty_ibc_tote", Shapes.block(), MapBlocks::metal);
        prop("armchair", Shapes.or(Block.box(1, 0, 1, 15, 8, 15), Block.box(1, 8, 11, 15, 16, 15)), MapBlocks::soft);
        prop("dining_table", Block.box(0, 0, 0, 16, 13, 16), MapBlocks::wood);
        prop("wooden_chair", Shapes.or(Block.box(3, 0, 3, 13, 8, 13), Block.box(3, 8, 11, 13, 16, 13)), MapBlocks::wood);
        prop("coffee_table", Block.box(0, 0, 2, 16, 8, 14), MapBlocks::wood);
        prop("kitchen_counter", Block.box(0, 0, 2, 16, 15, 16), MapBlocks::wood);
        prop("kitchen_sink", Block.box(0, 0, 2, 16, 16, 16), MapBlocks::wood);
        prop("stove", Block.box(1, 0, 2, 15, 15, 16), MapBlocks::metal);
        prop("television", Block.box(0, 0, 2, 16, 15, 15), MapBlocks::wood);
        prop("toilet", Block.box(3, 0, 2, 13, 15, 16), MapBlocks::stone);
        prop("washbasin", Block.box(2, 0, 5, 14, 14, 16), MapBlocks::stone);
        prop("filing_cabinet", Block.box(2, 0, 2, 14, 16, 16), MapBlocks::metal);
        prop("dresser", Block.box(0, 0, 4, 16, 14, 16), MapBlocks::wood);
        for (String name : List.of("red_drum", "yellow_drum", "green_drum")) {
            prop(name, Block.box(2, 0, 2, 14, 16, 14), MapBlocks::metal);
        }
        prop("wooden_barrel", Block.box(2, 0, 2, 14, 16, 14), MapBlocks::wood);
        prop("drum_pallet", Shapes.block(), MapBlocks::metal);
        prop("power_pole", Block.box(5, 0, 5, 11, 16, 11), MapBlocks::wood);
        prop("power_pole_top", Shapes.or(Block.box(5, 0, 5, 11, 16, 11), Block.box(0, 8, 6, 16, 11, 10)), MapBlocks::wood);
        prop("power_pole_transformer", Shapes.or(Block.box(5, 0, 5, 11, 16, 11), Block.box(3, 1, 0, 13, 14, 6)), MapBlocks::wood);
        prop("power_line", Block.box(0, 11, 0, 16, 13, 16), p -> p.strength(1).sound(SoundType.METAL).noCollision());
        prop("low_power_line", Block.box(0, 3, 0, 16, 5, 16), p -> p.strength(1).sound(SoundType.METAL).noCollision());
        prop("fallen_leaves", Block.box(0, 0, 0, 16, 1, 16), p -> p.instabreak().sound(SoundType.GRASS).noCollision());
        prop("tree_stump", Block.box(2, 0, 2, 14, 9, 14), MapBlocks::wood);
        prop("sandbags", Block.box(0, 0, 3, 16, 13, 13), p -> p.strength(1).sound(SoundType.SAND));
        prop("turnstile", Shapes.or(Block.box(0, 0, 1, 6, 15, 15), Block.box(6, 9, 7, 16, 11, 9)), MapBlocks::metal);
        prop("bollard", Block.box(2, 0, 2, 14, 13, 14), MapBlocks::metal);
        prop("park_bench", Shapes.or(Block.box(0, 0, 3, 16, 8, 13), Block.box(0, 8, 11, 16, 16, 14)), MapBlocks::wood);
        prop("headstone", Block.box(1, 0, 4, 15, 15, 13), MapBlocks::stone);
        prop("mine_cart", Block.box(0, 0, 0, 16, 14, 16), MapBlocks::metal);

        plant("dead_grass", 9, false);
        plant("tall_dead_grass", 15, false);
        plant("weeds", 8, false);
        plant("brambles", 14, true);
        // width, length, height in blocks and what stands in the way; the scripts read these lines
        vehicle("burnt_car", 2, 4, 2, new double[][] {{2, 0, 1, 30, 13, 63}, {4, 13, 19, 28, 24, 49}});
        vehicle("abandoned_car", 2, 4, 2, new double[][] {{2, 0, 1, 30, 13, 63}, {4, 13, 19, 28, 24, 49}});
        vehicle("pickup_wreck", 2, 5, 2, new double[][] {{1, 0, 1, 31, 15, 79}, {3, 15, 20, 29, 29, 43}, {1, 15, 44, 31, 20, 79}});
        vehicle("van_wreck", 2, 5, 3, new double[][] {{1, 0, 1, 31, 18, 79}, {1, 18, 12, 31, 38, 79}});
        vehicle("truck_wreck", 3, 7, 3, new double[][] {{3, 0, 2, 45, 22, 110}, {4, 22, 14, 44, 40, 40}, {3, 22, 44, 45, 34, 110}});
        vehicle("forklift_wreck", 2, 3, 3, new double[][] {{4, 0, 16, 28, 18, 47}, {4, 18, 18, 28, 37, 42}, {6, 0, 10, 26, 40, 16}, {8, 0, 0, 24, 3, 10}});

        vehicle("tanker_wreck", 3, 9, 3, new double[][] {{3, 0, 2, 45, 22, 142}, {4, 22, 14, 44, 40, 40}, {4, 22, 46, 44, 46, 142}});
        // what the army left
        vehicle("battle_tank_wreck", 3, 9, 3, new double[][] {{1, 0, 38, 47, 17, 144}, {6, 17, 40, 42, 23, 144}, {8, 23, 50, 40, 36, 118}, {20, 24, 0, 28, 32, 58}, {12, 36, 68, 37, 47, 103}});
        vehicle("troop_carrier_wreck", 3, 8, 3, new double[][] {{1, 0, 4, 47, 16, 120}, {4, 16, 4, 44, 31, 120}, {9, 31, 20, 43, 39, 106}, {10, 9, 119, 46, 28, 128}});
        vehicle("scout_car_wreck", 2, 5, 2, new double[][] {{1, 0, 2, 31, 15, 80}, {3, 15, 4, 29, 20, 80}, {4, 20, 28, 28, 32, 60}});
        vehicle("field_gun", 3, 6, 2, new double[][] {{4, 0, 26, 44, 18, 52}, {9, 16, 26, 39, 28, 36}, {18, 13, 0, 31, 26, 58}, {2, 0, 50, 46, 8, 94}});
        vehicle("helicopter_wreck", 3, 8, 3, new double[][] {{8, 0, 4, 40, 33, 98}, {5, 0, 30, 43, 2, 86}, {11, 33, 48, 37, 42, 97}, {13, 8, 98, 35, 30, 124}, {4, 43, 42, 44, 47, 88}});
        vehicle("helicopter_tail", 2, 7, 3, new double[][] {{8, 0, 0, 24, 17, 88}, {4, 9, 79, 28, 12, 90}, {14, 14, 80, 21, 46, 110}});
        vehicle("rotor_blade", 1, 5, 1, new double[][] {{4, 0, 0, 12, 3, 50}, {4, 0, 50, 12, 13, 79}});
        vehicle("camp_bed", 1, 2, 1, new double[][] {{1, 0, 1, 15, 8, 31}});
        prop("tank_trap", Block.box(2, 0, 2, 14, 14, 14), MapBlocks::metal);
        prop("ammo_crates", Block.box(0, 0, 1, 16, 10, 15), MapBlocks::wood);
        prop("artillery_shells", Block.box(0, 0, 0, 16, 14, 16), MapBlocks::metal);
        prop("shell_casings", Block.box(1, 0, 1, 15, 2, 15), p -> p.instabreak().sound(SoundType.METAL).noCollision());
        prop("field_radio", Block.box(1, 0, 3, 15, 11, 14), MapBlocks::metal);
        prop("camo_net", Block.box(0, 15, 0, 16, 16, 16), p -> soft(p).noCollision());
        add("scorched_earth", p -> new Block(p.strength(0.6F).sound(SoundType.GRAVEL)));
        add("tent_canvas", p -> new Block(soft(p)));
        add("tent_canvas_slab", p -> new SlabBlock(soft(p)));
        add("tent_canvas_stairs", p -> new StairBlock(get("tent_canvas").defaultBlockState(), soft(p)));

        vehicle("sofa", 2, 1, 1, new double[][] {{1, 0, 1, 31, 8, 15}, {1, 8, 11, 31, 16, 15}});
        vehicle("single_bed", 1, 2, 1, new double[][] {{0, 0, 0, 16, 9, 32}});
        vehicle("bathtub", 1, 2, 1, new double[][] {{1, 0, 1, 15, 10, 31}});
        vehicle("fridge", 1, 1, 2, new double[][] {{1, 0, 2, 15, 30, 16}});
        vehicle("lockers", 1, 1, 2, new double[][] {{0, 0, 5, 16, 31, 16}});
        vehicle("bookcase", 1, 1, 2, new double[][] {{0, 0, 7, 16, 31, 16}});
        vehicle("wardrobe", 2, 1, 2, new double[][] {{1, 0, 4, 31, 31, 16}});
        vehicle("dumpster", 3, 2, 2, new double[][] {{1, 0, 3, 47, 19, 29}, {1, 19, 12, 47, 24, 29}});

        // how many blocks from the middle to the side and how thick the wall is; scripts/rounds.py has the same
        round("round_steel_3", 3, 0, MapBlocks::metal);
        round("round_steel_5", 5, 0, MapBlocks::metal);
        round("round_steel_7", 7, 0, MapBlocks::metal);
        round("round_steel_9", 9, 0, MapBlocks::metal);
        round("round_rusted_5", 5, 0, MapBlocks::metal);
        round("round_rusted_7", 7, 0, MapBlocks::metal);
        round("round_rusted_9", 9, 0, MapBlocks::metal);
        round("round_blue_5", 5, 0, MapBlocks::metal);
        round("round_concrete_6", 6, 14, MapBlocks::stone);
        round("round_white_brick_2", 2, 10, MapBlocks::stone);
        round("round_white_brick_4", 4, 12, MapBlocks::stone);
        round("round_white_brick_5", 5, 12, MapBlocks::stone);
        round("round_painted_brick_4", 4, 12, MapBlocks::stone);
        round("round_painted_brick_5", 5, 12, MapBlocks::stone);
        round("round_brick_2", 2, 10, MapBlocks::stone);
        round("round_brick_3", 3, 10, MapBlocks::stone);
        round("round_brick_4", 4, 12, MapBlocks::stone);
        round("round_stone_4", 4, 12, MapBlocks::stone);

        plant("nettles", 13, false);
        plant("thistles", 14, false);
        plant("ferns", 11, false);
        plant("reeds", 15, false);
        plant("dry_fern", 10, false);
        plant("bare_shrub", 14, false);
        // without random ticks it never spreads
        add("ivy", p -> new VineBlock(p.replaceable().noCollision().strength(0.2F).sound(SoundType.VINE)));

        // Tier 2 - Modern Downtown & Streetscape (18)
        prop("bike_rack", Block.box(1, 0, 4, 15, 12, 12), MapBlocks::metal);
        prop("parking_meter", Block.box(5, 0, 5, 11, 15, 11), MapBlocks::metal);
        prop("newspaper_box", Block.box(3, 0, 3, 13, 15, 13), MapBlocks::metal);
        prop("bus_stop_sign", Block.box(4, 0, 6, 12, 16, 10), MapBlocks::metal);
        prop("planter_box_modern", Block.box(1, 0, 2, 15, 13, 14), MapBlocks::stone);
        prop("bench_backless", Block.box(0, 0, 3, 16, 8, 13), MapBlocks::wood);
        prop("cafe_table", Shapes.or(Block.box(4, 0, 4, 12, 12, 12), Block.box(1, 11, 1, 15, 13, 15)), MapBlocks::metal);
        prop("cafe_chair", Shapes.or(Block.box(4, 0, 4, 12, 8, 12), Block.box(4, 8, 11, 12, 14, 13)), MapBlocks::metal);
        vehicle("street_kiosk_atm", 1, 1, 2, new double[][] {{1, 0, 2, 15, 29, 14}});
        vehicle("vending_machine", 1, 1, 2, new double[][] {{1, 0, 2, 15, 30, 14}});
        prop("mailbox_drop", Block.box(3, 0, 4, 13, 14, 12), MapBlocks::metal);
        prop("fire_hydrant", Block.box(4, 0, 4, 12, 13, 12), MapBlocks::metal);
        prop("utility_box_street", Block.box(2, 0, 3, 14, 14, 13), MapBlocks::metal);
        prop("ac_condenser", Block.box(1, 0, 3, 15, 13, 13), MapBlocks::metal);
        prop("scaffolding_pole", Block.box(1, 0, 2, 15, 16, 14), MapBlocks::metal);
        vehicle("dumpster_lid_prop", 2, 1, 2, new double[][] {{1, 0, 1, 31, 19, 15}});
        prop("security_camera_pole", Block.box(5, 0, 2, 11, 14, 11), MapBlocks::metal);
        prop("crosswalk_signal", Block.box(5, 0, 4, 11, 15, 11), MapBlocks::metal);

        // Tier 3 - Metro & Transit (9)
        vehicle("metro_ticket_kiosk", 1, 1, 2, new double[][] {{2, 0, 2, 14, 30, 14}});
        prop("metro_map_board", Block.box(1, 0, 6, 15, 15, 10), MapBlocks::metal);
        vehicle("metro_bench_double", 2, 1, 1, new double[][] {{1, 0, 2, 31, 13, 14}});
        prop("metro_trash_pair", Block.box(1, 0, 4, 15, 14, 12), MapBlocks::metal);
        prop("payphone_booth", Block.box(3, 2, 4, 13, 15, 12), MapBlocks::metal);
        prop("cable_tray_wall", Block.box(0, 6, 5, 16, 10, 16), MapBlocks::metal);
        prop("tunnel_fan_unit", Block.box(2, 2, 2, 14, 16, 14), MapBlocks::metal);
        prop("third_rail_cover", Block.box(0, 0, 4, 16, 8, 12), MapBlocks::metal);
        prop("track_signal_light", Block.box(4, 0, 4, 12, 15, 12), MapBlocks::metal);

        // Tier 4 - Factory, Harbor, Dam & Quarry Industrial (14)
        prop("generator_portable", Block.box(2, 0, 4, 14, 11, 12), MapBlocks::metal);
        prop("welder_cart", Block.box(2, 0, 2, 14, 15, 14), MapBlocks::metal);
        prop("pallet_jack", Block.box(3, 0, 1, 13, 15, 15), MapBlocks::metal);
        prop("forklift_forks_prop", Block.box(1, 0, 1, 15, 14, 15), MapBlocks::wood);
        prop("oil_spill_tray", Block.box(1, 0, 1, 15, 15, 15), MapBlocks::metal);
        prop("pressure_gauge_stand", Block.box(4, 0, 4, 12, 15, 12), MapBlocks::metal);
        prop("toolbox_rolling", Block.box(2, 0, 3, 14, 14, 13), MapBlocks::metal);
        prop("workbench_vise", Block.box(1, 0, 2, 15, 12, 14), MapBlocks::wood);
        prop("life_ring_post", Block.box(4, 0, 5, 12, 16, 11), MapBlocks::metal);
        prop("mooring_bollard_heavy", Block.box(2, 0, 3, 14, 12, 13), MapBlocks::metal);
        prop("buoy_chain_coil", Block.box(2, 0, 2, 14, 6, 14), MapBlocks::metal);
        prop("cargo_straps_rack", Block.box(1, 0, 3, 15, 14, 13), MapBlocks::metal);
        prop("concrete_pipe_small", Block.box(2, 0, 1, 14, 13, 15), MapBlocks::stone);
        prop("flood_barrier_sandbag", Block.box(1, 0, 4, 15, 8, 12), p -> p.strength(1).sound(SoundType.SAND));

        // Tier 5 - Interior, Office & Military Tactical (14)
        vehicle("office_desk_modern", 2, 1, 1, new double[][] {{1, 0, 2, 31, 12, 14}});
        prop("office_chair_mesh", Shapes.or(Block.box(3, 0, 3, 13, 8, 13), Block.box(4, 8, 11, 12, 15, 13)), MapBlocks::metal);
        prop("computer_monitor", Block.box(1, 0, 3, 15, 9, 11), MapBlocks::metal);
        vehicle("server_rack_half", 1, 1, 2, new double[][] {{2, 0, 1, 14, 31, 15}});
        prop("water_cooler", Block.box(4, 0, 4, 12, 16, 12), MapBlocks::metal);
        prop("coffee_machine", Block.box(3, 0, 3, 13, 11, 13), MapBlocks::metal);
        prop("microwave_oven", Block.box(1, 0, 3, 15, 8, 13), MapBlocks::metal);
        prop("whiteboard_stand", Block.box(1, 0, 5, 15, 15, 11), MapBlocks::metal);
        prop("cot_folding", Block.box(2, 0, 0, 14, 8, 16), MapBlocks::soft);
        prop("ammo_can_open", Block.box(3, 0, 4, 13, 12, 13), MapBlocks::metal);
        prop("radio_antenna_tripod", Block.box(3, 0, 3, 13, 16, 13), MapBlocks::metal);
        prop("medical_cart", Block.box(2, 0, 3, 14, 14, 13), MapBlocks::metal);
        prop("generator_solar_panel", Block.box(1, 0, 2, 15, 12, 14), MapBlocks::metal);
        prop("weapon_rack_wall", Block.box(1, 1, 9, 15, 15, 15), MapBlocks::metal);

        // Tier 6 - Expanded Furniture, Shelving, Seating & Planters (37)
        vehicle("bookshelf_tall_oak", 1, 1, 2, new double[][] {{1, 0, 8, 15, 31, 15}});
        prop("bookshelf_low_modern", Block.box(1, 0, 6, 15, 10, 15), MapBlocks::wood);
        prop("bookshelf_corner", Block.box(2, 0, 2, 15, 15, 15), MapBlocks::wood);
        prop("wire_rack_shelf", Block.box(2, 0, 4, 14, 16, 12), MapBlocks::metal);
        vehicle("industrial_rack_tall", 1, 1, 2, new double[][] {{1, 0, 3, 15, 31, 13}});
        vehicle("display_shelf_glass", 1, 1, 2, new double[][] {{1, 0, 4, 15, 30, 12}});
        prop("wall_floating_shelf", Block.box(1, 7, 10, 15, 14, 16), MapBlocks::wood);
        prop("spice_kitchen_shelf", Block.box(1, 4, 10, 15, 14, 16), MapBlocks::wood);
        vehicle("executive_desk", 2, 1, 1, new double[][] {{1, 0, 1, 31, 13, 15}});
        vehicle("writing_desk_wood", 2, 1, 1, new double[][] {{2, 0, 2, 30, 12, 14}});
        prop("conference_table_end", Block.box(1, 0, 0, 15, 13, 15), MapBlocks::wood);
        prop("conference_table_mid", Block.box(1, 0, 0, 15, 13, 16), MapBlocks::wood);
        prop("drafting_table", Block.box(1, 0, 2, 15, 14, 14), MapBlocks::wood);
        prop("round_dining_table", Block.box(1, 0, 1, 15, 12, 15), MapBlocks::wood);
        prop("kitchen_island_block", Block.box(0, 0, 1, 16, 14, 15), MapBlocks::wood);
        prop("side_end_table", Block.box(3, 0, 3, 13, 9, 13), MapBlocks::metal);
        prop("nightstand_wood", Block.box(3, 0, 3, 13, 14, 13), MapBlocks::wood);
        vehicle("reception_counter", 2, 1, 1, new double[][] {{1, 0, 1, 31, 15, 15}});
        prop("sofa_modern_left", Shapes.or(Block.box(0, 0, 2, 16, 7, 14), Block.box(0, 7, 10, 16, 13, 15)), MapBlocks::soft);
        prop("sofa_modern_mid", Shapes.or(Block.box(0, 0, 2, 16, 7, 14), Block.box(0, 7, 10, 16, 13, 15)), MapBlocks::soft);
        prop("sofa_modern_right", Shapes.or(Block.box(0, 0, 2, 16, 7, 14), Block.box(0, 7, 10, 16, 13, 15)), MapBlocks::soft);
        vehicle("loveseat_leather", 2, 1, 1, new double[][] {{2, 0, 1, 30, 13, 15}});
        prop("sectional_corner", Block.box(0, 0, 1, 15, 13, 15), MapBlocks::soft);
        prop("ottoman_tufted", Block.box(2, 0, 2, 14, 7, 14), MapBlocks::soft);
        prop("bar_stool_chrome", Block.box(4, 0, 4, 12, 13, 12), MapBlocks::metal);
        prop("folding_chair_steel", Shapes.or(Block.box(4, 0, 3, 12, 8, 12), Block.box(4, 8, 11, 12, 14, 13)), MapBlocks::metal);
        prop("bench_waiting_room", Shapes.or(Block.box(0, 0, 3, 16, 7, 12), Block.box(0, 7, 10, 16, 13, 13)), MapBlocks::soft);
        prop("beanbag_chair", Block.box(2, 0, 2, 14, 11, 14), MapBlocks::soft);
        prop("lounge_chair_midcentury", Shapes.or(Block.box(2, 0, 3, 14, 7, 13), Block.box(3, 7, 10, 13, 13, 13)), MapBlocks::soft);
        prop("planter_round_concrete", Block.box(2, 0, 2, 14, 11, 14), MapBlocks::stone);
        prop("planter_tall_ceramic", Block.box(4, 0, 4, 12, 15, 12), MapBlocks::stone);
        prop("planter_window_box", Block.box(1, 0, 5, 15, 8, 11), MapBlocks::stone);
        prop("planter_corner_wood", Block.box(3, 0, 3, 14, 14, 14), MapBlocks::wood);
        prop("planter_hanging_fern", Block.box(3, 6, 3, 13, 16, 13), p -> soft(p).noCollision());
        prop("potted_monstera", Block.box(3, 0, 3, 13, 13, 13), MapBlocks::stone);
        prop("potted_ficus_tree", Block.box(3, 0, 3, 13, 16, 13), MapBlocks::stone);
        prop("potted_snake_plant", Block.box(4, 0, 4, 12, 14, 12), MapBlocks::stone);

        // Tier 7 - Sleek Modern Street, Metro, Office & Tactical (24)
        vehicle("ev_charger_station", 1, 1, 2, new double[][] {{3, 0, 4, 13, 29, 12}});
        vehicle("escooter_dock", 2, 1, 1, new double[][] {{1, 0, 4, 31, 12, 12}});
        vehicle("outdoor_heater", 1, 1, 2, new double[][] {{1, 0, 1, 15, 31, 15}});
        prop("menu_aframe", Block.box(3, 0, 4, 13, 14, 12), MapBlocks::metal);
        vehicle("rooftop_skylight_unit", 2, 1, 1, new double[][] {{1, 0, 1, 31, 8, 15}});
        vehicle("flagpole_banner", 1, 1, 2, new double[][] {{1, 0, 5, 15, 31, 11}});
        vehicle("dumpster_compactor", 2, 2, 2, new double[][] {{1, 0, 1, 31, 27, 31}});
        vehicle("digital_arrival_sign", 2, 1, 1, new double[][] {{1, 7, 6, 31, 16, 10}});
        vehicle("fare_validator_post", 1, 1, 2, new double[][] {{4, 0, 4, 12, 21, 12}});
        vehicle("hand_sanitizer_stand", 1, 1, 2, new double[][] {{4, 0, 4, 12, 22, 12}});
        prop("laptop_open", Block.box(2, 0, 3, 14, 8, 13), MapBlocks::metal);
        prop("lcd_monitor", Block.box(1, 0, 6, 15, 11, 11), MapBlocks::metal);
        prop("desktop_tower_modern", Block.box(4, 0, 3, 12, 13, 13), MapBlocks::metal);
        prop("printer_copier", Block.box(2, 0, 3, 14, 13, 13), MapBlocks::metal);
        prop("router_wifi_wall", Block.box(4, 4, 11, 12, 12, 15), MapBlocks::metal);
        prop("smart_speaker_hub", Block.box(5, 0, 5, 11, 6, 11), MapBlocks::soft);
        prop("mini_fridge_glass", Block.box(3, 0, 3, 13, 13, 13), MapBlocks::metal);
        prop("sink_modern_vanity", Block.box(1, 5, 4, 15, 16, 15), MapBlocks::stone);
        prop("trash_can_pedal", Block.box(4, 0, 4, 12, 12, 12), MapBlocks::metal);
        vehicle("coat_rack_modern", 1, 1, 2, new double[][] {{3, 0, 3, 13, 29, 13}});
        prop("hard_case_pelican", Block.box(1, 0, 3, 15, 5, 13), MapBlocks::metal);
        prop("drone_crate", Block.box(2, 0, 3, 14, 9, 13), MapBlocks::metal);
        vehicle("portable_light_tower", 1, 1, 2, new double[][] {{1, 0, 2, 15, 31, 14}});
        vehicle("tactical_map_table", 2, 1, 1, new double[][] {{1, 0, 1, 31, 13, 15}});
    }

    private static void add(String name, Function<Properties, Block> maker) {
        MAKERS.put(name, maker);
    }

    private static void prop(String name, VoxelShape north, Function<Properties, Properties> material) {
        add(name, p -> new PropBlock(north, material.apply(p).noOcclusion()));
    }

    private static void vehicle(String name, int width, int length, int height, double[][] boxes) {
        add(name, p -> new VehicleBlock(width, length, height, boxes, metal(p).noOcclusion().pushReaction(PushReaction.IMMOVEABLE)));
    }

    private static void round(String name, int radius, int thickness, Function<Properties, Properties> material) {
        add(name, p -> new RoundBlock(radius, thickness, material.apply(p).noOcclusion().pushReaction(PushReaction.IMMOVEABLE)));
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

    private static Properties soft(Properties p) {
        return p.strength(0.6F).sound(SoundType.WOOL);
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
