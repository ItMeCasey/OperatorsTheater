package com.itmecasey.ot.block;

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
 * A wreck or a piece of furniture several blocks in size. Every block of it knows which part it is, counted from the front left bottom: to the right, then to the back,
 * then up. Parts without anything in them are not placed. FACING is where the front points.
 */
public final class VehicleBlock extends Block {
    public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
    /** The largest wreck has 81 parts. */
    public static final IntegerProperty PART = IntegerProperty.create("part", 0, 80);
    private final int width;
    private final int length;
    private final VoxelShape[] parts;
    private final Map<Direction, VoxelShape>[] shapes;

    /** Boxes are {from x, y, z, to x, y, z} in sixteenths of a block over the whole wreck, front to the north. */
    @SuppressWarnings("unchecked")
    public VehicleBlock(int width, int length, int height, double[][] boxes, Properties properties) {
        super(properties);
        this.width = width;
        this.length = length;
        parts = new VoxelShape[width * length * height];
        shapes = new Map[parts.length];
        for (int part = 0; part < parts.length; part++) {
            int x = part % width * 16;
            int y = part / (width * length) * 16;
            int z = part / width % length * 16;
            VoxelShape shape = Shapes.empty();
            for (double[] b : boxes) {
                double[] from = {Math.max(0, b[0] - x), Math.max(0, b[1] - y), Math.max(0, b[2] - z)};
                double[] to = {Math.min(16, b[3] - x), Math.min(16, b[4] - y), Math.min(16, b[5] - z)};
                if (from[0] < to[0] && from[1] < to[1] && from[2] < to[2]) {
                    shape = Shapes.or(shape, box(from[0], from[1], from[2], to[0], to[1], to[2]));
                }
            }
            parts[part] = shape;
            shapes[part] = Shapes.rotateHorizontal(shape);
        }
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(PART, 0));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    /** Where a part is, seen from the first one. */
    private BlockPos offset(int part, Direction facing) {
        return BlockPos.ZERO.relative(facing.getClockWise(), part % width).relative(facing.getOpposite(), part / width % length).above(part / (width * length));
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // the front points at whoever places it
        Direction facing = context.getHorizontalDirection().getOpposite();
        for (int part = 0; part < parts.length; part++) {
            BlockPos at = context.getClickedPos().offset(offset(part, facing));
            if (!parts[part].isEmpty() && !context.getLevel().getBlockState(at).canBeReplaced()) {
                return null;
            }
        }
        return defaultBlockState().setValue(FACING, facing);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
        for (int part = 1; part < parts.length; part++) {
            if (!parts[part].isEmpty()) {
                level.setBlockAndUpdate(pos.offset(offset(part, state.getValue(FACING))), state.setValue(PART, part));
            }
        }
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
        Direction facing = state.getValue(FACING);
        BlockPos first = pos.subtract(offset(Math.min(state.getValue(PART), parts.length - 1), facing));
        for (int part = 0; part < parts.length; part++) {
            BlockPos at = first.offset(offset(part, facing));
            if (at.equals(pos) || !level.getBlockState(at).equals(state.setValue(PART, part))) {
                continue;
            }
            if (part == 0) {
                // only this one drops the wreck, or an explosion would hand out one for each part
                level.destroyBlock(at, !player.isCreative() && (!state.requiresCorrectToolForDrops() || player.getMainHandItem().isCorrectToolForDrops(state)), player);
            } else {
                level.setBlock(at, Blocks.AIR.defaultBlockState(), UPDATE_ALL | UPDATE_SUPPRESS_DROPS);
            }
        }
        return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int part = state.getValue(PART);
        return part < parts.length && !parts[part].isEmpty() ? shapes[part].get(state.getValue(FACING)) : Shapes.block();
    }

    @Override
    protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return false;
    }
}
