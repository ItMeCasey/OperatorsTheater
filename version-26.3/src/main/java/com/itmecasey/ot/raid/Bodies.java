package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.entity.BarelyCoreEntities;
import com.itmecasey.ot.ModInfo;
import com.mojang.authlib.GameProfile;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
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
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ResolvableProfile;
import net.minecraft.world.level.storage.TagValueInput;
import org.jspecify.annotations.Nullable;

/** Players who are not there: the dead, whose gear can be taken, and the ones who lost their connection, who can still be killed. */
public final class Bodies {
    private static final int SLOTS = 54;
    private static final int REVEAL_TICKS = 15;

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

    static boolean open(ServerPlayer server, Mannequin mannequin) {
        Body body = of(mannequin);
        if (body == null || body.alive || server.isSpectator()) {
            return false;
        }
        com.itmecasey.ot.progress.Tracker.searched(server, mannequin.getUUID(), "searched.bodies");
        Component title = body.name.startsWith("entity.") ? Component.translatable(body.name) : Component.literal(body.name);
        Contents container = (Contents) contents(mannequin);
        server.openMenu(new SimpleMenuProvider((id, inventory, p) -> new BodySearchMenu(id, inventory, container, server), title));
        return true;
    }

    /** The same one for everybody who looks at once. */
    public static SimpleContainer contents(Mannequin mannequin) {
        return OPEN.computeIfAbsent(mannequin, Contents::new);
    }

    private static final class Contents extends SimpleContainer {
        // the map holds its bodies weakly, so this must too
        private final WeakReference<Mannequin> of;
        private final List<ItemStackWithSlot> hidden = new ArrayList<>();
        private final int totalInitial;
        private int revealed;
        private int ticks;
        private boolean loading = true;

        Contents(Mannequin mannequin) {
            super(SLOTS);
            of = new WeakReference<>(mannequin);
            List<ItemStackWithSlot> gear = DATA.get(mannequin).gear;
            this.totalInitial = gear.size();
            for (ItemStackWithSlot item : gear) {
                hidden.add(new ItemStackWithSlot(item.slot(), item.stack().copy()));
            }
            loading = false;
        }

        boolean hasHidden() {
            return !hidden.isEmpty();
        }

        /** Advances progressive search by 1 tick; reveals the next item every REVEAL_TICKS. */
        void tickSearch(ServerPlayer searcher) {
            if (hidden.isEmpty()) {
                return;
            }
            ticks++;
            if (ticks >= REVEAL_TICKS) {
                ticks = 0;
                ItemStackWithSlot next = hidden.removeFirst();
                loading = true;
                setItem(next.slot(), next.stack());
                loading = false;
                revealed++;
                Mannequin mannequin = of.get();
                if (mannequin != null) {
                    mannequin.level().playSound(null, mannequin.blockPosition(), SoundEvents.BUNDLE_INSERT, SoundSource.PLAYERS, 0.35F, 0.9F + revealed * 0.03F);
                }
                if (hidden.isEmpty()) {
                    searcher.sendOverlayMessage(Component.literal("Searched"));
                } else {
                    searcher.sendOverlayMessage(Component.literal("Searching... " + revealed + "/" + totalInitial));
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
            for (ItemStackWithSlot item : hidden) {
                gear.add(new ItemStackWithSlot(item.slot(), item.stack().copy()));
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

    /** Six-row loot container that reveals fallen gear progressively while open. */
    private static final class BodySearchMenu extends ChestMenu {
        private final Contents contents;
        private final ServerPlayer searcher;

        BodySearchMenu(int id, Inventory inventory, Contents contents, ServerPlayer searcher) {
            super(MenuType.GENERIC_9x6, id, inventory, contents, 6);
            this.contents = contents;
            this.searcher = searcher;
        }

        @Override
        public void broadcastChanges() {
            if (contents.hasHidden()) {
                contents.tickSearch(searcher);
            }
            super.broadcastChanges();
        }
    }
}
