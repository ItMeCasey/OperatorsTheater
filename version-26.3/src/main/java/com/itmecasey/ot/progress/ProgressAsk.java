package com.itmecasey.ot.progress;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** A tab is open and wants the numbers. */
// core-bypass: the payload type BarelyCorePayloads takes
public record ProgressAsk() implements CustomPacketPayload {
    public static final Type<ProgressAsk> TYPE = new Type<>(Ids.id("progress_ask"));
    public static final StreamCodec<RegistryFriendlyByteBuf, ProgressAsk> CODEC = StreamCodec.unit(new ProgressAsk());

    @Override
    public Type<ProgressAsk> type() {
        return TYPE;
    }
}
