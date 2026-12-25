package com.itmecasey.ot.safehouse;

import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A station of one tier, several blocks in size. Part 0 draws the whole model. Only the Safehouse places and removes them. */
public final class StationBlock extends Block {
    public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final IntegerProperty PART = IntegerProperty.create("part", 0, 15);
    private final String station;
    private final Plan.Model model;
    private final Map<Direction, VoxelShape>[] shapes;

    @SuppressWarnings("unchecked")
    public StationBlock(Plan.Model model, Properties properties) {
        super(properties);
        this.model = model;
        String name = model.name().substring("safehouse_".length());
        this.station = name.equals("range_bench") ? "range" : name.substring(0, name.lastIndexOf('_'));
        shapes = new Map[model.parts().size()];
        for (int part = 0; part < shapes.length; part++) {
            int[] b = model.parts().get(part).shape();
            VoxelShape south = b == null ? Shapes.empty() : box(b[0], b[1], b[2], b[3], b[4], b[5]);
            // the turner starts from a shape that looks north
            shapes[part] = Shapes.rotateHorizontal(Shapes.rotateHorizontal(south).get(Direction.SOUTH));
        }
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH).setValue(PART, 0));
    }

    public Plan.Model model() {
        return model;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (player instanceof ServerPlayer server) {
            Desk.open(server, station, pos);
        }
        return InteractionResult.SUCCESS;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int part = state.getValue(PART);
        return part < shapes.length ? shapes[part].get(state.getValue(FACING)) : Shapes.empty();
    }

    @Override
    protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return false;
    }
}
