package com.itmecasey.ot.faction;

import java.util.Locale;
import org.jspecify.annotations.Nullable;

/** What a player belongs to. It only decides how the groups in {@link Group} treat them. */
public enum Faction {
    LONGSTONE, RUBEZH, KUROSHIO;

    public String id() {
        return name().toLowerCase(Locale.ROOT);
    }

    public static @Nullable Faction of(String id) {
        for (Faction faction : values()) {
            if (faction.id().equals(id)) {
                return faction;
            }
        }
        return null;
    }
}
