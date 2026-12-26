package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Prediction;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import org.jspecify.annotations.Nullable;

/**
 * Insured gear. A stack says who insured it; the book holds what comes back to them and from when. Cover lasts one raid: what is carried
 * out of one, by anybody, loses its mark, and what still lies on its owner's body when the raid ends goes into the book.
 */
public final class InsuranceBook extends SavedData {
    private static final String MARK = "ot_insured";
    private static final String RETURN_MINUTES = "ot_insured_minutes";

    record Claim(UUID owner, ItemStack stack, long due) {
        static final Codec<Claim> CODEC = RecordCodecBuilder.create(i -> i.group(
            UUIDUtil.CODEC.fieldOf("owner").forGetter(Claim::owner),
            ItemStack.CODEC.fieldOf("stack").forGetter(Claim::stack),
            Codec.LONG.fieldOf("due").forGetter(Claim::due)
        ).apply(i, Claim::new));
    }

    private static final SavedDataType<InsuranceBook> TYPE = new SavedDataType<>(Ids.id("insurance"), InsuranceBook::new,
        Claim.CODEC.listOf().xmap(InsuranceBook::new, book -> List.copyOf(book.claims)));

    private final List<Claim> claims = new ArrayList<>();

    private InsuranceBook() {
    }

    private InsuranceBook(List<Claim> claims) {
        this.claims.addAll(claims);
    }

    public static InsuranceBook of(MinecraftServer server) {
        return server.getDataStorage().computeIfAbsent(TYPE);
    }

    public static @Nullable UUID insurer(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        return data == null ? null : data.copyTag().read(MARK, UUIDUtil.CODEC).orElse(null);
    }

    /** Custom return delay in real minutes stored on the stack, or 0 when using the config default. */
    public static int returnMinutes(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        if (data == null) {
            return 0;
        }
        int minutes = data.copyTag().getIntOr(RETURN_MINUTES, 0);
        return minutes > 0 ? minutes : 0;
    }

    /** Only what does not stack, so that a mark can never be split in two. */
    public static boolean insurable(ItemStack stack) {
        return !stack.isEmpty() && stack.getMaxStackSize() == 1 && insurer(stack) == null;
    }

    public static void mark(ItemStack stack, UUID owner) {
        mark(stack, owner, 0);
    }

    /** Marks a stack as insured with an optional per-policy return delay in real minutes (<= 0 uses the config default). */
    public static void mark(ItemStack stack, UUID owner, int returnMinutes) {
        CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> {
            tag.store(MARK, UUIDUtil.CODEC, owner);
            if (returnMinutes > 0) {
                tag.putInt(RETURN_MINUTES, returnMinutes);
            } else {
                tag.remove(RETURN_MINUTES);
            }
        });
    }

    private static ItemStack unmarked(ItemStack stack) {
        ItemStack copy = stack.copy();
        if (insurer(copy) != null || returnMinutes(copy) > 0) {
            CustomData.update(DataComponents.CUSTOM_DATA, copy, tag -> {
                tag.remove(MARK);
                tag.remove(RETURN_MINUTES);
            });
        }
        return copy;
    }

    /** Everything carried and worn that could be insured now, as the stacks in the inventory and copies of what is worn. */
    static int uninsured(ServerPlayer player) {
        // the secure container is never lost, so there is nothing to insure
        return (int) Vault.lootable(player).stream().filter(item -> insurable(item.stack())).count();
    }

    /** Copies of the worn rig and backpack, in that order, empty ones too. Nothing without Armory. */
    public static List<ItemStack> worn(ServerPlayer player) {
        List<ItemStack> worn = Worn.get(player);
        return worn.isEmpty() ? worn : List.of(worn.get(Worn.RIG), worn.get(Worn.BACK));
    }

    /** Insures the piece at this index of {@link #worn}. */
    public static boolean insureWorn(ServerPlayer player, int index) {
        return insureWorn(player, index, 0);
    }

    /** Insures the piece at this index of {@link #worn} with an optional per-policy return delay in real minutes (<= 0 uses the config default). */
    public static boolean insureWorn(ServerPlayer player, int index, int returnMinutes) {
        List<ItemStack> worn = worn(player);
        if (index < 0 || index >= worn.size() || !insurable(worn.get(index))) {
            return false;
        }
        mark(worn.get(index), player.getUUID(), returnMinutes);
        Worn.set(player, index == 0 ? Worn.RIG : Worn.BACK, worn.get(index));
        return true;
    }

    static void insureAll(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
            if (insurable(inventory.getItem(slot))) {
                mark(inventory.getItem(slot), player.getUUID());
            }
        }
        for (int index = 0; index < 2; index++) {
            insureWorn(player, index);
        }
    }

    /** Takes every mark off what a player carries. */
    static void clear(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
            if (insurer(inventory.getItem(slot)) != null) {
                inventory.setItem(slot, unmarked(inventory.getItem(slot)));
            }
        }
        List<ItemStack> worn = Worn.get(player);
        for (int place = 0; place < worn.size(); place++) {
            if (insurer(worn.get(place)) != null) {
                Worn.set(player, place, unmarked(worn.get(place)));
            }
        }
    }

    /** What of this gear its owner had insured comes back to them after its policy's delay (or the config default). */
    void claim(UUID owner, List<ItemStack> gear, long nowMillis, int defaultMinutes) {
        for (ItemStack stack : gear) {
            if (owner.equals(insurer(stack))) {
                long due = InsurancePolicy.dueAt(nowMillis, returnMinutes(stack), defaultMinutes);
                claims.add(new Claim(owner, unmarked(stack), due));
                setDirty();
            }
        }
    }

    public List<ItemStack> ready(UUID owner) {
        long now = System.currentTimeMillis();
        return claims.stream().filter(claim -> claim.owner.equals(owner) && claim.due <= now).map(claim -> claim.stack.copy()).toList();
    }

    /** Hands over what is ready and forgets it. */
    public List<ItemStack> take(UUID owner) {
        long now = System.currentTimeMillis();
        List<ItemStack> taken = new ArrayList<>();
        claims.removeIf(claim -> claim.owner.equals(owner) && claim.due <= now && taken.add(claim.stack.copy()));
        if (!taken.isEmpty()) {
            setDirty();
        }
        return taken;
    }

    static void give(ServerPlayer player) {
        of(player.level().getServer()).take(player.getUUID()).forEach(stack -> player.getInventory().placeItemBackInInventory(stack, Prediction.SERVER_ONLY));
    }
}
