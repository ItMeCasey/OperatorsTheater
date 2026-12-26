package com.itmecasey.ot;

import com.itmecasey.barelycore.api.compat.BarelyCoreMods;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.mojang.logging.LogUtils;
import java.lang.reflect.Field;
import java.util.function.Supplier;
import java.util.function.UnaryOperator;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.biome.Biome;
import org.slf4j.Logger;

/**
 * Whether a world is a Raid world: one made with the world type Raid ({@code level-type=ot:raid} on a server), where the game is raids and there
 * is no vanilla play. This is the one thing other mods ask; its name and methods stay.
 */
public final class RaidWorld {
    private static final Logger LOG = LogUtils.getLogger();
    /** Marker file written into the root folder of every Raid world save. */
    public static final String MARKER_FILE = "ot-raid-world";
    /** The ground of a Raid world is all of this biome, which nothing else uses. */
    private static final ResourceKey<Biome> BIOME = ResourceKey.create(Registries.BIOME, Ids.id("raid_world"));

    private static volatile boolean server;
    private static volatile boolean client;
    private static boolean armory;

    private RaidWorld() {
    }

    /** On the server. True from when its levels exist. */
    public static boolean is(MinecraftServer server) {
        return server.overworld() != null && server.overworld().getChunkSource().getGenerator().getBiomeSource().possibleBiomes().stream().anyMatch(biome -> biome.is(BIOME));
    }

    /** On either side, without anything at hand: whether the world being run or played in is a Raid world. */
    public static boolean current() {
        return server || client;
    }

    static void init() {
        BarelyCorePayloads.playToClient(RaidWorldPayload.TYPE, RaidWorldPayload.CODEC, (payload, player) -> onClient(payload.raid()));
        BarelyCoreEvents.serverStarted(started -> {
            server = is(started);
            if (server) {
                lockInventory();
            }
        });
        BarelyCoreEvents.serverStopping(stopping -> server = false);
        BarelyCoreEvents.playerJoin(player -> BarelyCorePayloads.sendToPlayer(player, new RaidWorldPayload(server)));
    }

    /** The client has left the server. */
    public static void left() {
        client = false;
    }

    static void onClient(boolean raid) {
        client = raid;
        if (raid) {
            lockInventory();
        }
    }

    /** In a Raid world Operator's Armory's inventory lock is on and its Gunsmith Workbench crafts nothing, whatever its config says. */
    private static synchronized void lockInventory() {
        if (armory || !BarelyCoreMods.isLoaded("oa")) {
            return;
        }
        armory = true;
        swap("lockInventory", configured -> current() || configured);
        swap("crafting", configured -> !current() && configured);
    }

    /** Armory's setting of this name then answers what the raid says of it. */
    private static void swap(String name, UnaryOperator<Boolean> raid) {
        try {
            Field field = Class.forName("com.itmecasey.oa.OaConfig").getField(name);
            Supplier<?> configured = (Supplier<?>) field.get(null);
            field.set(null, (Supplier<Boolean>) () -> raid.apply(Boolean.TRUE.equals(configured.get())));
        } catch (ReflectiveOperationException e) {
            LOG.error("This Operator's Armory has no setting {}", name, e);
        }
    }
}
