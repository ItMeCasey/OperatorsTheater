package com.itmecasey.ot.map;

import com.itmecasey.ot.raid.Markers;
import com.itmecasey.ot.ModInfo;
import com.itmecasey.ot.faction.Faction;
import com.itmecasey.ot.faction.Factions;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.RequiredArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;
import java.io.IOException;
import java.util.Arrays;
import java.util.Map;
import java.util.OptionalInt;
import java.util.Set;
import java.util.UUID;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.DimensionArgument;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.UuidArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.levelgen.Heightmap;
import org.jspecify.annotations.Nullable;

/** {@code /ot map} and {@code /ot raid}, for people who build maps. */
public final class MapCommands {
    private static final SimpleCommandExceptionType NOT_A_MAP = error("not_a_map");
    private static final SimpleCommandExceptionType NO_FILE = error("no_file");
    private static final SimpleCommandExceptionType HAS_FILE = error("has_file");
    private static final SimpleCommandExceptionType BUSY = error("busy");
    private static final SimpleCommandExceptionType NO_RAID = error("no_raid");
    private static final SimpleCommandExceptionType NOT_A_FACTION = error("not_a_faction");
    private static final SimpleCommandExceptionType NOT_SAVED = error("not_saved");

    private MapCommands() {
    }

    private static SimpleCommandExceptionType error(String name) {
        return new SimpleCommandExceptionType(text(name));
    }

    private static Component text(String name, Object... with) {
        return Component.translatable("commands." + ModInfo.ID + "." + name, with);
    }

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal(ModInfo.ID).requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
            .then(Commands.literal("map")
                .then(Commands.literal("new").then(map()
                    .then(Commands.argument("width", IntegerArgumentType.integer(1, Plots.LARGEST_MAP))
                        .then(Commands.argument("length", IntegerArgumentType.integer(1, Plots.LARGEST_MAP)).executes(MapCommands::create)))))
                .then(Commands.literal("go").then(map().executes(MapCommands::go)))
                .then(Commands.literal("save").then(map().executes(MapCommands::save)))
                .then(Commands.literal("reset").then(map().executes(MapCommands::reset)))
                .then(Commands.literal("unmark").then(map().executes(MapCommands::unmark))))
            .then(Commands.literal("raid")
                .then(Commands.literal("open").then(map().executes(MapCommands::open)))
                .then(Commands.literal("close").then(map().then(Commands.argument("raid", UuidArgument.uuid()).executes(MapCommands::close))))
                .then(Commands.literal("list").then(map().executes(MapCommands::list))))
            .then(Commands.literal("faction").then(Commands.argument("player", EntityArgument.player())
                .then(Commands.literal("none").executes(context -> faction(context, null)))
                .then(Commands.argument("faction", StringArgumentType.word()).suggests((context, builder) -> SharedSuggestionProvider.suggest(Arrays.stream(Faction.values()).map(Faction::id), builder))
                    .executes(context -> {
                        Faction faction = Faction.of(StringArgumentType.getString(context, "faction"));
                        if (faction == null) {
                            throw NOT_A_FACTION.create();
                        }
                        return faction(context, faction);
                    })))));
    }

    private static int faction(CommandContext<CommandSourceStack> context, @Nullable Faction faction) throws CommandSyntaxException {
        ServerPlayer player = EntityArgument.getPlayer(context, "player");
        Factions.get(context.getSource().getServer()).set(player.getUUID(), faction);
        context.getSource().sendSuccess(() -> text("faction", player.getDisplayName(), Component.translatable("faction.ot." + (faction == null ? "none" : faction.id()))), true);
        return 1;
    }

    private static RequiredArgumentBuilder<CommandSourceStack, Identifier> map() {
        return Commands.argument("map", DimensionArgument.dimension());
    }

    private static ServerLevel level(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = DimensionArgument.getDimension(context, "map");
        if (MapGenerator.mapOf(level) == null) {
            throw NOT_A_MAP.create();
        }
        return level;
    }

    private static MapFile file(ServerLevel level) throws CommandSyntaxException {
        return MapStore.of(level.getServer()).get(MapGenerator.mapOf(level)).orElseThrow(NO_FILE::create);
    }

    private static int create(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        MapStore store = MapStore.of(level.getServer());
        Identifier map = MapGenerator.mapOf(level);
        if (store.get(map).isPresent()) {
            throw HAS_FILE.create();
        }
        try {
            store.save(map, new MapFile(IntegerArgumentType.getInteger(context, "width"), IntegerArgumentType.getInteger(context, "length"), Map.of()));
        } catch (IOException e) {
            throw NOT_SAVED.create();
        }
        context.getSource().sendSuccess(() -> text("created", map.toString()), true);
        return 1;
    }

    private static int go(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        ServerLevel level = level(context);
        if (RaidPlots.of(level).book().isDirty(PlotBook.WORKSHOP)) {
            throw BUSY.create();
        }
        send(player, level, PlotBook.WORKSHOP, file(level));
        return 1;
    }

    private static int save(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        file(level);
        CommandSourceStack source = context.getSource();
        String map = MapGenerator.mapOf(level).toString();
        if (!MapSaver.start(level, problem -> {
            if (problem == null) {
                source.sendSuccess(() -> text("saved", map), true);
            } else {
                source.sendFailure(text("save_failed", map, String.valueOf(problem.getMessage())));
            }
        })) {
            throw BUSY.create();
        }
        source.sendSuccess(() -> text("saving", map), false);
        return 1;
    }

    private static int reset(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        if (MapSaver.saving(level)) {
            throw BUSY.create();
        }
        RaidPlots.of(level).resetWorkshop(level);
        context.getSource().sendSuccess(() -> text("reset", MapGenerator.mapOf(level).toString()), true);
        return 1;
    }

    private static int unmark(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        Identifier map = MapGenerator.mapOf(level);
        boolean had = Markers.discard(level.getServer(), map);
        context.getSource().sendSuccess(() -> text(had ? "unmarked" : "not_marked", map.toString()), true);
        return had ? 1 : 0;
    }

    private static int open(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        MapFile file = file(level);
        UUID raid = UUID.randomUUID();
        OptionalInt plot = RaidPlots.of(level).open(level, raid);
        if (plot.isEmpty()) {
            throw NO_FILE.create();
        }
        if (context.getSource().getPlayer() != null) {
            send(context.getSource().getPlayer(), level, plot.getAsInt(), file);
        }
        context.getSource().sendSuccess(() -> text("opened", raid.toString(), plot.getAsInt()), true);
        return 1;
    }

    private static int close(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        UUID raid = UuidArgument.getUuid(context, "raid");
        if (!RaidPlots.of(level).close(level, raid)) {
            throw NO_RAID.create();
        }
        context.getSource().sendSuccess(() -> text("closed", raid.toString()), true);
        return 1;
    }

    private static int list(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        Map<Integer, UUID> open = RaidPlots.of(level(context)).book().open();
        if (open.isEmpty()) {
            context.getSource().sendSuccess(() -> text("none_open"), false);
        }
        open.forEach((plot, raid) -> context.getSource().sendSuccess(() -> text("open", raid.toString(), plot), false));
        return open.size();
    }

    /** To the middle of a copy, on top of whatever is there. */
    private static void send(ServerPlayer player, ServerLevel level, int plot, MapFile file) {
        int x = (Plots.mapX(plot) * 2 + file.width()) * 8;
        int z = (Plots.mapZ(plot) * 2 + file.length()) * 8;
        level.getChunk(x >> 4, z >> 4);
        int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z);
        if (y <= level.getMinY()) {
            y = 64;
            player.getAbilities().flying = player.isCreative() || player.isSpectator();
            player.onUpdateAbilities();
        }
        player.teleportTo(level, x + 0.5, y, z + 0.5, Set.of(), player.getYRot(), player.getXRot(), true);
    }
}
