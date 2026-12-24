package com.itmecasey.ot;

import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.barelycore.api.registration.BarelyCoreTabs;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;

/** Names what there is to register, and only touches {@link OtContent} once the registries ask for it. */
final class Registration {
    private Registration() {
    }

    static void init() {
        BarelyCoreRegistrations.registerAll(Registries.BLOCK, List.of(new Entry<Block>(ModInfo.ID, "raid_terminal", key -> OtContent.TERMINAL)));
        BarelyCoreRegistrations.registerAll(Registries.ITEM, List.of(new Entry<Item>(ModInfo.ID, "raid_terminal",
            key -> new BlockItem(OtContent.TERMINAL, new Item.Properties().setId(ResourceKey.create(Registries.ITEM, Ids.id("raid_terminal"))).useBlockDescriptionPrefix()))));
        BarelyCoreTabs.register(ModInfo.ID, "main", Component.translatable("itemGroup.ot"), () -> OtContent.TERMINAL, output -> output.accept(OtContent.TERMINAL));
    }
}
