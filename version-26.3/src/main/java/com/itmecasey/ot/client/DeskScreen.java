package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.safehouse.DeskAction;
import com.itmecasey.ot.safehouse.DeskPayload;
import net.minecraft.client.Minecraft;

/** A station of the Safehouse or a boarded door: what the server last said about it. */
public final class DeskScreen extends CoreScreen {
    private static final int WIDTH = 220;
    private static final int HEIGHT = 200;
    private static final int TOP = 20;

    private DeskPayload now;

    private DeskScreen(DeskPayload now) {
        super(now.title(), WIDTH, HEIGHT);
        this.now = now;
    }

    static void show(DeskPayload payload) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.gui.screen() instanceof DeskScreen screen) {
            screen.now = payload;
            if (payload.open()) {
                minecraft.gui.setScreen(new DeskScreen(payload));
            }
        } else if (payload.open()) {
            minecraft.gui.setScreen(new DeskScreen(payload));
        }
    }

    @Override
    protected void initWidgets() {
        addRenderableWidget(new RowList(panelLeft() + 8, panelTop() + TOP, WIDTH - 16, HEIGHT - TOP - 8, now.title(), () -> now.rows().stream()
            .map(row -> new RowList.Row(row.name(), row.right(), !row.action().isEmpty(), !row.action().isEmpty())).toList(),
            row -> BarelyCorePayloads.sendToServer(new DeskAction(now.rows().get(row).action()))));
    }

    @Override
    public void removed() {
        super.removed();
        // a newer screen of the same desk, or a chest it opened, keeps the server's view as it is
        if (Minecraft.getInstance().getConnection() != null && !(Minecraft.getInstance().gui.screen() instanceof DeskScreen)) {
            BarelyCorePayloads.sendToServer(new DeskAction(""));
        }
    }
}
