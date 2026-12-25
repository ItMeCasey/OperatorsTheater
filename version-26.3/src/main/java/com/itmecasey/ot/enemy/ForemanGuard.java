package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** One of the two old shift hands who still take the Foreman's orders. They know the place well enough not to need the lamps. */
public final class ForemanGuard extends Soldier {
    public static final int LOOKS = 2;
    private static final Skill SKILL = new Skill(2.2, 10, 8, 0, 0);

    public ForemanGuard(EntityType<? extends ForemanGuard> type, Level level) {
        super(type, level);
    }

    @Override
    public Group group() {
        return Group.FOREMAN;
    }

    @Override
    String speaker() {
        return "foreman_guards";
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
        return 70;
    }

    @Override
    boolean covers() {
        return true;
    }

    @Override
    boolean seesInDark() {
        return true;
    }

    @Override
    public boolean say(String line) {
        return super.say(line.equals("fire") ? "fight" : line);
    }

    @Override
    String downLine(Fighter friend) {
        return friend instanceof Foreman ? "boss_dies" : "down";
    }
}
