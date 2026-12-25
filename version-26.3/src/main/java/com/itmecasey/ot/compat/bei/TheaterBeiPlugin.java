package com.itmecasey.ot.compat.bei;

import com.itmecasey.bei.api.BeiPlugin;
import com.itmecasey.bei.api.CustomRecipe;
import com.itmecasey.bei.api.IBeiPlugin;
import com.itmecasey.bei.api.ICategoryRegistration;
import com.itmecasey.bei.api.IRecipeRegistration;
import com.itmecasey.bei.api.RecipeCategory;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.compat.Drops;
import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** Barely Enough Items finds this class by its annotation, so only BEI loads it. */
@BeiPlugin
public class TheaterBeiPlugin implements IBeiPlugin {
    private RecipeCategory category;
    private List<Drops.Page> pages = List.of();

    @Override
    public void registerCategories(ICategoryRegistration registration) {
        pages = Drops.pages();
        int rows = Drops.rows(pages);
        RecipeCategory.Builder builder = RecipeCategory.builder(Ids.id("drops")).title(Component.translatable(Drops.TITLE))
                .station(new ItemStack(Items.BARREL)).size(26 + Drops.COLUMNS * 18, rows * 18).input(0, 0);
        for (int i = 0; i < rows * Drops.COLUMNS; i++) {
            builder.output(26 + i % Drops.COLUMNS * 18, i / Drops.COLUMNS * 18);
        }
        category = builder.build();
        registration.register(category);
    }

    @Override
    public void registerRecipes(IRecipeRegistration registration) {
        for (Drops.Page page : pages) {
            registration.add(category, CustomRecipe.builder().id(page.id().toString()).input(page.source())
                    .output(page.drops().toArray(ItemStack[]::new)).build());
        }
    }
}
