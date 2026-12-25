package com.itmecasey.ot;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

/**
 * A name in the config is either a value or a section, once: the loader refuses the whole mod otherwise, and compiling does not notice.
 * Read from the source, as the config cannot be built without the game.
 */
class ConfigNamesTest {
    private static final Pattern CALL = Pattern.compile("(?:\\.|\\b)(push|pop|define|factor)\\((?:b, )?(?:\"(\\w+)\")?");

    @Test
    void noNameIsUsedTwice() throws IOException {
        Path at = Path.of("").toAbsolutePath();
        while (!Files.isDirectory(at.resolve("version-26.3"))) {
            at = at.getParent();
        }
        List<Path> configs;
        try (var versions = Files.list(at)) {
            configs = versions.map(v -> v.resolve("src/main/java/com/itmecasey/ot/OtConfig.java")).filter(Files::exists).toList();
        }
        assertTrue(!configs.isEmpty());
        for (Path config : configs) {
            Set<String> values = new HashSet<>();
            Set<String> sections = new HashSet<>();
            List<String> open = new ArrayList<>();
            Matcher call = CALL.matcher(Files.readString(config));
            List<String> clashes = new ArrayList<>();
            while (call.find()) {
                if (call.group(1).equals("pop")) {
                    open.removeLast();
                } else if (call.group(2) != null) {
                    String name = String.join(".", open) + (open.isEmpty() ? "" : ".") + call.group(2);
                    if (call.group(1).equals("push")) {
                        open.add(call.group(2));
                        if (values.contains(name) || !sections.add(name)) {
                            clashes.add(name);
                        }
                    } else if (sections.contains(name) || !values.add(name)) {
                        clashes.add(name);
                    }
                }
            }
            assertTrue(values.size() > 40, "read only " + values.size() + " values");
            assertEquals(List.of(), clashes, config.toString());
        }
    }
}
