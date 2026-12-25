package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** Locals who never left: old guns, no plates, bad nerves. */
public final class Stray extends Fighter {
    public static final int LOOKS = 6;
    private static final Skill SKILL = new Skill(3.6, 18, 9, .4F, .4F);

    public Stray(EntityType<? extends Stray> type, Level level) {
        super(type, level);
    }

    @Override
    public Group group() {
        return Group.STRAYS;
    }

    @Override
    public Skill skill() {
        return SKILL;
    }

    @Override
    public int looks() {
        return LOOKS;
    }
}
