package com.itmecasey.ot.raid;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Canonical regional coordinates and distant horizon landmark silhouettes for all 7 raid maps.
 * Coordinates match the normalized (u, v) pins on the Varga region map in {@code TerminalScreen}:
 * +u is east (+X in Minecraft), +v is south (+Z in Minecraft), -v is north (-Z in Minecraft).
 */
public final class Landmarks {
    public enum Kind {
        EXCAVATOR_CRANE,
        DAM_WALL,
        SMOKESTACKS,
        CLOCK_TOWER,
        TRANSIT_ARCH,
        LIGHTHOUSE,
        TWIN_SPIRE
    }

    public record Entry(String id, float u, float v, Kind kind, float baseHeight) {
    }

    /**
     * A landmark seen from another map on the distant horizon.
     *
     * @param id          target map path (e.g. {@code "downtown"})
     * @param bearingRad  angle in radians from {@code atan2(dx, dz)}:
     *                    {@code PI} / {@code -PI} = north (-Z), {@code 0} = south (+Z),
     *                    {@code +PI/2} = east (+X), {@code -PI/2} = west (-X)
     * @param distance    normalized map distance in {@code (u, v)} space
     * @param heightScale apparent vertical scale factor (positive; taller landmarks and closer maps appear larger)
     * @param kind        silhouette geometry kind to render
     */
    public record LandmarkView(String id, double bearingRad, double distance, double heightScale, Kind kind) {
    }

    private static final List<Entry> ALL = List.of(
        new Entry("quarry", 0.17f, 0.25f, Kind.EXCAVATOR_CRANE, 1.05f),
        new Entry("dam", 0.42f, 0.23f, Kind.DAM_WALL, 1.15f),
        new Entry("factory", 0.21f, 0.65f, Kind.SMOKESTACKS, 1.10f),
        new Entry("old_town", 0.52f, 0.50f, Kind.CLOCK_TOWER, 0.95f),
        new Entry("metro", 0.52f, 0.84f, Kind.TRANSIT_ARCH, 0.85f),
        new Entry("harbor", 0.74f, 0.62f, Kind.LIGHTHOUSE, 1.00f),
        new Entry("downtown", 0.64f, 0.30f, Kind.TWIN_SPIRE, 1.65f)
    );

    private static final Map<String, Entry> BY_ID;
    private static final Map<String, List<LandmarkView>> VISIBLE_FROM;

    static {
        Map<String, Entry> map = new LinkedHashMap<>();
        for (Entry entry : ALL) {
            map.put(entry.id(), entry);
        }
        BY_ID = Map.copyOf(map);

        Map<String, List<LandmarkView>> visible = new LinkedHashMap<>();
        for (Entry origin : ALL) {
            List<LandmarkView> views = new ArrayList<>(ALL.size() - 1);
            for (Entry target : ALL) {
                if (target.id().equals(origin.id())) {
                    continue;
                }
                double dx = target.u() - origin.u();
                double dz = target.v() - origin.v();
                double distance = Math.hypot(dx, dz);
                double bearing = Math.atan2(dx, dz);
                double heightScale = target.baseHeight() / Math.max(0.28, distance + 0.18);
                views.add(new LandmarkView(target.id(), bearing, distance, heightScale, target.kind()));
            }
            views.sort(Comparator.comparingDouble(LandmarkView::distance).reversed());
            visible.put(origin.id(), List.copyOf(views));
        }
        VISIBLE_FROM = Map.copyOf(visible);
    }

    private Landmarks() {
    }

    public static List<Entry> all() {
        return ALL;
    }

    public static Entry byId(String mapId) {
        return BY_ID.get(normalize(mapId));
    }

    /**
     * Returns the other 6 landmarks visible from {@code mapId}, sorted far-to-near so distant
     * silhouettes draw cleanly behind nearer ones. Returns an empty list for unknown maps.
     */
    public static List<LandmarkView> visibleFrom(String mapId) {
        return VISIBLE_FROM.getOrDefault(normalize(mapId), List.of());
    }

    private static String normalize(String mapId) {
        if (mapId == null) {
            return "";
        }
        int colon = mapId.indexOf(':');
        return colon >= 0 ? mapId.substring(colon + 1) : mapId;
    }
}
