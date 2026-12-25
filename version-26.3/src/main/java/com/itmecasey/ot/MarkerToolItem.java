package com.itmecasey.ot;

import com.itmecasey.ot.raid.Markers;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;

/** An operator's tool for a map's markers: on air it says which one it places. What it does on a block is in {@link Markers#clicked}, ahead of the block's own use. */
final class MarkerToolItem extends Item {
    MarkerToolItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (player instanceof ServerPlayer server) {
            Markers.choose(server);
        }
        return InteractionResult.SUCCESS;
    }
}
