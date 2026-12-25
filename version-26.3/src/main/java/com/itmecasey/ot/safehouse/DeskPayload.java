package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** What a station's screen shows: rows of a name and a value; a row with an action can be clicked. */
// core-bypass: the payload type BarelyCorePayloads takes
public record DeskPayload(boolean open, Component title, List<Row> rows) implements CustomPacketPayload {
    public record Row(Component name, Component right, String action) {
        static final StreamCodec<RegistryFriendlyByteBuf, Row> CODEC = StreamCodec.composite(ComponentSerialization.TRUSTED_STREAM_CODEC, Row::name,
            ComponentSerialization.TRUSTED_STREAM_CODEC, Row::right, ByteBufCodecs.STRING_UTF8, Row::action, Row::new);
    }

    public static final Type<DeskPayload> TYPE = new Type<>(Ids.id("desk"));
    public static final StreamCodec<RegistryFriendlyByteBuf, DeskPayload> CODEC = StreamCodec.composite(ByteBufCodecs.BOOL, DeskPayload::open,
        ComponentSerialization.TRUSTED_STREAM_CODEC, DeskPayload::title, Row.CODEC.apply(ByteBufCodecs.list()), DeskPayload::rows, DeskPayload::new);

    @Override
    public Type<DeskPayload> type() {
        return TYPE;
    }
}
