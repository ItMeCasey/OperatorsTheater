package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;

/** Asks the server to begin placing a task item or beacon at a designated raid spot. */
// core-bypass: the payload type BarelyCorePayloads takes
public record PlaceItemPayload(String spotId, String itemId) implements CustomPacketPayload {
    public static final Type<PlaceItemPayload> TYPE = new Type<>(Ids.id("place_item"));
    public static final StreamCodec<RegistryFriendlyByteBuf, PlaceItemPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.stringUtf8(128), PlaceItemPayload::spotId,
        ByteBufCodecs.stringUtf8(128), PlaceItemPayload::itemId,
        PlaceItemPayload::new
    );

    public static void init() {
        BarelyCorePayloads.playToServer(TYPE, CODEC, PlaceItemPayload::handle);
    }

    private static void handle(PlaceItemPayload payload, Player sender) {
        if (sender instanceof ServerPlayer player) {
            RaidHost.startPlace(player, payload.spotId, payload.itemId);
        }
    }

    @Override
    public Type<PlaceItemPayload> type() {
        return TYPE;
    }
}
