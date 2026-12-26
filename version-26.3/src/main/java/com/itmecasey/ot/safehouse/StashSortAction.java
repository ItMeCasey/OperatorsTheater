package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Client request to sort and compact the currently open Safehouse Stash. */
// core-bypass: the payload type BarelyCorePayloads takes
public record StashSortAction() implements CustomPacketPayload {
    public static final Type<StashSortAction> TYPE = new Type<>(Ids.id("stash_sort"));
    public static final StreamCodec<RegistryFriendlyByteBuf, StashSortAction> CODEC = StreamCodec.unit(new StashSortAction());

    @Override
    public Type<StashSortAction> type() {
        return TYPE;
    }
}
