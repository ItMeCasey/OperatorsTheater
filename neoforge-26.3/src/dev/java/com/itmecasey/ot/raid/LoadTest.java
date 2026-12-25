package com.itmecasey.ot.raid;

import com.itmecasey.ot.Ids;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.neoforge.dev.SelfTest;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;

/**
 * Several full raids at once, one on each map and then again, and how long the server's ticks take meanwhile. Run with
 * {@code OT_LOAD=cap python scripts/server_check.py} to fill raids to the configured most players, or with a number for that many full raids.
 */
public final class LoadTest {
    private static final List<String> MAPS = List.of("factory", "harbor", "dam", "old_town", "quarry", "metro");
    private static final int SAMPLES = 60;
    private static final int APART = 100;

    private LoadTest() {
    }

    /** {@code load} is a number of full raids, or anything else to fill raids up to the configured most players. */
    public static void plan(MinecraftServer server, String load) {
        boolean capped = !load.matches("\\d+");
        List<Long> times = new ArrayList<>();
        int[] count = {0};
        List<ServerPlayer> everybody = new ArrayList<>();
        SelfTest.then("raids open", after(40), () -> {
            RaidTest.players(server);
            for (int i = 0; capped ? everybody.size() < OtConfig.maxRaidPlayers.get() : i < Integer.parseInt(load); i++) {
                String map = MAPS.get(i % MAPS.size());
                MapSettings settings = SettingsLoader.all().get(Ids.id(map));
                List<List<UUID>> squads = new ArrayList<>();
                int left = Math.min(settings.players(), settings.squads() * settings.squadSize());
                if (capped) {
                    left = Math.min(left, OtConfig.maxRaidPlayers.get() - everybody.size());
                }
                count[0]++;
                for (int squad = 0; squad < settings.squads() && left > 0; squad++) {
                    List<UUID> members = new ArrayList<>();
                    for (int m = 0; m < settings.squadSize() && left > 0; m++, left--) {
                        ServerPlayer player = RaidTest.join("L" + i + "_" + squad + "_" + m);
                        player.setGameMode(GameType.SURVIVAL);
                        player.getAbilities().invulnerable = true;
                        members.add(player.getUUID());
                        everybody.add(player);
                    }
                    squads.add(members);
                }
                RaidHost.start(server, new Ticket(UUID.randomUUID(), Ids.id(map), squads));
            }
            SelfTest.check("raids opened for " + everybody.size() + " players", !everybody.isEmpty());
        });
        for (int sample = 0; sample < SAMPLES; sample++) {
            SelfTest.then("sample", after(APART), () -> {
                for (long time : server.getTickTimesNanos()) {
                    times.add(time);
                }
            });
        }
        SelfTest.then("result", after(1), () -> {
            long[] sorted = times.stream().mapToLong(Long::longValue).sorted().toArray();
            double mean = times.stream().mapToLong(Long::longValue).average().orElse(0) / 1e6;
            System.out.printf("SELFTEST INFO load of %d raids and %d players: tick ms mean %.1f, p99 %.1f, worst %.1f%n", count[0], everybody.size(), mean,
                sorted[sorted.length * 99 / 100] / 1e6, sorted[sorted.length - 1] / 1e6);
            SelfTest.check("the server keeps up on average", mean < 50);
        });
    }

    private static BooleanSupplier after(int ticks) {
        int[] count = {0};
        return () -> ++count[0] > ticks;
    }
}
