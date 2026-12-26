package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** Told on arriving: where this raid's copy of the map is in the level, how big it is and where its ways out are, counted from its corner. */
// core-bypass: the payload type BarelyCorePayloads takes
public record MapPayload(String map, int cornerX, int cornerZ, int width, int length, List<Spot> spots, List<PlaceSpot> placeSpots) implements CustomPacketPayload {
    public record Spot(String id, int x, int y, int z) {
        static final StreamCodec<RegistryFriendlyByteBuf, Spot> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, Spot::id,
            ByteBufCodecs.INT, Spot::x, ByteBufCodecs.INT, Spot::y, ByteBufCodecs.INT, Spot::z, Spot::new);
    }

    public record PlaceSpot(String id, double x, double y, double z, double radius, boolean explicit) {
        static final StreamCodec<RegistryFriendlyByteBuf, PlaceSpot> CODEC = StreamCodec.composite(
            ByteBufCodecs.STRING_UTF8, PlaceSpot::id,
            ByteBufCodecs.DOUBLE, PlaceSpot::x,
            ByteBufCodecs.DOUBLE, PlaceSpot::y,
            ByteBufCodecs.DOUBLE, PlaceSpot::z,
            ByteBufCodecs.DOUBLE, PlaceSpot::radius,
            ByteBufCodecs.BOOL, PlaceSpot::explicit,
            PlaceSpot::new);
    }

    public static final Type<MapPayload> TYPE = new Type<>(Ids.id("raid_map"));
    public static final StreamCodec<RegistryFriendlyByteBuf, MapPayload> CODEC = StreamCodec.composite(ByteBufCodecs.STRING_UTF8, MapPayload::map,
        ByteBufCodecs.INT, MapPayload::cornerX, ByteBufCodecs.INT, MapPayload::cornerZ, ByteBufCodecs.VAR_INT, MapPayload::width,
        ByteBufCodecs.VAR_INT, MapPayload::length, Spot.CODEC.apply(ByteBufCodecs.list()), MapPayload::spots,
        PlaceSpot.CODEC.apply(ByteBufCodecs.list()), MapPayload::placeSpots, MapPayload::new);

    @Override
    public Type<MapPayload> type() {
        return TYPE;
    }
}
