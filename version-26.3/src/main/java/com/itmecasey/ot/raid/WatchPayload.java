package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Whom a fallen player watches: the {@code index}th of {@code count} squad mates left. A count of 0 ends it. */
// core-bypass: the payload type BarelyCorePayloads takes
public record WatchPayload(String name, int index, int count) implements CustomPacketPayload {
    public static final WatchPayload OVER = new WatchPayload("", 0, 0);
    public static final Type<WatchPayload> TYPE = new Type<>(Ids.id("watch"));
    public static final StreamCodec<RegistryFriendlyByteBuf, WatchPayload> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, WatchPayload::name,
        ByteBufCodecs.VAR_INT, WatchPayload::index, ByteBufCodecs.VAR_INT, WatchPayload::count, WatchPayload::new);

    @Override
    public Type<WatchPayload> type() {
        return TYPE;
    }
}
