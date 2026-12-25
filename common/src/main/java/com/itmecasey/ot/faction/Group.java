package com.itmecasey.ot.faction;

import java.util.Collection;
import java.util.Locale;

/** The groups on the maps that players do not belong to, with what each thinks of Longstone, Rubezh and Kuroshio. */
public enum Group {
    STRAYS(Attitude.HOSTILE, Attitude.WARY, Attitude.HUNTED),
    WARDENS(Attitude.WARY, Attitude.HUNTED, Attitude.HOSTILE),
    CROWS(Attitude.HUNTED, Attitude.HOSTILE, Attitude.WARY),
    BLACK_GUARD(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    /** Snipers of no side, there for the kill. They shoot players, and only shoot near anybody else. */
    HUNTERS(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    /** The boss of the Factory with his guards. */
    FOREMAN(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    /** The bosses of Harbor, Dam, Old Town, Quarry and Metro, with whoever is theirs. */
    MARLOWES(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    VARGA(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    CHURCH(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    POWDERMAN(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    CONDUCTOR(Attitude.HUNTED, Attitude.HUNTED, Attitude.HUNTED),
    /** Operators run by the computer, in the places no player took. Every squad of them is for itself. */
    OPERATORS(Attitude.HOSTILE, Attitude.HOSTILE, Attitude.HOSTILE);

    private final Attitude[] toward;

    Group(Attitude... toward) {
        this.toward = toward;
    }

    /** Also what it is called as a speaker in {@link com.itmecasey.ot.voice.VoiceBook}. */
    public String id() {
        return name().toLowerCase(Locale.ROOT);
    }

    public Attitude toward(Faction faction) {
        return toward[faction.ordinal()];
    }

    /** A squad is treated like its most hated member. Whoever belongs to nobody is shot on sight. */
    public Attitude toward(Collection<Faction> squad) {
        return squad.stream().map(this::toward).max(Attitude::compareTo).orElse(Attitude.HOSTILE);
    }
}
