package com.itmecasey.ot.raid;

import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.UUID;

/**
 * Tracks squad-ready synchronization at the start of a raid.
 * The raid stays frozen until every connected member in {@code expected} reports ready.
 */
public final class DeploySync {
    public record Counts(int ready, int expected) {
    }

    private final Set<UUID> expected = new LinkedHashSet<>();
    private final Set<UUID> ready = new LinkedHashSet<>();
    private boolean started;

    public DeploySync(Collection<UUID> expectedMembers) {
        if (expectedMembers != null) {
            expected.addAll(expectedMembers);
        }
    }

    public boolean started() {
        return started;
    }

    public boolean isExpected(UUID id) {
        return expected.contains(id);
    }

    public boolean isReady(UUID id) {
        return ready.contains(id);
    }

    public Counts counts() {
        return new Counts(ready.size(), expected.size());
    }

    /**
     * Marks a member as loaded and ready.
     *
     * @return {@code true} only on the transition where all expected members are now ready and the raid starts.
     */
    public boolean markReady(UUID id) {
        if (started || id == null || !expected.contains(id)) {
            return false;
        }
        ready.add(id);
        return checkStart();
    }

    /**
     * Removes a disconnected member from the expected set so the squad cannot soft-lock.
     *
     * @return {@code true} only on the transition where remaining expected members are now all ready and the raid starts.
     */
    public boolean removeMember(UUID id) {
        if (id == null) {
            return false;
        }
        expected.remove(id);
        ready.remove(id);
        if (started || expected.isEmpty()) {
            return false;
        }
        return checkStart();
    }

    private boolean checkStart() {
        if (!started && !expected.isEmpty() && ready.containsAll(expected)) {
            started = true;
            return true;
        }
        return false;
    }
}
