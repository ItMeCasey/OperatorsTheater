package com.itmecasey.ot.map;

import java.util.Map;
import java.util.OptionalInt;
import java.util.SortedMap;
import java.util.SortedSet;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.UUID;

/**
 * Which plots of one map are taken. A plot is handed out again only after its old chunks are gone. Raids are named by a UUID, never by a
 * player or a server, so that a raid can be asked for by another server.
 */
public final class PlotBook {
    /** The copy that is edited and saved as the map. Never used for a raid. */
    public static final int WORKSHOP = 0;

    private final SortedMap<Integer, UUID> open = new TreeMap<>();
    private final SortedSet<Integer> dirty = new TreeSet<>();

    public PlotBook() {
    }

    public PlotBook(Map<Integer, UUID> open, Iterable<Integer> dirty) {
        this.open.putAll(open);
        dirty.forEach(this.dirty::add);
    }

    /** Takes the lowest free plot. */
    public int open(UUID raid) {
        if (plotOf(raid).isPresent()) {
            throw new IllegalStateException("Raid " + raid + " already has a plot");
        }
        int plot = WORKSHOP + 1;
        while (open.containsKey(plot) || dirty.contains(plot)) {
            plot++;
        }
        open.put(plot, raid);
        return plot;
    }

    /** Ends a raid. Its plot waits to be cleaned. */
    public OptionalInt close(UUID raid) {
        OptionalInt plot = plotOf(raid);
        plot.ifPresent(p -> {
            open.remove(p);
            dirty.add(p);
        });
        return plot;
    }

    /** Raids do not survive a restart. */
    public void closeAll() {
        dirty.addAll(open.keySet());
        open.clear();
    }

    /** Throws the workshop copy away; it is made again from the saved map. */
    public void resetWorkshop() {
        dirty.add(WORKSHOP);
    }

    public void cleaned(int plot) {
        dirty.remove(plot);
    }

    public boolean isDirty(int plot) {
        return dirty.contains(plot);
    }

    public OptionalInt nextDirty() {
        return dirty.isEmpty() ? OptionalInt.empty() : OptionalInt.of(dirty.first());
    }

    public OptionalInt plotOf(UUID raid) {
        return open.entrySet().stream().filter(e -> e.getValue().equals(raid)).mapToInt(Map.Entry::getKey).findFirst();
    }

    public SortedMap<Integer, UUID> open() {
        return new TreeMap<>(open);
    }

    public SortedSet<Integer> dirty() {
        return new TreeSet<>(dirty);
    }
}
