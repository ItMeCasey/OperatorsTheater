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
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.entity.player.Player;

/** Asks the server to open a fallen corpse's loot container in a Raid world. */
// core-bypass: the payload type BarelyCorePayloads takes
public record LootBodyPayload(int entityId) implements CustomPacketPayload {
    public static final Type<LootBodyPayload> TYPE = new Type<>(Ids.id("loot_body"));
    public static final StreamCodec<RegistryFriendlyByteBuf, LootBodyPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.VAR_INT, LootBodyPayload::entityId, LootBodyPayload::new);
    private static final double MAX_DIST_SQR = 25.0;

    public static void init() {
        BarelyCorePayloads.playToServer(TYPE, CODEC, LootBodyPayload::handle);
    }

    private static void handle(LootBodyPayload payload, Player sender) {
        if (!(sender instanceof ServerPlayer player) || !RaidWorld.current()) {
            return;
        }
        Entity entity = player.level().getEntity(payload.entityId);
        if (entity instanceof Mannequin mannequin && mannequin.isAlive() && !mannequin.isRemoved()
                && player.distanceToSqr(mannequin) <= MAX_DIST_SQR) {
            Bodies.open(player, mannequin);
        }
    }

    @Override
    public Type<LootBodyPayload> type() {
        return TYPE;
    }
}
