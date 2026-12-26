package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.Ids;
import com.mojang.authlib.GameProfile;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.AbstractButton;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.narration.NarrationElementOutput;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.multiplayer.JoinMultiplayerScreen;
import net.minecraft.client.gui.screens.options.AccessibilityOptionsScreen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.gui.screens.worldselection.SelectWorldScreen;
import net.minecraft.client.input.InputWithModifiers;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.resources.DefaultPlayerSkin;
import net.minecraft.network.chat.Component;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.Util;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.PlayerSkin;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * Custom Escape from Varga title screen with left-column Departures-style navigation
 * and a live 3D player character preview (full-bright saved Raid loadout, or dimmed default skin).
 */
public final class VargaTitleScreen extends Screen {
    private static final Logger LOG = LogUtils.getLogger();

    private static final int LEFT_X = 24;
    private static final int COL_W = 176;
    private static final int BTN_H = 22;
    private static final int BTN_GAP = 5;
    private static final int ACC_W = BTN_H;
    private static final int SCRIM_ALPHA = 0x9C;
    private static final int SCRIM_RGB = 0x090B09;

    private static final int TEXT_NORMAL = 0xFFEAECE8;
    private static final int TEXT_HOVER = 0xFFFFFFFF;
    private static final int TEXT_COPYRIGHT = 0xFFD0D4CE;
    private static final int PANEL_NORMAL = 0xB8141614;
    private static final int PANEL_HOVER = 0xD8222622;
    private static final int PANEL_BORDER = 0xFF3E443E;
    private static final int PANEL_BORDER_PRIMARY = 0xFFE8B45A;
    private static final int SCRIM_LEFT = 0xB0090B09;

    private static final int DIM_LIGHT = LightCoordsUtil.pack(3, 3);
    private static final float PLAYER_HEIGHT = 1.8F;
    private static final float PLAYER_WIDTH = 0.6F;
    private static final float IDLE_CYCLE_SECONDS = 22.0F;
    private static final float FRONT_BODY_YAW = -14.0F;
    private static final float WINDOW_BODY_YAW = -148.0F;
    private static final float FRONT_HEAD_OFFSET = -4.0F;

    private @Nullable PlayerSkin skin;
    private boolean skinRequested;
    private boolean useSprites;
    private boolean useWordmark;
    private boolean warnedModelFailure;
    private long openedAtMs;
    private int colX;
    private int colW;
    private int wordmarkX;
    private int wordmarkY;
    private int wordmarkW;
    private int wordmarkH;

    private @Nullable Method isGunMethod;
    private boolean gunCheckResolved;

    public VargaTitleScreen() {
        super(Component.translatable("gui.ot.menu.title"));
    }

    @Override
    protected void init() {
        if (openedAtMs == 0L) {
            openedAtMs = Util.getMillis();
        }
        useSprites = VargaMenu.hasButtonSprites();
        useWordmark = VargaMenu.hasWordmark();
        MenuCharacter.invalidateCache();
        requestSkin();

        colX = Math.max(18, Math.min(LEFT_X, Math.round(width * 0.045F)));
        colW = Math.min(COL_W, Math.max(146, Math.round(width * 0.34F)));
        int pairW = colW - ACC_W - BTN_GAP * 2;
        int splitW = pairW / 2;
        int splitRightW = pairW - splitW;

        int startY;
        if (useWordmark) {
            wordmarkW = Math.min(colW + 20, Math.max(132, Math.round(height * 0.62F)));
            wordmarkH = Math.round(wordmarkW / VargaMenu.WORDMARK_ASPECT);
            wordmarkX = colX + (colW - wordmarkW) / 2;
            wordmarkY = Math.max(8, Math.min(28, height / 16));
            startY = wordmarkY + wordmarkH - Math.round(wordmarkH * 0.08F);
        } else {
            int titleY = Math.max(28, height / 6);
            startY = titleY + 42;
        }
        int y = startY;

        addRenderableWidget(new VargaButton(colX, y, colW, BTN_H + 2,
            Component.translatable("gui.ot.menu.raid"), true, useSprites,
            () -> VargaMenu.openOrCreateRaid(minecraft, this)));
        y += BTN_H + 2 + BTN_GAP + 2;

        addRenderableWidget(new VargaButton(colX, y, colW, BTN_H,
            Component.translatable("gui.ot.menu.vanilla"), false, useSprites,
            () -> minecraft.gui.setScreen(new SelectWorldScreen(this))));
        y += BTN_H + BTN_GAP;

        addRenderableWidget(new VargaButton(colX, y, colW, BTN_H,
            Component.translatable("gui.ot.menu.multiplayer"), false, useSprites,
            () -> minecraft.gui.setScreen(new JoinMultiplayerScreen(this))));
        y += BTN_H + BTN_GAP;

        addRenderableWidget(new VargaButton(colX, y, splitW, BTN_H,
            Component.translatable("gui.ot.menu.mods"), false, useSprites,
            () -> VargaMenu.openMods(minecraft, this)));
        addRenderableWidget(new VargaButton(colX + splitW + BTN_GAP, y, splitRightW, BTN_H,
            Component.translatable("gui.ot.menu.settings"), false, useSprites,
            () -> minecraft.gui.setScreen(new OptionsScreen(this, minecraft.options))));
        var accessibility = new VargaIconButton(colX + splitW + BTN_GAP + splitRightW + BTN_GAP, y, ACC_W, BTN_H,
            Component.translatable("gui.ot.menu.accessibility"), useSprites,
            () -> minecraft.gui.setScreen(new AccessibilityOptionsScreen(this, minecraft.options)));
        accessibility.setTooltip(Tooltip.create(Component.translatable("gui.ot.menu.accessibility")));
        addRenderableWidget(accessibility);
        y += BTN_H + BTN_GAP + 6;

        addRenderableWidget(new VargaButton(colX, y, colW, BTN_H,
            Component.translatable("gui.ot.menu.exit_game"), false, useSprites,
            () -> minecraft.stop()));
    }

    private void requestSkin() {
        if (skinRequested) {
            return;
        }
        skinRequested = true;
        skin = DefaultPlayerSkin.get(minecraft.getUser().getProfileId());
        try {
            GameProfile profile = minecraft.getGameProfile();
            CompletableFuture<Optional<PlayerSkin>> future = minecraft.getSkinManager().get(profile);
            future.thenAccept(opt -> opt.ifPresent(loaded -> minecraft.execute(() -> skin = loaded)));
        } catch (RuntimeException e) {
            LOG.debug("Using default player skin on title screen: {}", e.toString());
        }
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
        VargaMenu.drawBackdrop(graphics, width, height, 0x10);
        // Smooth horizontal left-side scrim (fillGradient is vertical only) so there is zero hard seam
        int solidEnd = Math.min(width, colX + colW + 8);
        int fadeEnd = Math.min(width, solidEnd + 110);
        graphics.fill(0, 0, solidEnd, height, (SCRIM_ALPHA << 24) | SCRIM_RGB);
        int span = Math.max(1, fadeEnd - solidEnd);
        int step = 2;
        for (int x = solidEnd; x < fadeEnd; x += step) {
            float t = (float) (x - solidEnd) / (float) span;
            // Ease-out curve for a soft vignette transition across the window edge
            float alphaFactor = (1.0F - t) * (1.0F - t);
            int a = Math.round(SCRIM_ALPHA * alphaFactor);
            if (a > 0) {
                graphics.fill(x, 0, Math.min(fadeEnd, x + step), height, (a << 24) | SCRIM_RGB);
            }
        }
        // Subtle fade transition along the bottom edge
        graphics.fillGradient(0, height - 34, width, height, 0x00000000, 0x70080A08);
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
        super.extractRenderState(graphics, mouseX, mouseY, partialTick);

        if (useWordmark) {
            VargaMenu.drawWordmark(graphics, wordmarkX, wordmarkY, wordmarkW, wordmarkH);
        } else {
            int titleY = Math.max(28, height / 6);
            // Fallback amber display title when wordmark.png is absent
            String title = getTitle().getString().toUpperCase(java.util.Locale.ROOT);
            float scale = height < 280 ? 1.35F : 1.65F;
            graphics.pose().pushMatrix();
            graphics.pose().translate(colX, titleY);
            graphics.pose().scale(scale, scale);
            graphics.text(font, title, 1, 1, 0xA0000000, false);
            graphics.text(font, title, 0, 0, VargaMenu.AMBER, false);
            graphics.pose().popMatrix();

            int ruleY = titleY + Math.round(font.lineHeight * scale) + 6;
            graphics.fill(colX, ruleY, colX + colW, ruleY + 1, VargaMenu.AMBER);
        }

        // Live 3D operator preview in the right-center area (clear of left buttons and right workbench)
        drawCharacter(graphics, mouseX, mouseY);

        drawCopyright(graphics);
    }

    private void drawCopyright(GuiGraphicsExtractor graphics) {
        Component packLine = Component.translatable("gui.ot.menu.copyright_pack");
        Component mojangLine = Component.translatable("gui.ot.menu.copyright_mojang");
        int right = width - 6;
        int topY = height - 20;
        int bottomY = height - 10;
        graphics.text(font, packLine, right - font.width(packLine), topY, TEXT_COPYRIGHT, true);
        graphics.text(font, mojangLine, right - font.width(mojangLine), bottomY, TEXT_COPYRIGHT, true);
    }

    private void drawCharacter(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        MenuCharacter.Snapshot snapshot = MenuCharacter.load();
        boolean hasRaidCharacter = snapshot != null;

        // Grounded in front of the broken window bay, clear of the left buttons and right workbench/ledge
        int centerX = Math.round(width * 0.595F);
        int feetY = Math.round(height * 0.895F);
        float modelScale = Math.max(32.0F, height * 0.275F);
        int yCenter = feetY - Math.round(PLAYER_HEIGHT * 0.5F * modelScale);
        int boxW = Math.max(104, Math.round(width * 0.26F));
        int boxH = Math.max(124, Math.round(modelScale * 2.25F));
        int x0 = centerX - boxW / 2;
        int y0 = yCenter - boxH / 2;
        int x1 = centerX + boxW / 2;
        int y1 = y0 + boxH;

        drawGroundShadow(graphics, centerX - Math.round(modelScale * 0.04F), feetY, modelScale);

        AvatarRenderState state = new AvatarRenderState();
        state.entityType = EntityTypes.PLAYER;
        state.skin = skin != null ? skin : DefaultPlayerSkin.get(minecraft.getUser().getProfileId());
        state.pose = Pose.STANDING;
        state.scale = 1.0F;
        state.ageScale = 1.0F;
        state.boundingBoxWidth = PLAYER_WIDTH;
        state.boundingBoxHeight = PLAYER_HEIGHT;
        state.showHat = true;
        state.showJacket = true;
        state.showLeftSleeve = true;
        state.showRightSleeve = true;
        state.showLeftPants = true;
        state.showRightPants = true;
        state.showCape = false;
        state.mainArm = HumanoidArm.RIGHT;
        state.rightArmPose = HumanoidModel.ArmPose.EMPTY;
        state.leftArmPose = HumanoidModel.ArmPose.EMPTY;
        state.headEquipment = ItemStack.EMPTY;
        state.chestEquipment = ItemStack.EMPTY;
        state.legsEquipment = ItemStack.EMPTY;
        state.feetEquipment = ItemStack.EMPTY;
        state.rightHandItemStack = ItemStack.EMPTY;
        state.leftHandItemStack = ItemStack.EMPTY;
        state.lightCoords = hasRaidCharacter ? LightCoordsUtil.FULL_BRIGHT : DIM_LIGHT;

        float elapsed = (Util.getMillis() - openedAtMs) / 1000.0F;
        state.ageInTicks = elapsed * 20.0F;
        // Subtle breathing weight shift (kept tiny so legs stay planted)
        state.walkAnimationPos = elapsed * 0.65F;
        state.walkAnimationSpeed = 0.032F + 0.014F * (float) Math.sin(elapsed * 1.15F);

        if (hasRaidCharacter) {
            state.headEquipment = snapshot.head();
            state.chestEquipment = snapshot.chest();
            state.legsEquipment = snapshot.legs();
            state.feetEquipment = snapshot.feet();
            applyHeldItem(state, snapshot.mainHand(), true);
            applyHeldItem(state, snapshot.offHand(), false);
        }

        // Smooth 22s looping idle cycle with cubic/smoothstep easing:
        //   0-6s:  facing slightly toward camera with subtle glance toward workbench
        //   6-12s: smoothly turns body + head away toward the broken window & holds
        //  12-16s: slow slight head scan left/right across the valley
        //  16-22s: smoothly turns back toward the front-left resting pose
        float cycle = elapsed % IDLE_CYCLE_SECONDS;
        if (cycle < 0.0F) {
            cycle += IDLE_CYCLE_SECONDS;
        }
        float breathYaw = (float) Math.sin(elapsed * 0.55F) * 1.8F;
        float breathPitch = (float) Math.sin(elapsed * 0.9F) * 1.1F;

        float bodyYaw = FRONT_BODY_YAW;
        float headOffset = FRONT_HEAD_OFFSET;
        float headPitch = 0.0F;
        float frontWeight = 1.0F;

        if (cycle < 6.0F) {
            // Phase 1: front-left resting pose with gentle glance toward the right workbench
            float glanceIn = smoothstep(cycle, 1.5F, 2.7F);
            float glanceOut = smoothstep(cycle, 4.1F, 5.4F);
            float glance = glanceIn * (1.0F - glanceOut);
            bodyYaw = FRONT_BODY_YAW + breathYaw * 0.8F + glance * 4.5F;
            headOffset = FRONT_HEAD_OFFSET + glance * 22.0F;
            headPitch = glance * 3.5F;
            frontWeight = 1.0F;
        } else if (cycle < 12.0F) {
            // Phase 2: turn body + head smoothly toward the broken window bay and watch the valley
            float turnT = smootherstep(cycle, 6.2F, 9.0F);
            float leadIn = smoothstep(cycle, 6.0F, 7.1F);
            float leadSettle = smoothstep(cycle, 7.8F, 9.5F);
            bodyYaw = lerp(FRONT_BODY_YAW, WINDOW_BODY_YAW, turnT) + breathYaw * 0.5F;
            headOffset = FRONT_HEAD_OFFSET * (1.0F - turnT) - 20.0F * leadIn * (1.0F - leadSettle);
            headPitch = -3.5F * turnT;
            frontWeight = 1.0F - turnT;
        } else if (cycle < 16.0F) {
            // Phase 3: calm left/right scan across the dam and factory outside
            float scanLeft = smoothstep(cycle, 12.2F, 13.4F) * (1.0F - smoothstep(cycle, 13.6F, 14.4F));
            float scanRight = smoothstep(cycle, 14.0F, 15.0F) * (1.0F - smoothstep(cycle, 15.2F, 16.0F));
            bodyYaw = WINDOW_BODY_YAW + breathYaw * 0.9F + (scanRight - scanLeft) * 3.0F;
            headOffset = scanRight * 20.0F - scanLeft * 22.0F;
            headPitch = -3.5F + (scanLeft + scanRight) * -1.2F;
            frontWeight = 0.0F;
        } else {
            // Phase 4: smoothly turn back to the front-left resting pose
            float returnT = smootherstep(cycle, 16.4F, 19.6F);
            float leadIn = smoothstep(cycle, 16.0F, 17.3F);
            float leadSettle = smoothstep(cycle, 18.2F, 20.4F);
            bodyYaw = lerp(WINDOW_BODY_YAW, FRONT_BODY_YAW, returnT) + breathYaw * 0.8F;
            headOffset = FRONT_HEAD_OFFSET * returnT + 22.0F * leadIn * (1.0F - leadSettle);
            headPitch = -3.5F * (1.0F - returnT);
            frontWeight = returnT;
        }

        // Gentle mouse-follow fades out cleanly when the operator turns away toward the window
        float mouseNormX = (centerX - mouseX) / Math.max(80.0F, width * 0.45F);
        float mouseNormY = (yCenter - mouseY) / Math.max(80.0F, height * 0.55F);
        float mouseYaw = (float) Math.toDegrees(Math.atan(mouseNormX)) * 0.28F * frontWeight;
        float mousePitch = (float) Math.toDegrees(Math.atan(mouseNormY)) * 0.16F * frontWeight;

        state.bodyRot = 180.0F + bodyYaw;
        state.yRot = headOffset + mouseYaw;
        state.xRot = -(headPitch + breathPitch + mousePitch);

        Quaternionf cameraAngle = new Quaternionf().rotateX((float) Math.toRadians(1.5F));
        Quaternionf bodyAngle = new Quaternionf().rotateZ((float) Math.PI).mul(cameraAngle);
        Vector3f translation = new Vector3f(0.0F, PLAYER_HEIGHT * 0.5F, 0.0F);

        try {
            graphics.entity(state, modelScale, translation, bodyAngle, cameraAngle.conjugate(new Quaternionf()), x0, y0, x1, y1);
        } catch (RuntimeException e) {
            if (!warnedModelFailure) {
                warnedModelFailure = true;
                LOG.warn("Could not render 3D menu character preview: {}", e.toString());
            }
        }
    }

    /** Soft layered elliptical contact shadow beneath the character's boots on the concrete floor. */
    private static void drawGroundShadow(GuiGraphicsExtractor graphics, int centerX, int feetY, float modelScale) {
        int rx = Math.max(12, Math.round(modelScale * 0.56F));
        int ry = Math.max(4, Math.round(modelScale * 0.105F));
        int maxAlpha = 0x72;
        int bands = 4;
        for (int dy = -ry; dy <= ry; dy++) {
            float ny = (float) dy / (float) ry;
            float rowSq = Math.max(0.0F, 1.0F - ny * ny);
            float rowSpan = (float) Math.sqrt(rowSq);
            for (int b = 0; b < bands; b++) {
                float outerFrac = 1.0F - (float) b / (float) bands;
                int halfW = Math.round(rx * rowSpan * outerFrac);
                if (halfW <= 0) {
                    continue;
                }
                float alphaWeight = rowSq * outerFrac * 0.34F;
                int a = Math.clamp(Math.round(maxAlpha * alphaWeight), 0, 255);
                if (a > 0) {
                    graphics.fill(centerX - halfW, feetY + dy, centerX + halfW, feetY + dy + 1, (a << 24) | 0x050706);
                }
            }
        }
    }

    private static float smoothstep(float value, float edge0, float edge1) {
        float t = Math.clamp((value - edge0) / Math.max(0.0001F, edge1 - edge0), 0.0F, 1.0F);
        return t * t * (3.0F - 2.0F * t);
    }

    private static float smootherstep(float value, float edge0, float edge1) {
        float t = Math.clamp((value - edge0) / Math.max(0.0001F, edge1 - edge0), 0.0F, 1.0F);
        return t * t * t * (t * (t * 6.0F - 15.0F) + 10.0F);
    }

    private static float lerp(float a, float b, float t) {
        return a + (b - a) * t;
    }

    private void applyHeldItem(AvatarRenderState state, ItemStack stack, boolean mainHand) {
        if (stack.isEmpty()) {
            return;
        }
        try {
            ItemDisplayContext ctx = mainHand ? ItemDisplayContext.THIRD_PERSON_RIGHT_HAND : ItemDisplayContext.THIRD_PERSON_LEFT_HAND;
            if (mainHand) {
                state.rightHandItemStack = stack;
                minecraft.getItemModelResolver().updateForTopItem(state.rightHandItemState, stack, ctx, null, null, 0);
                state.rightArmPose = isGun(stack) ? HumanoidModel.ArmPose.CROSSBOW_HOLD : HumanoidModel.ArmPose.ITEM;
            } else {
                state.leftHandItemStack = stack;
                minecraft.getItemModelResolver().updateForTopItem(state.leftHandItemState, stack, ctx, null, null, 0);
                state.leftArmPose = isGun(stack) ? HumanoidModel.ArmPose.CROSSBOW_HOLD : HumanoidModel.ArmPose.ITEM;
            }
        } catch (RuntimeException ignored) {
            if (mainHand) {
                state.rightHandItemStack = ItemStack.EMPTY;
                state.rightArmPose = HumanoidModel.ArmPose.EMPTY;
            } else {
                state.leftHandItemStack = ItemStack.EMPTY;
                state.leftArmPose = HumanoidModel.ArmPose.EMPTY;
            }
        }
    }

    private boolean isGun(ItemStack stack) {
        if (!gunCheckResolved) {
            gunCheckResolved = true;
            if (BarelyCoreMods.isLoaded("oa")) {
                try {
                    isGunMethod = Class.forName("com.itmecasey.ot.enemy.Arms").getMethod("isGun", ItemStack.class);
                } catch (ReflectiveOperationException | LinkageError ignored) {
                }
            }
        }
        if (isGunMethod == null) {
            return false;
        }
        try {
            return Boolean.TRUE.equals(isGunMethod.invoke(null, stack));
        } catch (ReflectiveOperationException | RuntimeException ignored) {
            return false;
        }
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return false;
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    /** Departures-style left-column button using {@code varga:widget/button*} sprites when available. */
    private static final class VargaButton extends AbstractButton {
        private final boolean primary;
        private final boolean useSprites;
        private final Runnable action;

        VargaButton(int x, int y, int width, int height, Component message, boolean primary, boolean useSprites, Runnable action) {
            super(x, y, width, height, message);
            this.primary = primary;
            this.useSprites = useSprites;
            this.action = action;
        }

        @Override
        public void onPress(InputWithModifiers input) {
            action.run();
        }

        @Override
        protected void extractContents(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
            boolean hovered = isHoveredOrFocused();
            if (useSprites) {
                var sprite = hovered ? VargaMenu.BTN_HOVER : (primary ? VargaMenu.BTN_SELECTED : VargaMenu.BTN_NORMAL);
                graphics.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, getX(), getY(), getWidth(), getHeight());
            } else {
                graphics.fill(getX(), getY(), getX() + getWidth(), getY() + getHeight(), hovered ? PANEL_HOVER : PANEL_NORMAL);
                int border = hovered || primary ? PANEL_BORDER_PRIMARY : PANEL_BORDER;
                graphics.fill(getX(), getY(), getX() + getWidth(), getY() + 1, border);
                graphics.fill(getX(), getY() + getHeight() - 1, getX() + getWidth(), getY() + getHeight(), border);
                graphics.fill(getX(), getY(), getX() + 1, getY() + getHeight(), border);
                graphics.fill(getX() + getWidth() - 1, getY(), getX() + getWidth(), getY() + getHeight(), border);
            }
            if (primary || hovered) {
                graphics.fill(getX(), getY(), getX() + 2, getY() + getHeight(), VargaMenu.AMBER);
            }

            var font = Minecraft.getInstance().font;
            int color = primary && hovered ? VargaMenu.AMBER : hovered ? TEXT_HOVER : TEXT_NORMAL;
            int textX = getX() + (getWidth() - font.width(getMessage())) / 2;
            int textY = getY() + (getHeight() - font.lineHeight) / 2;
            graphics.text(font, getMessage(), textX, textY, color, true);
        }

        @Override
        protected void updateWidgetNarration(NarrationElementOutput output) {
            defaultButtonNarrationText(output);
        }
    }

    /** Square icon button rendering the anti-aliased accessibility glyph texture. */
    private static final class VargaIconButton extends AbstractButton {
        private static final net.minecraft.resources.Identifier ICON = Ids.id("textures/gui/accessibility.png");
        private static final int ICON_SIZE = 16;
        private static final int TINT_NORMAL = TEXT_NORMAL;
        private static final int TINT_HOVER = 0xFFF0A020;

        private final boolean useSprites;
        private final Runnable action;

        VargaIconButton(int x, int y, int width, int height, Component narration, boolean useSprites, Runnable action) {
            super(x, y, width, height, narration);
            this.useSprites = useSprites;
            this.action = action;
        }

        @Override
        public void onPress(InputWithModifiers input) {
            action.run();
        }

        @Override
        protected void extractContents(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
            boolean hovered = isHoveredOrFocused();
            if (useSprites) {
                var sprite = hovered ? VargaMenu.BTN_HOVER : VargaMenu.BTN_NORMAL;
                graphics.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, getX(), getY(), getWidth(), getHeight());
            } else {
                graphics.fill(getX(), getY(), getX() + getWidth(), getY() + getHeight(), hovered ? PANEL_HOVER : PANEL_NORMAL);
                int border = hovered ? PANEL_BORDER_PRIMARY : PANEL_BORDER;
                graphics.fill(getX(), getY(), getX() + getWidth(), getY() + 1, border);
                graphics.fill(getX(), getY() + getHeight() - 1, getX() + getWidth(), getY() + getHeight(), border);
                graphics.fill(getX(), getY(), getX() + 1, getY() + getHeight(), border);
                graphics.fill(getX() + getWidth() - 1, getY(), getX() + getWidth(), getY() + getHeight(), border);
            }
            if (hovered) {
                graphics.fill(getX(), getY(), getX() + 2, getY() + getHeight(), VargaMenu.AMBER);
            }

            int iconX = getX() + (getWidth() - ICON_SIZE) / 2;
            int iconY = getY() + (getHeight() - ICON_SIZE) / 2;
            int tint = hovered ? TINT_HOVER : TINT_NORMAL;
            graphics.blit(RenderPipelines.GUI_TEXTURED, ICON, iconX, iconY, 0, 0, ICON_SIZE, ICON_SIZE, 64, 64, 64, 64, tint);
        }

        @Override
        protected void updateWidgetNarration(NarrationElementOutput output) {
            defaultButtonNarrationText(output);
        }
    }
}
