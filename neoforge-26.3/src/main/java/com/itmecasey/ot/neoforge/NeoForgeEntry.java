package com.itmecasey.ot.neoforge;

import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.OperatorsTheater;
import com.itmecasey.ot.RaidWorld;
import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.ot.enemy.Hearing;
import com.itmecasey.ot.raid.RaidDrops;
import com.itmecasey.ot.raid.RaidHost;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.level.Level;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus; // core-bypass: Core registers keys but not their category
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.neoforge.event.VanillaGameEvent; // core-bypass: Core has no hook for game events
import net.neoforged.neoforge.common.NeoForge; // core-bypass: Core has no hook that stops damage
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent; // core-bypass: Core has no hook to cancel XP orb spawns
import net.neoforged.neoforge.event.entity.item.ItemTossEvent; // core-bypass: Core has no hook for player item toss
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent; // core-bypass: Core has no hook for applied damage
import net.neoforged.neoforge.event.entity.living.LivingExperienceDropEvent; // core-bypass: Core has no hook for vanilla XP drops
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent; // core-bypass: Core has no hook that stops damage
import net.neoforged.neoforge.event.entity.player.PlayerXpEvent; // core-bypass: Core has no hook for vanilla XP gain
import net.neoforged.neoforge.event.level.BlockDropsEvent; // core-bypass: Core has no hook for block XP drops

@Mod(ModInfo.ID)
public final class NeoForgeEntry {
    public NeoForgeEntry(IEventBus bus) {
        OperatorsTheater.init();
        // core-bypass: Core has no hook that stops damage
        NeoForge.EVENT_BUS.addListener(LivingIncomingDamageEvent.class, event -> {
            if (event.getEntity().level().isClientSide()) {
                return;
            }
            if (!RaidHost.mayHurt(event.getSource().getEntity(), event.getEntity())) {
                event.setCanceled(true);
                return;
            }
            if (event.getEntity() instanceof ServerPlayer player
                && event.getSource().getEntity() instanceof Fighter fighter) {
                float capped = fighter.capOpeningShot(player, event.getAmount());
                if (capped != event.getAmount()) {
                    if (capped <= 0.0F) {
                        event.setCanceled(true);
                    } else {
                        event.setAmount(capped);
                    }
                }
            }
        });
        // record non-bullet damage (falls, explosions, melee, DoT, environmental) on the death-report body diagram
        // core-bypass: Core has no hook for applied damage
        NeoForge.EVENT_BUS.addListener(LivingDamageEvent.Post.class, event -> {
            if (!event.getEntity().level().isClientSide()) {
                RaidHost.damaged(event.getEntity(), event.getSource(), event.getInflictedDamage());
            }
        });
        // block all vanilla XP drops, orbs, and gains in Raid worlds and any ot: dimension (OT uses its own Raid/skill XP)
        // core-bypass: Core has no hook for vanilla XP drops
        NeoForge.EVENT_BUS.addListener(LivingExperienceDropEvent.class, event -> {
            if (!event.getEntity().level().isClientSide() && noVanillaXp(event.getEntity().level())) {
                event.setDroppedExperience(0);
                event.setCanceled(true);
            }
        });
        // core-bypass: Core has no hook for block XP drops
        NeoForge.EVENT_BUS.addListener(BlockDropsEvent.class, event -> {
            if (event.getLevel() instanceof ServerLevel level && noVanillaXp(level)) {
                event.setDroppedExperience(0);
            }
        });
        // core-bypass: Core has no hook to cancel XP orb spawns
        NeoForge.EVENT_BUS.addListener(EntityJoinLevelEvent.class, event -> {
            if (!event.getLevel().isClientSide() && event.getEntity() instanceof ExperienceOrb && noVanillaXp(event.getLevel())) {
                event.setCanceled(true);
            }
        });
        // core-bypass: Core has no hook for vanilla XP gain
        NeoForge.EVENT_BUS.addListener(PlayerXpEvent.PickupXp.class, event -> {
            if (!event.getEntity().level().isClientSide() && noVanillaXp(event.getEntity().level())) {
                event.getOrb().discard();
                event.setCanceled(true);
            }
        });
        // core-bypass: Core has no hook for vanilla XP gain
        NeoForge.EVENT_BUS.addListener(PlayerXpEvent.XpChange.class, event -> {
            if (!event.getEntity().level().isClientSide() && noVanillaXp(event.getEntity().level()) && event.getAmount() > 0) {
                event.setAmount(0);
                event.setCanceled(true);
            }
        });
        // core-bypass: Core has no hook for vanilla XP gain
        NeoForge.EVENT_BUS.addListener(PlayerXpEvent.LevelChange.class, event -> {
            if (!event.getEntity().level().isClientSide() && noVanillaXp(event.getEntity().level()) && event.getLevels() > 0) {
                event.setLevels(0);
                event.setCanceled(true);
            }
        });
        // place player-dropped items cleanly on the ground in Raid worlds (no tossing, picked up with F)
        // core-bypass: Core has no hook for player item toss
        NeoForge.EVENT_BUS.addListener(ItemTossEvent.class, event -> {
            if (event.getPlayer() instanceof net.minecraft.server.level.ServerPlayer player) {
                RaidDrops.placeDropped(player, event.getEntity());
            }
        });
        // what enemies hear
        // core-bypass: Core has no hook for game events
        NeoForge.EVENT_BUS.addListener(VanillaGameEvent.class, event -> {
            if (event.getLevel() instanceof ServerLevel level) {
                Hearing.gameEvent(level, event.getVanillaEvent(), event.getEventPosition(), event.getCause(), event.getContext().affectedState());
            }
        });
        boolean client = FMLEnvironment.getDist() == Dist.CLIENT;
        if (client) {
            NeoForgeClient.init(bus);
        }
        if (System.getenv("MOD_SELFTEST") != null) {
            dev("SelfTest");
        }
        if (client && System.getenv("OT_TOUR") != null) {
            dev("Tour");
        }
        if (client && System.getenv("OT_PLAY") != null) {
            dev("Play");
        }
    }

    private static boolean noVanillaXp(Level level) {
        return RaidWorld.current() || level.dimension().identifier().getNamespace().equals(ModInfo.ID);
    }

    /** The self test and the client tour only exist in builds made with -PdevTools. */
    private static void dev(String name) {
        try {
            Class.forName("com.itmecasey.ot.neoforge.dev." + name).getMethod("install").invoke(null);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(name + " is not in this build (run with -PdevTools)", e);
        }
    }
}
