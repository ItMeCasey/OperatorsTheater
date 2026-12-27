package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** What a client draws of its raid's weather besides the game's rain. */
// core-bypass: the payload type BarelyCorePayloads takes
public record SkyPayload(String clouds, float fog, String falls, float rain, float thunder) implements CustomPacketPayload {
    public static final Type<SkyPayload> TYPE = new Type<>(Ids.id("sky"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SkyPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.STRING_UTF8, SkyPayload::clouds,
        ByteBufCodecs.FLOAT, SkyPayload::fog,
        ByteBufCodecs.STRING_UTF8, SkyPayload::falls,
        ByteBufCodecs.FLOAT, SkyPayload::rain,
        ByteBufCodecs.FLOAT, SkyPayload::thunder,
        SkyPayload::new);

    @Override
    public Type<SkyPayload> type() {
        return TYPE;
    }
}
