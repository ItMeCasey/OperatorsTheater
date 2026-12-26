package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.junit.jupiter.api.Test;

final class LandmarksTest {
    @Test
    void registersAllSevenMapsWithUniqueKinds() {
        List<Landmarks.Entry> all = Landmarks.all();
        assertEquals(7, all.size());
        assertEquals(7, all.stream().map(Landmarks.Entry::id).collect(Collectors.toSet()).size());
        assertEquals(7, all.stream().map(Landmarks.Entry::kind).collect(Collectors.toSet()).size());
        for (String id : List.of("quarry", "dam", "factory", "old_town", "metro", "harbor", "downtown")) {
            assertNotNull(Landmarks.byId(id), "Missing landmark for " + id);
        }
    }

    @Test
    void visibleFromExcludesSelfAndSortsFarToNear() {
        for (Landmarks.Entry origin : Landmarks.all()) {
            List<Landmarks.LandmarkView> views = Landmarks.visibleFrom(origin.id());
            assertEquals(6, views.size());
            assertFalse(views.stream().anyMatch(v -> v.id().equals(origin.id())));
            for (int i = 0; i < views.size(); i++) {
                Landmarks.LandmarkView view = views.get(i);
                assertTrue(view.distance() > 0.0, "Distance must be positive for " + view.id());
                assertTrue(view.heightScale() > 0.0, "Height scale must be positive for " + view.id());
                if (i > 0) {
                    assertTrue(views.get(i - 1).distance() >= view.distance(),
                        "Expected far-to-near ordering from " + origin.id());
                }
            }
        }
        assertEquals(6, Landmarks.visibleFrom("ot:old_town").size());
        assertTrue(Landmarks.visibleFrom("safehouse").isEmpty());
    }

    @Test
    void compassBearingsFromOldTownMatchRegionMap() {
        Map<String, Landmarks.LandmarkView> views = Landmarks.visibleFrom("old_town").stream()
            .collect(Collectors.toMap(Landmarks.LandmarkView::id, v -> v));

        // Bearing = atan2(dx, dz) where dx = east (+X), dz = south (+Z)
        Landmarks.LandmarkView dam = views.get("dam");
        assertTrue(Math.cos(dam.bearingRad()) < -0.85, "Dam should be roughly north (-Z) of old_town");

        Landmarks.LandmarkView metro = views.get("metro");
        assertTrue(Math.cos(metro.bearingRad()) > 0.99, "Metro should be due south (+Z) of old_town");

        Landmarks.LandmarkView factory = views.get("factory");
        assertTrue(Math.sin(factory.bearingRad()) < -0.80, "Factory should be roughly west (-X) of old_town");

        Landmarks.LandmarkView harbor = views.get("harbor");
        assertTrue(Math.sin(harbor.bearingRad()) > 0.80, "Harbor should be roughly east (+X) of old_town");

        Landmarks.LandmarkView downtown = views.get("downtown");
        assertTrue(Math.sin(downtown.bearingRad()) > 0.35 && Math.cos(downtown.bearingRad()) < -0.50,
            "Downtown should be northeast (+X, -Z) of old_town");
    }
}
