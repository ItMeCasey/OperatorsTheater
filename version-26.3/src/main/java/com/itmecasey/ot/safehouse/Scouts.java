package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/** What the scouts come back with: parts, some of them better than common, and from the van now and then a rare find. */
final class Scouts {
    private Scouts() {
    }

    static void bring(ServerPlayer player, double least, double most, double better, boolean van) {
        RandomSource random = player.getRandom();
        int count = (int) least + random.nextInt(Math.max(1, (int) (most - least) + 1));
        for (int i = 0; i < count; i++) {
            give(player, random.nextDouble() < better ? (random.nextInt(4) == 0 ? "rare" : "uncommon") : "common");
        }
        if (van && random.nextDouble() < .05) {
            give(player, "relic");
        }
    }

    private static void give(ServerPlayer player, String rarity) {
        List<String> of = SafehouseData.partNames().stream().filter(name -> SafehouseData.rarity(name).equals(rarity)).toList();
        if (of.isEmpty()) {
            return;
        }
        Item item = BuiltInRegistries.ITEM.getValue(Ids.id(of.get(player.getRandom().nextInt(of.size()))));
        ItemStack found = new ItemStack(item);
        if (!player.getInventory().add(found)) {
            player.spawnAtLocation(player.level(), found);
        }
    }
}
