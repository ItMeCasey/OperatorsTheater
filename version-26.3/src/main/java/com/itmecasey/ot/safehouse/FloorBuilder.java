package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.MapBlocks;
import com.itmecasey.ot.OtContent;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

/** Puts a floor into the world as its owner has it now: the rooms in their state, the doors and the stations. Only what differs is changed. */
final class FloorBuilder {
    /** The height of the floor blocks; rooms are 3 high above them. */
    static final int Y = 8;
    private static final int[][] SIDES = {{0, -1}, {0, 1}, {-1, 0}, {1, 0}};

    private enum State {
        SHUT, FILTHY, SWEPT, LIVED
    }

    private final Plan.Floor plan = Plan.floor();
    private final Catalog catalog;
    private final Home home;
    private final BlockPos origin;
    private final Map<BlockPos, BlockState> blocks = new LinkedHashMap<>();
    private final Map<Long, String> cells = new HashMap<>();
    private final Set<Long> used = new HashSet<>();

    private FloorBuilder(Catalog catalog, Home home, BlockPos origin) {
        this.catalog = catalog;
        this.home = home;
        this.origin = origin;
        plan.rooms().forEach((room, parts) -> parts.forEach(p -> {
            for (int x = p[0]; x <= p[1]; x++) {
                for (int z = p[2]; z <= p[3]; z++) {
                    cells.put(key(x, z), room);
                }
            }
        }));
    }

    static BlockPos origin(int plot) {
        return new BlockPos(plot % 64 * 256 + 8, Y, plot / 64 * 256 + 8);
    }

    private static long key(int x, int z) {
        return (long) x << 32 | z & 0xffffffffL;
    }

    private static int x(long key) {
        return (int) (key >> 32);
    }

    private static int z(long key) {
        return (int) key;
    }

    /** Where one comes in. */
    static BlockPos start(int plot) {
        int[] start = Plan.floor().start();
        return origin(plot).offset(start[0], 1, start[1]);
    }

    static void build(ServerLevel level, int plot, Catalog catalog, Home home) {
        FloorBuilder builder = new FloorBuilder(catalog, home, origin(plot));
        builder.rooms();
        builder.doorsAndWindows();
        builder.stations();
        builder.clutter();
        builder.blocks.forEach((pos, state) -> {
            if (level.getBlockState(pos) != state) {
                level.setBlock(pos, state, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_SUPPRESS_DROPS);
            }
        });
    }

    /** A flat that is shut shows nothing, but the corridor can always be walked. */
    private boolean walkable(String room) {
        return room.equals("corridor") || home.open(catalog, room);
    }

    private State state(String room) {
        if (!walkable(room)) {
            return State.SHUT;
        }
        boolean better = false;
        boolean done = true;
        for (Catalog.Station station : catalog.stations().values()) {
            if (home.hidden(station.id())) {
                continue;
            }
            int tier = home.tier(station.id());
            if (tier >= 2 && station.tier(tier).room().equals(room)) {
                better = true;
            }
            boolean belongs = room.equals("corridor") || station.tiers().getLast().room().equals(room);
            done &= !belongs || tier >= station.tiers().size();
        }
        boolean stations = catalog.stations().values().stream().anyMatch(s -> !home.hidden(s.id()) && s.tiers().getLast().room().equals(room));
        if (done && (stations || room.equals("corridor"))) {
            return State.LIVED;
        }
        return better || room.equals("corridor") && home.open(catalog, "corridor") ? State.SWEPT : State.FILTHY;
    }

    private static Block map(String name) {
        return MapBlocks.get(name);
    }

    private static Block own(String name) {
        return SafehouseBlocks.get(name);
    }

    private static Block floorOf(String room, State state) {
        return switch (room) {
            case "living", "bed" -> map(state == State.FILTHY ? "weathered_planks" : "wood_floor");
            case "kitchen", "bath", "sick" -> map(state == State.FILTHY ? "cracked_floor_tiles" : "floor_tiles");
            case "grow" -> map("packed_dirt");
            case "corridor", "shaft", "store" -> map("cracked_concrete");
            default -> map("stained_concrete");
        };
    }

    private static Block wallOf(String room, State state) {
        boolean peeling = state == State.FILTHY;
        String paper = switch (room) {
            case "living" -> "green";
            case "bed" -> "blue";
            case "workshop", "ammo" -> "ochre";
            case "sick", "grow" -> "pink";
            default -> null;
        };
        if (paper != null) {
            return own("sh_wallpaper_" + paper + (peeling ? "_peeling" : ""));
        }
        return map(switch (room) {
            case "kitchen", "bath" -> "wall_tiles";
            case "shaft" -> "factory_brick";
            default -> peeling ? "painted_brick" : "office_plaster";
        });
    }

    private void set(int x, int y, int z, BlockState state) {
        blocks.put(origin.offset(x, y, z), state);
    }

    private void rooms() {
        Map<Long, String> walls = new HashMap<>();
        cells.forEach((cell, room) -> {
            int x = x(cell);
            int z = z(cell);
            State state = state(room);
            set(x, 0, z, floorOf(room, state).defaultBlockState());
            set(x, 4, z, map("stained_concrete").defaultBlockState());
            // a shut room is filled with its own walls, so that nothing of it is seen
            for (int y = 1; y <= 3; y++) {
                set(x, y, z, state == State.SHUT ? map("painted_brick").defaultBlockState() : Blocks.AIR.defaultBlockState());
            }
            for (int i = -1; i <= 1; i++) {
                for (int j = -1; j <= 1; j++) {
                    long next = key(x + i, z + j);
                    // a wall between two rooms takes the look of the one that is open
                    if (!cells.containsKey(next) && (state != State.SHUT || !walls.containsKey(next))) {
                        walls.put(next, room);
                    }
                }
            }
        });
        walls.forEach((cell, room) -> {
            State state = state(room);
            Block block = state == State.SHUT ? map("painted_brick") : wallOf(room, state);
            for (int y = 0; y <= 4; y++) {
                set(x(cell), y, z(cell), block.defaultBlockState());
            }
        });
    }

    private void doorsAndWindows() {
        for (Plan.Door door : plan.doors()) {
            boolean open = walkable(door.a()) && walkable(door.b());
            used.add(key(door.x(), door.z()));
            for (int[] side : SIDES) {
                used.add(key(door.x() + side[0], door.z() + side[1]));
            }
            for (int y = 1; y <= 2; y++) {
                set(door.x(), y, door.z(), (open ? Blocks.AIR : own("sh_boarded_door")).defaultBlockState());
            }
            set(door.x(), 0, door.z(), map("stained_concrete").defaultBlockState());
        }
        for (Plan.Window window : plan.windows()) {
            State state = state(window.room());
            if (state != State.SHUT) {
                String name = state == State.FILTHY ? "sh_window_boards" : state == State.SWEPT ? "sh_window_tight" : "sh_window_curtain";
                set(window.x(), 2, window.z(), own(name).defaultBlockState());
            }
        }
    }

    /** From the model's left toward its right, seen from the front. */
    static Direction right(Direction facing) {
        return facing.getCounterClockWise();
    }

    private void stations() {
        for (Plan.Spot spot : plan.stations()) {
            Direction facing = Direction.byName(spot.facing());
            BlockPos at = new BlockPos(spot.x(), 1, spot.z());
            used.add(key(spot.x(), spot.z()));
            used.add(key(spot.x() + right(facing).getStepX(), spot.z() + right(facing).getStepZ()));
            if (state(spot.room()) == State.SHUT) {
                continue;
            }
            switch (spot.station()) {
                case "terminal" -> set(at.getX(), 1, at.getZ(), with(OtContent.TERMINAL.defaultBlockState(), "facing", facing.getSerializedName()));
                case "telephone" -> other("oe:telephone", at, facing, null);
                case "workbench" -> other("oa:gunsmith_workbench", at, facing, "left");
                default -> station(spot, at, facing);
            }
        }
    }

    /** A block of another mod, when that mod is there. */
    private void other(String id, BlockPos at, Direction facing, String half) {
        BuiltInRegistries.BLOCK.getOptional(Identifier.parse(id)).ifPresent(block -> {
            BlockState state = with(block.defaultBlockState(), "facing", facing.getSerializedName());
            if (half == null) {
                set(at.getX(), at.getY(), at.getZ(), state);
                return;
            }
            set(at.getX(), at.getY(), at.getZ(), with(state, "half", "left"));
            BlockPos next = at.relative(right(facing));
            set(next.getX(), next.getY(), next.getZ(), with(state, "half", "right"));
        });
    }

    private static BlockState with(BlockState state, String property, String value) {
        Property<?> found = state.getBlock().getStateDefinition().getProperty(property);
        return found == null ? state : set(state, found, value);
    }

    private static <T extends Comparable<T>> BlockState set(BlockState state, Property<T> property, String value) {
        return property.getValue(value).map(v -> state.setValue(property, v)).orElse(state);
    }

    private void station(Plan.Spot spot, BlockPos at, Direction facing) {
        boolean bench = spot.station().equals("range_bench");
        String station = bench ? "range" : spot.station();
        int tier = home.tier(station);
        if (home.hidden(station) || tier == 0 || bench && tier < 2 || !catalog.stations().containsKey(station)
            || !catalog.stations().get(station).tier(tier).room().equals(spot.room())) {
            return;
        }
        String name = "safehouse_" + (bench ? "range_bench" : station + "_" + tier);
        if (!(own(name) instanceof StationBlock block)) {
            return;
        }
        Plan.Model model = block.model();
        BlockPos anchor = at.relative(right(facing), model.anchor()[0]).above(model.anchor()[1]);
        for (int part = 0; part < model.parts().size(); part++) {
            int[] offset = model.parts().get(part).at();
            BlockPos pos = anchor.relative(right(facing), offset[0]).above(offset[1]).relative(facing, offset[2]);
            used.add(key(pos.getX(), pos.getZ()));
            set(pos.getX(), pos.getY(), pos.getZ(), block.defaultBlockState().setValue(StationBlock.FACING, facing).setValue(StationBlock.PART, part));
        }
    }

    /** Lamps, and what lies around in a room nobody has swept. */
    private void clutter() {
        List<String> junk = List.of("concrete_rubble", "trash_bags", "cardboard_boxes", "brick_rubble", "trash_bin");
        plan.rooms().keySet().forEach(room -> {
            State state = state(room);
            if (state == State.SHUT) {
                return;
            }
            List<Long> own = cells.entrySet().stream().filter(e -> e.getValue().equals(room)).map(Map.Entry::getKey).sorted().toList();
            if (state != State.FILTHY) {
                long middle = own.get(own.size() / 2);
                set(x(middle), 3, z(middle), map("hanging_lamp").defaultBlockState());
                if (state == State.LIVED && own.size() > 8) {
                    long other = own.get(own.size() / 5);
                    set(x(other), 3, z(other), map("hanging_lamp").defaultBlockState());
                }
                return;
            }
            // against a wall, out of the way of doors and stations
            List<Long> free = new ArrayList<>(own.stream().filter(cell -> !used.contains(cell)
                && java.util.Arrays.stream(SIDES).anyMatch(s -> !cells.containsKey(key(x(cell) + s[0], z(cell) + s[1])))).toList());
            if (room.equals("living") && !free.isEmpty()) {
                long lamp = free.removeFirst();
                set(x(lamp), 1, z(lamp), map("work_light").defaultBlockState());
            }
            if (room.equals("living") || room.equals("kitchen")) {
                return;
            }
            boolean corridor = room.equals("corridor");
            for (int i = 0, placed = 0; i < free.size() && placed < (corridor ? 10 : 2); i += 3, placed++) {
                set(x(free.get(i)), 1, z(free.get(i)), map(junk.get((i + room.length()) % junk.size())).defaultBlockState());
            }
        });
    }

    static Identifier dimension() {
        return Ids.id("safehouse");
    }
}
