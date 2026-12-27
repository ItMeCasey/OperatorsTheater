package com.itmecasey.ot.enemy;

import com.itmecasey.ot.faction.Group;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jspecify.annotations.Nullable;

/**
 * An operator the computer plays, in a place no player took. They move from loot to loot with their squad, fight whoever is not in it,
 * take from the dead, and in the end walk to a way out and are gone with what they carry.
 */
public final class Operator extends Soldier {
    public static final int LOOKS = 4;
    // Fairer opening reaction (16 ticks = 0.8s) and realistic aim spread so solo players aren't instantly one-tapped.
    private static final Skill SKILL = new Skill(4, 16, 10, .42F, .22F);
    private @Nullable BlockPos exit;
    private long leaveAt;
    private long next;

    public Operator(EntityType<? extends Operator> type, Level level) {
        super(type, level);
    }

    /** Where they get out, and from when they make for it. */
    public void leaveBy(BlockPos exit, long from) {
        this.exit = exit;
        this.leaveAt = from;
    }

    @Override
    public Group group() {
        return Group.OPERATORS;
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
    public boolean friend(@Nullable Object other) {
        return other == this || other instanceof Operator operator && squad() != null && squad().equals(operator.squad());
    }

    @Override
    double leash() {
        return 1000;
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
        next = level().getGameTime() + 200 + getRandom().nextInt(200);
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

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        if (exit == null || tickCount % 20 != 0 || level.getGameTime() < leaveAt || getTarget() != null) {
            return;
        }
        if (exit.distToCenterSqr(position()) < 16) {
            discard();
        } else if (!route().equals(List.of(exit))) {
            join(squad(), List.of(exit));
        }
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.storeNullable("exit", BlockPos.CODEC, exit);
        output.putLong("leave_at", leaveAt);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        exit = input.read("exit", BlockPos.CODEC).orElse(null);
        leaveAt = input.getLongOr("leave_at", 0);
    }
}
