package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** What the marker tool is to place from now on. */
// core-bypass: the payload type BarelyCorePayloads takes
public record MarkerAction(String mode) implements CustomPacketPayload {
    public static final Type<MarkerAction> TYPE = new Type<>(Ids.id("marker_mode"));
    public static final StreamCodec<RegistryFriendlyByteBuf, MarkerAction> CODEC = StreamCodec.composite(ByteBufCodecs.stringUtf8(64), MarkerAction::mode, MarkerAction::new);

    @Override
    public Type<MarkerAction> type() {
        return TYPE;
    }
}
