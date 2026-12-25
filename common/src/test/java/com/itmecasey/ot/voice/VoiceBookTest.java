package com.itmecasey.ot.voice;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class VoiceBookTest {
    private static final List<String> GROUPS = List.of("longstone", "rubezh", "kuroshio", "strays", "wardens", "crows");

    private static String text(String path) throws IOException {
        try (InputStream in = VoiceBookTest.class.getResourceAsStream("/assets/ot/" + path)) {
            return new String(in.readAllBytes(), StandardCharsets.UTF_8);
        }
    }

    @Test
    void everyClipHasItsSoundFileAndSubtitle() throws IOException {
        String sounds = text("sounds.json");
        String words = text("lang/en_us.json");
        assertEquals(375 + 4 * 29 + 2 * 22, VoiceBook.all().size());
        assertEquals(375 + 4 * 29 + 2 * 22, sounds.split("\n  \"voice\\.", -1).length - 1);
        for (VoiceBook.Clip clip : VoiceBook.all()) {
            int at = sounds.indexOf("\n  \"" + clip.sound() + "\": {");
            assertTrue(at >= 0, clip.sound());
            String sound = sounds.substring(at, sounds.indexOf("\n  }", at));
            String file = sound.replaceAll("(?s).*\"name\": \"ot:([^\"]+)\".*", "$1");
            String subtitle = sound.replaceAll("(?s).*\"subtitle\": \"([^\"]+)\".*", "$1");
            assertTrue(words.contains("\"" + subtitle + "\": \""), clip.sound());
            assertTrue(file.equals(clip.sound().replace('.', '/')) || file.startsWith("voice/people/"), clip.sound());
            assertTrue(sound.contains("\"attenuation_distance\": " + clip.range()), clip.sound());
            assertNotNull(VoiceBookTest.class.getResource("/assets/ot/sounds/" + file + ".ogg"), clip.sound());
            assertTrue(clip.ticks() > (clip.sound().contains(".pain_") ? 2 : 5) && clip.ticks() < 200, clip.sound());
        }
    }

    @Test
    void everySoldierHasEveryLine() {
        for (String group : GROUPS) {
            assertEquals(group.equals("kuroshio") ? 3 : 2, VoiceBook.voices(group).size());
            for (int i = 0; i < 50; i++) {
                for (String line : List.of("warn", "spot", "fire", "reload", "grenade", "flank", "hurt", "down", "kill", "lost", "idle", "retreat")) {
                    assertTrue(!VoiceBook.clips(group, new UUID(i * 7919L, i), line).isEmpty(), group + " " + line);
                }
            }
        }
    }

    @Test
    void someCryOut() {
        for (String voice : List.of("strays_1", "strays_2", "wardens_1", "wardens_2")) {
            assertEquals(17, VoiceBook.clips(voice, new UUID(1, 2), "pain").size());
            assertEquals(12, VoiceBook.clips(voice, new UUID(1, 2), "death").size());
        }
        assertEquals(13, VoiceBook.clips("crows", new UUID(1, 2), "pain").size());
        assertEquals(9, VoiceBook.clips("crows", new UUID(1, 2), "death").size());
        assertTrue(VoiceBook.clips("rubezh", new UUID(1, 2), "pain").isEmpty());
    }

    @Test
    void soldiersDifferAndStayTheSame() {
        Set<Float> pitches = new HashSet<>();
        Set<String> voices = new HashSet<>();
        for (int i = 0; i < 200; i++) {
            UUID who = UUID.nameUUIDFromBytes(new byte[] {(byte) i});
            float pitch = VoiceBook.pitch("wardens", who);
            assertTrue(pitch >= 1 - VoiceBook.SPREAD - 1E-5F && pitch <= 1 + VoiceBook.SPREAD + 1E-5F);
            assertEquals(pitch, VoiceBook.pitch("wardens", who));
            assertEquals(1, VoiceBook.pitch("foreman", who));
            pitches.add(pitch);
            voices.add(VoiceBook.clips("wardens", who, "spot").getFirst().sound());
        }
        assertTrue(pitches.size() > 100);
        assertEquals(2, voices.size());
    }

    @Test
    void theBlackGuardIsSilent() {
        assertTrue(VoiceBook.voices("black_guard").isEmpty());
        assertTrue(VoiceBook.clips("black_guard", new UUID(1, 2), "spot").isEmpty());
    }
}
