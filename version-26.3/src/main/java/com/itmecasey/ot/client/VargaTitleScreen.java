package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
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
        openedAtMs = System.currentTimeMillis();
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

        // Right-center framing: window valley sits behind, workbench stays clear on far right
        int boxW = Math.max(96, Math.round(width * 0.24F));
        int boxH = Math.max(120, Math.round(height * 0.72F));
        int centerX = Math.round(width * 0.625F);
        int bottomY = Math.round(height * 0.94F);
        int x0 = centerX - boxW / 2;
        int y0 = bottomY - boxH;
        int x1 = centerX + boxW / 2;
        int y1 = bottomY;
        float modelScale = Math.max(36.0F, boxH * 0.43F);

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

        float elapsed = (System.currentTimeMillis() - openedAtMs) / 1000.0F;
        state.ageInTicks = elapsed * 20.0F;

        if (hasRaidCharacter) {
            state.headEquipment = snapshot.head();
            state.chestEquipment = snapshot.chest();
            state.legsEquipment = snapshot.legs();
            state.feetEquipment = snapshot.feet();
            applyHeldItem(state, snapshot.mainHand(), true);
            applyHeldItem(state, snapshot.offHand(), false);
        }

        // Subtle idle sway + gentle mouse-follow yaw so the operator feels alive
        float sway = (float) Math.sin(elapsed * 0.85F) * 4.5F;
        float mouseNormX = (centerX - mouseX) / Math.max(80.0F, width * 0.45F);
        float mouseNormY = ((y0 + y1) * 0.42F - mouseY) / Math.max(80.0F, height * 0.55F);
        float yaw = -18.0F + sway + (float) Math.toDegrees(Math.atan(mouseNormX)) * 0.45F;
        float pitch = (float) Math.toDegrees(Math.atan(mouseNormY)) * 0.22F;

        state.bodyRot = 180.0F + yaw;
        state.yRot = yaw;
        state.xRot = -pitch;

        Quaternionf cameraAngle = new Quaternionf().rotateX((float) Math.toRadians(pitch));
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

    /** Square icon button rendering a crisp Barely Core pixel-style Accessibility glyph. */
    private static final class VargaIconButton extends AbstractButton {
        private static final String[] GLYPH = {
            "....#####....",
            "..##.....##..",
            ".#...###...#.",
            ".#...###...#.",
            "#.....#.....#",
            "#.#########.#",
            "#.....#.....#",
            "#.....#.....#",
            ".#...#.#...#.",
            ".#..#...#..#.",
            ".#..#...#..#.",
            "..##.....##..",
            "....#####...."
        };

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

            int glyphW = GLYPH[0].length();
            int glyphH = GLYPH.length;
            int gx = getX() + (getWidth() - glyphW) / 2;
            int gy = getY() + (getHeight() - glyphH) / 2;
            int color = hovered ? VargaMenu.AMBER : TEXT_NORMAL;
            int shadow = 0x90000000;
            for (int r = 0; r < glyphH; r++) {
                String row = GLYPH[r];
                for (int c = 0; c < glyphW; c++) {
                    if (row.charAt(c) == '#') {
                        graphics.fill(gx + c + 1, gy + r + 1, gx + c + 2, gy + r + 2, shadow);
                    }
                }
            }
            for (int r = 0; r < glyphH; r++) {
                String row = GLYPH[r];
                for (int c = 0; c < glyphW; c++) {
                    if (row.charAt(c) == '#') {
                        graphics.fill(gx + c, gy + r, gx + c + 1, gy + r + 1, color);
                    }
                }
            }
        }

        @Override
        protected void updateWidgetNarration(NarrationElementOutput output) {
            defaultButtonNarrationText(output);
        }
    }
}
