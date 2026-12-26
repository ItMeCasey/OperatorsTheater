package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Insures a single slot from the player's currently open GearMenu. */
// core-bypass: the payload type BarelyCorePayloads takes
public record InsureAction(int containerId, int slotIndex) implements CustomPacketPayload {
    public static final Type<InsureAction> TYPE = new Type<>(Ids.id("insure_action"));
    public static final StreamCodec<RegistryFriendlyByteBuf, InsureAction> CODEC = StreamCodec.composite(
        ByteBufCodecs.VAR_INT, InsureAction::containerId,
        ByteBufCodecs.VAR_INT, InsureAction::slotIndex,
        InsureAction::new);

    @Override
    public Type<InsureAction> type() {
        return TYPE;
    }
}
