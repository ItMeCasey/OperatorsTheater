package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Opens the faction screen. {@code faction} is empty for a newcomer; {@code scrip} is true when the price is in Operator's Exchange's money. */
// core-bypass: the payload type BarelyCorePayloads takes
public record FactionScreenPayload(String faction, boolean scrip, int price) implements CustomPacketPayload {
    public static final Type<FactionScreenPayload> TYPE = new Type<>(Ids.id("faction_screen"));
    public static final StreamCodec<RegistryFriendlyByteBuf, FactionScreenPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.stringUtf8(32), FactionScreenPayload::faction, ByteBufCodecs.BOOL, FactionScreenPayload::scrip,
        ByteBufCodecs.VAR_INT, FactionScreenPayload::price, FactionScreenPayload::new);

    @Override
    public Type<FactionScreenPayload> type() {
        return TYPE;
    }
}
