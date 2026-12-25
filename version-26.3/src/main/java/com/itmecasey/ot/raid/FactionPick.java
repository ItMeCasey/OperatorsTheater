package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** From the player: the faction they want, or an empty string to see the screen. */
// core-bypass: the payload type BarelyCorePayloads takes
public record FactionPick(String faction) implements CustomPacketPayload {
    public static final Type<FactionPick> TYPE = new Type<>(Ids.id("faction_pick"));
    public static final StreamCodec<RegistryFriendlyByteBuf, FactionPick> CODEC = StreamCodec.composite(ByteBufCodecs.stringUtf8(32), FactionPick::faction, FactionPick::new);

    @Override
    public Type<FactionPick> type() {
        return TYPE;
    }
}
