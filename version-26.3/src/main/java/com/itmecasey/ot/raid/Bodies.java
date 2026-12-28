package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.entity.BarelyCoreEntities;
import com.itmecasey.ot.ModInfo;
import com.mojang.authlib.GameProfile;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.function.IntSupplier;
import net.minecraft.core.UUIDUtil;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ResolvableProfile;
import net.minecraft.world.level.storage.TagValueInput;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/** Players who are not there: the dead, whose gear can be taken, and the ones who lost their connection, who can still be killed. */
public final class Bodies {
    private static final Logger LOG = LogUtils.getLogger();
    private static final int SLOTS = 54;
    private static final int REVEAL_TICKS = 15;
    private static boolean lookedGearPanel;
    private static @Nullable MethodHandle gearOpen;
    private static @Nullable MethodHandle gearLocked;

    /** Whose body it is. {@code alive} is somebody who can come back to it. */
    public record Body(UUID owner, String name, boolean alive, List<ItemStackWithSlot> gear) {
        static final Body NONE = new Body(new UUID(0, 0), "", false, List.of());
        static final Codec<Body> CODEC = RecordCodecBuilder.create(i -> i.group(
            UUIDUtil.CODEC.fieldOf("owner").forGetter(Body::owner),
            Codec.STRING.fieldOf("name").forGetter(Body::name),
            Codec.BOOL.fieldOf("alive").forGetter(Body::alive),
            ItemStackWithSlot.CODEC.listOf().fieldOf("gear").forGetter(Body::gear)
        ).apply(i, Body::new));
    }

    /** Players are not told what a body carries before they open it. */
    private static final BarelyCoreEntities.Data<Body> DATA = BarelyCoreEntities.data(ModInfo.ID, "body", Body.CODEC, StreamCodec.of((buffer, body) -> {
    }, buffer -> Body.NONE));
    private static final Map<Mannequin, Contents> OPEN = new WeakHashMap<>();

    private Bodies() {
    }

    public static void init() {
        BarelyCoreEntities.onInteract(Bodies::interact);
        LootBodyPayload.init();
    }

    public static @Nullable Body of(Entity entity) {
        if (!(entity instanceof Mannequin) || entity.level().isClientSide()) {
            return null;
        }
        Body body = DATA.get(entity);
        return body == null || body.name.isEmpty() ? null : body;
    }

    static Mannequin leave(ServerLevel level, Entity at, GameProfile profile, float health, boolean alive, List<ItemStackWithSlot> gear) {
        CompoundTag tag = new CompoundTag();
        tag.store("profile", ResolvableProfile.CODEC, ResolvableProfile.createResolved(profile));
        return place(level, at, tag, health, new Body(profile.id(), profile.name(), alive, List.copyOf(gear)));
    }

    /** What is left of somebody who was never a player: a body in their own clothes, with everything they had. */
    public static void fallen(ServerLevel level, Entity at, String name, Identifier skin, List<ItemStackWithSlot> gear) {
        CompoundTag profile = new CompoundTag();
        profile.putString("texture", skin.toString());
        CompoundTag tag = new CompoundTag();
        tag.put("profile", profile);
        place(level, at, tag, 20, new Body(at.getUUID(), name, false, List.copyOf(gear)));
    }

    private static Mannequin place(ServerLevel level, Entity at, CompoundTag tag, float health, Body body) {
        boolean alive = body.alive;
        tag.store("pose", Mannequin.POSE_CODEC, alive ? Pose.STANDING : Pose.SWIMMING);
        tag.putBoolean("hide_description", true);
        tag.putBoolean("Invulnerable", !alive);
        Mannequin mannequin = EntityTypes.MANNEQUIN.create(level, EntitySpawnReason.EVENT);
        mannequin.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), tag));
        mannequin.setPose(alive ? Pose.STANDING : Pose.SWIMMING);
        mannequin.snapTo(at.getX(), at.getY(), at.getZ(), at.getYRot(), 0);
        mannequin.setYHeadRot(at.getYRot());
        mannequin.setYBodyRot(at.getYRot());
        mannequin.setHealth(health);
        DATA.set(mannequin, body);
        dress(mannequin, body.gear);
        level.addFreshEntity(mannequin);
        return mannequin;
    }

    /** What it wears is only for show; the real items are in its data. */
    private static void dress(Mannequin mannequin, List<ItemStackWithSlot> gear) {
        for (Map.Entry<Integer, EquipmentSlot> slot : Inventory.EQUIPMENT_SLOT_MAPPING.int2ObjectEntrySet().stream().map(e -> Map.entry(e.getIntKey(), e.getValue())).toList()) {
            if (slot.getValue().isArmor() || slot.getValue() == EquipmentSlot.OFFHAND) {
                ItemStack worn = gear.stream().filter(item -> item.slot() == slot.getKey()).map(ItemStackWithSlot::stack).findFirst().orElse(ItemStack.EMPTY);
                mannequin.setItemSlot(slot.getValue(), worn.copy());
            }
        }
    }

    static void undress(Mannequin mannequin) {
        for (EquipmentSlot slot : EquipmentSlot.values()) {
            mannequin.setItemSlot(slot, ItemStack.EMPTY);
        }
    }

    private static boolean interact(Player player, InteractionHand hand, Entity entity) {
        if (!(entity instanceof Mannequin mannequin) || !(player instanceof ServerPlayer server)) {
            return false;
        }
        return open(server, mannequin);
    }

    private static @Nullable MethodHandle findGearPanel() {
        if (!lookedGearPanel) {
            lookedGearPanel = true;
            if (BarelyCoreMods.isLoaded("oa")) {
                try {
                    gearLocked = MethodHandles.publicLookup().findStatic(Class.forName("com.itmecasey.oa.item.Carry"), "locked", MethodType.methodType(boolean.class, Player.class));
                    gearOpen = MethodHandles.publicLookup().findStatic(Class.forName("com.itmecasey.oa.bench.GearMenu"), "open", MethodType.methodType(void.class,
                        ServerPlayer.class, Component.class, AbstractContainerMenu.class, IntSupplier.class, IntSupplier.class, IntSupplier.class));
                } catch (ReflectiveOperationException | LinkageError e) {
                    LOG.warn("This version of Operator's Armory cannot show a body search beside the gear", e);
                }
            }
        }
        return gearOpen;
    }

    private static boolean showsGearPanel(ServerPlayer player) {
        if (findGearPanel() == null) {
            return false;
        }
        try {
            return (boolean) gearLocked.invoke((Player) player);
        } catch (Throwable e) {
            throw new IllegalStateException("Operator's Armory could not say whether the inventory is locked", e);
        }
    }

    static boolean open(ServerPlayer server, Mannequin mannequin) {
        Body body = of(mannequin);
        if (body == null || body.alive || server.isSpectator()) {
            return false;
        }
        com.itmecasey.ot.progress.Tracker.searched(server, mannequin.getUUID(), "searched.bodies");
        Component title = body.name.startsWith("entity.") ? Component.translatable(body.name) : Component.literal(body.name);
        Contents container = (Contents) contents(mannequin);
        if (showsGearPanel(server)) {
            BodySearchMenu menu = new BodySearchMenu(0, server.getInventory(), container, server, false);
            try {
                findGearPanel().invoke(server, title, (AbstractContainerMenu) menu,
                    (IntSupplier) container::known, (IntSupplier) container::total, (IntSupplier) container::percent);
            } catch (Throwable e) {
                throw new IllegalStateException("Operator's Armory could not open its gear panel for a body search", e);
            }
            return true;
        }
        server.openMenu(new SimpleMenuProvider((id, inventory, p) -> new BodySearchMenu(id, inventory, container, server, true), title));
        return true;
    }

    /** The same one for everybody who looks at once. */
    public static SimpleContainer contents(Mannequin mannequin) {
        return OPEN.computeIfAbsent(mannequin, Contents::new);
    }

    private static final class Contents extends SimpleContainer {
        // the map holds its bodies weakly, so this must too
        private final WeakReference<Mannequin> of;
        /** Real slot indices in discovery order so unrevealed items stay hidden in GearMenu (slot >= known && slot < total). */
        private final List<Integer> order = new ArrayList<>();
        private final int totalInitial;
        private int revealed;
        private int ticks;
        private boolean loading = true;

        Contents(Mannequin mannequin) {
            super(SLOTS);
            of = new WeakReference<>(mannequin);
            List<ItemStackWithSlot> gear = DATA.get(mannequin).gear;
            for (ItemStackWithSlot item : gear) {
                if (item.slot() >= 0 && item.slot() < SLOTS && !item.stack().isEmpty()) {
                    setItem(item.slot(), item.stack().copy());
                    order.add(item.slot());
                }
            }
            this.totalInitial = order.size();
            loading = false;
        }

        int known() {
            return revealed;
        }

        int total() {
            return totalInitial;
        }

        int percent() {
            return revealed >= totalInitial ? 0 : Math.clamp(ticks * 100 / REVEAL_TICKS, 0, 100);
        }

        boolean hasHidden() {
            return revealed < totalInitial;
        }

        /** Advances progressive search by 1 tick; reveals the next item every REVEAL_TICKS. */
        void tickSearch(ServerPlayer searcher, boolean showOverlay) {
            if (!hasHidden()) {
                return;
            }
            ticks++;
            if (ticks >= REVEAL_TICKS) {
                ticks = 0;
                revealed++;
                Mannequin mannequin = of.get();
                if (mannequin != null) {
                    mannequin.level().playSound(null, mannequin.blockPosition(), SoundEvents.BUNDLE_INSERT, SoundSource.PLAYERS, 0.35F, 0.9F + revealed * 0.03F);
                }
                if (showOverlay) {
                    if (!hasHidden()) {
                        searcher.sendOverlayMessage(Component.translatable("gui.ot.body.searched"));
                    } else {
                        searcher.sendOverlayMessage(Component.translatable("gui.ot.body.searching", revealed, totalInitial));
                    }
                }
            }
        }

        @Override
        public void setChanged() {
            super.setChanged();
            Mannequin mannequin = of.get();
            if (loading || mannequin == null) {
                return;
            }
            List<ItemStackWithSlot> gear = new ArrayList<>();
            for (int slot = 0; slot < getContainerSize(); slot++) {
                if (!getItem(slot).isEmpty()) {
                    gear.add(new ItemStackWithSlot(slot, getItem(slot).copy()));
                }
            }
            Body body = DATA.get(mannequin);
            DATA.set(mannequin, new Body(body.owner, body.name, body.alive, gear));
            dress(mannequin, gear);
        }

        @Override
        public boolean stillValid(Player player) {
            Mannequin mannequin = of.get();
            return mannequin != null && !mannequin.isRemoved() && mannequin.level() == player.level() && mannequin.distanceToSqr(player) < 36;
        }
    }

    /** Six-row loot menu backed by a sequential view of revealed items so GearMenu displays progressive search slots natively. */
    private static final class BodySearchMenu extends AbstractContainerMenu {
        private final Contents contents;
        private final ServerPlayer searcher;
        private final boolean showOverlay;
        private final SimpleContainer view = new SimpleContainer(SLOTS) {
            @Override
            public void setChanged() {
                super.setChanged();
                pushToContents();
            }
        };
        private boolean syncing;

        BodySearchMenu(int id, Inventory inventory, Contents contents, ServerPlayer searcher, boolean showOverlay) {
            super(MenuType.GENERIC_9x6, id);
            this.contents = contents;
            this.searcher = searcher;
            this.showOverlay = showOverlay;
            for (int i = 0; i < SLOTS; i++) {
                addSlot(new Slot(view, i, 8 + i % 9 * 18, 18 + i / 9 * 18) {
                    @Override
                    public boolean mayPlace(ItemStack stack) {
                        return false;
                    }
                });
            }
            addStandardInventorySlots(inventory, 8, 140);
            pullFromContents();
        }

        private void pullFromContents() {
            syncing = true;
            try {
                int known = contents.known();
                for (int i = 0; i < SLOTS; i++) {
                    ItemStack next = i < known ? contents.getItem(contents.order.get(i)) : ItemStack.EMPTY;
                    if (!ItemStack.matches(view.getItem(i), next)) {
                        view.setItem(i, next.copy());
                    }
                }
            } finally {
                syncing = false;
            }
        }

        private void pushToContents() {
            if (syncing) {
                return;
            }
            int known = contents.known();
            for (int i = 0; i < known; i++) {
                int realSlot = contents.order.get(i);
                ItemStack inView = view.getItem(i);
                if (!ItemStack.matches(contents.getItem(realSlot), inView)) {
                    contents.setItem(realSlot, inView.copy());
                }
            }
        }

        @Override
        public void broadcastChanges() {
            if (contents.hasHidden()) {
                contents.tickSearch(searcher, showOverlay);
            }
            pullFromContents();
            super.broadcastChanges();
        }

        @Override
        public boolean stillValid(Player player) {
            return contents.stillValid(player);
        }

        @Override
        public ItemStack quickMoveStack(Player player, int index) {
            Slot slot = slots.get(index);
            if (index >= SLOTS || !slot.hasItem()) {
                return ItemStack.EMPTY;
            }
            ItemStack stack = slot.getItem();
            ItemStack before = stack.copy();
            if (!moveItemStackTo(stack, SLOTS, slots.size(), true)) {
                return ItemStack.EMPTY;
            }
            if (stack.isEmpty()) {
                slot.setByPlayer(ItemStack.EMPTY);
            } else {
                slot.setChanged();
            }
            return before;
        }
    }
}
