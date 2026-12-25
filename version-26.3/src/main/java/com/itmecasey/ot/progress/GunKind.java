package com.itmecasey.ot.progress;

import java.util.Map;
import java.util.Optional;

/** What kind of gun one of Operator's Armory's is, by the start of its name. */
final class GunKind {
    private static final Map<String, String> KINDS = Map.ofEntries(Map.entry("m9c", "pistol"), Map.entry("lm92", "pistol"), Map.entry("r6", "pistol"),
        Map.entry("k9", "smg"), Map.entry("m9k", "smg"), Map.entry("dh2", "rifle"), Map.entry("iw4", "rifle"), Map.entry("iw60", "rifle"),
        Map.entry("lm95", "rifle"), Map.entry("zk47", "rifle"), Map.entry("iw10", "marksman"), Map.entry("ap30", "sniper"),
        Map.entry("g12", "shotgun"), Map.entry("sg8", "shotgun"), Map.entry("mg51", "machine_gun"));

    private GunKind() {
    }

    static Optional<String> of(String item) {
        int end = item.indexOf('_');
        return Optional.ofNullable(KINDS.get(end < 0 ? item : item.substring(0, end)));
    }
}
