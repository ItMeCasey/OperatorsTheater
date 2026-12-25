package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** A watcher asks for the next mate (1), the one before (-1), or to stop (0). */
// core-bypass: the payload type BarelyCorePayloads takes
public record WatchAction(int step) implements CustomPacketPayload {
    public static final Type<WatchAction> TYPE = new Type<>(Ids.id("watch_action"));
    public static final StreamCodec<RegistryFriendlyByteBuf, WatchAction> CODEC = StreamCodec.composite(ByteBufCodecs.INT, WatchAction::step, WatchAction::new);

    @Override
    public Type<WatchAction> type() {
        return TYPE;
    }
}
