package com.itmecasey.ot.enemy;

import java.util.Comparator;
import java.util.EnumSet;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

/** What a squad does while nothing happens: stands guard, or walks its round behind the one in front, with a rest at every corner. */
final class PostGoal extends Goal {
    private static final double SPREAD = 2.2;
    /** Farther behind than this, and the one in front waits. */
    private static final double BEHIND = 12;
    private final Soldier mob;
    private Soldier leader;
    private int look;
    private int next;
    private int rest;
    private boolean walking;
    /** How far it was to the next corner when they last set out for it. */
    private double before;

    PostGoal(Soldier mob) {
        this.mob = mob;
        this.leader = mob;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
        return mob.getTarget() == null && mob.search == null && mob.hasHome();
    }

    @Override
    public void start() {
        look = 0;
        rest = 10 + mob.getRandom().nextInt(20);
        walking = false;
    }

    @Override
    public void tick() {
        if (mob.route().isEmpty()) {
            go(Vec3.atBottomCenterOf(mob.getHomePosition()), 1.3, .7);
            return;
        }
        List<Soldier> mates = null;
        if (--look < 0) {
            look = 20;
            mates = mob.mates();
            leader = mates.stream().min(Comparator.comparing(Soldier::getUUID)).orElse(mob);
        }
        if (leader != mob) {
            follow();
            return;
        }
        if (mates != null && walking && mates.stream().anyMatch(mate -> mate.getTarget() == null && mate.distanceTo(mob) > BEHIND && mate.distanceTo(mob) < BEHIND * 2.5)) {
            mob.getNavigation().stop();
            walking = false;
            rest = 20;
            return;
        }
        if (--rest > 0 || !mob.getNavigation().isDone()) {
            return;
        }
        BlockPos to = mob.route().get(next % mob.route().size());
        double far = Math.sqrt(to.distToCenterSqr(mob.position()));
        if (walking && (far < 2.5 || far > before - 2)) {
            // there, or there is no way to it
            next++;
            walking = false;
            rest = 20 + mob.getRandom().nextInt(50);
            return;
        }
        walking = true;
        before = far;
        rest = 5;
        mob.getNavigation().moveTo(to.getX() + .5, to.getY(), to.getZ() + .5, .7);
    }

    /** Beside or behind the one in front, each at a place of their own. */
    private void follow() {
        if (look % 5 == 0) {
            double turn = Math.toRadians(leader.getYRot()) + (mob.getId() % 3 - 1) * 1.1;
            go(leader.position().add(Math.sin(turn) * SPREAD, 0, -Math.cos(turn) * SPREAD), 3, mob.distanceTo(leader) > 7 ? .95 : .75);
        }
    }

    private void go(Vec3 to, double near, double speed) {
        if (mob.position().distanceTo(to) > near && (mob.getNavigation().isDone() || !mob.route().isEmpty())) {
            mob.getNavigation().moveTo(to.x, to.y, to.z, speed);
        }
    }

    @Override
    public void stop() {
        mob.getNavigation().stop();
    }
}
