package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
import com.mojang.serialization.Codec;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.equipment.Equippable;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;

/**
 * Free raids with a kit drawn from {@code ot:gear/scav_run}. A player's own gear stays in the vault the whole time and comes back however
 * the run ends; what they carry out of it is added. When each may go again is kept here.
 */
public final class ScavRuns extends SavedData {
    private static final SavedDataType<ScavRuns> TYPE = new SavedDataType<>(Ids.id("scav_runs"), ScavRuns::new,
        Codec.unboundedMap(UUIDUtil.STRING_CODEC, Codec.LONG).xmap(ScavRuns::new, runs -> Map.copyOf(runs.next)));

    private final Map<UUID, Long> next = new HashMap<>();

    private ScavRuns() {
    }

    private ScavRuns(Map<UUID, Long> next) {
        this.next.putAll(next);
    }

    static ScavRuns of(MinecraftServer server) {
        return server.getDataStorage().computeIfAbsent(TYPE);
    }

    /** Seconds until this player may go on another run. */
    int wait(UUID player) {
        return (int) Math.max(0, (next.getOrDefault(player, 0L) - System.currentTimeMillis() + 999) / 1000);
    }

    void went(UUID player) {
        next.put(player, System.currentTimeMillis() + OtConfig.scavCooldownMinutes.get() * 60_000L);
        setDirty();
    }

    /** Puts a drawn kit on a player whose own gear is in the vault already. */
    static void equip(ServerPlayer player) {
        Vault.equip(player, List.of());
        var table = player.level().getServer().reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, Ids.id("gear/scav_run")));
        for (ItemStack stack : table.getRandomItems(new LootParams.Builder(player.level()).withParameter(LootContextParams.ORIGIN, player.position())
            .withParameter(LootContextParams.THIS_ENTITY, player).create(LootContextParamSets.GIFT))) {
            Equippable worn = stack.get(DataComponents.EQUIPPABLE);
            EquipmentSlot slot = worn == null ? null : worn.slot();
            if (slot != null && slot.isArmor() && player.getItemBySlot(slot).isEmpty()) {
                player.setItemSlot(slot, stack);
            } else {
                player.getInventory().add(stack);
            }
        }
    }
}
