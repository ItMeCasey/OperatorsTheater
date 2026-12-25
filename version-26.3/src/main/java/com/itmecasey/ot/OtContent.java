package com.itmecasey.ot;

import com.itmecasey.ot.enemy.BlackGuard;
import com.itmecasey.ot.enemy.Crow;
import com.itmecasey.ot.enemy.Stray;
import com.itmecasey.ot.enemy.Warden;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;

/** Blocks, items and entities. Loading this class makes them, which only works while the registries are open: see {@link Registration}. */
public final class OtContent {
    public static final RaidTerminalBlock TERMINAL = new RaidTerminalBlock(BlockBehaviour.Properties.of().setId(ResourceKey.create(Registries.BLOCK, Ids.id("raid_terminal")))
        .strength(3.5F, 6).sound(SoundType.METAL).requiresCorrectToolForDrops().noOcclusion());

    public static final EntityType<Stray> STRAY = EntityType.Builder.<Stray>of(Stray::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("stray")));

    public static final EntityType<Warden> WARDEN = EntityType.Builder.<Warden>of(Warden::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("warden")));

    public static final EntityType<Crow> CROW = EntityType.Builder.<Crow>of(Crow::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("crow")));

    public static final EntityType<BlackGuard> BLACK_GUARD = EntityType.Builder.<BlackGuard>of(BlackGuard::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("black_guard")));

    private OtContent() {
    }
}
