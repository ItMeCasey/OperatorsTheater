package com.itmecasey.ot.enemy;

import com.itmecasey.barelycore.api.entity.BarelyCoreEntities;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.OtContent;
import java.util.List;
import java.util.function.Supplier;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;

/** Registers the people on the maps. */
public final class Enemies {
    public static Supplier<Item> strayEgg;
    public static Supplier<Item> wardenEgg;

    private Enemies() {
    }

    public static void init() {
        BarelyCoreRegistrations.registerAll(Registries.ENTITY_TYPE, List.of(new Entry<EntityType<?>>(ModInfo.ID, "stray", key -> OtContent.STRAY),
            new Entry<EntityType<?>>(ModInfo.ID, "warden", key -> OtContent.WARDEN)));
        BarelyCoreEntities.attributes(() -> OtContent.STRAY, Fighter::attributes);
        BarelyCoreEntities.attributes(() -> OtContent.WARDEN, Fighter::attributes);
        strayEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "stray_spawn_egg", () -> OtContent.STRAY, 0x5B5545, 0x8A6F4E);
        wardenEgg = BarelyCoreEntities.spawnEgg(ModInfo.ID, "warden_spawn_egg", () -> OtContent.WARDEN, 0x3E4630, 0xA02820);
    }
}
