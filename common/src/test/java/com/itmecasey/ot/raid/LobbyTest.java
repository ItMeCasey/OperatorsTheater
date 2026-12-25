package com.itmecasey.ot.raid;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class LobbyTest {
    private final UUID a = UUID.randomUUID();
    private final UUID b = UUID.randomUUID();
    private final UUID c = UUID.randomUUID();
    private final List<List<List<UUID>>> launched = new ArrayList<>();
    private final Lobby lobby = new Lobby(map -> map.equals("two") ? new Lobby.Limits(2, 2, 4, 100) : map.equals("solo") ? new Lobby.Limits(1, 1, 1, 100) : map.equals("three") ? new Lobby.Limits(3, 2, 3, 100) : null,
        (map, squads) -> launched.add(squads));

    private void ticks(int count) {
        for (int i = 0; i < count; i++) {
            lobby.tick();
        }
    }

    @Test
    void aSquadGoesWhenTheCountdownEnds() {
        assertTrue(lobby.pick(a, "two"));
        assertTrue(lobby.invite(a, b));
        assertTrue(lobby.accept(b, a));
        assertTrue(lobby.ready(a, true));
        assertEquals(-1, lobby.countdown(a));
        assertTrue(lobby.ready(b, true));
        assertEquals(100, lobby.countdown(a));
        ticks(99);
        assertTrue(launched.isEmpty());
        ticks(1);
        assertEquals(List.of(List.of(List.of(a, b))), launched);
        assertEquals(-1, lobby.countdown(a));
        assertFalse(lobby.squad(a).isReady(a));
        assertEquals(Set.of(a, b), lobby.squad(b).members());
    }

    @Test
    void aFullRaidGoesSooner() {
        for (UUID player : List.of(a, b)) {
            lobby.pick(player, "two");
            lobby.ready(player, true);
        }
        assertEquals(Lobby.FULL_COUNTDOWN, lobby.countdown(a));
        ticks(Lobby.FULL_COUNTDOWN);
        assertEquals(1, launched.size());
        assertEquals(2, launched.getFirst().size());
    }

    @Test
    void aSquadThatDoesNotFitWaitsForTheNextRaid() {
        for (UUID player : List.of(a, b)) {
            lobby.pick(player, "solo");
            lobby.ready(player, true);
        }
        ticks(Lobby.FULL_COUNTDOWN);
        assertEquals(List.of(List.of(List.of(a))), launched);
        assertTrue(lobby.countdown(b) > 0);
        ticks(100);
        assertEquals(List.of(List.of(b)), launched.get(1));
    }

    @Test
    void changingTheSquadStopsTheCountdown() {
        lobby.pick(a, "two");
        lobby.invite(a, b);
        lobby.ready(a, true);
        assertTrue(lobby.countdown(a) > 0);
        assertTrue(lobby.accept(b, a));
        assertEquals(-1, lobby.countdown(a));
        assertFalse(lobby.squad(a).isReady(a));
        lobby.ready(a, true);
        lobby.ready(b, true);
        assertTrue(lobby.ready(b, false));
        assertEquals(-1, lobby.countdown(a));
        ticks(200);
        assertTrue(launched.isEmpty());
        lobby.ready(b, true);
        lobby.leave(b);
        assertEquals(-1, lobby.countdown(a));
    }

    @Test
    void onlyTheLeaderDecides() {
        lobby.pick(a, "two");
        lobby.invite(a, b);
        lobby.accept(b, a);
        assertFalse(lobby.pick(b, "solo"));
        assertFalse(lobby.invite(b, c));
        assertFalse(lobby.accept(c, a));
        lobby.leave(a);
        assertEquals(b, lobby.squad(b).leader());
        assertTrue(lobby.pick(b, "solo"));
    }

    @Test
    void squadsNeverGrowPastWhatTheMapAllows() {
        lobby.pick(a, "two");
        lobby.invite(a, b);
        lobby.invite(a, c);
        assertTrue(lobby.accept(b, a));
        assertFalse(lobby.accept(c, a));
        assertTrue(lobby.pick(a, "solo"));
        assertFalse(lobby.ready(a, true));
        assertFalse(lobby.pick(a, "unknown"));
    }

    @Test
    void aRaidNeverHoldsMorePlayersThanTheMapAllows() {
        UUID d = UUID.randomUUID();
        UUID e = UUID.randomUUID();
        for (UUID[] pair : new UUID[][] {{a, b}, {c, d}}) {
            lobby.pick(pair[0], "three");
            lobby.invite(pair[0], pair[1]);
            lobby.accept(pair[1], pair[0]);
        }
        lobby.pick(e, "three");
        for (UUID player : List.of(a, b, c, d, e)) {
            lobby.ready(player, true);
        }
        ticks(Lobby.FULL_COUNTDOWN);
        assertEquals(List.of(List.of(List.of(a, b), List.of(e))), launched);
        assertTrue(lobby.countdown(c) > 0);
    }

    @Test
    void squadsWaitWhileTheServersRaidsAreFull() {
        int[] room = {0};
        java.util.List<java.util.List<UUID>> gone = new java.util.ArrayList<>();
        Lobby capped = new Lobby(map -> new Lobby.Limits(1, 1, 1, 100), (map, squads) -> gone.addAll(squads), () -> room[0]);
        UUID one = UUID.randomUUID();
        capped.pick(one, "solo");
        capped.ready(one, true);
        for (int tick = 0; tick < 200; tick++) {
            capped.tick();
        }
        org.junit.jupiter.api.Assertions.assertTrue(gone.isEmpty());
        org.junit.jupiter.api.Assertions.assertTrue(capped.full(one));
        room[0] = 1;
        for (int tick = 0; tick < 100; tick++) {
            capped.tick();
        }
        org.junit.jupiter.api.Assertions.assertEquals(java.util.List.of(java.util.List.of(one)), gone);
    }
}
