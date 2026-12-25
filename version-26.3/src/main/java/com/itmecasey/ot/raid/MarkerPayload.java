package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Opens the marker tool's screen with what it places now. */
// core-bypass: the payload type BarelyCorePayloads takes
public record MarkerPayload(String mode) implements CustomPacketPayload {
    public static final Type<MarkerPayload> TYPE = new Type<>(Ids.id("markers"));
    public static final StreamCodec<RegistryFriendlyByteBuf, MarkerPayload> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, MarkerPayload::mode, MarkerPayload::new);

    @Override
    public Type<MarkerPayload> type() {
        return TYPE;
    }
}
