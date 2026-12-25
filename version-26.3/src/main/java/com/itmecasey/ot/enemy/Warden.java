package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** The garrison that stopped taking orders: squads that guard a place or walk around it, in helmets and vests. They do not panic, and do not leave their post for long. */
public final class Warden extends Soldier {
    public static final int LOOKS = 4;
    private static final Skill SKILL = new Skill(2.4, 12, 8, 0, 0);

    public Warden(EntityType<? extends Warden> type, Level level) {
        super(type, level);
    }

    @Override
    public Group group() {
        return Group.WARDENS;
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
        return 36;
    }

    @Override
    boolean covers() {
        return true;
    }
}
