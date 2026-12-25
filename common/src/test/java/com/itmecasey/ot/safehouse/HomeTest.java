package com.itmecasey.ot.safehouse;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.itmecasey.ot.safehouse.Home.Answer;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;

/** The rules, run on the data the mod ships. */
class HomeTest {
    private static final long MINUTE = 60_000;
    private final Catalog catalog = load();

    private static JsonObject read(Path file) {
        try {
            return JsonParser.parseString(Files.readString(file)).getAsJsonObject();
        } catch (IOException e) {
            throw new AssertionError(e);
        }
    }

    private static Catalog load() {
        Path data = Stream.of("../version-26.3", "version-26.3").map(Path::of).filter(Files::isDirectory).findFirst().orElseThrow().resolve("src/main/resources/data/ot");
        Map<String, Catalog.Station> stations = new LinkedHashMap<>();
        List<Catalog.Flat> flats = new ArrayList<>();
        try (Stream<Path> files = Files.list(data.resolve("safehouse_station"))) {
            files.sorted().forEach(file -> {
                String id = file.getFileName().toString().replace(".json", "");
                stations.put(id, Catalog.station(id, read(file)));
            });
        } catch (IOException e) {
            throw new AssertionError(e);
        }
        for (int i = 1; i <= 4; i++) {
            flats.add(Catalog.flat(read(data.resolve("safehouse_flat/flat_" + i + ".json"))));
        }
        return Catalog.of(stations, flats);
    }

    /** Builds everything that can be built, one wave after another. */
    private void buildAll(Set<String> hidden) {
        Home home = new Home(0);
        home.hide(hidden);
        long now = 0;
        for (boolean more = true; more; ) {
            more = false;
            if (home.canOpen(catalog) == Answer.OK) {
                home.openNext(catalog, now);
                more = true;
            }
            for (String station : catalog.stations().keySet()) {
                if (home.canBuild(catalog, station) == Answer.OK) {
                    home.build(catalog, station, now);
                    more = true;
                }
            }
            now += 24 * 60 * MINUTE;
            home.tick(catalog, now);
        }
        catalog.stations().keySet().forEach(station -> assertEquals(hidden.contains(station) ? 0 : 3, home.tier(station), station));
        assertEquals(4, home.flats());
    }

    @Test
    void everythingCanBeBuilt() {
        buildAll(Set.of());
        buildAll(Set.of("kitchen"));
    }

    @Test
    void withoutFuelAStationWorksAsItsFirstTier() {
        Home home = new Home(Map.of("generator", 2, "workshop", 2), Map.of(), Map.of(), 4, 0, 0, 0, 0, 0);
        assertFalse(home.powered(catalog));
        assertEquals(1, home.works(catalog, "workshop"));
        assertEquals(Answer.OK, home.addFuel(catalog));
        assertEquals(2, home.works(catalog, "workshop"));
        home.tick(catalog, 5 * 60 * MINUTE + 1);
        assertEquals(0, home.fuel());
    }

    @Test
    void jobsRunAndAreTakenOnce() {
        Home home = new Home(Map.of("workshop", 1), Map.of(), Map.of(), 1, 0, 0, 0, 0, 0);
        Catalog.Job job = catalog.stations().get("workshop").jobs().getFirst();
        assertEquals(Answer.OK, home.canStart(catalog, "workshop", job));
        home.start(catalog, "workshop", job, 0);
        assertEquals(Answer.BUSY, home.canStart(catalog, "workshop", job));
        assertNull(home.take(catalog, "workshop", MINUTE));
        assertNotNull(home.take(catalog, "workshop", job.minutes() * MINUTE));
        assertNull(home.take(catalog, "workshop", job.minutes() * MINUTE));
    }

    @Test
    void scoutsComeBackOnce() {
        Home home = new Home(Map.of("scouts", 1), Map.of(), Map.of(), 2, 0, 0, 0, 0, 0);
        home.send(catalog, 0);
        assertFalse(home.back(MINUTE));
        assertTrue(home.back(home.tripTime(catalog)));
        assertFalse(home.back(home.tripTime(catalog)));
    }

    @Test
    void waterFillsUpToWhatTheStationHolds() {
        Home home = new Home(Map.of("water", 1), Map.of(), Map.of(), 1, 0, 0, 0, 0, 0);
        home.tick(catalog, 100 * 60 * MINUTE);
        assertTrue(home.drink(3));
        assertFalse(home.drink(1));
    }

    @Test
    void trainingIsOnceADayAtTheGymAndCappedOnTheRange() {
        long day = Home.TRAINING_DAY;
        Home home = new Home(0);
        assertEquals(0, home.gymRest(day));
        home.workedOut(day);
        assertEquals(day - 1, home.gymRest(day + 1));
        assertEquals(0, home.gymRest(2 * day));
        assertEquals(3, home.shoot(day, 3, 5), 1e-9);
        assertEquals(2, home.shoot(day + 1, 3, 5), 1e-9);
        assertEquals(0, home.shoot(day + 2, 3, 5), 1e-9);
        assertEquals(3, home.shoot(2 * day, 3, 5), 1e-9);
    }
}
