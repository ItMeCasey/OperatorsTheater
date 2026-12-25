package com.itmecasey.ot.enemy;

import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.phys.Vec3;

/** Goes where somebody was, and looks around there. */
final class SearchGoal extends Goal {
    private static final int LONGEST = 500;
    private final Fighter mob;
    private Vec3 to = Vec3.ZERO;
    private int left;
    private int looks;

    SearchGoal(Fighter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return mob.search != null && mob.getTarget() == null;
    }

    @Override
    public boolean canContinueToUse() {
        return canUse() && left > 0 && looks > 0;
    }

    @Override
    public void start() {
        to = mob.search;
        left = LONGEST;
        looks = 4;
        mob.getNavigation().moveTo(to.x, to.y, to.z, .9);
    }

    @Override
    public void tick() {
        left -= 2;
        if (!to.equals(mob.search)) {
            start();
        } else if (mob.getNavigation().isDone() && --looks > 0) {
            Vec3 near = LandRandomPos.getPos(mob, 7, 3);
            if (near != null) {
                mob.getNavigation().moveTo(near.x, near.y, near.z, .7);
            }
        }
    }

    @Override
    public void stop() {
        if (to.equals(mob.search)) {
            mob.search = null;
        }
        mob.getNavigation().stop();
    }
}
