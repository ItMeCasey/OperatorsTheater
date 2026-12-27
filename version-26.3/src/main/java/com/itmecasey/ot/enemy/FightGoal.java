package com.itmecasey.ot.enemy;

import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.faction.Attitude;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.EnumSet;
import java.util.List;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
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
    /** Nobody of theirs may be this close to where a grenade lands. */
    private static final double SAFE = 9;
    private static final int PIN = 12;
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
    private boolean openingBurst;
    private boolean flanked;
    /** The places on the way around somebody, and how often they set out for the next one. */
    private final Deque<Vec3> around = new ArrayDeque<>();
    private int tries;
    /** When the pin was pulled, or 0. */
    private long pin;
    private @Nullable Vec3 throwTo;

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
        int react = (int) Math.round(mob.skill().react() * OtConfig.enemyReaction.get());
        shootAt = now + react + mob.getRandom().nextInt(react + 1);
        moveAt = now + 20;
        steady = 0;
        burst = 0;
        reloading = false;
        opened = false;
        openingBurst = false;
        flanked = false;
        pin = 0;
        around.clear();
        mob.flanking = false;
        mob.say("spot");
    }

    @Override
    public void stop() {
        mob.flanking = false;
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
            if (mob.moves()) {
                hide(target);
            }
            moveAt = now + 40;
        }
        reloading = loads;
        if (pin > 0 || !loads && burst == 0 && now % 10 == 0 && grenade(target, sees, now)) {
            toss(now);
        } else if (!loads) {
            shoot(target, sees, now);
        }
        if (mob.moves() && now >= moveAt && mob.getNavigation().isDone()) {
            move(target, sees, now);
        }
    }

    /** Whether now is the time for a grenade: at somebody behind something, or who has stood at one place for long. */
    private boolean grenade(LivingEntity target, boolean sees, long now) {
        double distance = mob.position().distanceTo(seenAt);
        if (!mob.throwsGrenades() || distance < 10 || distance > 28 || (sees ? steady < 80 || mob.getRandom().nextInt(6) > 0 : now - seen < 20 || now - seen > 240) || Arms.grenade(mob).isEmpty()
            || mob.friends(FAR * 2).stream().anyMatch(friend -> friend.position().distanceTo(seenAt) < SAFE)) {
            return false;
        }
        if (Toss.way(mob, mob.getEyePosition(), seenAt) == null) {
            return false;
        }
        throwTo = seenAt;
        pin = now;
        mob.getNavigation().stop();
        Arms.sound(mob, "pin");
        mob.threw();
        return true;
    }

    private void toss(long now) {
        mob.getLookControl().setLookAt(throwTo.x, throwTo.y + 2, throwTo.z);
        if (now - pin >= PIN) {
            pin = 0;
            shootAt = now + 15;
            Vec3 way = Toss.way(mob, mob.getEyePosition(), throwTo);
            if (way != null) {
                Arms.toss(mob, Arms.grenade(mob), way);
            }
        }
    }

    /** Plans a way around the side to behind them, unless one of the others is already on it. */
    private boolean goAround(LivingEntity target) {
        double distance = mob.position().subtract(seenAt).horizontalDistance();
        if (!mob.flanks() || distance < 8 || distance > 45 || mob.getRandom().nextInt(3) == 0) {
            return false;
        }
        List<Fighter> friends = mob.friends(48);
        if (friends.stream().noneMatch(friend -> friend.getTarget() == target) || friends.stream().anyMatch(friend -> friend.flanking)) {
            return false;
        }
        Vec3 back = mob.position().subtract(seenAt).multiply(1, 0, 1).normalize();
        Vec3 side = new Vec3(-back.z, 0, back.x).scale(mob.getRandom().nextBoolean() ? 1 : -1);
        double wide = Math.clamp(distance, 11, 18);
        around.add(seenAt.add(side.scale(wide)).add(back.scale(wide * .3)));
        around.add(seenAt.add(side.scale(wide * .7)).subtract(back.scale(wide * .7)));
        tries = 0;
        mob.flanking = true;
        mob.say("flank");
        return true;
    }

    /** The next steps on the way around. False once they are there. */
    private boolean keepGoing(long now) {
        Vec3 next = around.peek();
        if (next != null && (mob.position().subtract(next).horizontalDistance() < 4 || ++tries > 7)) {
            around.remove();
            tries = 0;
            next = around.peek();
        }
        mob.flanking = next != null;
        if (next != null) {
            go(LandRandomPos.getPosTowards(mob, 12, 5, next), 1.15);
            moveAt = now + 5;
        }
        return next != null;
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
            openingBurst = !opened;
            miss = miss(target, openingBurst);
            if (!opened) {
                opened = true;
                mob.say("fire");
            }
        }
        boolean safeFirst = openingBurst && mob.openingShotProtected() && target instanceof Player;
        Vec3 at = (sees ? target.position() : seenAt).add(0, target.getBbHeight() * (safeFirst ? .48 : .65), 0);
        if (friendly(at)) {
            burst = 0;
            shootAt = now + 10;
            moveAt = Math.min(moveAt, now);
            return;
        }
        Arms.pull(mob, at.add(miss.scale(mob.getEyePosition().distanceTo(at))), mob.getNavigation().isDone());
        if (--burst == 0) {
            openingBurst = false;
            shootAt = now + 10 + random.nextInt(25);
        }
    }

    /** How far beside the target this burst goes, for each block of distance. Better with time, worse in the dark and at somebody who runs. */
    private Vec3 miss(LivingEntity target, boolean opening) {
        RandomSource random = mob.getRandom();
        double degrees = mob.skill().aim() / OtConfig.enemyAccuracy.get() * switch (mob.level().getDifficulty()) {
            case PEACEFUL, EASY -> 1.3;
            case NORMAL -> 1;
            case HARD -> .8;
        };
        degrees *= 1.5 - Math.min(steady, 80) / 80.0 * .7;
        // First burst is wider so AI operators don't instantly headshot players before they can react.
        degrees *= opening ? 1.75 : 1.0;
        degrees *= target.isSprinting() ? 1.5 : 1;
        degrees *= mob.getNavigation().isDone() ? 1 : 1.3;
        degrees *= mob.level().getMaxLocalRawBrightness(target.blockPosition()) < 6 ? 1.6 : 1;
        double off = Math.tan(Math.toRadians(degrees)) * .7;
        double yOff = random.nextGaussian() * off * .6;
        if (opening && mob.openingShotProtected() && target instanceof Player) {
            // Never let vertical spread lift a non-boss opening burst upward into the player's head.
            yOff = Math.min(0.0, yOff);
        }
        return new Vec3(random.nextGaussian() * off, yOff, random.nextGaussian() * off);
    }

    private boolean friendly(Vec3 at) {
        Vec3 eye = mob.getEyePosition();
        return mob.friends(FAR).stream().anyMatch(friend -> friend.getBoundingBox().inflate(.4).clip(eye, at).isPresent());
    }

    private void move(LivingEntity target, boolean sees, long now) {
        RandomSource random = mob.getRandom();
        double distance = mob.distanceTo(target);
        if (keepGoing(now) || goAround(target) && keepGoing(now)) {
            return;
        }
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
