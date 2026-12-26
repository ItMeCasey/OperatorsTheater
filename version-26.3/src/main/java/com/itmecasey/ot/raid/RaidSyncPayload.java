package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Server-to-client synchronization state while waiting for a squad to finish loading into a raid. */
// core-bypass: the payload type BarelyCorePayloads takes
public record RaidSyncPayload(boolean waiting, int readyCount, int expectedCount, int fadeMs) implements CustomPacketPayload {
    public static final int DEFAULT_FADE_MS = 1400;
    public static final RaidSyncPayload CLEAR = new RaidSyncPayload(false, 0, 0, 0);

    public static final Type<RaidSyncPayload> TYPE = new Type<>(Ids.id("raid_sync"));
    public static final StreamCodec<RegistryFriendlyByteBuf, RaidSyncPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.BOOL, RaidSyncPayload::waiting,
        ByteBufCodecs.VAR_INT, RaidSyncPayload::readyCount,
        ByteBufCodecs.VAR_INT, RaidSyncPayload::expectedCount,
        ByteBufCodecs.VAR_INT, RaidSyncPayload::fadeMs,
        RaidSyncPayload::new);

    @Override
    public Type<RaidSyncPayload> type() {
        return TYPE;
    }
}
