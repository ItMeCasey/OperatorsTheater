package com.itmecasey.ot.script;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

class OtApiTest {
    @Test
    void listenersHearUntilTheirScriptsReload() {
        List<String> heard = new ArrayList<>();
        OtApi api = new OtApi("TEST");
        api.on("extracted", event -> heard.add(event.map()));
        api.on("extracted", event -> {
            throw new IllegalStateException("a broken script");
        });
        api.on("died", event -> heard.add("died"));
        OtApi.fire(new OtApi.Event("extracted", "p", "", "ot:dam"));
        OtApi.clear("TEST");
        OtApi.fire(new OtApi.Event("extracted", "p", "", "ot:dam"));
        assertEquals(List.of("ot:dam"), heard);
        assertThrows(IllegalArgumentException.class, () -> api.on("nothing", event -> {
        }));
    }

    @Test
    void withoutTheScriptModsNothingHappens() {
        assertFalse(ModJsBridge.install());
        assertFalse(KubeJsBridge.install(java.nio.file.Path.of("nowhere")));
    }
}
