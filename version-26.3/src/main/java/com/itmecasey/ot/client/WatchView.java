package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.WatchAction;
import com.itmecasey.ot.raid.WatchPayload;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

/** Whom a fallen player watches, always through that one's eyes. */
public final class WatchView {
    private static WatchPayload now = WatchPayload.OVER;

    private WatchView() {
    }

    public static boolean watching() {
        return now.count() > 0;
    }

    static void update(WatchPayload payload) {
        now = payload;
    }

    static void clear() {
        now = WatchPayload.OVER;
    }

    static void tick(Minecraft minecraft) {
        if (watching() && minecraft.options.getCameraType() != CameraType.FIRST_PERSON) {
            minecraft.options.setCameraType(CameraType.FIRST_PERSON);
        }
    }

    static void press(int step) {
        if (watching()) {
            BarelyCorePayloads.sendToServer(new WatchAction(step));
        }
    }

    static void draw(Canvas canvas, float partialTick) {
        if (!watching()) {
            return;
        }
        Component text = Component.translatable("gui.ot.watching", now.name(), now.index(), now.count());
        int middle = canvas.raw().guiWidth() / 2;
        int y = canvas.raw().guiHeight() - 60;
        int half = canvas.textWidth(text) / 2 + 6;
        canvas.fill(middle - half, y, middle + half, y + 16, 0xB4101210);
        canvas.text(text, middle - canvas.textWidth(text) / 2, y + 4, 0xFFF2F2EE);
    }
}
