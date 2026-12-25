package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Attitude;
import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import org.jspecify.annotations.Nullable;

/** Keeps the gun on somebody they are wary of, and shoots when they come close or aim. */
final class WarnGoal extends Goal {
    private static final double WARN = 16;
    private static final double CLOSE = 5;
    private static final int GRACE = 30;
    private static final int AIMED = 40;
    private static final double ON_ME = Math.cos(Math.toRadians(4));
    private final Fighter mob;
    private @Nullable Player who;
    private int close;
    private int aimed;
    private int again;

    WarnGoal(Fighter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    private boolean minds(@Nullable Player player, double far) {
        return player != null && player.level() == mob.level() && mob.distanceTo(player) < far && mob.attitude(player) == Attitude.WARY;
    }

    @Override
    public boolean canUse() {
        if (mob.getTarget() != null || (mob.tickCount + mob.getId()) % 8 > 1) {
            return false;
        }
        for (Player player : mob.level().players()) {
            if (minds(player, WARN) && mob.notices(player)) {
                who = player;
                return true;
            }
        }
        return false;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.getTarget() == null && minds(who, WARN + 4) && mob.getSensing().hasLineOfSight(who);
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        mob.getNavigation().stop();
        mob.setAggressive(true);
        mob.say("warn");
        close = 0;
        aimed = 0;
        again = 160;
    }

    @Override
    public void stop() {
        mob.setAggressive(false);
        who = null;
    }

    @Override
    public void tick() {
        mob.getLookControl().setLookAt(who, 40, 40);
        close = mob.distanceTo(who) < CLOSE ? close + 1 : 0;
        boolean aims = Arms.isGun(who.getMainHandItem()) && who.getLookAngle().dot(mob.getEyePosition().add(0, -.4, 0).subtract(who.getEyePosition()).normalize()) > ON_ME;
        aimed = aims ? aimed + 1 : 0;
        if (close > GRACE || aimed > AIMED) {
            mob.provoke(who);
        } else if (--again == 0 && mob.distanceTo(who) < WARN / 2) {
            mob.say("warn");
            again = 160;
        }
    }
}
