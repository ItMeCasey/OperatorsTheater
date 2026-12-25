package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** A player gives their raid up from its menu, and is missing in action. */
// core-bypass: the payload type BarelyCorePayloads takes
public record LeaveRaid() implements CustomPacketPayload { // core-bypass: the payload type BarelyCorePayloads takes
    public static final Type<LeaveRaid> TYPE = new Type<>(Ids.id("leave_raid"));
    public static final StreamCodec<RegistryFriendlyByteBuf, LeaveRaid> CODEC = StreamCodec.unit(new LeaveRaid());

    @Override
    public Type<LeaveRaid> type() {
        return TYPE;
    }
}
