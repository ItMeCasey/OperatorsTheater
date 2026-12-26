package com.itmecasey.ot.client;

import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FontDescription;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.Identifier;

import java.util.Locale;

/** Custom barred-D (Đ) currency glyph referencing Operator's Exchange's {@code oe:drak} bitmap font. */
final class Drak {
    static final FontDescription.Resource FONT = new FontDescription.Resource(Identifier.fromNamespaceAndPath("oe", "drak"));
    static final String CHAR = "\u0110";

    private Drak() {
    }

    static Component glyph() {
        return Component.literal(CHAR).withStyle(style -> style.withFont(FONT));
    }

    static MutableComponent amount(long value) {
        return Component.empty().append(glyph()).append(Component.literal(String.format(Locale.US, "%,d", value)));
    }
}
