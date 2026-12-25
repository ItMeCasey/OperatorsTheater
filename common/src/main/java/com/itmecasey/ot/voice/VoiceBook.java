package com.itmecasey.ot.voice;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;

/**
 * Who can say what. A speaker is a group ("wardens") or a boss ("foreman"). A group has several voices, and each of its members keeps one of them and a pitch of its own; a boss has one.
 * A line is what happened, such as "spot" or "reload". The Black Guard has no voice.
 */
public final class VoiceBook {
    /** How far a soldier's pitch can be from the recording. */
    public static final float SPREAD = .06F;
    private static final Map<String, Map<String, List<Clip>>> VOICES = read();

    /** One recording: the sound's name, how far it carries in blocks and how long it lasts in ticks. */
    public record Clip(String sound, int range, int ticks) {
    }

    private VoiceBook() {
    }

    private static Map<String, Map<String, List<Clip>>> read() {
        Map<String, Map<String, List<Clip>>> voices = new TreeMap<>();
        VoiceList.ALL.forEach((voice, all) -> {
            Map<String, List<Clip>> lines = new LinkedHashMap<>();
            for (String one : all.split(", ")) {
                String[] parts = one.split(" ");
                lines.computeIfAbsent(parts[0].substring(0, parts[0].lastIndexOf('_')), line -> new ArrayList<>())
                    .add(new Clip("voice." + voice + "." + parts[0], Integer.parseInt(parts[1]), Integer.parseInt(parts[2])));
            }
            voices.put(voice, lines);
        });
        return voices;
    }

    public static List<Clip> all() {
        return VOICES.values().stream().flatMap(lines -> lines.values().stream()).flatMap(List::stream).toList();
    }

    /** The voices a speaker has, none for an unknown one. */
    public static List<String> voices(String speaker) {
        return VOICES.containsKey(speaker) ? List.of(speaker) : VOICES.keySet().stream().filter(voice -> voice.matches(speaker + "_\\d+")).toList();
    }

    /** What this one can say about it; nothing when the speaker has no such line. */
    public static List<Clip> clips(String speaker, UUID who, String line) {
        List<String> voices = voices(speaker);
        return voices.isEmpty() ? List.of() : VOICES.get(voices.get(Math.floorMod(who.hashCode(), voices.size()))).getOrDefault(line, List.of());
    }

    /** The pitch this one always speaks at. A boss's pitch is part of its sounds. */
    public static float pitch(String speaker, UUID who) {
        return VOICES.containsKey(speaker) ? 1 : 1 - SPREAD + 2 * SPREAD * Math.floorMod(who.getMostSignificantBits() ^ who.getLeastSignificantBits() >>> 7, 1001L) / 1000F;
    }
}
