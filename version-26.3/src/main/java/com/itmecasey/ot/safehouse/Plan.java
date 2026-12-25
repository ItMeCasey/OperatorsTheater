package com.itmecasey.ot.safehouse;

import com.google.gson.Gson;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** The floor and the station blocks as {@code scripts/safehouse_assets.py} wrote them. */
public final class Plan {
    /** A rectangle of floor is {x0, x1, z0, z1}. A station stands with its model's left end at x, z, its back to a wall, looking {@code facing}. */
    public record Floor(Map<String, List<int[]>> rooms, List<Door> doors, List<Window> windows, List<Spot> stations, int[] start) {
    }

    public record Door(String a, String b, int x, int z) {
    }

    public record Window(int x, int z, String room) {
    }

    public record Spot(String station, String room, int x, int z, String facing) {
    }

    /** {@code at}: right, up and out from the wall, counted from the part that draws the model. {@code shape}: in sixteenths, looking south. */
    public record Part(int[] at, int[] shape) {
    }

    public record Model(String name, int wide, int deep, int high, int[] anchor, List<Part> parts) {
    }

    private static Floor floor;
    private static List<Model> models;

    private Plan() {
    }

    private static <T> T read(String name, Class<T> type) {
        try (Reader reader = new InputStreamReader(Objects.requireNonNull(Plan.class.getResourceAsStream("/ot_safehouse/" + name), name), StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, type);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    public static synchronized Floor floor() {
        if (floor == null) {
            floor = read("floor.json", Floor.class);
        }
        return floor;
    }

    public static synchronized List<Model> models() {
        if (models == null) {
            models = List.of(read("blocks.json", Model[].class));
        }
        return models;
    }
}
