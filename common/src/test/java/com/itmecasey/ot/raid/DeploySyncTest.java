package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class DeploySyncTest {
    @Test
    void soloPlayerStartsImmediatelyWhenReady() {
        UUID a = UUID.randomUUID();
        DeploySync sync = new DeploySync(List.of(a));

        assertFalse(sync.started());
        assertEquals(new DeploySync.Counts(0, 1), sync.counts());
        assertTrue(sync.markReady(a));
        assertTrue(sync.started());
        assertEquals(new DeploySync.Counts(1, 1), sync.counts());
    }

    @Test
    void squadWaitsUntilEveryMemberIsReady() {
        UUID a = UUID.randomUUID();
        UUID b = UUID.randomUUID();
        UUID c = UUID.randomUUID();
        DeploySync sync = new DeploySync(List.of(a, b, c));

        assertFalse(sync.markReady(a));
        assertFalse(sync.started());
        assertEquals(new DeploySync.Counts(1, 3), sync.counts());

        assertFalse(sync.markReady(c));
        assertFalse(sync.started());
        assertEquals(new DeploySync.Counts(2, 3), sync.counts());

        assertTrue(sync.markReady(b));
        assertTrue(sync.started());
        assertEquals(new DeploySync.Counts(3, 3), sync.counts());
    }

    @Test
    void duplicateAndUnknownReadyAreIdempotent() {
        UUID a = UUID.randomUUID();
        UUID b = UUID.randomUUID();
        UUID outsider = UUID.randomUUID();
        DeploySync sync = new DeploySync(List.of(a, b));

        assertFalse(sync.markReady(outsider));
        assertEquals(new DeploySync.Counts(0, 2), sync.counts());

        assertFalse(sync.markReady(a));
        assertFalse(sync.markReady(a));
        assertEquals(new DeploySync.Counts(1, 2), sync.counts());

        assertTrue(sync.markReady(b));
        assertFalse(sync.markReady(a));
        assertFalse(sync.markReady(b));
        assertTrue(sync.started());
    }

    @Test
    void disconnectUnblocksWaitingSquad() {
        UUID a = UUID.randomUUID();
        UUID b = UUID.randomUUID();
        DeploySync sync = new DeploySync(List.of(a, b));

        assertFalse(sync.markReady(a));
        assertFalse(sync.started());

        assertTrue(sync.removeMember(b));
        assertTrue(sync.started());
        assertEquals(new DeploySync.Counts(1, 1), sync.counts());
    }

    @Test
    void disconnectAfterStartDoesNotRestart() {
        UUID a = UUID.randomUUID();
        UUID b = UUID.randomUUID();
        DeploySync sync = new DeploySync(List.of(a, b));

        assertFalse(sync.markReady(a));
        assertTrue(sync.markReady(b));
        assertFalse(sync.removeMember(b));
        assertTrue(sync.started());
    }

    @Test
    void lastMemberDisconnectingDoesNotStart() {
        UUID a = UUID.randomUUID();
        DeploySync sync = new DeploySync(List.of(a));

        assertFalse(sync.removeMember(a));
        assertFalse(sync.started());
        assertEquals(new DeploySync.Counts(0, 0), sync.counts());
    }
}
