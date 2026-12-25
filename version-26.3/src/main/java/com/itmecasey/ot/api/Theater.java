package com.itmecasey.ot.api;

import com.itmecasey.ot.progress.Progress;
import com.itmecasey.ot.progress.Records;
import com.itmecasey.ot.progress.Skills;
import com.itmecasey.ot.progress.Tracker;
import com.itmecasey.ot.raid.RaidClock;
import com.itmecasey.ot.raid.RaidHost;
import java.util.Map;
import java.util.UUID;
import net.minecraft.server.MinecraftServer;

/** What other mods can call. Names and arguments here stay as they are. Everything runs on the server thread. */
public final class Theater {
    private Theater() {
    }

    /** The time of the raid this player is in, as minutes since midnight, or -1 when they are in none. */
    public static int raidTime(UUID player) {
        return RaidHost.minute(player);
    }

    /** Whether this player is in a raid and it is night there, from 18:00 to 06:00. */
    public static boolean raidNight(UUID player) {
        int minute = RaidHost.minute(player);
        return minute >= 0 && RaidClock.night(minute);
    }

    /** Whether it was night when this player last got out of a raid. For {@code RaidEvents.onExtracted}, when they are in the raid no more. */
    public static boolean extractedAtNight(UUID player) {
        return RaidHost.leftAtNight(player);
    }

    /** Adds to one of a player's statistics, which also trains the skills that learn from it. Only counts in a Raid world. */
    public static void addStat(UUID player, String key, double amount) {
        Tracker.add(player, key, amount);
    }

    /** A statistic kept at the largest value seen. */
    public static void bestStat(UUID player, String key, double value) {
        Tracker.best(player, key, value);
    }

    public static Map<String, Double> stats(MinecraftServer server, UUID player) {
        return Records.get(server).stats(player);
    }

    /**
     * Says that the caller carries out an effect, such as {@code safehouse.craft_time}. Skills with that effect are shown from then on;
     * the caller asks {@link #bonus} for how much.
     */
    public static void provides(String effect) {
        Skills.provide(effect);
    }

    /** What a player's skills give of an effect: a share such as 0.2, or an amount. 0 outside a Raid world. */
    public static double bonus(MinecraftServer server, UUID player, String effect) {
        return Progress.bonus(server, player, effect);
    }

    public static int skillLevel(MinecraftServer server, UUID player, String skill) {
        return Skills.level(server, player, skill);
    }

    /** Experience for a skill from outside, such as a gym or a firing range. */
    public static void train(MinecraftServer server, UUID player, String skill, double xp) {
        Skills.train(server, player, skill, xp);
    }
}
