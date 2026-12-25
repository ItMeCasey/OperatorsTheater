package com.itmecasey.ot;

import com.itmecasey.ot.raid.Markers;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;

/** An operator's tool for a map's markers: on a block it places one, sneaking it removes one, on air it says which. */
final class MarkerToolItem extends Item {
    MarkerToolItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        if (context.getPlayer() instanceof ServerPlayer player) {
            BlockPos clicked = context.getClickedPos();
            Markers.use(player, clicked, clicked.relative(context.getClickedFace()), player.isShiftKeyDown());
        }
        return InteractionResult.SUCCESS;
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (player instanceof ServerPlayer server) {
            Markers.choose(server);
        }
        return InteractionResult.SUCCESS;
    }
}
