package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** The rest of a player's squad in their raid: how each one is and where they stand, or fell. */
// core-bypass: the payload type BarelyCorePayloads takes
public record SquadPayload(List<Mate> mates) implements CustomPacketPayload {
    public enum State {
        HERE, AWAY, DOWN, OUT
    }

    /** {@code health} is a share from 0 to 1. */
    public record Mate(UUID id, String name, State state, float health, int x, int y, int z) {
        static final StreamCodec<RegistryFriendlyByteBuf, Mate> CODEC = StreamCodec.composite(UUIDUtil.STREAM_CODEC, Mate::id, ByteBufCodecs.STRING_UTF8, Mate::name,
            ByteBufCodecs.idMapper(i -> State.values()[i], State::ordinal), Mate::state, ByteBufCodecs.FLOAT, Mate::health,
            ByteBufCodecs.INT, Mate::x, ByteBufCodecs.INT, Mate::y, ByteBufCodecs.INT, Mate::z, Mate::new);
    }

    public static final Type<SquadPayload> TYPE = new Type<>(Ids.id("squad"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SquadPayload> CODEC = StreamCodec.composite(Mate.CODEC.apply(ByteBufCodecs.list()), SquadPayload::mates, SquadPayload::new);

    @Override
    public Type<SquadPayload> type() {
        return TYPE;
    }
}
