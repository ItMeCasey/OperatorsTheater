package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Somebody who lies up high and shoots players for the thrill of it. Belongs to nobody, says nothing and stays where they are. Others are no sport:
 * whoever of them comes near gets shots beside their feet until they leave.
 */
public final class Hunter extends Soldier {
    public static final int LOOKS = 3;
    private static final Skill SKILL = new Skill(.6, 30, 2, 0, 0);

    public Hunter(EntityType<? extends Hunter> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder hunterAttributes() {
        return Fighter.attributes().add(Attributes.FOLLOW_RANGE, 128);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        goalSelector.addGoal(3, new KeepClearGoal(this));
    }

    @Override
    public Group group() {
        return Group.HUNTERS;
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
    double sight() {
        return 112;
    }

    @Override
    boolean moves() {
        return false;
    }

    @Override
    double leash() {
        return 0;
    }

    @Override
    boolean follows(Vec3 at, boolean hunted) {
        return false;
    }

    /** Nobody but a player is ever a target, whoever shoots at them. */
    @Override
    public void provoke(LivingEntity by) {
        if (!(by instanceof Fighter)) {
            super.provoke(by);
        }
    }
}
