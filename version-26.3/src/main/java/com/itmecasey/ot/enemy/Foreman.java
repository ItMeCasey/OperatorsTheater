package com.itmecasey.ot.enemy;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.faction.Group;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

/** The boss of the Factory. Heavy armor and a sledgehammer. Once he has seen somebody he cuts the power, and then he hunts in the dark. */
public final class Foreman extends Soldier {
    public static final int LOOKS = 1;
    private static final Skill SKILL = new Skill(3, 10, 8, 0, 0);
    /** Lamps and what is left of them without power. Emergency lights have their own supply. */
    private static final Map<String, String> DARK = Map.of("tube_light", "broken_tube_light", "hanging_lamp", "broken_hanging_lamp", "wall_lamp", "broken_wall_lamp",
        "floor_lamp", "broken_floor_lamp", "flood_light", "broken_flood_light", "street_lamp", "broken_street_lamp", "work_light", "broken_floor_lamp");
    private static final int REACH = 48;

    private boolean cut;

    public Foreman(EntityType<? extends Foreman> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder bossAttributes() {
        return Fighter.attributes().add(Attributes.MAX_HEALTH, 50).add(Attributes.MOVEMENT_SPEED, .33).add(Attributes.KNOCKBACK_RESISTANCE, .8);
    }

    @Override
    public Group group() {
        return Group.FOREMAN;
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
    boolean seesInDark() {
        return true;
    }

    @Override
    public boolean say(String line) {
        return super.say(line.equals("fire") ? "fight" : line);
    }

    @Override
    String downLine(Fighter friend) {
        return "guard_dies";
    }

    @Override
    public boolean doHurtTarget(ServerLevel level, Entity target) {
        say("swing");
        return super.doHurtTarget(level, target);
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        if (!cut && getTarget() != null) {
            cut = true;
            say("power");
            cutPower(level);
        }
        if (cut && tickCount % 20 == 0) {
            // daylight does not go out with the lamps
            for (ServerPlayer player : level.players()) {
                if (player.closerThan(this, REACH)) {
                    player.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 60, 0, false, false));
                }
            }
            if (getTarget() == null && random.nextInt(8) == 0) {
                say("dark");
            }
        }
    }

    private void cutPower(ServerLevel level) {
        for (BlockPos pos : BlockPos.betweenClosed(blockPosition().offset(-REACH, -4, -REACH), blockPosition().offset(REACH, 18, REACH))) {
            if (!level.isLoaded(pos)) {
                continue;
            }
            BlockState state = level.getBlockState(pos);
            String dark = state.isAir() ? null : DARK.get(BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath());
            if (dark != null && BuiltInRegistries.BLOCK.getKey(state.getBlock()).getNamespace().equals(Ids.id(dark).getNamespace())) {
                Block block = BuiltInRegistries.BLOCK.getValue(Ids.id(dark));
                level.setBlock(pos, block.withPropertiesOf(state), Block.UPDATE_CLIENTS);
            }
        }
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.putBoolean("cut", cut);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        cut = input.getBooleanOr("cut", false);
    }
}
