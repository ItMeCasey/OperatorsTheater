package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** Nobody knows who sends them. One squad that comes in late, says nothing, never runs, and goes after everybody. */
public final class BlackGuard extends Soldier {
    public static final int LOOKS = 4;
    private static final Skill SKILL = new Skill(1.5, 7, 10, 0, 0);
    private long next;

    public BlackGuard(EntityType<? extends BlackGuard> type, Level level) {
        super(type, level);
    }

    @Override
    public Group group() {
        return Group.BLACK_GUARD;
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
        return 512;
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

    @Override
    void threw() {
        for (Soldier mate : mates()) {
            ((BlackGuard) mate).next = level().getGameTime() + 200 + getRandom().nextInt(200);
        }
    }

    @Override
    protected int pockets() {
        return 18;
    }
}
