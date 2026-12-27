package com.itmecasey.ot.neoforge.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.world.entity.Avatar;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.decoration.Mannequin;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Keeps fallen swimming-pose Mannequin corpses lying completely flat and still on the ground. */
@Mixin(AvatarRenderer.class)
abstract class AvatarRendererMixin {
    @Inject(method = "extractRenderState(Lnet/minecraft/world/entity/Avatar;Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;F)V", at = @At("RETURN"))
    private void ot$freezeCorpsePose(Avatar entity, AvatarRenderState state, float partialTicks, CallbackInfo info) {
        if (entity instanceof Mannequin && entity.getPose() == Pose.SWIMMING) {
            state.ageInTicks = 0.0F;
            state.walkAnimationPos = 0.0F;
            state.walkAnimationSpeed = 0.0F;
            // Zero swimAmount so HumanoidModel does not pose the arms/head into a swimming stroke;
            // ot$layCorpseFlat applies the horizontal ground rotation directly in setupRotations.
            state.swimAmount = 0.0F;
            state.isVisuallySwimming = true;
            state.xRot = 0.0F;
            state.yRot = 0.0F;
        }
    }

    @Inject(method = "setupRotations(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;FF)V", at = @At("TAIL"))
    private void ot$layCorpseFlat(AvatarRenderState state, PoseStack poseStack, float bodyRot, float entityScale, CallbackInfo info) {
        if (state.isVisuallySwimming && state.swimAmount == 0.0F && state.ageInTicks == 0.0F && !state.isFallFlying) {
            poseStack.rotateDegrees(Axis.XP, -90.0F);
            poseStack.translate(0.0F, -1.0F, 0.3F);
        }
    }
}
