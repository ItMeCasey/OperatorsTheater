package com.itmecasey.ot.neoforge.mixin;

import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.client.RaidView;
import com.itmecasey.ot.client.WatchView;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Suppresses vanilla view/hand bobbing in raids so our own sway method drives motion exclusively. */
@Mixin(GameRenderer.class)
abstract class GameRendererMixin {
    @Inject(method = "bobView", at = @At("HEAD"), cancellable = true)
    private void ot$disableBobInRaid(CameraRenderState camera, PoseStack poseStack, CallbackInfo info) {
        if (RaidView.inRaid() || WatchView.watching() || RaidWorld.current()) {
            info.cancel();
        }
    }
}
