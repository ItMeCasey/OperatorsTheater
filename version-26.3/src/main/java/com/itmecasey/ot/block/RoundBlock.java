package com.itmecasey.ot.block;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A layer of a round wall several blocks wide with 16 sides: a tank, a tower, a chimney. It is made in quarters; FACING is the quarter and PART the place in it: how far
 * to the right of the middle, and ten for every block outward after the first. The models come from {@code scripts/rounds.py}, which knows the same places.
 */
public final class RoundBlock extends Block {
    public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final IntegerProperty PART = IntegerProperty.create("part", 0, 89);
    private final int radius;
    private final int thickness;
    private final VoxelShape[] parts = new VoxelShape[90];
    private final Map<Direction, VoxelShape>[] shapes;

    /** The radius is in blocks beside the one in the middle, the thickness of the wall in sixteenths; 0 is a filled one. */
    @SuppressWarnings("unchecked")
    public RoundBlock(int radius, int thickness, Properties properties) {
        super(properties);
        this.radius = radius;
        this.thickness = thickness;
        shapes = new Map[parts.length];
        for (int part = 0; part < parts.length; part++) {
            parts[part] = part % 10 <= radius && part / 10 < radius ? shape(part % 10, -part / 10 - 1) : Shapes.empty();
            shapes[part] = Shapes.rotateHorizontal(parts[part]);
        }
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(PART, radius * 10 - 10));
    }

    private static boolean inside(double x, double z, double reach) {
        for (int side = 0; side < 16; side++) {
            if (x * Math.cos(side * Math.PI / 8) + z * Math.sin(side * Math.PI / 8) > reach + 1.0E-6) {
                return false;
            }
        }
        return true;
    }

    /** What stands in the way in one block, in rows two sixteenths wide; empty if the wall does not touch it or fills it with plain cubes. */
    private VoxelShape shape(int right, int back) {
        double reach = radius * 16 + 8;
        double middleX = right * 16;
        double middleZ = back * 16;
        boolean full = true;
        boolean within = thickness > 0;
        for (int corner = 0; corner < 4; corner++) {
            double x = middleX + (corner % 2 * 16 - 8);
            double z = middleZ + (corner / 2 * 16 - 8);
            full &= inside(x, z, reach - 1);
            within &= inside(x, z, reach - thickness);
        }
        if (full && (thickness == 0 || within)) {
            return Shapes.empty();
        }
        VoxelShape shape = Shapes.empty();
        for (int x = 0; x < 8; x++) {
            int from = -1;
            for (int z = 0; z <= 8; z++) {
                double px = middleX + x * 2 - 7;
                double pz = middleZ + z * 2 - 7;
                boolean wall = z < 8 && inside(px, pz, reach) && (thickness == 0 || !inside(px, pz, reach - thickness));
                if (wall) {
                    from = from < 0 ? z : from;
                } else if (from >= 0) {
                    shape = Shapes.or(shape, box(x * 2, 0, from * 2, x * 2 + 2, 16, z * 2));
                    from = -1;
                }
            }
        }
        return shape.optimize();
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    /** Where a block is, seen from the middle. */
    private static BlockPos offset(BlockState state) {
        Direction facing = state.getValue(FACING);
        int part = state.getValue(PART);
        return BlockPos.ZERO.relative(facing, part / 10 + 1).relative(facing.getClockWise(), part % 10);
    }

    private List<BlockState> layer() {
        List<BlockState> out = new ArrayList<>();
        for (Direction facing : Direction.Plane.HORIZONTAL) {
            for (int part = 0; part < parts.length; part++) {
                if (!parts[part].isEmpty()) {
                    out.add(defaultBlockState().setValue(FACING, facing).setValue(PART, part));
                }
            }
        }
        return out;
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // the side that is placed first looks at whoever places it
        BlockState state = defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
        BlockPos middle = context.getClickedPos().subtract(offset(state));
        for (BlockState other : layer()) {
            if (!context.getLevel().getBlockState(middle.offset(offset(other))).canBeReplaced()) {
                return null;
            }
        }
        return state;
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
        BlockPos middle = pos.subtract(offset(state));
        for (BlockState other : layer()) {
            if (other != state) {
                level.setBlockAndUpdate(middle.offset(offset(other)), other);
            }
        }
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
        BlockPos middle = pos.subtract(offset(state));
        for (BlockState other : layer()) {
            BlockPos at = middle.offset(offset(other));
            if (at.equals(pos) || level.getBlockState(at) != other) {
                continue;
            }
            if (other == defaultBlockState()) {
                // only this one drops the layer
                level.destroyBlock(at, !player.isCreative() && (!state.requiresCorrectToolForDrops() || player.getMainHandItem().isCorrectToolForDrops(state)), player);
            } else {
                level.setBlock(at, Blocks.AIR.defaultBlockState(), UPDATE_ALL | UPDATE_SUPPRESS_DROPS);
            }
        }
        return super.playerWillDestroy(level, pos, state, player);
    }

    /** No top and bottom between two layers. */
    @Override
    protected boolean skipRendering(BlockState state, BlockState neighbor, Direction direction) {
        return direction.getAxis().isVertical() && neighbor.getBlock() instanceof RoundBlock other && other.radius == radius && other.thickness == thickness
            && neighbor.getValue(FACING) == state.getValue(FACING) && neighbor.getValue(PART).equals(state.getValue(PART));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int part = state.getValue(PART);
        return parts[part].isEmpty() ? Shapes.block() : shapes[part].get(state.getValue(FACING));
    }

    @Override
    protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return false;
    }
}
