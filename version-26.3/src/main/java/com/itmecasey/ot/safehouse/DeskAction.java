package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** A clicked row; an empty action closes the screen. */
// core-bypass: the payload type BarelyCorePayloads takes
public record DeskAction(String action) implements CustomPacketPayload {
    public static final Type<DeskAction> TYPE = new Type<>(Ids.id("desk_action"));
    public static final StreamCodec<RegistryFriendlyByteBuf, DeskAction> CODEC = StreamCodec.composite(ByteBufCodecs.stringUtf8(256), DeskAction::action, DeskAction::new);

    @Override
    public Type<DeskAction> type() {
        return TYPE;
    }
}
