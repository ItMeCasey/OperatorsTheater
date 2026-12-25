package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Everything the terminal's screen shows. {@code open} is true for the one that opens it, {@code time} is the day time a raid can start at now. */
// core-bypass: the payload type BarelyCorePayloads takes
public record TerminalPayload(boolean open, List<MapInfo> maps, String picked, List<Person> squad, List<Person> others, int countdown, int time, Cover cover, int scavWait) implements CustomPacketPayload {
    public record MapInfo(String id, int minutes, int players, int squadSize, boolean pvp, int running, int waiting, String weather) {
        static final StreamCodec<RegistryFriendlyByteBuf, MapInfo> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, MapInfo::id, ByteBufCodecs.VAR_INT, MapInfo::minutes,
            ByteBufCodecs.VAR_INT, MapInfo::players, ByteBufCodecs.VAR_INT, MapInfo::squadSize, ByteBufCodecs.BOOL, MapInfo::pvp, ByteBufCodecs.VAR_INT, MapInfo::running,
            ByteBufCodecs.VAR_INT, MapInfo::waiting, ByteBufCodecs.STRING_UTF8, MapInfo::weather, MapInfo::new);
    }

    /** In the squad the leader comes first. {@code flag}: ready in the squad; for the others, whether they invited this player. */
    public record Person(UUID id, String name, boolean flag, boolean invited) {
        static final StreamCodec<RegistryFriendlyByteBuf, Person> CODEC = StreamCodec.composite(UUIDUtil.STREAM_CODEC, Person::id, ByteBufCodecs.STRING_UTF8, Person::name,
            ByteBufCodecs.BOOL, Person::flag, ByteBufCodecs.BOOL, Person::invited, Person::new);
    }

    /** Insurance at this terminal: how much could be insured, what that costs, in scrip or emeralds, and how much waits to be claimed. */
    public record Cover(int items, int cost, boolean scrip, int ready) {
        static final StreamCodec<RegistryFriendlyByteBuf, Cover> CODEC = StreamCodec.composite(ByteBufCodecs.VAR_INT, Cover::items, ByteBufCodecs.VAR_INT, Cover::cost,
            ByteBufCodecs.BOOL, Cover::scrip, ByteBufCodecs.VAR_INT, Cover::ready, Cover::new);
    }

    /** In place of the countdown: the squad waits and the server's raids are full. */
    public static final int FULL = -2;
    public static final Type<TerminalPayload> TYPE = new Type<>(Ids.id("terminal"));
    public static final StreamCodec<RegistryFriendlyByteBuf, TerminalPayload> CODEC = StreamCodec.composite(ByteBufCodecs.BOOL, TerminalPayload::open,
        MapInfo.CODEC.apply(ByteBufCodecs.list()), TerminalPayload::maps, ByteBufCodecs.STRING_UTF8, TerminalPayload::picked, Person.CODEC.apply(ByteBufCodecs.list()), TerminalPayload::squad,
        Person.CODEC.apply(ByteBufCodecs.list()), TerminalPayload::others, ByteBufCodecs.INT, TerminalPayload::countdown, ByteBufCodecs.VAR_INT, TerminalPayload::time, Cover.CODEC, TerminalPayload::cover, ByteBufCodecs.VAR_INT, TerminalPayload::scavWait, TerminalPayload::new);

    @Override
    public Type<TerminalPayload> type() {
        return TYPE;
    }
}
