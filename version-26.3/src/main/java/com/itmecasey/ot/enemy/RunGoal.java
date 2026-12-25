package com.itmecasey.ot.enemy;

import java.util.EnumSet;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.phys.Vec3;

/** Away from a grenade, or from everything. */
final class RunGoal extends Goal {
    /** Operator's Armory's thrown grenades. */
    private static final Identifier GRENADE = Identifier.fromNamespaceAndPath("oa", "grenade");
    private static final double BLAST = 7;
    private final Fighter mob;

    RunGoal(Fighter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        // whoever holds a spot stays on it
        if (!mob.moves()) {
            return false;
        }
        if (mob.runningFrom() == null && (mob.tickCount + mob.getId()) % 6 < 2) {
            for (Entity near : mob.level().getEntities(mob, mob.getBoundingBox().inflate(BLAST), e -> BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).equals(GRENADE))) {
                // not from one that flies away, such as their own
                if (near.getDeltaMovement().lengthSqr() > .02 && near.getDeltaMovement().dot(mob.position().subtract(near.position())) < 0) {
                    continue;
                }
                if (mob.getSensing().hasLineOfSight(near)) {
                    mob.say("grenade");
                    mob.run(near.position());
                    break;
                }
            }
        }
        return mob.runningFrom() != null;
    }

    @Override
    public void start() {
        mob.setAggressive(false);
        mob.getNavigation().stop();
    }

    @Override
    public void tick() {
        Vec3 from = mob.runningFrom();
        if (from != null && mob.getNavigation().isDone()) {
            Vec3 to = LandRandomPos.getPosAway(mob, 16, 6, from);
            if (to != null) {
                mob.getNavigation().moveTo(to.x, to.y, to.z, 1.35);
            }
        }
    }

    @Override
    public void stop() {
        mob.getNavigation().stop();
    }
}
