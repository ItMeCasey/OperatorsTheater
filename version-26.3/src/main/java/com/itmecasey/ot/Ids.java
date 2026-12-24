package com.itmecasey.ot;

import net.minecraft.resources.Identifier;

public final class Ids {
    private Ids() {
    }

    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(ModInfo.ID, path);
    }
}
