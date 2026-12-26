package com.itmecasey.ot.neoforge;

import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.OperatorsTheater;
import com.itmecasey.ot.enemy.Hearing;
import com.itmecasey.ot.raid.RaidHost;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus; // core-bypass: Core registers keys but not their category
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.neoforge.event.VanillaGameEvent; // core-bypass: Core has no hook for game events
import net.neoforged.neoforge.common.NeoForge; // core-bypass: Core has no hook that stops damage
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent; // core-bypass: Core has no hook for applied damage
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent; // core-bypass: Core has no hook that stops damage

@Mod(ModInfo.ID)
public final class NeoForgeEntry {
    public NeoForgeEntry(IEventBus bus) {
        OperatorsTheater.init();
        // core-bypass: Core has no hook that stops damage
        NeoForge.EVENT_BUS.addListener(LivingIncomingDamageEvent.class, event -> {
            if (!event.getEntity().level().isClientSide() && !RaidHost.mayHurt(event.getSource().getEntity(), event.getEntity())) {
                event.setCanceled(true);
            }
        });
        // record non-bullet damage (falls, explosions, melee, DoT, environmental) on the death-report body diagram
        // core-bypass: Core has no hook for applied damage
        NeoForge.EVENT_BUS.addListener(LivingDamageEvent.Post.class, event -> {
            if (!event.getEntity().level().isClientSide()) {
                RaidHost.damaged(event.getEntity(), event.getSource(), event.getInflictedDamage());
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

    /** The self test and the client tour only exist in builds made with -PdevTools. */
    private static void dev(String name) {
        try {
            Class.forName("com.itmecasey.ot.neoforge.dev." + name).getMethod("install").invoke(null);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(name + " is not in this build (run with -PdevTools)", e);
        }
    }
}
