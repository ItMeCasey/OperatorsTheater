package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.enemy.Arms;
import com.itmecasey.ot.enemy.Fighter;
import com.mojang.logging.LogUtils;
import java.util.List;
import java.util.function.Function;
import java.util.stream.IntStream;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.HumanoidMobRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

/** Draws a {@link Fighter} like a player, in one of its group's looks: textures/entity/&lt;name&gt;/1.png and up. */
public final class FighterRenderer<T extends Fighter> extends HumanoidMobRenderer<T, FighterRenderer.State, FighterRenderer.Model> {
    /** Not a player's state: the game would hand that to its own player renderer. */
    public static final class State extends HumanoidRenderState {
        int look;
        /** Holds a gun that is not pointed at anybody. */
        boolean lowered;
        /** Clothing and backpack from Operator's Armory. */
        List<ItemStack> worn = List.of();
    }

    /** The player's shape, with its outer layer of clothes. */
    public static final class Model extends HumanoidModel<State> {
        /** How far a lowered gun points down. */
        private static final float DOWN = .8F;

        Model(ModelPart root) {
            super(root);
        }

        @Override
        public void setupAnim(State state) {
            super.setupAnim(state);
            if (state.lowered) {
                rightArm.xRot += DOWN;
                leftArm.xRot += DOWN;
            }
        }
    }

    private final List<Identifier> looks;

    /** A boss has a shape of his or her own, and is drawn in it without Operator's Armory's gear, which would hide who it is. */
    private final boolean boss;

    public FighterRenderer(EntityRendererProvider.Context context, String name, int looks) {
        this(context, name, looks, BossShape.read(context.getResourceManager(), name));
    }

    private FighterRenderer(EntityRendererProvider.Context context, String name, int looks, @Nullable ModelPart shape) {
        super(context, new Model(shape == null ? context.bakeLayer(ModelLayers.PLAYER) : shape), .5F);
        boss = shape != null;
        this.looks = IntStream.rangeClosed(1, looks).mapToObj(i -> Ids.id("textures/entity/" + name + "/" + i + ".png")).toList();
        armor();
    }

    /** What draws Operator's Armory's armor on players. Found by name for the same reason as in {@link Arms}. */
    @SuppressWarnings("unchecked")
    private void armor() {
        if (BarelyCoreMods.isLoaded("oa")) {
            try {
                Function<State, List<ItemStack>> clothes = state -> state.worn;
                addLayer((RenderLayer<State, Model>) Class.forName("com.itmecasey.oa.client.ArmorLayer").getConstructor(RenderLayerParent.class, Function.class, boolean.class).newInstance(this, clothes, false));
            } catch (ReflectiveOperationException e) {
                LogUtils.getLogger().warn("The armor of Operator's Armory cannot be drawn on fighters: {}", e.toString());
            }
        }
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(T fighter, State state, float partialTicks) {
        super.extractRenderState(fighter, state, partialTicks);
        state.look = fighter.look();
        state.worn = boss ? List.of() : Arms.worn(fighter);
        if (boss) {
            // still worn, and still on the body to be taken
            state.headEquipment = ItemStack.EMPTY;
            state.chestEquipment = ItemStack.EMPTY;
            state.legsEquipment = ItemStack.EMPTY;
            state.feetEquipment = ItemStack.EMPTY;
        }
        state.lowered = !fighter.isAggressive() && Arms.isGun(fighter.getMainHandItem());
    }

    @Override
    protected HumanoidModel.ArmPose getArmPose(T fighter, HumanoidArm arm) {
        return Arms.isGun(fighter.getMainHandItem()) && fighter.getMainArm() == arm ? HumanoidModel.ArmPose.CROSSBOW_HOLD : super.getArmPose(fighter, arm);
    }

    @Override
    public Identifier getTextureLocation(State state) {
        return looks.get(Math.floorMod(state.look, looks.size()));
    }
}
