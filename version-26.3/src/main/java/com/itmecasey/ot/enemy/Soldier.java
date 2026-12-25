package com.itmecasey.ot.enemy;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** Somebody in a squad that guards a place or walks a round. */
public abstract class Soldier extends Fighter {
    private static final double TOGETHER = 48;

    private @Nullable UUID squad;
    /** Where the squad walks. Empty for one that stands guard. */
    private List<BlockPos> route = List.of();

    protected Soldier(EntityType<? extends Soldier> type, Level level) {
        super(type, level);
    }

    /** Puts them into a squad. Without a route each stands where they are now. */
    public void join(UUID squad, List<BlockPos> route) {
        this.squad = squad;
        this.route = List.copyOf(route);
    }

    public @Nullable UUID squad() {
        return squad;
    }

    public List<BlockPos> route() {
        return route;
    }

    @Override
    protected void idleGoals() {
        goalSelector.addGoal(6, new PostGoal(this));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
    }

    /** How far from their post or round they go after somebody they do not hunt. */
    abstract double leash();

    @Override
    boolean follows(Vec3 at, boolean hunted) {
        return hunted || !hasHome() || at.distanceTo(Vec3.atBottomCenterOf(getHomePosition())) < getHomeRadius() + leash();
    }

    /** Everybody of the squad who is near, themself included. */
    List<Soldier> mates() {
        List<Soldier> mates = new ArrayList<>(List.of(this));
        if (squad != null) {
            friends(TOGETHER).stream().filter(Soldier.class::isInstance).map(Soldier.class::cast).filter(other -> squad.equals(other.squad)).forEach(mates::add);
        }
        return mates;
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.storeNullable("squad", UUIDUtil.CODEC, squad);
        output.store("route", BlockPos.CODEC.listOf(), route);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        squad = input.read("squad", UUIDUtil.CODEC).orElse(null);
        route = input.read("route", BlockPos.CODEC.listOf()).orElse(List.of());
    }
}
