package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Sent once by a client after entering a raid and loading the chunk it stands in. */
// core-bypass: the payload type BarelyCorePayloads takes
public record RaidReadyPayload() implements CustomPacketPayload {
    public static final RaidReadyPayload INSTANCE = new RaidReadyPayload();
    public static final Type<RaidReadyPayload> TYPE = new Type<>(Ids.id("raid_ready"));
    public static final StreamCodec<RegistryFriendlyByteBuf, RaidReadyPayload> CODEC = StreamCodec.unit(INSTANCE);

    @Override
    public Type<RaidReadyPayload> type() {
        return TYPE;
    }
}
