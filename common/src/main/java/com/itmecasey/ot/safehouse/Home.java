package com.itmecasey.ot.safehouse;

import java.util.function.DoubleSupplier;
import java.util.function.IntSupplier;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/**
 * One player's Safehouse, without the game: what is built, what is being built or made, and what it runs on. Times are wall clock milliseconds, so work goes
 * on while its owner is away.
 */
public final class Home {
    public static final String GENERATOR = "generator";
    public static final String HEATING = "heating";
    public static final String STORAGE = "storage";
    public static final String WATER = "water";
    private static final long MINUTE = 60_000;
    private static final long HOUR = 60 * MINUTE;

    /** What a station is making; {@code done} is when it is ready to be taken. */
    public record Work(String job, long done) {
    }

    /** When the gym was last used, completed gym sessions, and the range experience given since {@code rangeFrom}. */
    public record Training(long gym, long rangeFrom, double range, int gymSessions) {
        public static final Training NONE = new Training(0, 0, 0, 0);

        public Training(long gym, long rangeFrom, double range) {
            this(gym, rangeFrom, range, 0);
        }
    }

    /** A day of training: a little short of a real one, so that the same hour of the next evening counts. */
    public static final long TRAINING_DAY = 20 * 60 * 60_000L;

    private static volatile DoubleSupplier buildFactor = () -> 1;
    private static volatile DoubleSupplier craftFactor = () -> 1;
    private static volatile DoubleSupplier tripFactor = () -> 1;
    private static volatile DoubleSupplier fuelFactor = () -> 1;
    private static volatile IntSupplier trainingHours = () -> 20;

    /** The server's say on how long things take: factors on the data's times, and the hours between two days of training. */
    public static void times(DoubleSupplier build, DoubleSupplier craft, DoubleSupplier trip, DoubleSupplier fuel, IntSupplier training) {
        buildFactor = build;
        craftFactor = craft;
        tripFactor = trip;
        fuelFactor = fuel;
        trainingHours = training;
    }

    private static long trainingDay() {
        return trainingHours.getAsInt() * 60 * 60_000L;
    }

    public enum Answer {
        OK, NO_ROOM, NEEDS, BUSY, DONE, TIERS, TIER_TOO_LOW, FULL
    }

    private final Map<String, Integer> tiers = new LinkedHashMap<>();
    private final Map<String, Long> building = new LinkedHashMap<>();
    private final Map<String, Work> work = new LinkedHashMap<>();
    private final Set<String> hidden = new HashSet<>();
    private int flats = 1;
    private long flatDone;
    private long fuel;
    private long coal;
    private double water;
    private long last;

    private Training training = Training.NONE;

    public Home(long now) {
        tiers.put(STORAGE, 1);
        last = now;
    }

    /** As it was saved. */
    public Home(Map<String, Integer> tiers, Map<String, Long> building, Map<String, Work> work, int flats, long flatDone, long fuel, long coal, double water, long last) {
        this.tiers.putAll(tiers);
        this.building.putAll(building);
        this.work.putAll(work);
        this.flats = flats;
        this.flatDone = flatDone;
        this.fuel = fuel;
        this.coal = coal;
        this.water = water;
        this.last = last;
    }

    public Map<String, Integer> tiers() {
        return tiers;
    }

    public Map<String, Long> building() {
        return building;
    }

    public Map<String, Work> work() {
        return work;
    }

    public int flats() {
        return flats;
    }

    public long flatDone() {
        return flatDone;
    }

    public long fuel() {
        return fuel;
    }

    public long coal() {
        return coal;
    }

    public double water() {
        return water;
    }

    public long last() {
        return last;
    }

    // ---- training ----

    public Training training() {
        return training;
    }

    public void training(Training saved) {
        training = saved;
    }

    /** How long until the gym can be used again; 0 when it can. */
    public long gymRest(long now) {
        return Math.max(0, training.gym() + trainingDay() - now);
    }

    public void workedOut(long now) {
        training = new Training(now, training.rangeFrom(), training.range(), training.gymSessions() + 1);
    }

    public int gymSessions() {
        return training.gymSessions();
    }

    public double rangeToday(long now) {
        return now - training.rangeFrom() < trainingDay() ? training.range() : 0;
    }

    /** Takes experience out of the day's allowance on the range: as much of {@code xp} as is left of {@code daily}. */
    public double shoot(long now, double xp, double daily) {
        double had = rangeToday(now);
        double given = Math.clamp(daily - had, 0, xp);
        if (given > 0) {
            training = new Training(training.gym(), had == 0 ? now : training.rangeFrom(), had + given, training.gymSessions());
        }
        return given;
    }

    /** Stations that need another mod and are not shown. A need for one counts as met. */
    public void hide(Set<String> stations) {
        hidden.clear();
        hidden.addAll(stations);
    }

    public boolean hidden(String station) {
        return hidden.contains(station);
    }

    public int tier(String station) {
        return tiers.getOrDefault(station, 0);
    }

    public int built() {
        return tiers.entrySet().stream().filter(e -> !hidden(e.getKey())).mapToInt(Map.Entry::getValue).sum();
    }

    public boolean open(Catalog catalog, String room) {
        return catalog.flats().stream().limit(flats).anyMatch(flat -> flat.rooms().contains(room));
    }

    // ---- power ----

    public int capacity(Catalog catalog) {
        int tier = tier(GENERATOR);
        if (tier == 0 || fuel <= 0) {
            return 0;
        }
        int more = tier(HEATING) >= 3 && coal > 0 ? 2 : 0;
        return (int) catalog.stations().get(GENERATOR).tier(tier).effect("capacity", 0) + more;
    }

    public int draw(Catalog catalog) {
        return catalog.stations().values().stream().filter(s -> tier(s.id()) > 0 && !hidden(s.id())).mapToInt(s -> s.tier(tier(s.id())).power()).sum();
    }

    public boolean powered(Catalog catalog) {
        return draw(catalog) <= capacity(catalog);
    }

    /** The tier a station works as: without power, one that needs it works as its first. */
    public int works(Catalog catalog, String station) {
        int tier = tier(station);
        if (tier > 1 && catalog.stations().get(station).tier(tier).power() > 0 && !powered(catalog)) {
            return 1;
        }
        return tier;
    }

    /** A number of the tier a station works as. */
    public double effect(Catalog catalog, String station, String name, double otherwise) {
        int tier = works(catalog, station);
        return tier == 0 ? otherwise : catalog.stations().get(station).tier(tier).effect(name, otherwise);
    }

    // ---- time ----

    /** Brings everything up to now. True when a station or a flat was finished. */
    public boolean tick(Catalog catalog, long now) {
        long passed = Math.max(0, now - last);
        last = now;
        boolean powered = powered(catalog);
        // work that needs a tier the station cannot work as waits
        work.replaceAll((station, made) -> {
            Catalog.Job job = catalog.stations().containsKey(station) ? catalog.stations().get(station).job(made.job()) : null;
            return job != null && !powered && job.tier() > 1 && made.done() > now - passed ? new Work(made.job(), made.done() + passed) : made;
        });
        if (draw(catalog) > 0 && fuel > 0) {
            fuel = Math.max(0, fuel - passed);
        }
        coal = Math.max(0, coal - passed);
        int waterTier = works(catalog, WATER);
        if (waterTier > 0) {
            Catalog.Tier tier = catalog.stations().get(WATER).tier(waterTier);
            water = Math.max(water, Math.min(tier.effect("holds", 0), water + tier.effect("bottles_per_hour", 0) * passed / HOUR));
        }
        boolean changed = false;
        for (var each = building.entrySet().iterator(); each.hasNext(); ) {
            var entry = each.next();
            if (entry.getValue() <= now) {
                tiers.merge(entry.getKey(), 1, Integer::sum);
                each.remove();
                changed = true;
            }
        }
        if (flatDone > 0 && flatDone <= now) {
            flats++;
            flatDone = 0;
            changed = true;
        }
        return changed;
    }

    // ---- building ----

    public Answer canBuild(Catalog catalog, String station) {
        Catalog.Station s = catalog.stations().get(station);
        if (s == null || hidden(station) || tier(station) >= s.tiers().size()) {
            return Answer.DONE;
        }
        if (building.containsKey(station)) {
            return Answer.BUSY;
        }
        Catalog.Tier next = s.tier(tier(station) + 1);
        if (!open(catalog, next.room())) {
            return Answer.NO_ROOM;
        }
        boolean met = next.needs().entrySet().stream().allMatch(need -> hidden(need.getKey()) || tier(need.getKey()) >= need.getValue());
        return met ? Answer.OK : Answer.NEEDS;
    }

    /** The parts must have been paid. Radio {@code work_speed} speeds up station construction. */
    public void build(Catalog catalog, String station, long now) {
        double speed = StationBonuses.radioWorkSpeed(effect(catalog, "radio", "work_speed", 1));
        long duration = Math.max(1, Math.round(catalog.stations().get(station).tier(tier(station) + 1).minutes() * MINUTE * buildFactor.getAsDouble() / speed));
        building.put(station, now + duration);
        tick(catalog, now);
    }

    /** Tiers needed to open the next flat; they shrink with the stations that are not shown. */
    public int tiersNeeded(Catalog catalog) {
        if (flats >= catalog.flats().size()) {
            return 0;
        }
        long shown = catalog.stations().keySet().stream().filter(s -> !hidden(s)).count();
        return (int) Math.round((double) catalog.flats().get(flats).tiers() * shown / Math.max(1, catalog.stations().size()));
    }

    public Answer canOpen(Catalog catalog) {
        if (flats >= catalog.flats().size()) {
            return Answer.DONE;
        }
        if (flatDone > 0) {
            return Answer.BUSY;
        }
        return built() >= tiersNeeded(catalog) ? Answer.OK : Answer.TIERS;
    }

    public void openNext(Catalog catalog, long now) {
        double speed = StationBonuses.radioWorkSpeed(effect(catalog, "radio", "work_speed", 1));
        flatDone = now + Math.max(1, Math.round(catalog.flats().get(flats).minutes() * MINUTE * buildFactor.getAsDouble() / speed));
        tick(catalog, now);
    }

    // ---- jobs ----

    public Answer canStart(Catalog catalog, String station, Catalog.Job job) {
        if (job == null || hidden(station)) {
            return Answer.DONE;
        }
        if (work.containsKey(station)) {
            return Answer.BUSY;
        }
        return works(catalog, station) >= job.tier() ? Answer.OK : Answer.TIER_TOO_LOW;
    }

    /** How long a job takes here: the Radio Corner speeds up all work, a better Ammo Bench its own. */
    public long duration(Catalog catalog, String station, Catalog.Job job) {
        double speed = StationBonuses.radioWorkSpeed(effect(catalog, "radio", "work_speed", 1)) * (station.equals("ammo") ? new double[] {1, 1, 1.2, 1.5}[works(catalog, station)] : 1)
            * (station.equals("grow") ? effect(catalog, "grow", "growth", 1) : 1);
        return Math.round(job.minutes() * MINUTE * craftFactor.getAsDouble() / speed);
    }

    /** The parts must have been paid, water with {@link #drink}. */
    public void start(Catalog catalog, String station, Catalog.Job job, long now) {
        start(catalog, station, job, now, 0);
    }

    /** As above, by someone whose skill takes a share off the time. */
    public void start(Catalog catalog, String station, Catalog.Job job, long now, double faster) {
        work.put(station, new Work(job.id(), now + quickened(duration(catalog, station, job), faster)));
        tick(catalog, now);
    }

    /** A time with a share such as 0.2 taken off it. */
    public static long quickened(long millis, double faster) {
        return Math.round(millis * (1 - Math.clamp(faster, 0, .9)));
    }

    /** The finished work of a station, which is then free; null when there is none. */
    public Catalog.Job take(Catalog catalog, String station, long now) {
        Work made = work.get(station);
        if (made == null || made.done() > now) {
            return null;
        }
        work.remove(station);
        return catalog.stations().get(station).job(made.job());
    }

    // ---- scouts ----

    public static final String SCOUTS = "scouts";
    public static final String TRIP = "trip";

    /** What a trip of the tier they work as is paid with. */
    public Map<String, Integer> tripCost(Catalog catalog) {
        return switch (works(catalog, SCOUTS)) {
            case 1 -> Map.of("ot:vegetables", 2, "water", 1);
            case 2 -> Map.of("ot:fuel_can", 1);
            case 3 -> Map.of("ot:fuel_can", 2);
            default -> Map.of();
        };
    }

    public long tripTime(Catalog catalog) {
        return Math.round(effect(catalog, SCOUTS, "trip_minutes", 60) * MINUTE * tripFactor.getAsDouble());
    }

    /** The trip must have been paid. */
    public void send(Catalog catalog, long now) {
        work.put(SCOUTS, new Work(TRIP, now + tripTime(catalog)));
        tick(catalog, now);
    }

    /** True once, when they are back. */
    public boolean back(long now) {
        Work trip = work.get(SCOUTS);
        if (trip == null || trip.done() > now) {
            return false;
        }
        work.remove(SCOUTS);
        return true;
    }

    public boolean drink(int bottles) {
        if (water < bottles) {
            return false;
        }
        water -= bottles;
        return true;
    }

    // ---- fuel ----

    /** One Fuel Can for the Generator. */
    public Answer addFuel(Catalog catalog) {
        int tier = tier(GENERATOR);
        if (tier == 0) {
            return Answer.TIER_TOO_LOW;
        }
        Catalog.Tier t = catalog.stations().get(GENERATOR).tier(tier);
        long can = (long) (t.effect("hours_per_can", 4) * HOUR * fuelFactor.getAsDouble());
        if (fuel > ((long) t.effect("cans", 1) - 1) * can) {
            return Answer.FULL;
        }
        fuel += can;
        return Answer.OK;
    }

    /** One Sack of Coal for the Heating, which holds two. */
    public Answer addCoal(Catalog catalog) {
        int tier = tier(HEATING);
        if (tier == 0) {
            return Answer.TIER_TOO_LOW;
        }
        long sack = (long) catalog.stations().get(HEATING).tier(tier).effect("hours_per_sack", 6) * HOUR;
        sack = (long) (sack * fuelFactor.getAsDouble());
        if (coal > sack) {
            return Answer.FULL;
        }
        coal += sack;
        return Answer.OK;
    }

    /** How much faster one rests and heals. */
    public double comfort(Catalog catalog) {
        return coal > 0 ? effect(catalog, HEATING, "comfort", 1) : 1;
    }

    public Map<String, Integer> copyOfTiers() {
        return new HashMap<>(tiers);
    }
}
