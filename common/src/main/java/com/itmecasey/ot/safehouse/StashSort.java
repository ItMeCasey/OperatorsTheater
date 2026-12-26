package com.itmecasey.ot.safehouse;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Pure-Java grid, scroll-clamping, and sort-ordering helpers for the Safehouse Stash. */
public final class StashSort {
    public static final int COLUMNS = 9;
    public static final int VISIBLE_ROWS = 6;
    public static final int DEFAULT_SLOTS = 54;
    public static final int MIN_THUMB_HEIGHT = 14;

    /** Sort descriptor for one stash slot. {@code originalIndex} is preserved so sorting is a bijection. */
    public record SortKey(int category, String namespace, String path, String displayName, int count, boolean empty, int originalIndex) {
    }

    public static final Comparator<SortKey> ORDER = Comparator
        .comparing(SortKey::empty)
        .thenComparingInt(SortKey::category)
        .thenComparing(SortKey::namespace, String.CASE_INSENSITIVE_ORDER)
        .thenComparing(SortKey::displayName, String.CASE_INSENSITIVE_ORDER)
        .thenComparing(SortKey::path, String.CASE_INSENSITIVE_ORDER)
        .thenComparingInt(key -> -key.count())
        .thenComparingInt(SortKey::originalIndex);

    private StashSort() {
    }

    /** Rounds a slot count up to a full multiple of {@link #COLUMNS}. */
    public static int roundSlots(int rawSlots) {
        if (rawSlots <= 0) {
            return 0;
        }
        return ((rawSlots + COLUMNS - 1) / COLUMNS) * COLUMNS;
    }

    /** Total number of 9-column rows needed for {@code totalSlots}. */
    public static int totalRows(int totalSlots) {
        if (totalSlots <= 0) {
            return 0;
        }
        return (totalSlots + COLUMNS - 1) / COLUMNS;
    }

    /** Largest valid top visible row index for {@code totalSlots}. */
    public static int maxScrollRow(int totalSlots) {
        return Math.max(0, totalRows(totalSlots) - VISIBLE_ROWS);
    }

    /** Clamps a row offset into {@code [0, maxScrollRow(totalSlots)]}. */
    public static int clampScrollRow(int scrollRow, int totalSlots) {
        int max = maxScrollRow(totalSlots);
        if (scrollRow < 0) {
            return 0;
        }
        return Math.min(scrollRow, max);
    }

    /** Computes the draggable scrollbar thumb height in pixels. */
    public static int thumbHeight(int trackHeight, int totalSlots) {
        int rows = totalRows(totalSlots);
        if (trackHeight <= 0 || rows <= VISIBLE_ROWS) {
            return Math.max(0, trackHeight);
        }
        int scaled = Math.round((float) trackHeight * VISIBLE_ROWS / rows);
        return Math.max(Math.min(MIN_THUMB_HEIGHT, trackHeight), Math.min(trackHeight, scaled));
    }

    /** Computes the thumb top offset (relative to the track top) for {@code scrollRow}. */
    public static int thumbTop(int scrollRow, int trackHeight, int thumbHeight, int totalSlots) {
        int max = maxScrollRow(totalSlots);
        int travel = Math.max(0, trackHeight - thumbHeight);
        if (max == 0 || travel == 0) {
            return 0;
        }
        int clamped = clampScrollRow(scrollRow, totalSlots);
        return Math.round((float) clamped * travel / max);
    }

    /** Maps a thumb top offset (relative to track top) back to a clamped scroll row. */
    public static int scrollRowForThumb(double thumbOffset, int trackHeight, int thumbHeight, int totalSlots) {
        int max = maxScrollRow(totalSlots);
        int travel = Math.max(0, trackHeight - thumbHeight);
        if (max == 0 || travel == 0) {
            return 0;
        }
        double ratio = Math.max(0.0, Math.min(1.0, thumbOffset / travel));
        return clampScrollRow((int) Math.round(ratio * max), totalSlots);
    }

    /** Returns the slot indices in sorted order. Every index in {@code 0..entries.size()-1} appears exactly once. */
    public static int[] sortOrder(List<SortKey> entries) {
        List<SortKey> sorted = new ArrayList<>(entries);
        sorted.sort(ORDER);
        int[] order = new int[sorted.size()];
        for (int i = 0; i < sorted.size(); i++) {
            order[i] = sorted.get(i).originalIndex();
        }
        return order;
    }
}
