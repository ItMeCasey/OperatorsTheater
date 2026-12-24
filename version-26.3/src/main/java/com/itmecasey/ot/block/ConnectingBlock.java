package com.itmecasey.ot.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;

/** Pipes, ducts and branches: reach out to their own kind, and to the block they were placed against. */
public class ConnectingBlock extends PipeBlock {
    public ConnectingBlock(float size, Properties properties) {
        super(size, properties);
        BlockState none = stateDefinition.any();
        for (Direction side : Direction.values()) {
            none = none.setValue(PROPERTY_BY_DIRECTION.get(side), false);
        }
        registerDefaultState(none);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, EAST, SOUTH, WEST, UP, DOWN);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockGetter level = context.getLevel();
        BlockState state = defaultBlockState();
        for (Direction side : Direction.values()) {
            boolean against = side == context.getClickedFace().getOpposite();
            state = state.setValue(PROPERTY_BY_DIRECTION.get(side), against || level.getBlockState(context.getClickedPos().relative(side)).is(this));
        }
        return state;
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction side, BlockPos other, BlockState neighbor, RandomSource random) {
        // it lets go of its own kind only: what holds it to a wall or to other blocks stays
        return neighbor.is(this) ? state.setValue(PROPERTY_BY_DIRECTION.get(side), true) : neighbor.isAir() ? state.setValue(PROPERTY_BY_DIRECTION.get(side), false) : state;
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState turned = state;
        for (Direction side : Direction.Plane.HORIZONTAL) {
            turned = turned.setValue(PROPERTY_BY_DIRECTION.get(rotation.rotate(side)), state.getValue(PROPERTY_BY_DIRECTION.get(side)));
        }
        return turned;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState turned = state;
        for (Direction side : Direction.Plane.HORIZONTAL) {
            turned = turned.setValue(PROPERTY_BY_DIRECTION.get(mirror.mirror(side)), state.getValue(PROPERTY_BY_DIRECTION.get(side)));
        }
        return turned;
    }
}
