package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.client.widget.TextButton;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.LeaveRaid;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.network.chat.Component;

/** What Escape brings up in a raid, in place of the game's menu. The raid goes on behind it. */
public final class RaidMenu extends CoreScreen {
    private static final int WIDTH = 150;
    private static final int HEIGHT = 24 + 3 * TextButton.HEIGHT + 2 * 4 + 8;

    public RaidMenu() {
        super(Component.translatable("gui.ot.menu"), WIDTH, HEIGHT);
    }

    @Override
    protected void initWidgets() {
        int x = panelLeft() + 8;
        int y = panelTop() + 24;
        addRenderableWidget(new TextButton(x, y, WIDTH - 16, Component.translatable("gui.ot.menu.return"), this::onClose));
        addRenderableWidget(new TextButton(x, y + TextButton.HEIGHT + 4, WIDTH - 16, Component.translatable("gui.ot.menu.settings"),
            () -> minecraft.gui.setScreen(new OptionsScreen(this, minecraft.options))));
        addRenderableWidget(new TextButton(x, y + 2 * (TextButton.HEIGHT + 4), WIDTH - 16, Component.translatable("gui.ot.menu.leave"), () -> {
            BarelyCorePayloads.sendToServer(new LeaveRaid());
            onClose();
        }));
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
