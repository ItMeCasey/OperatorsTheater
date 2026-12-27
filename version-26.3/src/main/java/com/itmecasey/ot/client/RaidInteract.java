package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.block.LockedDoorBlock;
import com.itmecasey.ot.raid.LootBodyPayload;
import com.itmecasey.ot.raid.MapPayload;
import com.itmecasey.ot.raid.PlaceItemPayload;
import com.itmecasey.ot.raid.PlaceState;
import com.itmecasey.ot.raid.TakeLootPayload;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Predicate;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.item.component.SwingAnimation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.AbstractFurnaceBlock;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.DispenserBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.DropperBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.ShulkerBoxBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Contextual reticle and Tarkov-style floating interaction menu for Raid worlds.
 * Replaces the vanilla crosshair: shows nothing when looking at nothing interactable.
 */
public final class RaidInteract {
    private static final double REACH = 4.0;
    private static final int BACK = 0xCC101210;
    private static final int BORDER = 0xFF3A3E3A;
    private static final int AMBER = 0xFFE8B45A;
    private static final int WHITE = 0xFFF2F2EE;
    private static final int MUTED = 0xFF7B8078;
    private static final int ROW_H = 13;
    private static final int PAD_X = 6;
    private static final int MIN_W = 68;

    private record Action(Component label, boolean enabled, Runnable execute) {
    }

    private record PickedEntity(Entity entity, double distSqr) {
    }

    private static final double ITEM_SURFACE_BIAS = 0.08;

    private static Component targetTitle = Component.empty();
    private static List<Action> actions = List.of();
    private static int selected;
    private static String lastTargetKey = "";

    private RaidInteract() {
    }

    /** Tells Operator's Armory that right-clicking a fallen corpse takes priority over aiming down sights. */
    static void registerArmoryUsable() {
        if (!BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        try {
            Predicate<HitResult> corpse = hit -> hit instanceof EntityHitResult entity
                && entity.getEntity() instanceof Mannequin mannequin
                && mannequin.getPose() == Pose.SWIMMING;
            Class.forName("com.itmecasey.oa.client.GunHands")
                .getMethod("usable", Predicate.class)
                .invoke(null, corpse);
        } catch (ReflectiveOperationException | LinkageError e) {
            LogUtils.getLogger().warn("Could not register corpse interaction with Operator's Armory: {}", e.toString());
        }
    }

    public static boolean hasTarget() {
        return !actions.isEmpty();
    }

    static void clear() {
        actions = List.of();
        targetTitle = Component.empty();
        selected = 0;
        lastTargetKey = "";
    }

    static void tick(Minecraft mc) {
        if (!RaidWorld.current() || mc.player == null || mc.level == null || mc.gui.screen() != null || mc.gui.hud.isHidden()) {
            clear();
            return;
        }
        LocalPlayer player = mc.player;
        Level level = mc.level;

        Vec3 eye = player.getEyePosition(1.0f);
        Vec3 look = player.getViewVector(1.0f);
        Vec3 end = eye.add(look.scale(REACH));

        // 1. Check nearby loose-loot entity (vanilla ItemEntity or oe:find) or fallen corpse along the look ray (closest clip wins vs block)
        PickedEntity hitItem = pickLooseItem(level, player, eye, end);
        PickedEntity hitCorpse = pickCorpse(level, player, eye, end);
        HitResult blockHit = player.pick(REACH, 1.0f, false);
        double blockDistSqr = blockHit.getType() == HitResult.Type.BLOCK
            ? blockHit.getLocation().distanceToSqr(eye)
            : Double.MAX_VALUE;
        double itemDistSqr = hitItem != null ? hitItem.distSqr() : Double.MAX_VALUE;
        double corpseDistSqr = hitCorpse != null ? hitCorpse.distSqr() : Double.MAX_VALUE;

        if (hitItem != null && itemDistSqr <= blockDistSqr + ITEM_SURFACE_BIAS && itemDistSqr <= corpseDistSqr) {
            Entity looseEntity = hitItem.entity();
            String key = "item:" + looseEntity.getId();
            if (!key.equals(lastTargetKey)) {
                selected = 0;
                lastTargetKey = key;
            }
            int id = looseEntity.getId();
            ItemStack stack = looseItemStack(looseEntity);
            Component name = stack.isEmpty() ? looseEntity.getDisplayName() : stack.getHoverName();
            targetTitle = !stack.isEmpty() && stack.getCount() > 1
                ? name.copy().append(" x" + stack.getCount())
                : name;
            actions = List.of(new Action(
                Component.translatable("gui.ot.interact.take"),
                true,
                () -> BarelyCorePayloads.sendToServer(new TakeLootPayload(id))
            ));
            clampSelection();
            return;
        }

        if (hitCorpse != null && corpseDistSqr <= blockDistSqr + ITEM_SURFACE_BIAS) {
            Mannequin corpse = (Mannequin) hitCorpse.entity();
            String key = "body:" + corpse.getId();
            if (!key.equals(lastTargetKey)) {
                selected = 0;
                lastTargetKey = key;
            }
            int id = corpse.getId();
            Component name = corpse.getDisplayName();
            targetTitle = name == null || name.getString().isBlank()
                ? Component.translatable("gui.ot.interact.body")
                : name;
            actions = List.of(new Action(
                Component.translatable("gui.ot.interact.search"),
                true,
                () -> BarelyCorePayloads.sendToServer(new LootBodyPayload(id))
            ));
            clampSelection();
            return;
        }

        // 2. Check looked-at block
        if (blockHit instanceof BlockHitResult bhr && bhr.getType() == HitResult.Type.BLOCK) {
            BlockPos pos = bhr.getBlockPos();
            BlockState state = level.getBlockState(pos);
            List<Action> found = new ArrayList<>();
            Component title = buildBlockActions(mc, player, level, pos, state, bhr, found);
            if (!found.isEmpty()) {
                appendPlaceActions(player, found);
                String key = "block:" + pos.asLong() + ":" + BuiltInRegistries.BLOCK.getKey(state.getBlock());
                if (!key.equals(lastTargetKey)) {
                    selected = 0;
                    lastTargetKey = key;
                }
                targetTitle = title;
                actions = found;
                clampSelection();
                return;
            }
        }

        // 3. Check nearby designated placement spot (for active OE place tasks or held placeable/beacon items)
        MapPayload.PlaceSpot spot = nearestPlaceSpot(player);
        if (spot != null) {
            List<Action> placeActions = buildPlaceActions(player, spot);
            if (!placeActions.isEmpty()) {
                String key = "place:" + spot.id();
                if (!key.equals(lastTargetKey)) {
                    selected = 0;
                    lastTargetKey = key;
                }
                targetTitle = prettySpot(spot.id());
                actions = placeActions;
                clampSelection();
                return;
            }
        }

        clear();
    }

    private static MapPayload.PlaceSpot nearestPlaceSpot(LocalPlayer player) {
        MapPayload current = OtClient.currentMap();
        if (current == null || current.placeSpots().isEmpty()) {
            return null;
        }
        MapPayload.PlaceSpot best = null;
        double bestDistSqr = Double.MAX_VALUE;
        for (MapPayload.PlaceSpot spot : current.placeSpots()) {
            double wx = current.cornerX() + spot.x();
            double wy = spot.y();
            double wz = current.cornerZ() + spot.z();
            if (!PlaceState.withinRadius(player.getX(), player.getY(), player.getZ(), wx, wy, wz, spot.radius())) {
                continue;
            }
            double dx = player.getX() - wx;
            double dy = player.getY() - wy;
            double dz = player.getZ() - wz;
            double d = dx * dx + dy * dy + dz * dz;
            if (d < bestDistSqr) {
                bestDistSqr = d;
                best = spot;
            }
        }
        return best;
    }

    private static void appendPlaceActions(LocalPlayer player, List<Action> out) {
        MapPayload.PlaceSpot spot = nearestPlaceSpot(player);
        if (spot != null) {
            out.addAll(buildPlaceActions(player, spot));
        }
    }

    private static List<Action> buildPlaceActions(LocalPlayer player, MapPayload.PlaceSpot spot) {
        Map<String, Action> unique = new LinkedHashMap<>();
        String spotNorm = spot.id().trim().toLowerCase(Locale.ROOT);
        Inventory inv = player.getInventory();
        ItemStack main = player.getMainHandItem();

        // Active OE place task goals matching this spot (or any spot when goal.spot is empty)
        for (TaskRadar.PlaceTarget target : TaskRadar.placeTargets()) {
            if (!target.spotName().isEmpty() && !target.spotName().equals(spotNorm)) {
                continue;
            }
            ItemStack match = findByDisplayName(main, inv, target.itemName());
            if (match.isEmpty()) {
                continue;
            }
            Identifier itemId = BuiltInRegistries.ITEM.getKey(match.getItem());
            String idStr = itemId.toString();
            unique.putIfAbsent(idStr, placeAction(spot.id(), idStr, match.getHoverName()));
        }

        // Fallback when holding an item on an explicit map spot or holding a beacon/marker-like item
        if (unique.isEmpty() && !main.isEmpty()) {
            Identifier heldId = BuiltInRegistries.ITEM.getKey(main.getItem());
            if (spot.explicit() || PlaceState.looksPlaceable(heldId.getPath())) {
                String idStr = heldId.toString();
                unique.put(idStr, placeAction(spot.id(), idStr, main.getHoverName()));
            }
        }
        return new ArrayList<>(unique.values());
    }

    private static Action placeAction(String spotId, String itemId, Component itemName) {
        return new Action(
            Component.translatable("gui.ot.interact.place", itemName),
            true,
            () -> BarelyCorePayloads.sendToServer(new PlaceItemPayload(spotId, itemId))
        );
    }

    private static ItemStack findByDisplayName(ItemStack main, Inventory inv, String lowerName) {
        if (!main.isEmpty() && main.getHoverName().getString().trim().toLowerCase(Locale.ROOT).equals(lowerName)) {
            return main;
        }
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack stack = inv.getItem(i);
            if (!stack.isEmpty() && stack.getHoverName().getString().trim().toLowerCase(Locale.ROOT).equals(lowerName)) {
                return stack;
            }
        }
        return ItemStack.EMPTY;
    }

    private static Component prettySpot(String id) {
        String pretty = id.replace('_', ' ');
        return pretty.isEmpty() ? Component.literal(id) : Component.literal(Character.toUpperCase(pretty.charAt(0)) + pretty.substring(1));
    }

    private static PickedEntity pickCorpse(Level level, LocalPlayer player, Vec3 eye, Vec3 end) {
        AABB search = new AABB(eye, end).inflate(0.75);
        PickedEntity best = null;
        double bestDistSqr = Double.MAX_VALUE;
        for (Entity entity : level.getEntities(player, search, e -> e instanceof Mannequin m && m.isAlive() && m.getPose() == Pose.SWIMMING)) {
            AABB box = entity.getBoundingBox().inflate(0.35);
            var clip = box.clip(eye, end);
            if (clip.isPresent()) {
                double d = clip.get().distanceToSqr(eye);
                if (d < bestDistSqr) {
                    bestDistSqr = d;
                    best = new PickedEntity(entity, d);
                }
            }
        }
        return best;
    }

    private static boolean isLooseItemEntity(Entity entity) {
        if (entity instanceof ItemEntity) {
            return true;
        }
        Identifier id = BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType());
        return id != null && "oe".equals(id.getNamespace()) && "find".equals(id.getPath());
    }

    private static ItemStack looseItemStack(Entity entity) {
        if (entity instanceof ItemEntity item) {
            return item.getItem();
        }
        try {
            Object result = entity.getClass().getMethod("item").invoke(entity);
            if (result instanceof ItemStack stack) {
                return stack;
            }
        } catch (ReflectiveOperationException | RuntimeException ignored) {
            // Fall through to pick result
        }
        ItemStack picked = entity.getPickResult();
        return picked == null ? ItemStack.EMPTY : picked;
    }

    private static PickedEntity pickLooseItem(Level level, LocalPlayer player, Vec3 eye, Vec3 end) {
        AABB search = new AABB(eye, end).inflate(0.6);
        PickedEntity best = null;
        double bestDistSqr = Double.MAX_VALUE;
        for (Entity entity : level.getEntities(player, search, e -> e.isAlive() && isLooseItemEntity(e))) {
            AABB box = entity.getBoundingBox().inflate(0.28);
            var clip = box.clip(eye, end);
            if (clip.isPresent()) {
                double d = clip.get().distanceToSqr(eye);
                if (d < bestDistSqr) {
                    bestDistSqr = d;
                    best = new PickedEntity(entity, d);
                }
            }
        }
        return best;
    }

    private static Component buildBlockActions(Minecraft mc, LocalPlayer player, Level level, BlockPos pos,
                                               BlockState state, BlockHitResult hit, List<Action> out) {
        Block block = state.getBlock();
        Identifier id = BuiltInRegistries.BLOCK.getKey(block);
        String ns = id.getNamespace();
        String path = id.getPath().toLowerCase(Locale.ROOT);
        Runnable useBlock = () -> {
            if (mc.gameMode != null && mc.player != null) {
                mc.gameMode.useItemOn(mc.player, InteractionHand.MAIN_HAND, hit);
                mc.player.swing(InteractionHand.MAIN_HAND, SwingAnimation.DEFAULT, false);
            }
        };

        // OT Locked door
        if (block instanceof LockedDoorBlock) {
            boolean open = state.getValue(DoorBlock.OPEN);
            if (open) {
                out.add(new Action(Component.translatable("gui.ot.interact.close"), true, useBlock));
            } else {
                ItemStack matchingKey = findKey(player.getInventory(), RaidView.currentMap());
                if (!matchingKey.isEmpty()) {
                    out.add(new Action(Component.translatable("gui.ot.interact.unlock"), true, useBlock));
                } else {
                    Component label = Component.translatable("gui.ot.interact.locked", expectedKeyLabel(RaidView.currentMap()));
                    out.add(new Action(label, false, () -> {}));
                }
            }
            return block.getName();
        }

        // Standard doors, trapdoors, fence gates
        if (block instanceof DoorBlock) {
            boolean open = state.getValue(DoorBlock.OPEN);
            out.add(new Action(Component.translatable(open ? "gui.ot.interact.close" : "gui.ot.interact.open"), true, useBlock));
            return block.getName();
        }
        if (block instanceof TrapDoorBlock) {
            boolean open = state.getValue(TrapDoorBlock.OPEN);
            out.add(new Action(Component.translatable(open ? "gui.ot.interact.close" : "gui.ot.interact.open"), true, useBlock));
            return block.getName();
        }
        if (block instanceof FenceGateBlock) {
            boolean open = state.getValue(FenceGateBlock.OPEN);
            out.add(new Action(Component.translatable(open ? "gui.ot.interact.close" : "gui.ot.interact.open"), true, useBlock));
            return block.getName();
        }

        // Levers
        if (block instanceof LeverBlock) {
            boolean powered = state.getValue(LeverBlock.POWERED);
            out.add(new Action(Component.translatable(powered ? "gui.ot.interact.flip" : "gui.ot.interact.pull"), true, useBlock));
            return block.getName();
        }

        // OE searchable containers
        if (isOeContainer(ns, path, level, pos)) {
            out.add(new Action(Component.translatable("gui.ot.interact.search"), true, useBlock));
            return block.getName();
        }

        // Vanilla / generic containers
        if (isContainer(block, level.getBlockEntity(pos))) {
            out.add(new Action(Component.translatable("gui.ot.interact.open"), true, useBlock));
            return block.getName();
        }

        // Raid Terminal / Trader Radio / Telephone / Gunsmith Workbench / Safehouse stations
        if (isStation(ns, path)) {
            out.add(new Action(Component.translatable("gui.ot.interact.use"), true, useBlock));
            return block.getName();
        }

        return Component.empty();
    }

    private static boolean isOeContainer(String ns, String path, Level level, BlockPos pos) {
        if (ns.equals("oe")) {
            return path.contains("crate") || path.contains("shelf") || path.contains("find")
                || path.contains("cache") || path.contains("box") || path.contains("locker")
                || path.contains("bag") || path.contains("safe") || path.contains("case")
                || path.contains("stash") || path.contains("trunk")
                || path.contains("jacket") || path.contains("cabinet") || path.contains("drawer")
                || path.contains("wardrobe") || path.contains("fridge") || path.contains("register")
                || path.contains("trash");
        }
        BlockEntity be = level.getBlockEntity(pos);
        if (be != null) {
            Identifier beId = BuiltInRegistries.BLOCK_ENTITY_TYPE.getKey(be.getType());
            if (beId != null && beId.getNamespace().equals("oe")) {
                return true;
            }
        }
        return false;
    }

    private static boolean isContainer(Block block, BlockEntity be) {
        if (block instanceof ChestBlock || block instanceof BarrelBlock || block instanceof ShulkerBoxBlock
            || block instanceof AbstractFurnaceBlock || block instanceof DispenserBlock
            || block instanceof DropperBlock || block instanceof HopperBlock) {
            return true;
        }
        return be instanceof Container;
    }

    private static boolean isStation(String ns, String path) {
        if (ns.equals("ot") && (path.equals("raid_terminal") || path.startsWith("safehouse_"))) {
            return true;
        }
        if (ns.equals("oe") && (path.contains("radio") || path.contains("desk") || path.contains("telephone"))) {
            return true;
        }
        if (ns.equals("oa") && path.contains("workbench")) {
            return true;
        }
        return path.equals("raid_terminal") || path.contains("trader_radio") || path.contains("telephone")
            || path.contains("gunsmith_workbench");
    }

    private static ItemStack findKey(Inventory inv, String currentMap) {
        String mapPath = "";
        if (!currentMap.isEmpty()) {
            int colon = currentMap.indexOf(':');
            mapPath = colon >= 0 ? currentMap.substring(colon + 1) : currentMap;
        }
        ItemStack fallback = ItemStack.EMPTY;
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack stack = inv.getItem(i);
            if (stack.isEmpty()) {
                continue;
            }
            Identifier id = BuiltInRegistries.ITEM.getKey(stack.getItem());
            if (id.getNamespace().equals("ot") && id.getPath().startsWith("key_")) {
                if (!mapPath.isEmpty() && id.getPath().startsWith("key_" + mapPath + "_")) {
                    return stack;
                }
                if (fallback.isEmpty()) {
                    fallback = stack;
                }
            }
        }
        return fallback;
    }

    private static Component expectedKeyLabel(String currentMap) {
        if (!currentMap.isEmpty()) {
            int colon = currentMap.indexOf(':');
            String path = colon >= 0 ? currentMap.substring(colon + 1) : currentMap;
            String pretty = path.replace('_', ' ');
            if (!pretty.isEmpty()) {
                return Component.literal(Character.toUpperCase(pretty.charAt(0)) + pretty.substring(1) + " Key");
            }
        }
        return Component.translatable("gui.ot.way.needs_key");
    }

    private static void clampSelection() {
        if (actions.isEmpty()) {
            selected = 0;
        } else {
            selected = Math.clamp(selected, 0, actions.size() - 1);
        }
    }

    /** Cycles the interact menu selection when 2+ options are available. Returns true if consumed. */
    public static boolean onScroll(double deltaY) {
        if (!RaidWorld.current() || actions.size() < 2 || deltaY == 0.0) {
            return false;
        }
        int step = deltaY > 0 ? -1 : 1;
        selected = Math.floorMod(selected + step, actions.size());
        return true;
    }

    static void press(Minecraft mc) {
        if (!RaidWorld.current() || mc.gui.screen() != null || actions.isEmpty()) {
            return;
        }
        clampSelection();
        Action action = actions.get(selected);
        if (action.enabled()) {
            action.execute().run();
        }
    }

    static void draw(Canvas canvas, float partialTick) {
        if (!RaidWorld.current() || actions.isEmpty()) {
            return;
        }
        int cx = canvas.raw().guiWidth() / 2;
        int cy = canvas.raw().guiHeight() / 2;

        // Crisp center dot + subtle corner brackets
        canvas.fill(cx - 1, cy - 1, cx + 1, cy + 1, AMBER);
        int b = 6;
        int t = 3;
        canvas.fill(cx - b, cy - b, cx - b + t, cy - b + 1, BORDER);
        canvas.fill(cx - b, cy - b, cx - b + 1, cy - b + t, BORDER);
        canvas.fill(cx + b - t, cy - b, cx + b, cy - b + 1, BORDER);
        canvas.fill(cx + b - 1, cy - b, cx + b, cy - b + t, BORDER);
        canvas.fill(cx - b, cy + b - 1, cx - b + t, cy + b, BORDER);
        canvas.fill(cx - b, cy + b - t, cx - b + 1, cy + b, BORDER);
        canvas.fill(cx + b - t, cy + b - 1, cx + b, cy + b, BORDER);
        canvas.fill(cx + b - 1, cy + b - t, cx + b, cy + b, BORDER);

        // Compute compact floating menu dimensions
        int width = Math.max(MIN_W, canvas.textWidth(targetTitle) + PAD_X * 2);
        for (Action action : actions) {
            width = Math.max(width, canvas.textWidth(action.label()) + PAD_X * 2 + 4);
        }
        int headerH = 12;
        int totalH = headerH + actions.size() * ROW_H + 2;
        int mx = cx + 12;
        int my = cy - totalH / 2;

        // Backing + border
        canvas.fill(mx, my, mx + width, my + totalH, BACK);
        canvas.outline(mx, my, width, totalH, BORDER);

        // Target title header
        canvas.text(targetTitle, mx + PAD_X, my + 2, MUTED);
        canvas.fill(mx + 1, my + headerH - 1, mx + width - 1, my + headerH, 0xFF282C28);

        // Action rows
        int ry = my + headerH + 1;
        for (int i = 0; i < actions.size(); i++) {
            Action action = actions.get(i);
            boolean isSelected = i == selected;
            if (isSelected) {
                canvas.fill(mx + 1, ry, mx + width - 1, ry + ROW_H, 0x44E8B45A);
                canvas.fill(mx + 1, ry, mx + 3, ry + ROW_H, AMBER);
            }
            int color = !action.enabled() ? MUTED : isSelected ? AMBER : WHITE;
            canvas.text(action.label(), mx + PAD_X + (isSelected ? 2 : 0), ry + 3, color);
            ry += ROW_H;
        }
    }
}
