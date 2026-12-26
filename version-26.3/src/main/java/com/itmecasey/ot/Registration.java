package com.itmecasey.ot;

import com.itmecasey.ot.raid.Markers;
import java.util.Map;
import java.util.LinkedHashMap;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.barelycore.api.registration.BarelyCoreTabs;
import com.itmecasey.ot.enemy.Enemies;
import com.itmecasey.ot.safehouse.SafehouseBlocks;
import java.util.List;
import java.util.stream.Stream;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;

/** Names what there is to register, and only touches {@link OtContent} once the registries ask for it. */
final class Registration {
    private static final String TERMINAL = "raid_terminal";
    private static final List<String> NAMES = Stream.concat(Stream.of(TERMINAL), MapBlocks.names().stream()).toList();

    private Registration() {
    }

    static void init() {
        BarelyCoreRegistrations.registerAll(Registries.BLOCK, NAMES.stream().map(name -> new Entry<Block>(ModInfo.ID, name, key -> block(name))).toList());
        BarelyCoreRegistrations.registerAll(Registries.ITEM, NAMES.stream().map(name -> new Entry<Item>(ModInfo.ID, name,
            key -> new BlockItem(block(name), new Item.Properties().setId(ResourceKey.create(Registries.ITEM, Ids.id(name))).useBlockDescriptionPrefix().stacksTo(1)))).toList());
        Map<String, Item> keys = new LinkedHashMap<>();
        BarelyCoreRegistrations.registerAll(Registries.ITEM, Keys.NAMES.stream().map(name -> new Entry<Item>(ModInfo.ID, name,
            key -> keys.computeIfAbsent(name, n -> new Item(new Item.Properties().setId(ResourceKey.create(Registries.ITEM, Ids.id(n))).stacksTo(1))))).toList());
        BarelyCoreRegistrations.registerAll(Registries.ITEM, List.of(new Entry<Item>(ModInfo.ID, Markers.TOOL,
            key -> keys.computeIfAbsent(Markers.TOOL, n -> new MarkerToolItem(new Item.Properties().setId(ResourceKey.create(Registries.ITEM, Ids.id(n))).stacksTo(1))))));
        BarelyCoreTabs.register(ModInfo.ID, "main", Component.translatable("itemGroup.ot"), () -> OtContent.TERMINAL, output -> {
            NAMES.forEach(name -> output.accept(block(name)));
            keys.values().forEach(output::accept);
            SafehouseBlocks.items().forEach(output::accept);
            output.accept(Enemies.strayEgg.get());
            output.accept(Enemies.wardenEgg.get());
            output.accept(Enemies.crowEgg.get());
            output.accept(Enemies.operatorEgg.get());
            output.accept(Enemies.blackGuardEgg.get());
            output.accept(Enemies.foremanEgg.get());
            output.accept(Enemies.foremanGuardEgg.get());
            Enemies.bossEggs.forEach(egg -> output.accept(egg.get()));
        });
    }

    private static Block block(String name) {
        return name.equals(TERMINAL) ? OtContent.TERMINAL : MapBlocks.get(name);
    }
}
