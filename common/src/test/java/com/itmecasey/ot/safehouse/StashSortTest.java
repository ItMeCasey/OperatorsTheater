package com.itmecasey.ot.safehouse;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.itmecasey.ot.safehouse.StashSort.SortKey;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

final class StashSortTest {
    @Test
    void roundsSlotCountsToFullRows() {
        assertEquals(0, StashSort.roundSlots(0));
        assertEquals(0, StashSort.roundSlots(-5));
        assertEquals(9, StashSort.roundSlots(1));
        assertEquals(54, StashSort.roundSlots(54));
        assertEquals(63, StashSort.roundSlots(55));
        assertEquals(108, StashSort.roundSlots(108));
        assertEquals(180, StashSort.roundSlots(180));
    }

    @Test
    void clampsScrollRowsForAllStorageTiers() {
        assertEquals(0, StashSort.maxScrollRow(54));
        assertEquals(0, StashSort.clampScrollRow(-3, 54));
        assertEquals(0, StashSort.clampScrollRow(10, 54));

        assertEquals(6, StashSort.maxScrollRow(108));
        assertEquals(0, StashSort.clampScrollRow(-1, 108));
        assertEquals(3, StashSort.clampScrollRow(3, 108));
        assertEquals(6, StashSort.clampScrollRow(99, 108));

        assertEquals(14, StashSort.maxScrollRow(180));
        assertEquals(14, StashSort.clampScrollRow(14, 180));
        assertEquals(14, StashSort.clampScrollRow(20, 180));
    }

    @Test
    void scrollbarThumbRoundTripsBounds() {
        int track = 108;
        int fullThumb = StashSort.thumbHeight(track, 54);
        assertEquals(track, fullThumb);
        assertEquals(0, StashSort.thumbTop(0, track, fullThumb, 54));
        assertEquals(0, StashSort.scrollRowForThumb(50, track, fullThumb, 54));

        int tier3Thumb = StashSort.thumbHeight(track, 180);
        assertTrue(tier3Thumb >= StashSort.MIN_THUMB_HEIGHT && tier3Thumb < track);
        assertEquals(0, StashSort.thumbTop(0, track, tier3Thumb, 180));
        assertEquals(track - tier3Thumb, StashSort.thumbTop(14, track, tier3Thumb, 180));
        assertEquals(0, StashSort.scrollRowForThumb(-20, track, tier3Thumb, 180));
        assertEquals(14, StashSort.scrollRowForThumb(500, track, tier3Thumb, 180));
        int midTop = StashSort.thumbTop(7, track, tier3Thumb, 180);
        assertEquals(7, StashSort.scrollRowForThumb(midTop, track, tier3Thumb, 180));
    }

    @Test
    void sortOrdersByCategoryNamespaceNameCountAndPacksEmptiesLast() {
        List<SortKey> entries = List.of(
            new SortKey(5, "minecraft", "cobblestone", "Cobblestone", 64, false, 0),
            new SortKey(0, "", "", "", 0, true, 1),
            new SortKey(0, "ot", "fuel_can", "Fuel Can", 1, false, 2),
            new SortKey(0, "ot", "bolts", "Bolts", 4, false, 3),
            new SortKey(0, "ot", "bolts", "Bolts", 16, false, 4),
            new SortKey(1, "oa", "ak", "AK-74", 1, false, 5),
            new SortKey(0, "", "", "", 0, true, 6)
        );

        int[] order = StashSort.sortOrder(entries);
        assertArrayEquals(new int[] {4, 3, 2, 5, 0, 1, 6}, order);
    }

    @Test
    void sortConservesEveryEntryAndTotalCount() {
        List<SortKey> entries = List.of(
            new SortKey(5, "minecraft", "oak_planks", "Oak Planks", 32, false, 0),
            new SortKey(0, "", "", "", 0, true, 1),
            new SortKey(3, "oi", "bandage", "Bandage", 5, false, 2),
            new SortKey(5, "minecraft", "apple", "Apple", 12, false, 3),
            new SortKey(0, "ot", "timber", "Timber", 8, false, 4),
            new SortKey(5, "minecraft", "oak_planks", "Oak Planks", 64, false, 5),
            new SortKey(0, "", "", "", 0, true, 6),
            new SortKey(1, "oa", "vest", "Vest", 1, false, 7)
        );

        int[] order = StashSort.sortOrder(entries);
        assertEquals(entries.size(), order.length);

        int[] sortedIndices = order.clone();
        Arrays.sort(sortedIndices);
        for (int i = 0; i < sortedIndices.length; i++) {
            assertEquals(i, sortedIndices[i]);
        }

        int beforeTotal = entries.stream().mapToInt(SortKey::count).sum();
        int afterTotal = Arrays.stream(order).map(idx -> entries.get(idx).count()).sum();
        assertEquals(beforeTotal, afterTotal);

        Map<String, Integer> beforeByItem = new HashMap<>();
        Map<String, Integer> afterByItem = new HashMap<>();
        for (SortKey key : entries) {
            if (!key.empty()) {
                beforeByItem.merge(key.namespace() + ":" + key.path(), key.count(), Integer::sum);
            }
        }
        for (int idx : order) {
            SortKey key = entries.get(idx);
            if (!key.empty()) {
                afterByItem.merge(key.namespace() + ":" + key.path(), key.count(), Integer::sum);
            }
        }
        assertEquals(beforeByItem, afterByItem);
    }
}
