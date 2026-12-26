package com.itmecasey.ot.enemy;

import com.itmecasey.ot.raid.Bodies;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.SwingAnimation;
import org.jspecify.annotations.Nullable;

/** Takes what is on the bodies of the dead. They keep it until they fall themselves. */
final class ScavengeGoal extends Goal {
    private static final double NEAR = 20;
    /** Ticks for each thing they take. */
    private static final int TAKE = 14;
    private static final int GIVE_UP = 240;
    private final Fighter mob;
    /** What they could not get to or have searched, until when they leave it alone. */
    private final Map<UUID, Long> done = new HashMap<>();
    private @Nullable Entity at;
    private int time;
    private int hands;

    ScavengeGoal(Fighter mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    private boolean free() {
        return mob.getTarget() == null && mob.search == null;
    }

    @Override
    public boolean canUse() {
        if (!free() || (mob.tickCount + mob.getId()) % 30 > 1) {
            return false;
        }
        long now = mob.level().getGameTime();
        done.values().removeIf(until -> until < now);
        at = mob.level().getEntities(mob, mob.getBoundingBox().inflate(NEAR, 5, NEAR), other -> !done.containsKey(other.getUUID()) && worth(other)).stream()
            .min(Comparator.comparingDouble(mob::distanceToSqr)).orElse(null);
        return at != null;
    }

    private boolean worth(Entity other) {
        return other instanceof Mannequin body && Bodies.of(body) instanceof Bodies.Body who && !who.alive() && next(Bodies.contents(body)) >= 0;
    }

    /** The first thing in there they have room for, or -1. */
    private int next(SimpleContainer from) {
        for (int slot = 0; slot < from.getContainerSize(); slot++) {
            if (!from.getItem(slot).isEmpty() && mob.getInventory().canAddItem(from.getItem(slot))) {
                return slot;
            }
        }
        return -1;
    }

    @Override
    public boolean canContinueToUse() {
        return free() && at != null && !at.isRemoved() && time < GIVE_UP && worth(at);
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        time = 0;
        hands = 0;
    }

    @Override
    public void tick() {
        mob.getLookControl().setLookAt(at, 30, 60);
        if (mob.distanceToSqr(at) > 4.5) {
            if (time++ % 20 == 0) {
                mob.getNavigation().moveTo(at, .85);
            }
            return;
        }
        mob.getNavigation().stop();
        if (++hands < TAKE) {
            return;
        }
        hands = 0;
        ItemStack taken = ItemStack.EMPTY;
        if (at instanceof Mannequin body) {
            SimpleContainer from = Bodies.contents(body);
            int slot = next(from);
            if (slot < 0) {
                return;
            }
            taken = from.removeItemNoUpdate(slot);
            ItemStack rest = mob.getInventory().addItem(taken.copy());
            if (!rest.isEmpty()) {
                from.addItem(rest);
            }
            from.setChanged();
        }
        if (!taken.isEmpty()) {
            mob.swing(InteractionHand.MAIN_HAND, SwingAnimation.DEFAULT, false);
            mob.playSound(SoundEvents.ITEM_PICKUP, .3F, 1);
        }
    }

    @Override
    public void stop() {
        if (at != null && time >= GIVE_UP) {
            done.put(at.getUUID(), mob.level().getGameTime() + 1200);
        }
        at = null;
        mob.getNavigation().stop();
    }
}
