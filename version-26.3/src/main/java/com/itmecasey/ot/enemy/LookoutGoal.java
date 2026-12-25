package com.itmecasey.ot.enemy;

import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.faction.Attitude;
import java.util.EnumSet;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import org.jspecify.annotations.Nullable;

/** Looks for somebody to shoot at: whoever is nearest, unless they are only wary of them. */
final class LookoutGoal extends Goal {
    private static final int EVERY = 8;
    private final Fighter mob;

    LookoutGoal(Fighter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.TARGET));
    }

    @Override
    public boolean canUse() {
        if ((mob.tickCount + mob.getId()) % EVERY / 2 != 0) {
            return false;
        }
        LivingEntity target = mob.getTarget();
        LivingEntity found = nearest(target);
        if (found != null && found != target) {
            mob.setTarget(found);
            if (target == null) {
                mob.say("spot");
                boolean hunted = mob.attitude(found) == Attitude.HUNTED;
                mob.call(found, hunted ? 48 : 16);
            }
        }
        return false;
    }

    private @Nullable LivingEntity nearest(@Nullable LivingEntity target) {
        LivingEntity best = null;
        // the one they are fighting has to be clearly farther away before they turn to another
        double near = target == null ? Double.MAX_VALUE : mob.distanceTo(target) * .6;
        for (LivingEntity other : mob.level().getEntitiesOfClass(LivingEntity.class, mob.getBoundingBox().inflate(mob.sight() * OtConfig.enemySight.get(), 48, mob.sight() * OtConfig.enemySight.get()), other -> other != mob && other != target)) {
            double distance = mob.distanceTo(other);
            if (distance >= near) {
                continue;
            }
            Attitude attitude = mob.attitude(other);
            if (attitude != null && attitude != Attitude.WARY && mob.notices(other)) {
                best = other;
                near = distance;
            }
        }
        return best;
    }
}
