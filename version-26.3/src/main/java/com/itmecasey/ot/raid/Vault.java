package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/**
 * One entry for every player who is in a raid: where they left from and what they carried. It is written before they go and taken out once,
 * when they come back, so nobody can be in two raids or keep what they lost. A raid on another server would use the same entries.
 */
public final class Vault extends SavedData {
    /** In a list of gear, the places beside the inventory: what is worn in place n has the slot {@code WORN + n}. A body has room for it there. */
    public static final int WORN = 45;

    public enum Fate {
        /** The raid is running, or was when the server stopped. */
        AWAY,
        /** They died or ran out of time while nobody could tell them. */
        LOST
    }

    public record Home(ResourceKey<Level> level, Vec3 pos, float yaw, float pitch, GameType mode) {
        static final Codec<Home> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceKey.codec(Registries.DIMENSION).fieldOf("level").forGetter(Home::level),
            Vec3.CODEC.fieldOf("pos").forGetter(Home::pos),
            Codec.FLOAT.fieldOf("yaw").forGetter(Home::yaw),
            Codec.FLOAT.fieldOf("pitch").forGetter(Home::pitch),
            GameType.CODEC.fieldOf("mode").forGetter(Home::mode)
        ).apply(i, Home::new));

        static Home of(ServerPlayer player) {
            return new Home(player.level().dimension(), player.position(), player.getYRot(), player.getXRot(), player.gameMode());
        }
    }

    public record Entry(UUID player, UUID raid, Home home, List<ItemStackWithSlot> gear, Fate fate, boolean scav) {
        static final Codec<Entry> CODEC = RecordCodecBuilder.create(i -> i.group(
            UUIDUtil.CODEC.fieldOf("player").forGetter(Entry::player),
            UUIDUtil.CODEC.fieldOf("raid").forGetter(Entry::raid),
            Home.CODEC.fieldOf("home").forGetter(Entry::home),
            ItemStackWithSlot.CODEC.listOf().fieldOf("gear").forGetter(Entry::gear),
            Codec.STRING.xmap(Fate::valueOf, Fate::name).fieldOf("fate").forGetter(Entry::fate),
            Codec.BOOL.optionalFieldOf("scav", false).forGetter(Entry::scav)
        ).apply(i, Entry::new));
    }

    private static final SavedDataType<Vault> TYPE = new SavedDataType<>(Ids.id("vault"), Vault::new, Entry.CODEC.listOf().xmap(Vault::new, vault -> List.copyOf(vault.entries.values())));

    private final Map<UUID, Entry> entries = new HashMap<>();

    private Vault() {
    }

    private Vault(List<Entry> entries) {
        entries.forEach(entry -> this.entries.put(entry.player, entry));
    }

    static Vault of(MinecraftServer server) {
        return server.getDataStorage().computeIfAbsent(TYPE);
    }

    public @Nullable Entry get(UUID player) {
        return entries.get(player);
    }

    /** False when the player is in a raid already. */
    boolean deposit(ServerPlayer player, UUID raid, boolean scav) {
        if (entries.containsKey(player.getUUID())) {
            return false;
        }
        entries.put(player.getUUID(), new Entry(player.getUUID(), raid, Home.of(player), carried(player), Fate.AWAY, scav));
        save(player.level().getServer());
        return true;
    }

    void lose(MinecraftServer server, UUID player) {
        // a scav run risks nothing of the player's own: the entry stays as it is and gives it back
        entries.computeIfPresent(player, (id, entry) -> entry.scav ? entry : new Entry(id, entry.raid, entry.home, List.of(), Fate.LOST, false));
        save(server);
    }

    /** The player's own file goes first: with both on disk or only that one, nothing is there twice. */
    void close(ServerPlayer player) {
        MinecraftServer server = player.level().getServer();
        server.getPlayerList().save(player);
        entries.remove(player.getUUID());
        save(server);
    }

    private void save(MinecraftServer server) {
        setDirty();
        server.getDataStorage().scheduleSave();
    }

    /** All that a player has on them, with what is worn beside the inventory. */
    static List<ItemStackWithSlot> carried(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        List<ItemStackWithSlot> all = new ArrayList<>();
        for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
            ItemStack stack = inventory.getItem(slot);
            if (!stack.isEmpty()) {
                all.add(new ItemStackWithSlot(slot, stack.copy()));
            }
        }
        List<ItemStack> worn = Worn.get(player);
        for (int place = 0; place < worn.size(); place++) {
            if (!worn.get(place).isEmpty()) {
                all.add(new ItemStackWithSlot(WORN + place, worn.get(place)));
            }
        }
        return all;
    }

    /** What stays on a body: everything but the secure container. */
    static List<ItemStackWithSlot> lootable(ServerPlayer player) {
        return carried(player).stream().filter(item -> item.slot() != WORN + Worn.SECURE).toList();
    }

    static void equip(ServerPlayer player, List<ItemStackWithSlot> gear) {
        player.getInventory().clearContent();
        for (int place = 0; place <= Worn.SECURE; place++) {
            Worn.set(player, place, ItemStack.EMPTY);
        }
        for (ItemStackWithSlot item : gear) {
            if (item.slot() >= WORN) {
                Worn.set(player, item.slot() - WORN, item.stack().copy());
            } else {
                player.getInventory().setItem(item.slot(), item.stack().copy());
            }
        }
    }

    static void sendHome(ServerPlayer player, Home home) {
        MinecraftServer server = player.level().getServer();
        player.setGameMode(home.mode);
        player.resetFallDistance();
        ServerLevel level = server.getLevel(home.level);
        if (level == null) {
            sendToSpawn(player);
        } else {
            player.teleportTo(level, home.pos.x, home.pos.y, home.pos.z, Set.of(), home.yaw, home.pitch, true);
        }
    }

    static void sendToSpawn(ServerPlayer player) {
        MinecraftServer server = player.level().getServer();
        Vec3 spawn = Vec3.atBottomCenterOf(server.getRespawnData().pos());
        player.teleportTo(server.findRespawnDimension(), spawn.x, spawn.y, spawn.z, Set.of(), 0, 0, true);
    }
}
