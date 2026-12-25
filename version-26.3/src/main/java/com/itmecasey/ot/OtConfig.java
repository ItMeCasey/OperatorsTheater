package com.itmecasey.ot;

import com.itmecasey.barelycore.api.config.BarelyCoreConfigs;
import java.util.function.Supplier;

/** What a server owner sets. The maps, their loot and who is on them are datapack JSON instead. */
public final class OtConfig {
    public static Supplier<Boolean> askFaction = () -> true;
    public static Supplier<Integer> changeScrip = () -> 3000;
    public static Supplier<Integer> changeEmeralds = () -> 64;
    public static Supplier<Double> bossChance = () -> 1.0;
    public static Supplier<Boolean> safehouse = () -> true;

    public static Supplier<Integer> maxRaidPlayers = () -> 20;

    public static Supplier<Integer> raidClockRate = () -> 7;

    public static Supplier<Integer> insureScrip = () -> 200;
    public static Supplier<Integer> insureEmeralds = () -> 2;
    public static Supplier<Integer> insuranceMinutes = () -> 10;

    public static Supplier<Integer> scavCooldownMinutes = () -> 20;

    public static Supplier<Integer> aiOperators = () -> 6;

    private OtConfig() {
    }

    public static void register() {
        BarelyCoreConfigs.Builder b = BarelyCoreConfigs.builder(ModInfo.ID, BarelyCoreConfigs.Side.SYNCED, "ot-common.toml");
        askFaction = b.comment("Show the faction screen to a player of no faction who joins.").define("askFactionOnJoin", true);
        changeScrip = b.comment("What changing faction costs with Operator's Exchange, in scrip.").define("changeFactionScrip", 3000, 0, 1_000_000);
        changeEmeralds = b.comment("What it costs without, in emeralds.").define("changeFactionEmeralds", 64, 0, 2304);
        bossChance = b.comment("How often bosses, snipers and the Black Guard are there, as a factor on each map's own chance. 0 turns them off.").define("bossChance", 1.0, 0.0, 10.0);
        safehouse = b.comment("Every player's own Safehouse. Off for servers that only want raids.").define("safehouse", true);
        maxRaidPlayers = b.comment("How many players can be in raids on this server at once. Squads beyond it wait.").define("maxPlayersInRaids", 20, 1, 1000);
        raidClockRate = b.comment("Game minutes of raid time that pass in a real minute. 0 stops the clock.").define("raidClockMinutesPerMinute", 7, 0, 720);
        insureScrip = b.comment("What insuring one item costs with Operator's Exchange, in scrip.").define("insureItemScrip", 200, 0, 1_000_000);
        insureEmeralds = b.comment("What it costs without, in emeralds.").define("insureItemEmeralds", 2, 0, 2304);
        insuranceMinutes = b.comment("Real minutes after a raid before insured gear can be claimed.").define("insuranceReturnMinutes", 10, 0, 10080);
        scavCooldownMinutes = b.comment("Real minutes between a player's scav runs.").define("scavRunCooldownMinutes", 20, 0, 10080);
        aiOperators = b.comment("The most operators the computer plays in a raid, in places no player took. Not on maps without PvP. 0 turns them off.").define("aiOperators", 6, 0, 40);
        b.register();
    }
}
