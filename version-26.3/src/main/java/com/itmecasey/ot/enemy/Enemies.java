package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.entity.BarelyCoreEntities;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.OtContent;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;

/** Registers the people on the maps. */
public final class Enemies {
    /** Sounds as the Black Guard comes in, faint at first. */
    public static final SoundEvent HORN = SoundEvent.createVariableRangeEvent(Ids.id("raid.black_guard_horn"));

    public static Supplier<Item> strayEgg;
    public static Supplier<Item> wardenEgg;
    public static Supplier<Item> crowEgg;
    public static Supplier<Item> blackGuardEgg;
    public static Supplier<Item> hunterEgg;
    public static Supplier<Item> operatorEgg;
    public static Supplier<Item> foremanEgg;
    public static final List<Supplier<Item>> bossEggs = new ArrayList<>();
    public static Supplier<Item> foremanGuardEgg;

    private Enemies() {
    }

    public static void init() {
        for (Boss.Kind kind : Boss.Kind.values()) {
            BarelyCoreRegistrations.registerAll(Registries.ENTITY_TYPE, List.of(new Entry<EntityType<?>>(ModInfo.ID, kind.id, key -> OtContent.boss(kind.ordinal()))));
            BarelyCoreEntities.attributes(() -> OtContent.boss(kind.ordinal()), () -> Boss.attributes(kind));
            bossEggs.add(BarelyCoreEntities.spawnEgg(ModInfo.ID, kind.id + "_spawn_egg", () -> OtContent.boss(kind.ordinal()), 0x2A2420, 0xC08A2A));
        }
        BarelyCoreRegistrations.registerAll(Registries.SOUND_EVENT, List.of(new Entry<SoundEvent>(ModInfo.ID, "raid.black_guard_horn", key -> HORN)));
        BarelyCoreRegistrations.registerAll(Registries.ENTITY_TYPE, List.of(new Entry<EntityType<?>>(ModInfo.ID, "stray", key -> OtContent.STRAY),
            new Entry<EntityType<?>>(ModInfo.ID, "warden", key -> OtContent.WARDEN),
            new Entry<EntityType<?>>(ModInfo.ID, "crow", key -> OtContent.CROW),
            new Entry<EntityType<?>>(ModInfo.ID, "black_guard", key -> OtContent.BLACK_GUARD),
            new Entry<EntityType<?>>(ModInfo.ID, "foreman", key -> OtContent.FOREMAN),
            new Entry<EntityType<?>>(ModInfo.ID, "foreman_guard", key -> OtContent.FOREMAN_GUARD)));
        BarelyCoreEntities.attributes(() -> OtContent.FOREMAN, Foreman::bossAttributes);
        BarelyCoreEntities.attributes(() -> OtContent.FOREMAN_GUARD, Fighter::attributes);
        BarelyCoreEntities.attributes(() -> OtContent.BLACK_GUARD, Fighter::attributes);
        BarelyCoreRegistrations.registerAll(Registries.ENTITY_TYPE, List.of(new Entry<EntityType<?>>(ModInfo.ID, "hunter", key -> OtContent.HUNTER)));
        BarelyCoreEntities.attributes(() -> OtContent.HUNTER, Hunter::hunterAttributes);
        hunterEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "hunter_spawn_egg", () -> OtContent.HUNTER, 0x3A4228, 0x8A7A50);
        BarelyCoreRegistrations.registerAll(Registries.ENTITY_TYPE, List.of(new Entry<EntityType<?>>(ModInfo.ID, "operator", key -> OtContent.OPERATOR)));
        BarelyCoreEntities.attributes(() -> OtContent.OPERATOR, Fighter::attributes);
        operatorEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "operator_spawn_egg", () -> OtContent.OPERATOR, 0x4A5238, 0x20241C);
        BarelyCoreEntities.attributes(() -> OtContent.STRAY, Fighter::attributes);
        BarelyCoreEntities.attributes(() -> OtContent.WARDEN, Fighter::attributes);
        BarelyCoreEntities.attributes(() -> OtContent.CROW, Fighter::attributes);
        strayEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "stray_spawn_egg", () -> OtContent.STRAY, 0x5B5545, 0x8A6F4E);
        wardenEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "warden_spawn_egg", () -> OtContent.WARDEN, 0x3E4630, 0xA02820);
        crowEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "crow_spawn_egg", () -> OtContent.CROW, 0x6A6E72, 0x1C1D1F);
        blackGuardEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "black_guard_spawn_egg", () -> OtContent.BLACK_GUARD, 0x1C1D1F, 0x3A3D42);
        foremanEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "foreman_spawn_egg", () -> OtContent.FOREMAN, 0x5A4630, 0xC08A2A);
        foremanGuardEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "foreman_guard_spawn_egg", () -> OtContent.FOREMAN_GUARD, 0x3C4A5A, 0xC08A2A);
    }
}
