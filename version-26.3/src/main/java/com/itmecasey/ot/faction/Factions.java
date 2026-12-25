package com.itmecasey.ot.faction;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.raid.RaidHost;
import com.mojang.serialization.Codec;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import org.jspecify.annotations.Nullable;

/** Which faction each player belongs to. */
public final class Factions extends SavedData {
    private static final SavedDataType<Factions> TYPE = new SavedDataType<>(Ids.id("factions"), Factions::new,
        Codec.unboundedMap(UUIDUtil.STRING_CODEC, Codec.STRING).xmap(Factions::new, factions -> Map.copyOf(factions.of)));

    private final Map<UUID, String> of = new HashMap<>();

    private Factions() {
    }

    private Factions(Map<UUID, String> of) {
        this.of.putAll(of);
    }

    public static Factions get(MinecraftServer server) {
        return server.getDataStorage().computeIfAbsent(TYPE);
    }

    /** Null for somebody who has not joined one. */
    public @Nullable Faction of(UUID player) {
        String id = of.get(player);
        return id == null ? null : Faction.of(id);
    }

    public void set(UUID player, @Nullable Faction faction) {
        if (faction == null) {
            of.remove(player);
        } else {
            of.put(player, faction.id());
        }
        setDirty();
    }

    /** How a group treats a player: with the squad they are in a raid with. */
    public static Attitude attitude(MinecraftServer server, Group group, UUID player) {
        Factions factions = get(server);
        List<Faction> squad = RaidHost.squad(player).stream().map(factions::of).filter(Objects::nonNull).toList();
        return group.toward(squad);
    }
}
