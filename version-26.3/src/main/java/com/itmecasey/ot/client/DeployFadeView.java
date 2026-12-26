package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.raid.RaidReadyPayload;
import com.itmecasey.ot.raid.RaidSyncPayload;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

/**
 * Coordinates the client-side frozen raid start screen and smooth fade-in once all squad members are loaded.
 */
public final class DeployFadeView {
    private static final int BACK_RGB = 0x0A0C0E;
    private static final int AMBER = 0xFFE8B45A;
    private static final int MUTED = 0xFFB4B8B0;

    private static boolean waiting;
    private static int readyCount;
    private static int expectedCount;
    private static long fadeStartMs;
    private static int fadeMs = RaidSyncPayload.DEFAULT_FADE_MS;
    private static boolean awaitingReady;
    private static boolean sentReady;

    private DeployFadeView() {
    }

    static void onMap() {
        awaitingReady = true;
        sentReady = false;
    }

    static void onSync(RaidSyncPayload payload) {
        if (payload.waiting()) {
            waiting = true;
            readyCount = payload.readyCount();
            expectedCount = payload.expectedCount();
            fadeStartMs = 0L;
        } else {
            if (payload.fadeMs() > 0) {
                fadeStartMs = System.currentTimeMillis();
                fadeMs = payload.fadeMs();
            }
            waiting = false;
            readyCount = payload.readyCount();
            expectedCount = payload.expectedCount();
        }
    }

    static void clear() {
        waiting = false;
        readyCount = 0;
        expectedCount = 0;
        fadeStartMs = 0L;
        fadeMs = RaidSyncPayload.DEFAULT_FADE_MS;
        awaitingReady = false;
        sentReady = false;
    }

    static boolean isWaiting() {
        return waiting;
    }

    static void tick(Minecraft minecraft) {
        if (!awaitingReady || sentReady) {
            return;
        }
        if (minecraft.player == null || minecraft.level == null) {
            return;
        }
        int cx = minecraft.player.blockPosition().getX() >> 4;
        int cz = minecraft.player.blockPosition().getZ() >> 4;
        if (minecraft.level.getChunkSource().hasChunk(cx, cz)) {
            BarelyCorePayloads.sendToServer(RaidReadyPayload.INSTANCE);
            sentReady = true;
            awaitingReady = false;
        }
    }

    static void draw(Canvas canvas, float partialTick) {
        float alpha;
        if (waiting) {
            alpha = 1.0f;
        } else if (fadeStartMs > 0L) {
            float t = (System.currentTimeMillis() - fadeStartMs) / (float) Math.max(1, fadeMs);
            if (t >= 1.0f) {
                fadeStartMs = 0L;
                return;
            }
            float inv = 1.0f - Math.clamp(t, 0.0f, 1.0f);
            alpha = inv * inv * inv;
        } else {
            return;
        }
        int a = Math.clamp(Math.round(alpha * 255.0f), 0, 255);
        if (a <= 0) {
            return;
        }
        int w = canvas.raw().guiWidth();
        int h = canvas.raw().guiHeight();
        canvas.fill(0, 0, w, h, (a << 24) | BACK_RGB);
        if (waiting) {
            Component text = expectedCount <= 1
                ? Component.translatable("gui.ot.deploy.synchronizing")
                : Component.translatable("gui.ot.deploy.waiting", readyCount, expectedCount);
            int tw = canvas.textWidth(text);
            int tx = (w - tw) / 2;
            int ty = h / 2 - 4;
            canvas.text(text, tx, ty, AMBER);
            Component sub = Component.translatable("gui.ot.deploy.holding");
            canvas.text(sub, (w - canvas.textWidth(sub)) / 2, ty + 14, MUTED);
        }
    }
}
