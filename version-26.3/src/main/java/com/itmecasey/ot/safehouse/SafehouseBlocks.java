package com.itmecasey.ot.safehouse;

import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations;
import com.itmecasey.barelycore.api.registration.BarelyCoreRegistrations.Entry;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.ModInfo;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;

/** The stations, the walls of the rooms, and the parts that stations are built from. */
public final class SafehouseBlocks {
    public static final List<String> ROOM_BLOCKS = List.of("sh_wallpaper_green", "sh_wallpaper_green_peeling", "sh_wallpaper_blue", "sh_wallpaper_blue_peeling",
        "sh_wallpaper_ochre", "sh_wallpaper_ochre_peeling", "sh_wallpaper_pink", "sh_wallpaper_pink_peeling", "sh_window_boards", "sh_window_tight", "sh_window_curtain", "sh_boarded_door");
    private static final Map<String, Block> MADE = new LinkedHashMap<>();
    private static final Map<String, Item> ITEMS = new LinkedHashMap<>();

    private SafehouseBlocks() {
    }

    public static Block get(String name) {
        return MADE.computeIfAbsent(name, SafehouseBlocks::make);
    }

    private static Block make(String name) {
        // nothing here can be broken: the floor is its owner's, and it is put back together by the game alone
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of().setId(ResourceKey.create(Registries.BLOCK, Ids.id(name))).strength(-1, 3600000).noLootTable();
        if (ROOM_BLOCKS.contains(name)) {
            return new Block(properties.sound(SoundType.WOOD).lightLevel(state -> name.equals("sh_window_boards") ? 7 : 0));
        }
        Plan.Model model = Plan.models().stream().filter(m -> m.name().equals(name)).findFirst().orElseThrow();
        return new StationBlock(model, properties.sound(SoundType.METAL).noOcclusion());
    }

    public static List<Item> items() {
        return new ArrayList<>(ITEMS.values());
    }

    /** Names of every part and rare find, and the vegetables. */
    private static List<String> parts() {
        return Stream.concat(SafehouseData.partNames().stream(), Stream.of("vegetables")).toList();
    }

    public static void init() {
        List<String> blocks = Stream.concat(ROOM_BLOCKS.stream(), Plan.models().stream().map(Plan.Model::name)).toList();
        BarelyCoreRegistrations.registerAll(Registries.BLOCK, blocks.stream().map(name -> new Entry<Block>(ModInfo.ID, name, key -> get(name))).toList());
        BarelyCoreRegistrations.registerAll(Registries.ITEM, parts().stream().map(name -> new Entry<Item>(ModInfo.ID, name,
            key -> ITEMS.computeIfAbsent(name, n -> new Item(new Item.Properties().setId(ResourceKey.create(Registries.ITEM, Ids.id(n))).stacksTo(SafehouseData.stack(n)))))).toList());
    }
}
