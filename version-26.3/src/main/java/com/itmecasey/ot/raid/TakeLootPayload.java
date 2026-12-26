package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.RaidWorld;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: the payload type BarelyCorePayloads takes
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/** Asks the server to pick up a nearby loose-loot item entity (vanilla or {@code oe:find}) in a Raid world. */
// core-bypass: the payload type BarelyCorePayloads takes
public record TakeLootPayload(int entityId) implements CustomPacketPayload {
    public static final Type<TakeLootPayload> TYPE = new Type<>(Ids.id("take_loot"));
    public static final StreamCodec<RegistryFriendlyByteBuf, TakeLootPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.VAR_INT, TakeLootPayload::entityId, TakeLootPayload::new);
    private static final double MAX_DIST_SQR = 25.0;

    public static void init() {
        BarelyCorePayloads.playToServer(TYPE, CODEC, TakeLootPayload::handle);
    }

    private static boolean isLooseFind(Entity entity) {
        Identifier id = BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType());
        return id != null && "oe".equals(id.getNamespace()) && "find".equals(id.getPath());
    }

    private static void handle(TakeLootPayload payload, Player sender) {
        if (!(sender instanceof ServerPlayer player) || !RaidWorld.current()) {
            return;
        }
        Entity entity = player.level().getEntity(payload.entityId);
        if (entity == null || !entity.isAlive() || entity.isRemoved() || player.distanceToSqr(entity) > MAX_DIST_SQR) {
            return;
        }
        if (entity instanceof ItemEntity item) {
            ItemStack stack = item.getItem().copy();
            if (stack.isEmpty()) {
                return;
            }
            int before = stack.getCount();
            // Routes through Operator's Armory InventoryMixin: hotbar first, then worn backpack.
            player.getInventory().add(stack);
            int moved = before - stack.getCount();
            if (moved <= 0) {
                player.sendSystemMessage(Component.translatable("gui.ot.interact.full"), true);
                return;
            }
            player.take(item, moved);
            if (stack.isEmpty()) {
                item.discard();
            } else {
                item.setItem(stack);
            }
            return;
        }
        if (isLooseFind(entity)) {
            int before = looseCount(entity);
            entity.interact(player, InteractionHand.MAIN_HAND, entity.position());
            if (entity.isAlive() && !entity.isRemoved() && looseCount(entity) >= before) {
                player.sendSystemMessage(Component.translatable("gui.ot.interact.full"), true);
            }
        }
    }

    private static int looseCount(Entity entity) {
        try {
            Object result = entity.getClass().getMethod("item").invoke(entity);
            if (result instanceof ItemStack stack) {
                return stack.getCount();
            }
        } catch (ReflectiveOperationException | RuntimeException ignored) {
            // Fall through to pick result
        }
        ItemStack picked = entity.getPickResult();
        return picked == null ? 0 : picked.getCount();
    }

    @Override
    public Type<TakeLootPayload> type() {
        return TYPE;
    }
}
