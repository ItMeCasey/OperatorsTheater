package com.itmecasey.ot.compat.jei;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.compat.Drops;
import java.util.List;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.recipe.types.IRecipeType;
import mezz.jei.api.registration.IRecipeCategoryRegistration;
import mezz.jei.api.registration.IRecipeRegistration;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** JEI finds this class by its annotation. BEI runs JEI plugins too and has its own plugin here, so with BEI this does nothing. */
@JeiPlugin
public class TheaterJeiPlugin implements IModPlugin {
    private static final IRecipeType<Drops.Page> TYPE = IRecipeType.create(Ids.id("drops"), Drops.Page.class);

    @Override
    public Identifier getPluginUid() {
        return Ids.id("jei");
    }

    @Override
    public void registerCategories(IRecipeCategoryRegistration registration) {
        if (!BarelyCoreMods.isLoaded("bei")) {
            registration.addRecipeCategories(new Category(registration.getJeiHelpers().getGuiHelper(), Drops.rows(Drops.pages())));
        }
    }

    @Override
    public void registerRecipes(IRecipeRegistration registration) {
        if (!BarelyCoreMods.isLoaded("bei")) {
            registration.addRecipes(TYPE, Drops.pages());
        }
    }

    private static final class Category implements IRecipeCategory<Drops.Page> {
        private final IDrawable icon;
        private final int rows;

        Category(IGuiHelper gui, int rows) {
            this.icon = gui.createDrawableItemStack(new ItemStack(Items.BARREL));
            this.rows = rows;
        }

        @Override
        public IRecipeType<Drops.Page> getRecipeType() {
            return TYPE;
        }

        @Override
        public Component getTitle() {
            return Component.translatable(Drops.TITLE);
        }

        @Override
        public int getWidth() {
            return 26 + Drops.COLUMNS * 18;
        }

        @Override
        public int getHeight() {
            return rows * 18;
        }

        @Override
        public IDrawable getIcon() {
            return icon;
        }

        @Override
        public void setRecipe(IRecipeLayoutBuilder builder, Drops.Page page, IFocusGroup focuses) {
            builder.addInputSlot(1, 1).setStandardSlotBackground().add(page.source());
            List<ItemStack> drops = page.drops();
            for (int i = 0; i < drops.size(); i++) {
                builder.addOutputSlot(27 + i % Drops.COLUMNS * 18, 1 + i / Drops.COLUMNS * 18).setStandardSlotBackground().add(drops.get(i));
            }
        }

        @Override
        public Identifier getIdentifier(Drops.Page page) {
            return page.id();
        }
    }
}
