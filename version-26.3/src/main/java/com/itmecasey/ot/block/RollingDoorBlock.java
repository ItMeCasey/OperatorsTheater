package com.itmecasey.ot.block;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A gate of any size: using one piece rolls all that hang together up or down. Only the roll at the top stays when it is up. */
public final class RollingDoorBlock extends PropBlock {
    public static final BooleanProperty OPEN = BlockStateProperties.OPEN;
    public static final BooleanProperty TOP = BooleanProperty.create("top");
    private static final int LARGEST = 128;
    private static final Map<Direction, VoxelShape> ROLLS = Shapes.rotateHorizontal(box(0, 8, 3, 16, 16, 12));
    /** Nothing to bump into, but still something to use to let the door down. */
    private static final Map<Direction, VoxelShape> SIDES = Shapes.rotateHorizontal(box(0, 0, 7, 1, 16, 8.6));

    public RollingDoorBlock(Properties properties) {
        super(box(0, 0, 7, 16, 16, 8.6), properties);
        registerDefaultState(defaultBlockState().setValue(OPEN, false).setValue(TOP, true));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(OPEN, TOP);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return super.getStateForPlacement(context).setValue(TOP, !context.getLevel().getBlockState(context.getClickedPos().above()).is(this));
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction side, BlockPos other, BlockState neighbor, RandomSource random) {
        return side == Direction.UP ? state.setValue(TOP, !neighbor.is(this)) : state;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide()) {
            boolean open = !state.getValue(OPEN);
            for (BlockPos piece : pieces(level, pos, state.getValue(FACING))) {
                level.setBlock(piece, level.getBlockState(piece).setValue(OPEN, open), UPDATE_CLIENTS);
            }
            level.playSound(null, pos, open ? SoundEvents.IRON_DOOR_OPEN : SoundEvents.IRON_DOOR_CLOSE, SoundSource.BLOCKS, 1, 0.6F);
        }
        return InteractionResult.SUCCESS;
    }

    private Set<BlockPos> pieces(Level level, BlockPos start, Direction facing) {
        Set<BlockPos> found = new HashSet<>(List.of(start));
        Deque<BlockPos> next = new ArrayDeque<>(found);
        while (!next.isEmpty() && found.size() < LARGEST) {
            BlockPos at = next.remove();
            for (Direction side : List.of(Direction.UP, Direction.DOWN, facing.getClockWise(), facing.getCounterClockWise())) {
                BlockPos to = at.relative(side);
                BlockState there = level.getBlockState(to);
                if (there.is(this) && there.getValue(FACING) == facing && found.add(to)) {
                    next.add(to);
                }
            }
        }
        return found;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return !state.getValue(OPEN) ? super.getShape(state, level, pos, context) : state.getValue(TOP) ? ROLLS.get(state.getValue(FACING)) : SIDES.get(state.getValue(FACING));
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return state.getValue(OPEN) && !state.getValue(TOP) ? Shapes.empty() : getShape(state, level, pos, context);
    }
}
