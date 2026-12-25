package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes

/** A button on the terminal's screen. {@code map} and {@code other} are only read by the ones that need them. */
// core-bypass: the payload type BarelyCorePayloads takes
public record TerminalAction(Kind kind, String map, UUID other) implements CustomPacketPayload {
    public enum Kind {
        PICK, READY, NOT_READY, INVITE, ACCEPT, LEAVE, CLOSE, INSURE, CLAIM, SCAV, SAFEHOUSE
    }

    private static final UUID NOBODY = new UUID(0, 0);
    public static final Type<TerminalAction> TYPE = new Type<>(Ids.id("terminal_action"));
    public static final StreamCodec<RegistryFriendlyByteBuf, TerminalAction> CODEC = StreamCodec.composite(
        ByteBufCodecs.idMapper(i -> Kind.values()[Math.floorMod(i, Kind.values().length)], Kind::ordinal), TerminalAction::kind, ByteBufCodecs.stringUtf8(256), TerminalAction::map,
        UUIDUtil.STREAM_CODEC, TerminalAction::other, TerminalAction::new);

    public static TerminalAction of(Kind kind) {
        return new TerminalAction(kind, "", NOBODY);
    }

    @Override
    public Type<TerminalAction> type() {
        return TYPE;
    }
}
