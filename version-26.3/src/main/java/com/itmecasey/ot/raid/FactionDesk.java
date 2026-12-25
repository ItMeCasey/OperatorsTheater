package com.itmecasey.ot.raid;

import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.faction.Faction;
import com.itmecasey.ot.faction.Factions;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Items;

/** Where players join a faction. The first time costs nothing; changing is dear, and not from inside a raid. */
public final class FactionDesk {
    /** Set by the client half. */
    public static Consumer<FactionScreenPayload> onScreen = payload -> {
    };

    private FactionDesk() {
    }

    public static void init() {
        BarelyCorePayloads.playToClient(FactionScreenPayload.TYPE, FactionScreenPayload.CODEC, (payload, player) -> onScreen.accept(payload));
        BarelyCorePayloads.playToServer(FactionPick.TYPE, FactionPick.CODEC, (payload, player) -> pick((ServerPlayer) player, payload.faction()));
        BarelyCoreEvents.playerJoin(player -> {
            // test runs join many players who have no hands to close a screen with
            if (OtConfig.askFaction.get() && Factions.get(player.level().getServer()).of(player.getUUID()) == null && System.getenv("MOD_SELFTEST") == null && System.getenv("OT_TOUR") == null) {
                show(player);
            }
        });
    }

    private static void show(ServerPlayer player) {
        Faction now = Factions.get(player.level().getServer()).of(player.getUUID());
        BarelyCorePayloads.sendToPlayer(player, new FactionScreenPayload(now == null ? "" : now.id(), Scrip.there(), price(player, Scrip.there() ? OtConfig.changeScrip.get() : OtConfig.changeEmeralds.get())));
    }

    private static void pick(ServerPlayer player, String id) {
        Faction wanted = Faction.of(id);
        Factions factions = Factions.get(player.level().getServer());
        Faction now = factions.of(player.getUUID());
        if (wanted == null || wanted == now) {
            show(player);
            return;
        }
        if (now != null) {
            if (RaidHost.inRaid(player.getUUID())) {
                say(player, Component.translatable("gui.ot.faction.in_raid"));
                return;
            }
            if (Scrip.there() ? !Scrip.pay(player, price(player, OtConfig.changeScrip.get())) : !payEmeralds(player)) {
                say(player, Component.translatable("gui.ot.faction.short"));
                return;
            }
        }
        factions.set(player.getUUID(), wanted);
        say(player, Component.translatable("gui.ot.faction.joined", Component.translatable("faction.ot." + wanted.id())));
    }

    private static int price(ServerPlayer player, int full) {
        return (int) Math.round(full * (1 - com.itmecasey.ot.progress.Progress.bonus(player.level().getServer(), player.getUUID(), "raid.faction_price")));
    }

    /** False, and nothing taken, when there are not enough. */
    private static boolean payEmeralds(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        int owed = price(player, OtConfig.changeEmeralds.get());
        if (inventory.countItem(Items.EMERALD) < owed) {
            return false;
        }
        for (int slot = 0; slot < inventory.getContainerSize() && owed > 0; slot++) {
            if (inventory.getItem(slot).is(Items.EMERALD)) {
                owed -= inventory.removeItem(slot, owed).getCount();
            }
        }
        return true;
    }

    private static void say(ServerPlayer player, Component text) {
        player.sendSystemMessage(text);
    }
}
