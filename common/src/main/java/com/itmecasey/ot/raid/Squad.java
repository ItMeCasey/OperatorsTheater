package com.itmecasey.ot.raid;

import java.util.LinkedHashSet;
import java.util.Set;
import java.util.UUID;

/** Players who deploy together. The leader is always the first member. */
public final class Squad {
    final Set<UUID> members = new LinkedHashSet<>();
    final Set<UUID> ready = new LinkedHashSet<>();
    final Set<UUID> invited = new LinkedHashSet<>();
    String map = "";

    Squad(UUID leader) {
        members.add(leader);
    }

    public UUID leader() {
        return members.iterator().next();
    }

    public Set<UUID> members() {
        return new LinkedHashSet<>(members);
    }

    public boolean isReady(UUID player) {
        return ready.contains(player);
    }

    public boolean invited(UUID player) {
        return invited.contains(player);
    }

    /** Empty when none is picked. */
    public String map() {
        return map;
    }
}
