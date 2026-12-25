package com.itmecasey.ot.neoforge.dev;

import com.itmecasey.barelycore.api.client.BarelyCoreClient;
import com.itmecasey.barelycore.api.event.BarelyCoreEvents;
import com.itmecasey.ot.safehouse.Safehouse;
import com.itmecasey.ot.safehouse.SafehouseDemo;
import java.util.ArrayDeque;
import java.util.Deque;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/** Development-only: the world scripts/play.py opens, which starts on the player's Safehouse floor. With OT_PLAY=shot it takes pictures and quits. */
public final class Play {
    private static final String WORLD = "Safehouse";

    private record Step(int delay, Runnable action) {
    }

    private static final Deque<Step> STEPS = new ArrayDeque<>();
    private static boolean opened;
    private static boolean entered;
    private static int idle;
    private static int wait;
    /** The corner of the player's floor. */
    private static BlockPos origin;

    private Play() {
    }

    public static void install() {
        BarelyCoreClient.tick(Play::tick);
        BarelyCoreEvents.commands((dispatcher, context) -> SafehouseDemo.register(dispatcher));
    }

    private static void tick(Minecraft minecraft) {
        boolean shot = "shot".equals(System.getenv("OT_PLAY"));
        if (shot && minecraft.mouseHandler.isMouseGrabbed()) {
            minecraft.mouseHandler.releaseMouse();
        }
        if (!opened) {
            if (minecraft.gui.overlay() != null || minecraft.level != null || minecraft.gui.screen() == null || ++idle < 20) {
                return;
            }
            opened = true;
            idle = 0;
            minecraft.options.pauseOnLostFocus = false;
            if (shot) {
                minecraft.getWindow().setWindowed(1920, 1080);
                minecraft.options.guiScale().set(2);
                minecraft.resizeGui();
            }
            if (minecraft.getLevelSource().levelExists(WORLD)) {
                minecraft.createWorldOpenFlows().openWorld(WORLD, () -> minecraft.setScreenAndShow(new TitleScreen()));
                return;
            }
            // creative, so that building at a station costs nothing
            LevelSettings settings = new LevelSettings(WORLD, GameType.CREATIVE, new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true, WorldDataConfiguration.DEFAULT);
            minecraft.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(0L, false, false),
                registries -> registries.lookupOrThrow(Registries.WORLD_PRESET).getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(), new TitleScreen());
        } else if (!entered) {
            if (minecraft.level != null && minecraft.player != null && ++idle > 40) {
                entered = true;
                onServer(player -> {
                    if (!Safehouse.inside(player) && !Safehouse.enter(player, player.getUUID())) {
                        System.out.println("OT-PLAY no Safehouse here");
                    }
                });
                if (shot) {
                    plan();
                    wait = 100;
                }
            }
        } else if (shot) {
            if (wait > 0) {
                wait--;
            } else if (!STEPS.isEmpty()) {
                Step step = STEPS.poll();
                step.action().run();
                wait = STEPS.isEmpty() ? 0 : STEPS.peek().delay();
            }
        }
    }

    private static void onServer(java.util.function.Consumer<ServerPlayer> action) {
        MinecraftServer server = Minecraft.getInstance().getSingleplayerServer();
        server.execute(() -> action.accept(server.getPlayerList().getPlayers().getFirst()));
    }

    private static void then(int delay, Runnable action) {
        STEPS.add(new Step(delay, action));
    }

    /** Stands the player at x, z of the floor plan, looking yaw (0 south, 90 west, 180 north, -90 east). */
    private static void view(String name, double x, double z, float yaw, float pitch) {
        then(10, () -> onServer(player -> {
            player.getAbilities().flying = true;
            player.onUpdateAbilities();
            player.teleportTo(player.level(), origin.getX() + x, origin.getY() + 1.3, origin.getZ() + z, java.util.Set.of(), yaw, pitch, true);
        }));
        then(50, () -> {
            Minecraft minecraft = Minecraft.getInstance();
            Screenshot.grab(minecraft.gameDirectory, "safehouse_" + name + ".png", minecraft.gameRenderer.mainRenderTarget(), 1, message -> {
            });
            System.out.println("OT-PLAY shot " + name);
        });
    }

    private static void plan() {
        then(1, () -> onServer(player -> {
            int plotX = player.blockPosition().getX() / 256 * 256;
            int plotZ = player.blockPosition().getZ() / 256 * 256;
            origin = new BlockPos(plotX + 8, 8, plotZ + 8);
            player.getInventory().clearContent();
        }));
        then(5, () -> Minecraft.getInstance().gui.hud.toggle());
        then(20, () -> {
        });
        view("1_first_day_living", 3.5, 3.5, 135, 18);
        view("2_first_day_kitchen", 4.5, 3.5, -145, 18);
        then(5, () -> onServer(player -> SafehouseDemo.set(player, 4, 3)));
        view("3_tier3_living", 3.5, 3.5, 135, 18);
        view("4_tier3_kitchen", 4.5, 3.5, -130, 18);
        view("5_tier3_shaft", 10.5, 7.5, 160, 0);
        view("6_tier3_bedroom", 18.5, 7.5, 135, 18);
        view("7_tier3_workshop", 3.5, 11.5, 130, 18);
        view("8_tier3_corridor", 8.5, 10.0, -90, 12);
        view("9_tier3_grow", 14.0, 12.5, 0, 18);
        view("10_tier3_sick", 11.0, 13.0, 90, 18);
        then(5, () -> onServer(player -> SafehouseDemo.set(player, -1, 1)));
        view("11_tier1_living", 3.5, 3.5, 135, 18);
        then(5, () -> Minecraft.getInstance().gui.hud.toggle());
        // a station's screen: the workshop's first tier, which stands in the kitchen
        then(10, () -> onServer(player -> player.teleportTo(player.level(), origin.getX() + 4.5, origin.getY() + 1, origin.getZ() + 1.5, java.util.Set.of(), -90, 25, true)));
        then(20, () -> {
            Minecraft minecraft = Minecraft.getInstance();
            for (BlockPos at : BlockPos.betweenClosed(origin.offset(4, 1, 0), origin.offset(7, 2, 4))) {
                if (BuiltInRegistries.BLOCK.getKey(minecraft.level.getBlockState(at).getBlock()).getPath().startsWith("safehouse_workshop")) {
                    minecraft.gameMode.useItemOn(minecraft.player, InteractionHand.MAIN_HAND, new BlockHitResult(Vec3.atCenterOf(at), Direction.WEST, at.immutable(), false));
                    break;
                }
            }
        });
        then(30, () -> {
            Minecraft minecraft = Minecraft.getInstance();
            Screenshot.grab(minecraft.gameDirectory, "safehouse_12_station_screen.png", minecraft.gameRenderer.mainRenderTarget(), 1, message -> {
            });
        });
        then(40, () -> {
            System.out.println("OT-PLAY done");
            Minecraft.getInstance().stop();
        });
        System.out.println("OT-PLAY planned " + GameType.CREATIVE);
    }
}
