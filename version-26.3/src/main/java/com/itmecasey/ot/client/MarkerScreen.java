package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.screen.CoreScreen;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.MarkerAction;
import com.itmecasey.ot.raid.Markers;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

/** Which marker the tool places. */
public final class MarkerScreen extends CoreScreen {
    private static final int WIDTH = 150;
    private static final int TOP = 20;

    private final String now;

    private MarkerScreen(String now) {
        super(Component.translatable("item.ot.marker_tool"), WIDTH, TOP + Markers.MODES.size() * RowList.ROW + 10);
        this.now = now;
    }

    static void show(String now) {
        Minecraft.getInstance().gui.setScreen(new MarkerScreen(now));
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    protected void initWidgets() {
        addRenderableWidget(new RowList(panelLeft() + 8, panelTop() + TOP, WIDTH - 16, Markers.MODES.size() * RowList.ROW + 2, getTitle(), () -> Markers.MODES.stream()
            .map(mode -> new RowList.Row(Component.translatable("ot.marker.mode." + mode), Component.empty(), mode.equals(now), true)).toList(), row -> {
                BarelyCorePayloads.sendToServer(new MarkerAction(Markers.MODES.get(row)));
                onClose();
            }));
    }
}
