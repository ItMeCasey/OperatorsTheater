package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.ot.Ids;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Method;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload; // core-bypass: BarelyCorePayloads
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import org.slf4j.Logger;

/** Client-to-server request to have the medical trader heal all post-raid injuries for Draks. */
public record PostRaidHealPayload(int cost) implements CustomPacketPayload { // core-bypass: BarelyCorePayloads
    private static final Logger LOG = LogUtils.getLogger();
    public static final Type<PostRaidHealPayload> TYPE = new Type<>(Ids.id("post_raid_heal"));
    public static final StreamCodec<RegistryFriendlyByteBuf, PostRaidHealPayload> CODEC = StreamCodec.composite(
        ByteBufCodecs.VAR_INT, PostRaidHealPayload::cost, PostRaidHealPayload::new);

    @Override
    public Type<PostRaidHealPayload> type() {
        return TYPE;
    }

    public static void handle(PostRaidHealPayload payload, ServerPlayer player) {
        if (!player.isAlive()) {
            return;
        }
        // Always compute heal cost server-side from missing health (never trust client-supplied cost).
        int missing = (int) Math.ceil(Math.max(0.0F, player.getMaxHealth() - player.getHealth()));
        int cost = Math.min(100_000, missing * 250);
        if (cost > 0 && Scrip.there()) {
            long have = Scrip.balance(player);
            if (have < cost || !Scrip.pay(player, cost)) {
                player.sendSystemMessage(Component.translatable("gui.ot.after.heal_no_money", cost, have));
                return;
            }
            player.inventoryMenu.broadcastChanges();
        }
        player.setHealth(player.getMaxHealth());
        player.getFoodData().setFoodLevel(Math.max(player.getFoodData().getFoodLevel(), 20));
        clearInfirmaryInjuries(player);
        player.sendSystemMessage(cost > 0
            ? Component.translatable("gui.ot.after.healed_paid", cost)
            : Component.translatable("gui.ot.after.healed_free"));
    }

    private static void clearInfirmaryInjuries(ServerPlayer player) {
        if (!BarelyCoreMods.isLoaded("oi")) {
            return;
        }
        try {
            Class<?> medical = Class.forName("com.itmecasey.oi.neoforge.Medical");
            Class<?> healthCls = Class.forName("com.itmecasey.oi.health.Health");
            Class<?> partCls = Class.forName("com.itmecasey.oi.health.Part");
            Object health = medical.getMethod("health", LivingEntity.class).invoke(null, player);
            if (health == null) {
                return;
            }
            Method set = healthCls.getMethod("set", String.class, double.class);
            Method key = partCls.getMethod("key");
            for (Object part : partCls.getEnumConstants()) {
                String pk = (String) key.invoke(part);
                set.invoke(health, "bleed." + pk, 0.0);
                set.invoke(health, "bleed_ticks." + pk, 0.0);
                set.invoke(health, "broken." + pk, 0.0);
                set.invoke(health, "lost." + pk, 0.0);
                set.invoke(health, "destroyed." + pk, 0.0);
            }
            set.invoke(health, "pain", 0.0);
            medical.getMethod("send", LivingEntity.class).invoke(null, player);
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("Could not clear Operator's Infirmary injuries during post-raid heal", e);
        }
    }
}
