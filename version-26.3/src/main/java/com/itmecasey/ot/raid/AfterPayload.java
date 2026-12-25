package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/**
 * How a raid went for one player. {@code items} is how many more things they came out with than they took in; {@code value} what that is
 * worth in Operator's Exchange's money, or -1 without it. {@code killer} is empty when nobody did it.
 */
// core-bypass: the payload type BarelyCorePayloads takes
public record AfterPayload(String map, Outcome outcome, int seconds, int kills, int items, int value, Component killer) implements CustomPacketPayload {
    public enum Outcome {
        EXTRACTED, KILLED, MISSING
    }

    public static final Type<AfterPayload> TYPE = new Type<>(Ids.id("after_raid"));
    public static final StreamCodec<RegistryFriendlyByteBuf, AfterPayload> CODEC = StreamCodec.of((buffer, after) -> {
        ByteBufCodecs.STRING_UTF8.encode(buffer, after.map);
        buffer.writeVarInt(after.outcome.ordinal());
        buffer.writeVarInt(after.seconds);
        buffer.writeVarInt(after.kills);
        buffer.writeVarInt(after.items);
        buffer.writeInt(after.value);
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buffer, after.killer);
    }, buffer -> new AfterPayload(ByteBufCodecs.STRING_UTF8.decode(buffer), Outcome.values()[Math.clamp(buffer.readVarInt(), 0, Outcome.values().length - 1)], buffer.readVarInt(), buffer.readVarInt(),
        buffer.readVarInt(), buffer.readInt(), ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buffer)));

    @Override
    public Type<AfterPayload> type() {
        return TYPE;
    }
}
