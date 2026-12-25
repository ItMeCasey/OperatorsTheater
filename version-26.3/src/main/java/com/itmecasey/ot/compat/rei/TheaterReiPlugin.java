package com.itmecasey.ot.compat.rei;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.compat.Drops;
import com.mojang.serialization.MapCodec;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import me.shedaniel.math.Point;
import me.shedaniel.math.Rectangle;
import me.shedaniel.rei.api.client.gui.Renderer;
import me.shedaniel.rei.api.client.gui.widgets.Widget;
import me.shedaniel.rei.api.client.gui.widgets.Widgets;
import me.shedaniel.rei.api.client.plugins.REIClientPlugin;
import me.shedaniel.rei.api.client.registry.category.CategoryRegistry;
import me.shedaniel.rei.api.client.registry.display.DisplayCategory;
import me.shedaniel.rei.api.client.registry.display.DisplayRegistry;
import me.shedaniel.rei.api.common.category.CategoryIdentifier;
import me.shedaniel.rei.api.common.display.DisplaySerializer;
import me.shedaniel.rei.api.common.display.basic.BasicDisplay;
import me.shedaniel.rei.api.common.util.EntryIngredients;
import me.shedaniel.rei.api.common.util.EntryStacks;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.Items;

/** REI: the drop pages. Each loader has a small class with REI's annotation. */
public class TheaterReiPlugin implements REIClientPlugin {
    private static final CategoryIdentifier<PageDisplay> ID = CategoryIdentifier.of(Ids.id("drops"));

    @Override
    public void registerCategories(CategoryRegistry registry) {
        registry.add(new Category(Drops.rows(Drops.pages())));
    }

    @Override
    public void registerDisplays(DisplayRegistry registry) {
        Drops.pages().forEach(page -> registry.add(new PageDisplay(page)));
    }

    /** One page as REI sees it. These never travel, so the serializer only exists because REI asks every display for one. */
    static final class PageDisplay extends BasicDisplay {
        private static final DisplaySerializer<PageDisplay> SERIALIZER = DisplaySerializer.of(
                MapCodec.unit(() -> {
                    throw new UnsupportedOperationException("client-side only");
                }),
                StreamCodec.of((buf, display) -> {
                    throw new UnsupportedOperationException("client-side only");
                }, buf -> {
                    throw new UnsupportedOperationException("client-side only");
                }),
                false);

        PageDisplay(Drops.Page page) {
            super(List.of(EntryIngredients.of(page.source())), page.drops().stream().map(EntryIngredients::of).toList(), Optional.of(page.id()));
        }

        @Override
        public CategoryIdentifier<?> getCategoryIdentifier() {
            return ID;
        }

        @Override
        public DisplaySerializer<? extends PageDisplay> getSerializer() {
            return SERIALIZER;
        }
    }

    private record Category(int rows) implements DisplayCategory<PageDisplay> {
        @Override
        public CategoryIdentifier<? extends PageDisplay> getCategoryIdentifier() {
            return ID;
        }

        @Override
        public Component getTitle() {
            return Component.translatable(Drops.TITLE);
        }

        @Override
        public Renderer getIcon() {
            return EntryStacks.of(Items.BARREL);
        }

        @Override
        public int getDisplayHeight() {
            return rows * 18 + 10;
        }

        @Override
        public int getDisplayWidth(PageDisplay display) {
            return 26 + Drops.COLUMNS * 18 + 10;
        }

        @Override
        public List<Widget> setupDisplay(PageDisplay display, Rectangle bounds) {
            List<Widget> widgets = new ArrayList<>();
            widgets.add(Widgets.createRecipeBase(bounds));
            int x = bounds.x + 6;
            int y = bounds.y + 6;
            widgets.add(Widgets.createSlot(new Point(x, y)).entries(display.getInputEntries().getFirst()).markInput());
            for (int i = 0; i < display.getOutputEntries().size(); i++) {
                widgets.add(Widgets.createSlot(new Point(x + 26 + i % Drops.COLUMNS * 18, y + i / Drops.COLUMNS * 18))
                        .entries(display.getOutputEntries().get(i)).markOutput());
            }
            return widgets;
        }
    }
}
