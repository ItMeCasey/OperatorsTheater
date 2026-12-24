package com.itmecasey.ot.neoforge.dev;

import com.itmecasey.barelycore.api.client.BarelyCoreClient;
import com.itmecasey.barelycore.api.network.BarelyCorePayloads;
import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.RaidTerminalBlock;
import com.itmecasey.ot.map.MapFile;
import com.itmecasey.ot.map.MapStore;
import com.itmecasey.ot.map.Plots;
import com.itmecasey.ot.raid.RaidTest;
import com.itmecasey.ot.raid.Raids;
import com.itmecasey.ot.raid.TerminalAction;
import com.itmecasey.ot.raid.TerminalPayload;
import com.itmecasey.ot.raid.TerminalPayload.MapInfo;
import com.itmecasey.ot.raid.TerminalPayload.Person;
import java.io.IOException;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.decoration.Mannequin;
import net.minecraft.world.entity.player.ChatVisiblity;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.level.storage.LevelStorageSource;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;

/** Development-only. Uses the terminal, goes into a raid and comes home, saves frames to run/screenshots and quits. */
public final class Tour {
    private static final String WORLD = "ot_shots";

    private record Step(int delay, Runnable action) {
    }

    private static final Deque<Step> STEPS = new ArrayDeque<>();
    private static boolean loading;
    private static boolean planned;
    private static int idle;
    private static int wait;
    private static int g;

    private Tour() {
    }

    public static void install() {
        BarelyCoreClient.tick(minecraft -> tick(minecraft));
    }

    private static void tick(Minecraft minecraft) {
        if (minecraft.mouseHandler.isMouseGrabbed()) {
            minecraft.mouseHandler.releaseMouse();
        }
        if (!loading) {
            createWorld(minecraft);
        } else if (!planned) {
            if (minecraft.level != null && minecraft.player != null && minecraft.gui.screen() == null && ++idle > 60) {
                planned = true;
                g = minecraft.level.getHeight(Heightmap.Types.MOTION_BLOCKING, 0, 0);
                plan();
                wait = 5;
            }
        } else if (wait > 0) {
            wait--;
        } else {
            Step step = STEPS.poll();
            if (step != null) {
                step.action().run();
                wait = STEPS.isEmpty() ? 0 : STEPS.peek().delay();
            }
        }
    }

    private static void createWorld(Minecraft minecraft) {
        if (minecraft.gui.overlay() != null || minecraft.level != null || minecraft.gui.screen() == null || ++idle < 20) {
            return;
        }
        minecraft.options.pauseOnLostFocus = false;
        minecraft.options.chatVisibility().set(ChatVisiblity.HIDDEN);
        LevelStorageSource source = minecraft.getLevelSource();
        if (source.levelExists(WORLD)) {
            try (LevelStorageSource.LevelStorageAccess access = source.createAccess(WORLD)) {
                access.deleteLevel();
            } catch (IOException e) {
                System.out.println("OT-TOUR could not delete the old world: " + e);
            }
        }
        LevelSettings settings = new LevelSettings(WORLD, GameType.SURVIVAL,
                new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true, WorldDataConfiguration.DEFAULT);
        loading = true;
        idle = 0;
        minecraft.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(0L, false, false),
                registries -> registries.lookupOrThrow(Registries.WORLD_PRESET).getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                new TitleScreen());
    }

    private static void then(int delay, Runnable action) {
        STEPS.add(new Step(delay, action));
    }

    private static void shot(int delay, String name) {
        then(delay, () -> {
            Minecraft minecraft = Minecraft.getInstance();
            Screenshot.grab(minecraft.gameDirectory, "ot_" + name + ".png", minecraft.gameRenderer.mainRenderTarget(), 1, message -> {
            });
            System.out.println("OT-TOUR shot " + name + " gui scale " + minecraft.getWindow().getGuiScale() + " window " + minecraft.getWindow().getWidth() + "x"
                    + minecraft.getWindow().getHeight());
        });
    }

    private static void onServer(Consumer<ServerPlayer> action) {
        MinecraftServer server = Minecraft.getInstance().getSingleplayerServer();
        server.execute(() -> action.accept(server.getPlayerList().getPlayers().get(0)));
    }

    private static void command(String text) {
        onServer(player -> {
            MinecraftServer server = player.level().getServer();
            server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput().withEntity(player), text);
        });
    }

    private static void scale(int scale) {
        Minecraft minecraft = Minecraft.getInstance();
        minecraft.options.guiScale().set(scale);
        minecraft.resizeGui();
    }

    private static void where(String name) {
        onServer(player -> System.out.println("OT-TOUR " + name + ": " + player.level().dimension().identifier() + " " + player.gameMode() + " " + player.blockPosition().toShortString()
            + " sticks " + player.getInventory().countItem(net.minecraft.world.item.Items.STICK)));
    }

    private static void send(TerminalAction.Kind kind, String map) {
        BarelyCorePayloads.sendToServer(new TerminalAction(kind, map, new UUID(0, 0)));
    }

    private static void useTerminal() {
        Minecraft minecraft = Minecraft.getInstance();
        BlockPos at = new BlockPos(0, g, 3);
        minecraft.gameMode.useItemOn(minecraft.player, InteractionHand.MAIN_HAND, new BlockHitResult(Vec3.atCenterOf(at), Direction.NORTH, at, false));
    }

    private static void plan() {
        int x = Plots.mapX(0) * 16;
        int z = Plots.mapZ(0) * 16;
        then(1, () -> {
            scale(3);
            command("time set noon");
            command("recipe give @s *");
            onServer(player -> {
                try {
                    MapStore.of(player.level().getServer()).save(Ids.id("gray"), new MapFile(3, 3, Map.of()));
                } catch (IOException e) {
                    throw new IllegalStateException(e);
                }
                Direction[] facing = {Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST};
                for (int i = 0; i < 4; i++) {
                    player.level().setBlockAndUpdate(new BlockPos(-3 * i, g, 3), OtContent.TERMINAL.defaultBlockState().setValue(RaidTerminalBlock.FACING, facing[i]));
                }
            });
            command("fill -14 " + (g - 1) + " -4 6 " + (g - 1) + " 10 minecraft:smooth_stone");
            command("give @s ot:raid_terminal");
        });
        String[][] looks = {{"front", "0.5", "0", "1.3", "0", "30"}, {"above", "1.9", "0.9", "1.5", "40", "42"}, {"side", "-2.5", "0", "1.2", "0", "30"}, {"back", "-5.5", "0", "1.3", "0", "30"}, {"row", "-4", "0.5", "-1", "0", "22"}};
        for (String[] look : looks) {
            then(5, () -> {
                command("gamemode creative");
                onServer(player -> {
                    player.getAbilities().flying = true;
                    player.onUpdateAbilities();
                    player.teleportTo(Double.parseDouble(look[1]), g + Double.parseDouble(look[2]), Double.parseDouble(look[3]));
                });
                command("tp @s " + look[1] + " " + (g + Double.parseDouble(look[2])) + " " + look[3] + " " + look[4] + " " + look[5]);
            });
            shot(30, "block_" + look[0]);
        }
        then(5, () -> Minecraft.getInstance().setScreenAndShow(new InventoryScreen(Minecraft.getInstance().player)));
        shot(20, "icon");
        // the map: a floor and a wall in its workshop, saved the way a map maker does
        then(5, () -> {
            Minecraft.getInstance().setScreenAndShow(null);
            command("ot map go ot:gray");
        });
        then(60, () -> {
            command("execute in ot:gray run fill " + x + " 0 " + z + " " + (x + 47) + " 0 " + (z + 47) + " minecraft:gray_concrete");
            command("execute in ot:gray run fill " + x + " 1 " + (z + 25) + " " + (x + 20) + " 4 " + (z + 25) + " minecraft:bricks");
        });
        then(20, () -> command("ot map save ot:gray"));
        then(60, () -> {
            command("execute in minecraft:overworld run tp @s 0.5 " + g + " 0.5 0 20");
            command("clear @s");
            command("give @s minecraft:stick 3");
            command("gamemode survival");
        });
        then(60, Tour::useTerminal);
        then(20, () -> send(TerminalAction.Kind.PICK, "ot:gray"));
        for (int s : new int[] {2, 3, 4}) {
            then(5, () -> scale(s));
            shot(15, "terminal_" + s);
        }
        then(5, () -> {
            scale(3);
            UUID me = Minecraft.getInstance().player.getUUID();
            Raids.onTerminal.accept(new TerminalPayload(false, List.of(new MapInfo("ot:factory", 30, 5, 4, true, 2, 1), new MapInfo("ot:gray", 30, 2, 2, true, 0, 0)), "ot:factory",
                List.of(new Person(me, "Casey", true, false), new Person(UUID.randomUUID(), "Ann", false, false), new Person(UUID.randomUUID(), "ALongPlayerName1", true, false)),
                List.of(new Person(UUID.randomUUID(), "Cal", true, false), new Person(UUID.randomUUID(), "Dee", false, true), new Person(UUID.randomUUID(), "SixteenLettersXY", false, false)), 12));
        });
        shot(2, "terminal_squad");
        then(5, () -> {
            where("before");
            send(TerminalAction.Kind.READY, "");
        });
        shot(90, "deployed");
        then(5, () -> where("deployed"));
        then(5, () -> onServer(player -> {
            // the start of the raid is the last place the player was put, so its corner can be worked out
            player.teleportTo(cornerX(player) + 30.5, 1, cornerZ(player) + 30.5);
            RaidTest.body(player);
        }));
        then(5, () -> command("execute as @s at @s run tp @s ~ ~ ~ 180 35"));
        shot(40, "body");
        then(5, () -> {
            Minecraft minecraft = Minecraft.getInstance();
            Mannequin body = minecraft.level.getEntitiesOfClass(Mannequin.class, minecraft.player.getBoundingBox().inflate(5)).getFirst();
            minecraft.gameMode.interact(minecraft.player, body, new EntityHitResult(body), InteractionHand.MAIN_HAND);
        });
        shot(20, "body_open");
        then(5, () -> {
            Minecraft.getInstance().player.closeContainer();
            onServer(player -> player.teleportTo(cornerX(player) + 42.5, 1, cornerZ(player) + 2.5));
        });
        then(20, () -> {
            Minecraft minecraft = Minecraft.getInstance();
            minecraft.gameMode.useItem(minecraft.player, InteractionHand.MAIN_HAND);
        });
        shot(18, "leaving");
        then(80, () -> where("home"));
        shot(5, "home");
        then(20, () -> {
            System.out.println("OT-TOUR done");
            Minecraft.getInstance().stop();
        });
    }

    private static int cornerX(ServerPlayer player) {
        return Plots.mapX(Plots.at(player.getBlockX() >> 4, player.getBlockZ() >> 4)) * 16;
    }

    private static int cornerZ(ServerPlayer player) {
        return Plots.mapZ(Plots.at(player.getBlockX() >> 4, player.getBlockZ() >> 4)) * 16;
    }
}
