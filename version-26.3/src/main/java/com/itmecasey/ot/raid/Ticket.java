package com.itmecasey.ot.raid;

import java.util.List;
import java.util.UUID;
import net.minecraft.resources.Identifier;

/** What the lobby hands to whoever runs the raid: everything that is needed to start it, and nothing that only this server knows. */
public record Ticket(UUID raid, Identifier map, List<List<UUID>> squads) {
}
