package com.itmecasey.ot;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Told on joining. */
// core-bypass: the payload type BarelyCorePayloads takes
record RaidWorldPayload(boolean raid) implements CustomPacketPayload {
    static final Type<RaidWorldPayload> TYPE = new Type<>(Ids.id("raid_world"));
    static final StreamCodec<RegistryFriendlyByteBuf, RaidWorldPayload> CODEC = StreamCodec.composite(ByteBufCodecs.BOOL, RaidWorldPayload::raid, RaidWorldPayload::new);

    @Override
    public Type<RaidWorldPayload> type() {
        return TYPE;
    }
}
