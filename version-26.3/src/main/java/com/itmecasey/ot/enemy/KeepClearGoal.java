package com.itmecasey.ot.enemy;

import java.util.Comparator;
import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** A {@link Hunter} with no player to shoot at keeps the others off: a shot into the ground beside whoever comes near, who then gets away. */
final class KeepClearGoal extends Goal {
    private static final double NEAR = 16;
    /** How far beside them the shot goes. */
    private static final double BESIDE = 1.8;
    private static final int AIM = 12;

    private final Hunter mob;
    private @Nullable Fighter other;
    private int aimed;
    private long next;

    KeepClearGoal(Hunter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        if (mob.getTarget() != null || mob.level().getGameTime() < next || (mob.tickCount + mob.getId()) % 10 > 1) {
            return false;
        }
        other = mob.level().getEntitiesOfClass(Fighter.class, mob.getBoundingBox().inflate(NEAR), one -> !(one instanceof Hunter) && one.isAlive() && mob.distanceTo(one) < NEAR
            && mob.getSensing().hasLineOfSight(one)).stream().min(Comparator.comparingDouble(mob::distanceToSqr)).orElse(null);
        return other != null;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.getTarget() == null && other != null && other.isAlive() && aimed <= AIM;
    }

    @Override
    public void start() {
        aimed = 0;
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        Vec3 way = other.position().subtract(mob.position());
        Vec3 side = new Vec3(-way.z, 0, way.x).normalize().scale(mob.getRandom().nextBoolean() ? BESIDE : -BESIDE);
        Vec3 at = other.position().add(side);
        mob.getLookControl().setLookAt(at);
        if (aimed++ == AIM) {
            Arms.pull(mob, at, true);
            // those who never run stay, and are shot at again
            if (other.moves()) {
                other.run(mob.position());
            }
        }
    }

    @Override
    public void stop() {
        next = mob.level().getGameTime() + 60 + mob.getRandom().nextInt(60);
        other = null;
    }
}
