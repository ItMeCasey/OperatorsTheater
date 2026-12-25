package com.itmecasey.ot;

import com.itmecasey.barelycore.api.config.BarelyCoreConfigs;
import com.itmecasey.ot.safehouse.Home;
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

    public static Supplier<Double> raidLength = () -> 1.0;
    public static Supplier<Double> countdown = () -> 1.0;
    public static Supplier<Double> lootAmount = () -> 1.0;
    public static Supplier<Double> keyChance = () -> 1.0;
    public static Supplier<Double> extractTime = () -> 1.0;
    public static Supplier<Double> extractPrice = () -> 1.0;
    public static Supplier<Double> extractChance = () -> 1.0;
    public static Supplier<Double> enemyNumbers = () -> 1.0;
    public static Supplier<Double> enemiesNear = () -> 1.0;
    public static Supplier<Double> enemyRespawn = () -> 1.0;
    public static Supplier<Double> enemyAccuracy = () -> 1.0;
    public static Supplier<Double> enemyReaction = () -> 1.0;
    public static Supplier<Double> enemySight = () -> 1.0;
    public static Supplier<Double> enemyHealth = () -> 1.0;
    public static Supplier<Double> bossHealth = () -> 1.0;
    public static Supplier<Double> nightSight = () -> 1.0;
    public static Supplier<Double> nightGoggles = () -> 1.0;
    public static Supplier<Double> nightFlashlights = () -> 1.0;
    public static Supplier<Double> nightLasers = () -> 1.0;
    public static Supplier<Double> nightBosses = () -> 1.0;
    public static Supplier<Double> nightLoot = () -> 1.0;
    public static Supplier<Double> nightExperience = () -> 1.0;
    public static Supplier<Double> fogDistance = () -> 1.0;
    public static Supplier<Double> weatherSight = () -> 1.0;
    public static Supplier<Double> weatherHearing = () -> 1.0;
    public static Supplier<Double> lightningRate = () -> 1.0;
    public static Supplier<Double> lightningFlash = () -> 1.0;
    public static Supplier<Double> skillExperience = () -> 1.0;
    public static Supplier<Double> skillBonus = () -> 1.0;
    public static Supplier<Double> buildTime = () -> 1.0;
    public static Supplier<Double> craftTime = () -> 1.0;
    public static Supplier<Double> tripTime = () -> 1.0;
    public static Supplier<Double> fuelTime = () -> 1.0;
    public static Supplier<Integer> weatherChangeMin = () -> 4;
    public static Supplier<Integer> weatherChangeMax = () -> 9;
    public static Supplier<Integer> trainingDayHours = () -> 20;


    public static Supplier<Boolean> hearing = () -> true;
    public static Supplier<Boolean> distantSounds = () -> true;
    public static Supplier<Integer> rifleShot = () -> 1500;
    public static Supplier<Integer> pistolShot = () -> 800;
    public static Supplier<Integer> shotgunShot = () -> 1200;
    public static Supplier<Integer> heavyShot = () -> 2500;
    public static Supplier<Integer> suppressedShot = () -> 300;
    public static Supplier<Integer> subsonicShot = () -> 80;
    public static Supplier<Integer> explosionNoise = () -> 2000;
    public static Supplier<Integer> footstepNoise = () -> 20;
    public static Supplier<Integer> doorNoise = () -> 40;
    public static Supplier<Integer> glassNoise = () -> 70;
    public static Supplier<Integer> flareNotice = () -> 100;
    public static Supplier<Integer> alertOthers = () -> 32;
    public static Supplier<Integer> nearSearchers = () -> 12;
    public static Supplier<Integer> middleSearchers = () -> 3;
    public static Supplier<Integer> alertSeconds = () -> 60;
    public static Supplier<Double> sprintNoise = () -> 2.0;
    public static Supplier<Double> nearBand = () -> 0.25;
    public static Supplier<Double> middleBand = () -> 0.6;
    public static Supplier<Double> wallMuffle = () -> 0.5;
    public static Supplier<Double> indoorMuffle = () -> 0.4;
    public static Supplier<Double> undergroundMuffle = () -> 0.15;
    public static Supplier<Double> thunderCover = () -> 0.25;
    public static Supplier<Double> distantVolume = () -> 1.0;

    public static Supplier<Double> windStrength = () -> 1.0;

    public static Supplier<Boolean> screenDroplets = () -> true;
    public static Supplier<Double> dropletStrength = () -> 1.0;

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
        b.push("raids");
        raidLength = factor(b, "raidLength", 0.1, 10.0);
        countdown = factor(b, "lobbyCountdown", 0.0, 10.0);
        lootAmount = factor(b, "lootAmount", 0.0, 10.0);
        keyChance = factor(b, "lockedRoomKeys", 0.0, 10.0);
        extractTime = factor(b, "extractTime", 0.0, 10.0);
        extractPrice = factor(b, "extractPrice", 0.0, 10.0);
        extractChance = factor(b, "extractChance", 0.0, 10.0);
        b.pop();
        b.push("enemies");
        enemyNumbers = factor(b, "enemyNumbers", 0.0, 5.0);
        enemiesNear = factor(b, "enemiesNearPlayers", 0.0, 5.0);
        enemyRespawn = factor(b, "enemyRespawnDelay", 0.1, 10.0);
        enemyAccuracy = factor(b, "enemyAccuracy", 0.1, 10.0);
        enemyReaction = factor(b, "enemyReactionTime", 0.1, 10.0);
        enemySight = factor(b, "enemySight", 0.1, 4.0);
        enemyHealth = factor(b, "enemyHealth", 0.1, 10.0);
        bossHealth = factor(b, "bossHealth", 0.1, 10.0);
        b.pop();
        b.push("hearing");
        hearing = b.define("hearing", true);
        distantSounds = b.define("distantSounds", true);
        rifleShot = b.define("rifleShotBlocks", 1500, 0, 10000);
        pistolShot = b.define("pistolShotBlocks", 800, 0, 10000);
        shotgunShot = b.define("shotgunShotBlocks", 1200, 0, 10000);
        heavyShot = b.define("heavyShotBlocks", 2500, 0, 10000);
        suppressedShot = b.define("suppressedShotBlocks", 300, 0, 10000);
        subsonicShot = b.define("subsonicShotBlocks", 80, 0, 10000);
        explosionNoise = b.define("explosionNoiseBlocks", 2000, 0, 10000);
        footstepNoise = b.define("footstepNoiseBlocks", 20, 0, 256);
        doorNoise = b.define("doorNoiseBlocks", 40, 0, 1000);
        glassNoise = b.define("glassNoiseBlocks", 70, 0, 1000);
        flareNotice = b.define("flareNoticeBlocks", 100, 0, 256);
        alertOthers = b.define("alertOthersBlocks", 32, 0, 256);
        nearSearchers = b.define("nearSearchers", 12, 0, 100);
        middleSearchers = b.define("middleSearchers", 3, 0, 100);
        alertSeconds = b.define("alertSeconds", 60, 0, 3600);
        sprintNoise = b.define("sprintNoise", 2.0, 1.0, 10.0);
        nearBand = b.define("nearBand", 0.25, 0.0, 1.0);
        middleBand = b.define("middleBand", 0.6, 0.0, 1.0);
        wallMuffle = b.define("wallMuffle", 0.5, 0.0, 1.0);
        indoorMuffle = b.define("indoorMuffle", 0.4, 0.0, 1.0);
        undergroundMuffle = b.define("undergroundMuffle", 0.15, 0.0, 1.0);
        thunderCover = b.define("thunderCover", 0.25, 0.0, 1.0);
        distantVolume = b.define("distantVolume", 1.0, 0.0, 2.0);
        b.pop();
        b.push("night");
        nightSight = factor(b, "nightSight", 0.1, 4.0);
        nightGoggles = factor(b, "nightGoggles", 0.0, 10.0);
        nightFlashlights = factor(b, "nightFlashlights", 0.0, 10.0);
        nightLasers = factor(b, "nightLasers", 0.0, 10.0);
        nightBosses = factor(b, "nightBosses", 0.0, 10.0);
        nightLoot = factor(b, "nightLoot", 0.0, 10.0);
        nightExperience = factor(b, "nightExperience", 0.0, 10.0);
        b.pop();
        b.push("weather");
        fogDistance = factor(b, "fogDistance", 0.1, 10.0);
        weatherSight = factor(b, "weatherOnSight", 0.0, 3.0);
        weatherHearing = factor(b, "weatherOnHearing", 0.0, 3.0);
        lightningRate = factor(b, "lightningStrikes", 0.0, 10.0);
        lightningFlash = factor(b, "lightningFlash", 0.0, 3.0);
        windStrength = factor(b, "windStrength", 0.0, 5.0);
        screenDroplets = b.define("screenDroplets", true);
        dropletStrength = factor(b, "dropletStrength", 0.0, 2.0);
        weatherChangeMin = b.define("weatherChangeMinutesMin", 4, 1, 600);
        weatherChangeMax = b.define("weatherChangeMinutesMax", 9, 1, 600);
        b.pop();
        b.push("skills");
        skillExperience = factor(b, "skillExperience", 0.0, 100.0);
        skillBonus = factor(b, "skillBonus", 0.0, 10.0);
        b.pop();
        b.push("safehouseTimes");
        buildTime = factor(b, "buildTime", 0.0, 10.0);
        craftTime = factor(b, "craftTime", 0.0, 10.0);
        tripTime = factor(b, "scoutTripTime", 0.0, 10.0);
        fuelTime = factor(b, "fuelDuration", 0.1, 100.0);
        trainingDayHours = b.define("trainingDayHours", 20, 0, 168);
        Home.times(() -> buildTime.get(), () -> craftTime.get(), () -> tripTime.get(), () -> fuelTime.get(), () -> trainingDayHours.get());
        b.pop();
        b.register();
    }

    /** A factor on what the data says: 1 leaves it as it is. */
    private static Supplier<Double> factor(BarelyCoreConfigs.Builder b, String name, double least, double most) {
        return b.define(name, 1.0, least, most);
    }
}
