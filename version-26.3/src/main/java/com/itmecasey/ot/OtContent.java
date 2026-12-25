package com.itmecasey.ot;

import com.itmecasey.ot.enemy.BlackGuard;
import com.itmecasey.ot.enemy.Boss;
import com.itmecasey.ot.enemy.Crow;
import com.itmecasey.ot.enemy.Foreman;
import com.itmecasey.ot.enemy.ForemanGuard;
import com.itmecasey.ot.enemy.Hunter;
import com.itmecasey.ot.enemy.Operator;
import com.itmecasey.ot.enemy.Stray;
import com.itmecasey.ot.enemy.Warden;
import java.util.List;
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
    public static final EntityType<Hunter> HUNTER = EntityType.Builder.<Hunter>of(Hunter::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("hunter")));

    public static final EntityType<Operator> OPERATOR = EntityType.Builder.<Operator>of(Operator::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("operator")));

    public static final EntityType<Foreman> FOREMAN = EntityType.Builder.<Foreman>of(Foreman::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("foreman")));

    public static final EntityType<ForemanGuard> FOREMAN_GUARD = EntityType.Builder.<ForemanGuard>of(ForemanGuard::new, MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
        .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id("foreman_guard")));

    public static final EntityType<Boss> JACK = boss(Boss.Kind.JACK);
    public static final EntityType<Boss> RUTH = boss(Boss.Kind.RUTH);
    public static final EntityType<Boss> DEAN = boss(Boss.Kind.DEAN);
    public static final EntityType<Boss> VARGA = boss(Boss.Kind.VARGA);
    public static final EntityType<Boss> VARGA_GUARD = boss(Boss.Kind.VARGA_GUARD);
    public static final EntityType<Boss> SEXTON = boss(Boss.Kind.SEXTON);
    public static final EntityType<Boss> WIDOW = boss(Boss.Kind.WIDOW);
    public static final EntityType<Boss> POWDERMAN = boss(Boss.Kind.POWDERMAN);
    public static final EntityType<Boss> CONDUCTOR = boss(Boss.Kind.CONDUCTOR);

    private static EntityType<Boss> boss(Boss.Kind kind) {
        return EntityType.Builder.<Boss>of((type, level) -> new Boss(type, level, kind), MobCategory.MONSTER).sized(.6F, 1.8F).eyeHeight(1.62F).clientTrackingRange(10)
            .noLootTable().build(ResourceKey.create(Registries.ENTITY_TYPE, Ids.id(kind.id)));
    }

    public static EntityType<Boss> boss(int ordinal) {
        return List.of(JACK, RUTH, DEAN, VARGA, VARGA_GUARD, SEXTON, WIDOW, POWDERMAN, CONDUCTOR).get(ordinal);
    }

    private OtContent() {
    }
}
