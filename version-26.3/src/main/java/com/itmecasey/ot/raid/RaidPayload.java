package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/**
 * What a player in a raid may know. {@code ticksLeft} is -1 when they are out of it. {@code leaving} is the way out they stand in, or
 * empty, and {@code leaveTicks} what is left until it takes them.
 */
// core-bypass: the payload type BarelyCorePayloads takes
public record RaidPayload(String map, int ticksLeft, List<Way> ways, String leaving, int leaveTicks, int intelMarks, boolean scav) implements CustomPacketPayload {
    public static final RaidPayload OVER = new RaidPayload("", -1, List.of(), "", 0, 0, false);

    public RaidPayload(String map, int ticksLeft, List<Way> ways, String leaving, int leaveTicks) {
        this(map, ticksLeft, ways, leaving, leaveTicks, 0, false);
    }

    public RaidPayload(String map, int ticksLeft, List<Way> ways, String leaving, int leaveTicks, int intelMarks) {
        this(map, ticksLeft, ways, leaving, leaveTicks, intelMarks, false);
    }

    public enum State {
        OPEN, UNKNOWN, NO_POWER, NEEDS_KEY, NEEDS_PRICE, WAITING, GONE
    }

    /** {@code detail} is the item it needs, and how many. */
    public record Way(String id, State state, String item, int count) {
        static final StreamCodec<RegistryFriendlyByteBuf, Way> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, Way::id,
            ByteBufCodecs.idMapper(i -> State.values()[i], State::ordinal), Way::state, ByteBufCodecs.STRING_UTF8, Way::item, ByteBufCodecs.VAR_INT, Way::count, Way::new);
    }

    public static final Type<RaidPayload> TYPE = new Type<>(Ids.id("raid"));
    public static final StreamCodec<RegistryFriendlyByteBuf, RaidPayload> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, RaidPayload::map,
        ByteBufCodecs.INT, RaidPayload::ticksLeft, Way.CODEC.apply(ByteBufCodecs.list()), RaidPayload::ways, ByteBufCodecs.STRING_UTF8, RaidPayload::leaving,
        ByteBufCodecs.VAR_INT, RaidPayload::leaveTicks, ByteBufCodecs.VAR_INT, RaidPayload::intelMarks, ByteBufCodecs.BOOL, RaidPayload::scav, RaidPayload::new);

    @Override
    public Type<RaidPayload> type() {
        return TYPE;
    }
}
