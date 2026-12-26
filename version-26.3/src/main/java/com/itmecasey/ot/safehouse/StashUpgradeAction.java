package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Client request to open the Safehouse Storage station upgrade view from the Stash. */
// core-bypass: the payload type BarelyCorePayloads takes
public record StashUpgradeAction() implements CustomPacketPayload {
    public static final Type<StashUpgradeAction> TYPE = new Type<>(Ids.id("stash_upgrade"));
    public static final StreamCodec<RegistryFriendlyByteBuf, StashUpgradeAction> CODEC = StreamCodec.unit(new StashUpgradeAction());

    @Override
    public Type<StashUpgradeAction> type() {
        return TYPE;
    }
}
