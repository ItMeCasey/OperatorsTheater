package com.itmecasey.ot.progress;

import com.itmecasey.ot.Ids;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** What a player's Tasks, Skills and Stats tabs show. */
// core-bypass: the payload type BarelyCorePayloads takes
public record ProgressPayload(Map<String, Double> stats, List<Line> skills, List<QuestLog.Quest> quests) implements CustomPacketPayload {
    /** One skill: its level and how far into the next it is, from 0 to 1. */
    public record Line(String id, String group, int level, int max, float next) {
        static final StreamCodec<RegistryFriendlyByteBuf, Line> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, Line::id,
            ByteBufCodecs.STRING_UTF8, Line::group, ByteBufCodecs.VAR_INT, Line::level, ByteBufCodecs.VAR_INT, Line::max, ByteBufCodecs.FLOAT, Line::next, Line::new);
    }

    public static final Type<ProgressPayload> TYPE = new Type<>(Ids.id("progress"));
    public static final StreamCodec<RegistryFriendlyByteBuf, ProgressPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.map(size -> new HashMap<String, Double>(), ByteBufCodecs.STRING_UTF8, ByteBufCodecs.DOUBLE), payload -> new HashMap<>(payload.stats),
        Line.CODEC.apply(ByteBufCodecs.list()), ProgressPayload::skills,
        QuestLog.Quest.CODEC.apply(ByteBufCodecs.list()), ProgressPayload::quests, ProgressPayload::new);

    @Override
    public Type<ProgressPayload> type() {
        return TYPE;
    }
}
