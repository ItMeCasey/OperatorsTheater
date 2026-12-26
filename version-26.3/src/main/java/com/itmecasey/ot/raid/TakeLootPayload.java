package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;

/** Asks the server to pick up a nearby loose-loot item entity in a Raid world. */
// core-bypass: the payload type BarelyCorePayloads takes
public record TakeLootPayload(int entityId) implements CustomPacketPayload {
    public static final Type<TakeLootPayload> TYPE = new Type<>(Ids.id("take_loot"));
    public static final StreamCodec<RegistryFriendlyByteBuf, TakeLootPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.VAR_INT, TakeLootPayload::entityId, TakeLootPayload::new);
    private static final double MAX_DIST_SQR = 25.0;

    public static void init() {
        BarelyCorePayloads.playToServer(TYPE, CODEC, TakeLootPayload::handle);
    }

    private static void handle(TakeLootPayload payload, Player sender) {
        if (!(sender instanceof ServerPlayer player) || !RaidWorld.current()) {
            return;
        }
        Entity entity = player.level().getEntity(payload.entityId);
        if (entity instanceof ItemEntity item && item.isAlive() && !item.isRemoved()
                && player.distanceToSqr(item) <= MAX_DIST_SQR) {
            item.setNoPickUpDelay();
            item.playerTouch(player);
        }
    }

    @Override
    public Type<TakeLootPayload> type() {
        return TYPE;
    }
}
