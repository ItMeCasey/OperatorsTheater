package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Attitude;
import java.util.EnumSet;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** A gunfight: short bursts, a step to the side, cover for reloading, and after whoever is out of sight. */
final class FightGoal extends Goal {
    private static final double FAR = 26;
    private static final double NEAR = 5;
    /** How long they look for somebody they lost, and how long when they hunt them. */
    private static final int PATIENCE = 140;
    private static final int LONG_PATIENCE = 500;
    private final Fighter mob;
    private @Nullable Vec3 seenAt;
    private long seen;
    private long shootAt;
    private long moveAt;
    private int steady;
    private int burst;
    private Vec3 miss = Vec3.ZERO;
    private boolean reloading;
    private boolean opened;
    private boolean flanked;

    FightGoal(Fighter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return mob.getTarget() != null && Arms.ready(mob);
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        long now = mob.level().getGameTime();
        mob.setAggressive(true);
        mob.search = null;
        seenAt = mob.getTarget().position();
        seen = now;
        shootAt = now + mob.skill().react() + mob.getRandom().nextInt(mob.skill().react() + 1);
        moveAt = now + 20;
        steady = 0;
        burst = 0;
        reloading = false;
        opened = false;
        flanked = false;
    }

    @Override
    public void stop() {
        mob.setAggressive(false);
        mob.getNavigation().stop();
        if (mob.getTarget() != null && !Arms.ready(mob)) {
            // no rounds left
            mob.say("reload");
        }
    }

    @Override
    public void tick() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            return;
        }
        long now = mob.level().getGameTime();
        boolean sees = mob.notices(target);
        if (sees) {
            seenAt = target.position();
            seen = now;
            steady++;
            flanked = false;
            mob.getLookControl().setLookAt(target, 40, 40);
        } else {
            steady = 0;
            mob.getLookControl().setLookAt(seenAt.x, seenAt.y + 1.4, seenAt.z);
            boolean hunts = mob.attitude(target) == Attitude.HUNTED;
            if (now - seen > (hunts ? LONG_PATIENCE : PATIENCE)) {
                mob.say("lost");
                mob.search = mob.follows(seenAt, hunts) ? seenAt : null;
                mob.setTarget(null);
                return;
            }
        }
        boolean loads = Arms.reloading(mob);
        if (loads && !reloading) {
            mob.say("reload");
            hide(target);
            moveAt = now + 40;
        }
        reloading = loads;
        if (!loads) {
            shoot(target, sees, now);
        }
        if (now >= moveAt && mob.getNavigation().isDone()) {
            move(target, sees, now);
        }
    }

    private void shoot(LivingEntity target, boolean sees, long now) {
        RandomSource random = mob.getRandom();
        if (burst == 0) {
            // whoever just went out of sight gets a few shots after them
            if (now < shootAt || !sees && now - seen > 25) {
                if (!sees && now - seen > 60) {
                    Arms.reload(mob);
                }
                return;
            }
            burst = 2 + random.nextInt(mob.skill().burst() - 1);
            miss = miss(target);
            if (!opened) {
                opened = true;
                mob.say("fire");
            }
        }
        Vec3 at = (sees ? target.position() : seenAt).add(0, target.getBbHeight() * .65, 0);
        if (friendly(at)) {
            burst = 0;
            shootAt = now + 10;
            moveAt = Math.min(moveAt, now);
            return;
        }
        Arms.pull(mob, at.add(miss.scale(mob.getEyePosition().distanceTo(at))), mob.getNavigation().isDone());
        if (--burst == 0) {
            shootAt = now + 10 + random.nextInt(25);
        }
    }

    /** How far beside the target this burst goes, for each block of distance. Better with time, worse in the dark and at somebody who runs. */
    private Vec3 miss(LivingEntity target) {
        RandomSource random = mob.getRandom();
        double degrees = mob.skill().aim() * switch (mob.level().getDifficulty()) {
            case PEACEFUL, EASY -> 1.3;
            case NORMAL -> 1;
            case HARD -> .8;
        };
        degrees *= 1.5 - Math.min(steady, 80) / 80.0 * .7;
        degrees *= target.isSprinting() ? 1.5 : 1;
        degrees *= mob.getNavigation().isDone() ? 1 : 1.3;
        degrees *= mob.level().getMaxLocalRawBrightness(target.blockPosition()) < 6 ? 1.6 : 1;
        double off = Math.tan(Math.toRadians(degrees)) * .7;
        return new Vec3(random.nextGaussian() * off, random.nextGaussian() * off * .6, random.nextGaussian() * off);
    }

    private boolean friendly(Vec3 at) {
        Vec3 eye = mob.getEyePosition();
        return mob.friends(FAR).stream().anyMatch(friend -> friend.getBoundingBox().inflate(.4).clip(eye, at).isPresent());
    }

    private void move(LivingEntity target, boolean sees, long now) {
        RandomSource random = mob.getRandom();
        double distance = mob.distanceTo(target);
        if (!sees && !mob.follows(seenAt, mob.attitude(target) == Attitude.HUNTED)) {
            // they wait for them where they are
            moveAt = now + 30;
        } else if (!sees) {
            Vec3 to = seenAt;
            if (!flanked && random.nextInt(3) == 0) {
                Vec3 side = seenAt.subtract(mob.position()).cross(new Vec3(0, random.nextBoolean() ? 1 : -1, 0)).normalize().scale(9);
                Vec3 around = LandRandomPos.getPosTowards(mob, 14, 5, seenAt.add(side));
                if (around != null) {
                    mob.say("flank");
                    to = around;
                }
            }
            flanked = true;
            go(to, 1);
            moveAt = now + 30;
        } else if (distance > FAR) {
            go(LandRandomPos.getPosTowards(mob, 12, 5, target.position()), 1);
            moveAt = now + 20;
        } else if (distance < NEAR) {
            go(LandRandomPos.getPosAway(mob, 8, 4, target.position()), 1.15);
            moveAt = now + 20;
        } else {
            if (mob.covers() && random.nextInt(5) < 2) {
                hide(target);
            } else if (random.nextInt(5) < 3) {
                go(LandRandomPos.getPos(mob, 5, 2), .9);
            }
            moveAt = now + 30 + random.nextInt(50);
        }
    }

    private void go(@Nullable Vec3 to, double speed) {
        if (to != null) {
            mob.getNavigation().moveTo(to.x, to.y, to.z, speed);
        }
    }

    /** To the nearest of a few places where the target cannot see them. */
    private void hide(LivingEntity from) {
        Vec3 best = null;
        for (int i = 0; i < 12; i++) {
            Vec3 to = LandRandomPos.getPos(mob, 9, 3);
            if (to != null && (best == null || mob.distanceToSqr(to) < mob.distanceToSqr(best)) && mob.level().clip(new ClipContext(from.getEyePosition(), to.add(0, 1.2, 0),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mob)).getType() != HitResult.Type.MISS) {
                best = to;
            }
        }
        go(best != null ? best : LandRandomPos.getPosAway(mob, 8, 4, from.position()), 1.2);
    }
}
