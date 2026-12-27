package com.itmecasey.ot.neoforge.mixin;

import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.world.entity.Avatar;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.decoration.Mannequin;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Freezes animation state on fallen swimming-pose Mannequin corpses so they lie completely still. */
@Mixin(AvatarRenderer.class)
abstract class AvatarRendererMixin {
    @Inject(method = "extractRenderState", at = @At("RETURN"))
    private void ot$freezeCorpsePose(Avatar entity, AvatarRenderState state, float partialTicks, CallbackInfo info) {
        if (entity instanceof Mannequin && entity.getPose() == Pose.SWIMMING) {
            state.ageInTicks = 0.0F;
            state.walkAnimationPos = 0.0F;
            state.walkAnimationSpeed = 0.0F;
            state.swimAmount = 0.0F;
            state.xRot = 0.0F;
            state.yRot = 0.0F;
        }
    }
}
