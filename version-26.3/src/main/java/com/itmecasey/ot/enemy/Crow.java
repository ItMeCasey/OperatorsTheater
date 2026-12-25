package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** Carrion Company, who came to strip the place. Squads that go from one place with loot to the next, get around the side, throw grenades, and take what the dead leave behind. */
public final class Crow extends Soldier {
    public static final int LOOKS = 4;
    private static final Skill SKILL = new Skill(2, 9, 10, .25F, 0);
    private long next;

    public Crow(EntityType<? extends Crow> type, Level level) {
        super(type, level);
    }

    @Override
    public Group group() {
        return Group.CROWS;
    }

    @Override
    public Skill skill() {
        return SKILL;
    }

    @Override
    public int looks() {
        return LOOKS;
    }

    @Override
    double leash() {
        return 60;
    }

    @Override
    boolean covers() {
        return true;
    }

    @Override
    boolean flanks() {
        return true;
    }

    @Override
    boolean throwsGrenades() {
        return level().getGameTime() >= next;
    }

    /** The whole squad waits a while before another one flies. */
    @Override
    void threw() {
        for (Soldier mate : mates()) {
            ((Crow) mate).next = level().getGameTime() + 200 + getRandom().nextInt(200);
        }
    }

    @Override
    protected int pockets() {
        return 36;
    }

    @Override
    protected void idleGoals() {
        goalSelector.addGoal(5, new ScavengeGoal(this));
        super.idleGoals();
    }
}
