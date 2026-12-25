package com.itmecasey.ot.block;

import com.itmecasey.ot.raid.Raids;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.BlockHitResult;

/** A door that only its key opens. In a raid it stays unlocked once someone has used the key; outside one, those in creative mode pass. */
public final class LockedDoorBlock extends DoorBlock {
    public LockedDoorBlock(Properties properties) {
        super(BlockSetType.IRON, properties);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        BlockPos lower = state.getValue(HALF) == DoubleBlockHalf.LOWER ? pos : pos.below();
        if (player instanceof ServerPlayer server && Raids.opens(server, lower)) {
            // nobody left out of the sound: the client does not play it itself
            setOpen(null, level, state, pos, !state.getValue(OPEN));
        }
        return InteractionResult.SUCCESS_SERVER;
    }
}
