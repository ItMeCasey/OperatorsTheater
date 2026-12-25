package com.itmecasey.ot.safehouse;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The stations and flats as the data packs give them. */
public record Catalog(Map<String, Station> stations, List<Flat> flats) {
    public record Tier(String room, int minutes, int power, Map<String, Integer> cost, Map<String, Integer> needs, Map<String, Double> effect) {
        public double effect(String name, double otherwise) {
            return effect.getOrDefault(name, otherwise);
        }
    }

    public record Job(String id, int tier, String makes, int count, int minutes, Map<String, Integer> parts) {
    }

    public record Station(String id, List<Tier> tiers, List<Job> jobs) {
        public Tier tier(int number) {
            return tiers.get(number - 1);
        }

        public Job job(String id) {
            return jobs.stream().filter(job -> job.id().equals(id)).findFirst().orElse(null);
        }
    }

    public record Flat(int order, int tiers, int minutes, Map<String, Integer> cost, List<String> rooms) {
    }

    public static final Catalog EMPTY = new Catalog(Map.of(), List.of());

    public static Station station(String id, JsonObject json) {
        List<Tier> tiers = new ArrayList<>();
        for (JsonElement element : json.getAsJsonArray("tiers")) {
            JsonObject tier = element.getAsJsonObject();
            Map<String, Double> effect = new LinkedHashMap<>();
            if (tier.has("effect")) {
                // a pair is a least and a most
                tier.getAsJsonObject("effect").entrySet().stream().filter(e -> e.getValue().isJsonArray() && e.getValue().getAsJsonArray().size() == 2).forEach(e -> {
                    effect.put(e.getKey() + "_min", e.getValue().getAsJsonArray().get(0).getAsDouble());
                    effect.put(e.getKey() + "_max", e.getValue().getAsJsonArray().get(1).getAsDouble());
                });
                tier.getAsJsonObject("effect").entrySet().stream().filter(e -> e.getValue().isJsonPrimitive() && e.getValue().getAsJsonPrimitive().isNumber()).forEach(e -> effect.put(e.getKey(), e.getValue().getAsDouble()));
            }
            tiers.add(new Tier(tier.get("room").getAsString(), tier.get("minutes").getAsInt(), tier.get("power").getAsInt(), amounts(tier, "cost"), amounts(tier, "needs"), effect));
        }
        List<Job> jobs = new ArrayList<>();
        if (json.has("jobs")) {
            for (JsonElement element : json.getAsJsonArray("jobs")) {
                JsonObject job = element.getAsJsonObject();
                jobs.add(new Job(job.get("id").getAsString(), job.get("tier").getAsInt(), job.get("makes").getAsString(), job.get("count").getAsInt(), job.get("minutes").getAsInt(), amounts(job, "parts")));
            }
        }
        return new Station(id, List.copyOf(tiers), List.copyOf(jobs));
    }

    public static Flat flat(JsonObject json) {
        List<String> rooms = new ArrayList<>();
        json.getAsJsonArray("rooms").forEach(room -> rooms.add(room.getAsString()));
        return new Flat(json.get("order").getAsInt(), json.get("tiers").getAsInt(), json.get("minutes").getAsInt(), amounts(json, "cost"), List.copyOf(rooms));
    }

    public static Catalog of(Map<String, Station> stations, List<Flat> flats) {
        return new Catalog(stations, flats.stream().sorted(Comparator.comparingInt(Flat::order)).toList());
    }

    private static Map<String, Integer> amounts(JsonObject of, String key) {
        Map<String, Integer> found = new LinkedHashMap<>();
        if (of.has(key)) {
            of.getAsJsonObject(key).entrySet().forEach(e -> found.put(e.getKey(), e.getValue().getAsInt()));
        }
        return found;
    }
}
