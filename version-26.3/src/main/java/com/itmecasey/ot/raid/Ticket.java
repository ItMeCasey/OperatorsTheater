package com.itmecasey.ot.raid;

import java.util.List;
import java.util.UUID;
import net.minecraft.resources.Identifier;

/** What the lobby hands to whoever runs the raid: everything that is needed to start it, and nothing that only this server knows. */
public record Ticket(UUID raid, Identifier map, List<List<UUID>> squads, boolean night, boolean scav, RaidTime time, int startMinute) {
    public Ticket(UUID raid, Identifier map, List<List<UUID>> squads) {
        this(raid, map, squads, false, false, RaidTime.SLOT_A, RaidTime.slotMinute(0, System.currentTimeMillis()));
    }

    public Ticket(UUID raid, Identifier map, List<List<UUID>> squads, boolean night, boolean scav) {
        this(raid, map, squads, night, scav, night ? RaidTime.SLOT_B : RaidTime.SLOT_A,
            RaidTime.slotMinute(night ? 1 : 0, System.currentTimeMillis()));
    }

    public Ticket(UUID raid, Identifier map, List<List<UUID>> squads, boolean night, boolean scav, RaidTime time) {
        this(raid, map, squads, night, scav, time,
            RaidTime.slotMinute((time == null ? RaidTime.SLOT_A : time).ordinal(), System.currentTimeMillis()));
    }

    /** After a map's id in what a squad waits for: the night time. */
    static final String NIGHT = "@night";

    static String map(String key) {
        return RaidTime.stripSuffix(key);
    }
}
