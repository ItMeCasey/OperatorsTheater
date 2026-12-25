package com.itmecasey.ot.faction;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import java.util.EnumSet;
import java.util.List;
import org.junit.jupiter.api.Test;

class GroupTest {
    @Test
    void theWorstMemberCounts() {
        assertEquals(Attitude.WARY, Group.STRAYS.toward(List.of(Faction.RUBEZH)));
        assertEquals(Attitude.HOSTILE, Group.STRAYS.toward(List.of(Faction.RUBEZH, Faction.LONGSTONE)));
        assertEquals(Attitude.HUNTED, Group.STRAYS.toward(List.of(Faction.KUROSHIO, Faction.RUBEZH, Faction.LONGSTONE)));
        assertEquals(Attitude.HOSTILE, Group.STRAYS.toward(List.of()));
    }

    @Test
    void everyGroupHasOneOfEachAndEveryFactionToo() {
        EnumSet<Group> living = EnumSet.of(Group.STRAYS, Group.WARDENS, Group.CROWS);
        for (Group group : living) {
            EnumSet<Attitude> all = EnumSet.noneOf(Attitude.class);
            for (Faction faction : Faction.values()) {
                all.add(group.toward(faction));
            }
            assertEquals(EnumSet.allOf(Attitude.class), all);
        }
        for (Faction faction : Faction.values()) {
            EnumSet<Attitude> all = EnumSet.noneOf(Attitude.class);
            for (Group group : living) {
                all.add(group.toward(faction));
            }
            assertEquals(EnumSet.allOf(Attitude.class), all);
        }
    }

    @Test
    void bossesAndTheBlackGuardHuntEverybody() {
        for (Faction faction : Faction.values()) {
            for (Group group : EnumSet.range(Group.BLACK_GUARD, Group.CONDUCTOR)) {
                assertEquals(Attitude.HUNTED, group.toward(faction));
            }
        }
    }

    @Test
    void namesGoBothWays() {
        for (Faction faction : Faction.values()) {
            assertEquals(faction, Faction.of(faction.id()));
        }
        assertNull(Faction.of("strays"));
    }
}
