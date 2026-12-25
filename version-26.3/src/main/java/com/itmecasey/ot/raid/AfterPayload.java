package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/**
 * How a raid went for one player. {@code items} is how many more things they came out with than they took in; {@code value} what that is
 * worth in Operator's Exchange's money, or -1 without it. {@code killer} is empty when nobody did it, {@code cause} is what it was done with
 * or how it happened, empty for one who did not die. {@code hits} are the bullets that struck them, in order.
 */
// core-bypass: the payload type BarelyCorePayloads takes
public record AfterPayload(String map, Outcome outcome, int seconds, int kills, int items, int value, Component killer, Component cause,
    List<Hit> hits, List<Line> stats) implements CustomPacketPayload { // core-bypass: the payload type BarelyCorePayloads takes
    public enum Outcome {
        EXTRACTED, KILLED, MISSING
    }

    /** {@code zone} is Operator's Armory's, {@code through} false when armor stopped it, {@code distance} in blocks. */
    public record Hit(String zone, float damage, boolean through, Component weapon, Component round, int distance, Component attacker) {
        static final StreamCodec<RegistryFriendlyByteBuf, Hit> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, Hit::zone, ByteBufCodecs.FLOAT, Hit::damage,
            ByteBufCodecs.BOOL, Hit::through, ComponentSerialization.TRUSTED_STREAM_CODEC, Hit::weapon, ComponentSerialization.TRUSTED_STREAM_CODEC, Hit::round,
            ByteBufCodecs.VAR_INT, Hit::distance, ComponentSerialization.TRUSTED_STREAM_CODEC, Hit::attacker, Hit::new);
    }

    public record Line(Component name, Component value) {
        static final StreamCodec<RegistryFriendlyByteBuf, Line> CODEC = StreamCodec.composite(ComponentSerialization.TRUSTED_STREAM_CODEC, Line::name,
            ComponentSerialization.TRUSTED_STREAM_CODEC, Line::value, Line::new);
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
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buffer, after.cause);
        Hit.CODEC.apply(ByteBufCodecs.list()).encode(buffer, after.hits);
        Line.CODEC.apply(ByteBufCodecs.list()).encode(buffer, after.stats);
    }, buffer -> new AfterPayload(ByteBufCodecs.STRING_UTF8.decode(buffer), Outcome.values()[Math.clamp(buffer.readVarInt(), 0, Outcome.values().length - 1)], buffer.readVarInt(), buffer.readVarInt(),
        buffer.readVarInt(), buffer.readInt(), ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buffer), ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buffer),
        Hit.CODEC.apply(ByteBufCodecs.list()).decode(buffer), Line.CODEC.apply(ByteBufCodecs.list()).decode(buffer)));

    @Override
    public Type<AfterPayload> type() {
        return TYPE;
    }
}
