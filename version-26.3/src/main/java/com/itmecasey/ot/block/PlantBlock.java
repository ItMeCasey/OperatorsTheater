package com.itmecasey.ot.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.VegetationBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Grows on anything flat, concrete too. Thorns hold back whoever walks through. */
public final class PlantBlock extends VegetationBlock {
    private final VoxelShape shape;
    private final boolean thorns;

    public PlantBlock(double height, boolean thorns, Properties properties) {
        super(properties);
        this.shape = box(2, 0, 2, 14, height, 14);
        this.thorns = thorns;
    }

    @Override
    protected boolean mayPlaceOn(BlockState state, BlockGetter level, BlockPos pos) {
        return state.isFaceSturdy(level, pos, Direction.UP);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shape.move(state.getOffset(pos));
    }

    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity, InsideBlockEffectApplier effects, boolean precise) {
        if (thorns && entity instanceof LivingEntity) {
            entity.makeStuckInBlock(state, new Vec3(0.6, 0.8, 0.6));
        }
    }
}
