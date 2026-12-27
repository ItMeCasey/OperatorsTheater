package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.Ids;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * What the places for loot hold without a loot mod: a barrel with vanilla goods, or with Armory's gear, where a spot is free, and things on the floor
 * at loose spots. Furniture of the map stays furniture. All of it goes with the raid's copy of the map.
 */
final class SimpleLoot {
    private SimpleLoot() {
    }

    private static ResourceKey<LootTable> table(String name) {
        return ResourceKey.create(Registries.LOOT_TABLE, Ids.id("loot/" + name));
    }

    private static String of(String kind) {
        return switch (kind) {
            case "weapon_crate", "ammo_box", "supply_crate" -> BarelyCoreMods.isLoaded("oa") ? "weapons_armory" : "weapons";
            case "medical_case" -> "medical";
            case "safe", "cash_register", "briefcase" -> "valuables";
            default -> "general";
        };
    }

    private static void safehouse(ServerLevel level, BarrelBlockEntity barrel, String place, Vec3 at) {
        LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, at).create(LootContextParamSets.CHEST);
        int slot = 0;
        for (ItemStack stack : level.getServer().reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, Ids.id("safehouse/" + place))).getRandomItems(params)) {
            while (slot < barrel.getContainerSize() && !barrel.getItem(slot).isEmpty()) {
                slot++;
            }
            if (slot < barrel.getContainerSize()) {
                barrel.setItem(slot, stack);
            }
        }
    }

    /**
     * Parts for the Safehouse where a loot mod makes the loot: its containers are its own, so the parts lie on the floor at loose spots, now and then one
     * of the rare finds. Skips spots already occupied by another loose item so we never stack a floating ItemEntity on top of a resting oe:find entity.
     */
    static void parts(ServerLevel level, List<LootSpots.Loose> loose) {
        for (LootSpots.Loose spot : loose) {
            if (hasLooseAt(level, spot.pos())) {
                continue;
            }
            if (level.getRandom().nextFloat() < .3F) {
                drop(level, spot.place(), spot.pos());
            } else if (level.getRandom().nextFloat() < .1F) {
                drop(level, "rare", spot.pos());
            }
        }
    }

    private static boolean hasLooseAt(ServerLevel level, Vec3 at) {
        AABB box = AABB.ofSize(at, 0.75, 0.75, 0.75);
        return !level.getEntities((Entity) null, box, entity -> {
            if (entity instanceof ItemEntity) {
                return true;
            }
            var id = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType());
            return id != null && "oe".equals(id.getNamespace()) && "find".equals(id.getPath());
        }).isEmpty();
    }

    /** The first thing a Safehouse table gives, on the floor. */
    private static void drop(ServerLevel level, String table, Vec3 at) {
        LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, at).create(LootContextParamSets.CHEST);
        level.getServer().reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, Ids.id("safehouse/" + table))).getRandomItems(params).stream().findFirst()
            .ifPresent(stack -> {
                ItemEntity lying = new ItemEntity(level, at.x, at.y + 0.1, at.z, FoundInRaid.mark(stack), 0, 0, 0);
                lying.setUnlimitedLifetime();
                level.addFreshEntity(lying);
            });
    }

    static void place(ServerLevel level, List<LootSpots.Container> containers, List<LootSpots.Loose> loose) {
        for (LootSpots.Container spot : containers) {
            if (!spot.block() && level.getBlockState(spot.pos()).canBeReplaced() && !spot.facing().getAxis().isVertical()) {
                level.setBlock(spot.pos(), Blocks.BARREL.defaultBlockState().setValue(BarrelBlock.FACING, spot.facing()), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                if (level.getBlockEntity(spot.pos()) instanceof BarrelBlockEntity barrel) {
                    barrel.setLootTable(table(of(spot.kind())), level.getRandom().nextLong());
                    // filled now and not when opened, to mark what is in it
                    barrel.unpackLootTable(null);
                    // parts for the Safehouse lie where the design puts them, and now and then a rare find in a safe
                    safehouse(level, barrel, spot.place(), Vec3.atCenterOf(spot.pos()));
                    if (spot.kind().equals("safe")) {
                        safehouse(level, barrel, "rare", Vec3.atCenterOf(spot.pos()));
                    }
                    for (int slot = 0; slot < barrel.getContainerSize(); slot++) {
                        FoundInRaid.mark(barrel.getItem(slot));
                    }
                }
            }
        }
        for (LootSpots.Loose spot : loose) {
            Vec3 at = spot.pos();
            LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, at).create(LootContextParamSets.CHEST);
            for (ItemStack stack : level.getServer().reloadableRegistries().getLootTable(table("loose")).getRandomItems(params)) {
                ItemEntity lying = new ItemEntity(level, at.x, at.y + 0.1, at.z, FoundInRaid.mark(stack), 0, 0, 0);
                lying.setUnlimitedLifetime();
                level.addFreshEntity(lying);
            }
        }
    }
}
