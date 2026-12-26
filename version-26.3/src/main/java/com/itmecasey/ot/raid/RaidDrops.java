package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.RaidWorld;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Tarkov-style loose item behavior in Raid worlds: disables vanilla walk-over auto-pickup (players use {@code F} via
 * {@link TakeLootPayload}) and places player-dropped items cleanly on the nearest solid surface instead of tossing them.
 */
public final class RaidDrops {
    private RaidDrops() {
    }

    public static void init() {
        BarelyCoreEvents.itemPickup((player, item) -> RaidWorld.current());
    }

    /**
     * Repositions a player-tossed {@link ItemEntity} onto the nearest solid surface along the player's look ray (or safely
     * at their feet if no ground is found below). Mutates the tossed entity in place before it enters the level so the
     * {@code ItemStack} and all of its components are conserved 1:1 with zero duplication or loss.
     */
    public static void placeDropped(ServerPlayer player, ItemEntity item) {
        if (player == null || item == null || !RaidWorld.current() || player.level().isClientSide() || item.getItem().isEmpty()) {
            return;
        }
        Level level = player.level();
        Vec3 eye = player.getEyePosition();
        Vec3 look = player.getViewVector(1.0F);
        Vec3 end = eye.add(look.scale(DropPlacement.MAX_REACH));
        BlockHitResult hit = level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        boolean hitBlock = hit.getType() == HitResult.Type.BLOCK;
        Direction face = hitBlock ? hit.getDirection() : Direction.UP;
        Vec3 hitPos = hit.getLocation();

        DropPlacement.Point cand = DropPlacement.candidate(
            eye.x, eye.y, eye.z,
            look.x, look.y, look.z,
            DropPlacement.MAX_REACH,
            hitBlock,
            hitPos.x, hitPos.y, hitPos.z,
            face.getStepX(), face.getStepY(), face.getStepZ()
        );

        Vec3 downStart = new Vec3(cand.x(), cand.y(), cand.z());
        Vec3 downEnd = new Vec3(cand.x(), cand.y() - DropPlacement.MAX_DROP_SEARCH, cand.z());
        BlockHitResult ground = level.clip(new ClipContext(downStart, downEnd, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));

        boolean foundGround = ground.getType() == HitResult.Type.BLOCK;
        double groundY = foundGround ? ground.getLocation().y : player.getY();
        if (!foundGround) {
            Vec3 feetStart = new Vec3(player.getX(), player.getY() + 0.5, player.getZ());
            Vec3 feetEnd = new Vec3(player.getX(), player.getY() - 2.0, player.getZ());
            BlockHitResult feetGround = level.clip(new ClipContext(feetStart, feetEnd, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
            if (feetGround.getType() == HitResult.Type.BLOCK) {
                groundY = feetGround.getLocation().y;
            }
        }

        DropPlacement.Point placed = DropPlacement.resolve(
            cand.x(), cand.z(),
            foundGround, groundY,
            player.getX(), groundY, player.getZ()
        );

        item.snapTo(placed.x(), placed.y(), placed.z(), player.getYRot(), 0.0F);
        item.setDeltaMovement(Vec3.ZERO);
        item.setNeverPickUp();
        item.setUnlimitedLifetime();
    }
}
