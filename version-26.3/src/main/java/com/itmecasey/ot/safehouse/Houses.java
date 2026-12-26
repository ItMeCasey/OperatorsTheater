package com.itmecasey.ot.safehouse;

import com.itmecasey.ot.Ids;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

/** Every player's Safehouse, kept with the world and never erased. */
final class Houses extends SavedData {
    /** Where its owner or a visitor came from. */
    record Back(ResourceKey<Level> level, Vec3 pos, float yaw, float pitch, GameType mode) {
        static final Codec<Back> CODEC = RecordCodecBuilder.create(i -> i.group(ResourceKey.codec(Registries.DIMENSION).fieldOf("level").forGetter(Back::level),
            Vec3.CODEC.fieldOf("pos").forGetter(Back::pos), Codec.FLOAT.fieldOf("yaw").forGetter(Back::yaw), Codec.FLOAT.fieldOf("pitch").forGetter(Back::pitch),
            GameType.CODEC.fieldOf("mode").forGetter(Back::mode)).apply(i, Back::new));
    }

    static final class House {
        final UUID owner;
        final int plot;
        final Home home;
        /** The stored things by their place in the whole storage. */
        final Map<Integer, net.minecraft.world.item.ItemStack> items = new HashMap<>();
        final Set<UUID> invited = new HashSet<>();
        boolean starterGiven;

        House(UUID owner, int plot, Home home) {
            this.owner = owner;
            this.plot = plot;
            this.home = home;
        }
    }

    private static final Codec<Home.Work> WORK = RecordCodecBuilder.create(i -> i.group(Codec.STRING.fieldOf("job").forGetter(Home.Work::job), Codec.LONG.fieldOf("done").forGetter(Home.Work::done))
        .apply(i, Home.Work::new));
    private static final Codec<Home.Training> TRAINING = RecordCodecBuilder.create(i -> i.group(Codec.LONG.fieldOf("gym").forGetter(Home.Training::gym),
        Codec.LONG.fieldOf("range_from").forGetter(Home.Training::rangeFrom), Codec.DOUBLE.fieldOf("range").forGetter(Home.Training::range),
        Codec.INT.optionalFieldOf("gym_sessions", 0).forGetter(Home.Training::gymSessions)).apply(i, Home.Training::new));
    private static final Codec<Home> HOME = RecordCodecBuilder.create(i -> i.group(
        Codec.unboundedMap(Codec.STRING, Codec.INT).fieldOf("tiers").forGetter(Home::tiers),
        Codec.unboundedMap(Codec.STRING, Codec.LONG).fieldOf("building").forGetter(Home::building),
        Codec.unboundedMap(Codec.STRING, WORK).fieldOf("work").forGetter(Home::work),
        Codec.INT.fieldOf("flats").forGetter(Home::flats),
        Codec.LONG.fieldOf("flat_done").forGetter(Home::flatDone),
        Codec.LONG.fieldOf("fuel").forGetter(Home::fuel),
        Codec.LONG.fieldOf("coal").forGetter(Home::coal),
        Codec.DOUBLE.fieldOf("water").forGetter(Home::water),
        Codec.LONG.fieldOf("last").forGetter(Home::last),
        TRAINING.optionalFieldOf("training", Home.Training.NONE).forGetter(Home::training)
    ).apply(i, (tiers, building, work, flats, flatDone, fuel, coal, water, last, training) -> {
        Home home = new Home(tiers, building, work, flats, flatDone, fuel, coal, water, last);
        home.training(training);
        return home;
    }));
    private static final Codec<House> HOUSE = RecordCodecBuilder.create(i -> i.group(
        UUIDUtil.CODEC.fieldOf("owner").forGetter((House h) -> h.owner),
        Codec.INT.fieldOf("plot").forGetter((House h) -> h.plot),
        HOME.fieldOf("home").forGetter((House h) -> h.home),
        ItemStackWithSlot.CODEC.listOf().fieldOf("items").forGetter((House h) -> h.items.entrySet().stream().filter(e -> !e.getValue().isEmpty())
            .map(e -> new ItemStackWithSlot(e.getKey(), e.getValue())).toList()),
        UUIDUtil.CODEC.listOf().fieldOf("invited").forGetter((House h) -> List.copyOf(h.invited)),
        Codec.BOOL.optionalFieldOf("starter_given", false).forGetter((House h) -> h.starterGiven)
    ).apply(i, (owner, plot, home, items, invited, starterGiven) -> {
        House house = new House(owner, plot, home);
        items.forEach(item -> house.items.put(item.slot(), item.stack()));
        house.invited.addAll(invited);
        house.starterGiven = starterGiven;
        return house;
    }));
    private record Visit(UUID player, Back back) {
        static final Codec<Visit> CODEC = RecordCodecBuilder.create(i -> i.group(UUIDUtil.CODEC.fieldOf("player").forGetter(Visit::player), Back.CODEC.fieldOf("back").forGetter(Visit::back))
            .apply(i, Visit::new));
    }

    private static final Codec<Houses> CODEC = RecordCodecBuilder.create(i -> i.group(
        HOUSE.listOf().fieldOf("houses").forGetter((Houses h) -> new ArrayList<>(h.houses.values())),
        Visit.CODEC.listOf().fieldOf("visits").forGetter((Houses h) -> h.backs.entrySet().stream().map(e -> new Visit(e.getKey(), e.getValue())).toList())
    ).apply(i, (houses, visits) -> {
        Houses all = new Houses();
        houses.forEach(house -> all.houses.put(house.owner, house));
        visits.forEach(visit -> all.backs.put(visit.player, visit.back));
        return all;
    }));
    private static final SavedDataType<Houses> TYPE = new SavedDataType<>(Ids.id("safehouses"), Houses::new, CODEC);

    private final Map<UUID, House> houses = new HashMap<>();
    /** Where to send those back who are in a Safehouse. */
    final Map<UUID, Back> backs = new HashMap<>();

    private Houses() {
    }

    static Houses of(MinecraftServer server) {
        return server.getDataStorage().computeIfAbsent(TYPE);
    }

    @Nullable House get(UUID owner) {
        return houses.get(owner);
    }

    House getOrMake(UUID owner) {
        return houses.computeIfAbsent(owner, id -> {
            setDirty();
            return new House(id, houses.size(), new Home(System.currentTimeMillis()));
        });
    }

    @Nullable House atPlot(int plot) {
        return houses.values().stream().filter(house -> house.plot == plot).findFirst().orElse(null);
    }
}
