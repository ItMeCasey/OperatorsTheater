package com.itmecasey.ot.faction;

/** How a group treats somebody, the mildest first. */
public enum Attitude {
    /** Warns, and holds fire until they come close, aim or shoot. */
    WARY,
    /** Shoots on sight. */
    HOSTILE,
    /** Shoots on sight, goes after them and calls the others. */
    HUNTED
}
