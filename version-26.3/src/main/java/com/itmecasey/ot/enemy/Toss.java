package com.itmecasey.ot.enemy;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** Works out how to throw a grenade so that it comes down at a place. */
final class Toss {
    /** How Operator's Armory's grenades fly. */
    private static final double DRAG = .985;
    private static final double GRAVITY = .05;
    private static final double[] SPEEDS = {.75, 1, 1.25};
    /** It rolls on a little after it lands. */
    private static final double SHORT = 1;
    private static final double CLOSE = 2.5;

    private Toss() {
    }

    /** The first movement of the flattest throw that gets there past everything in between, or null. */
    static @Nullable Vec3 way(Entity by, Vec3 from, Vec3 to) {
        Vec3 flat = new Vec3(to.x - from.x, 0, to.z - from.z);
        Vec3 aim = to.subtract(flat.normalize().scale(SHORT));
        for (int up = 5; up <= 65; up += 10) {
            for (double speed : SPEEDS) {
                double rise = Math.toRadians(up);
                Vec3 go = flat.normalize().scale(Math.cos(rise) * speed).add(0, Math.sin(rise) * speed, 0);
                Vec3 end = lands(by, from, go);
                if (end != null && end.distanceTo(aim) < CLOSE) {
                    return go;
                }
            }
        }
        return null;
    }

    /** Where it first touches the ground, null when it hits a wall before that. */
    private static @Nullable Vec3 lands(Entity by, Vec3 from, Vec3 go) {
        Vec3 at = from;
        for (int tick = 0; tick < 70; tick++) {
            go = new Vec3(go.x * DRAG, go.y * DRAG - GRAVITY, go.z * DRAG);
            Vec3 next = at.add(go);
            BlockHitResult hit = by.level().clip(new ClipContext(at, next, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, by));
            if (hit.getType() != HitResult.Type.MISS) {
                return hit.getDirection().getStepY() > 0 ? hit.getLocation() : null;
            }
            at = next;
        }
        return null;
    }
}
