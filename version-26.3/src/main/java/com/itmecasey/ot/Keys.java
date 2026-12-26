package com.itmecasey.ot;

import java.util.List;
import java.util.stream.Stream;

/** The keys of the locked rooms: a vault and a store on each map. */
final class Keys {
    static final List<String> NAMES = Stream.of("factory", "harbor", "dam", "old_town", "quarry", "metro", "downtown")
        .flatMap(map -> Stream.of("key_" + map + "_vault", "key_" + map + "_store")).toList();

    private Keys() {
    }
}
