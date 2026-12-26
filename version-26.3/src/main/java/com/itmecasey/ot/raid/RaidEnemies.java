package com.itmecasey.ot.raid;

import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.itmecasey.ot.OtConfig;
import com.itmecasey.ot.OtContent;
import com.itmecasey.ot.enemy.Enemies;
import com.itmecasey.ot.enemy.Fighter;
import com.itmecasey.ot.enemy.Operator;
import com.itmecasey.ot.enemy.Soldier;
import com.itmecasey.ot.faction.Group;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.io.Reader;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.sounds.SoundSource;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

/**
 * The people in a raid. Where they are is drawn when it opens: near places for loot and unused starts, away from the squads and from each other. Those who guard something are where the good loot is. A band
 * appears once a player comes within reach and its chunk runs, long before anybody could see it.
 * As they fall, others come: never near a player, and never where one can see it.
 */
final class RaidEnemies {
    /** No band is closer than this to where a squad starts. */
    static final double FROM_START = 40;
    /** Minimum distance from any player when spawning replacement strays. */
    static final double RESPAWN_MIN_DIST = 64.0;
    private static final double APART = 28;
    private static final double WAKE = 112;
    /** AI PMCs wake from further away so distant fighting can be heard across the map. */
    private static final double WAKE_OPERATORS = 256.0;
    /** Around a player there are always some within this distance. */
    static final double AROUND = 112.0;
    /** How far they stray from their place while nothing happens. */
    private static final int HOME = 18;

    /** A squad on its round walks this far from its post, and as many places in a row. */
    private static final double ROUND = 26;
    /** One that goes from place to place for loot walks this far. */
    private static final double LONG_ROUND = 60;
    private static final int CORNERS = 4;
    /** In this order they choose where to begin. Whoever comes later keeps away from those before. */
    private static final List<Group> ORDER = List.of(Group.WARDENS, Group.CROWS, Group.STRAYS);
    /** Two squads that guard something are at least this far apart. */
    private static final double POSTS = 60;

    /**
     * How many of a group a raid has, from {@code data/<namespace>/raid_enemies/<map>.json}.
     *
     * @param least the fewest when it opens
     * @param most the most when it opens
     * @param small the fewest who stay together
     * @param band the most who stay together
     * @param around how many there are around each player at any time. With 0 the whole map is filled up again instead
     * @param respawn seconds between two bands that come for the fallen, 0 for never
     * @param places the kinds of places they are at, such as barracks, or of containers they guard, such as weapon_crate. Empty for anywhere
     * @param arrives for a squad that is not there when the raid opens but comes in later, if at all
     */
    record Strength(int least, int most, int small, int band, int around, int respawn, List<String> places, Optional<Arrival> arrives) {
        static final Codec<Strength> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(0, 200).fieldOf("least").forGetter(Strength::least),
            Codec.intRange(0, 200).fieldOf("most").forGetter(Strength::most),
            Codec.intRange(1, 10).optionalFieldOf("small", 1).forGetter(Strength::small),
            Codec.intRange(1, 10).optionalFieldOf("band", 3).forGetter(Strength::band),
            Codec.intRange(0, 50).optionalFieldOf("around", 6).forGetter(Strength::around),
            Codec.intRange(0, 3600).optionalFieldOf("respawn", 15).forGetter(Strength::respawn),
            Codec.STRING.listOf().optionalFieldOf("places", List.of()).forGetter(Strength::places),
            Arrival.CODEC.optionalFieldOf("arrives").forGetter(Strength::arrives)
        ).apply(i, Strength::new));

        int size(Random random) {
            return Math.min(small, band) + random.nextInt(Math.abs(band - small) + 1);
        }

        /** The size of the next band out of so many, so that the last one is not smaller than the others. */
        int part(int left, Random random) {
            int count = Math.min(left, size(random));
            return left == count || left - count >= small ? count : left - small >= small ? left - small : left;
        }
    }

    /**
     * @param chance that they come at all
     * @param from the earliest minute of the raid
     * @param until the latest
     * @param at where they can walk in, from the corner of the map
     */
    record Arrival(float chance, int from, int until, List<Vec3> at) {
        static final Codec<Arrival> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.floatRange(0, 1).fieldOf("chance").forGetter(Arrival::chance),
            Codec.intRange(0, 600).optionalFieldOf("from", 0).forGetter(Arrival::from),
            Codec.intRange(0, 600).optionalFieldOf("until", 0).forGetter(Arrival::until),
            Vec3.CODEC.listOf(1, 16).fieldOf("at").forGetter(Arrival::at)
        ).apply(i, Arrival::new));
    }

    /** Some who stay together, not there yet. */
    record Band(Group group, Vec3 at, int count, int first) {
        Band(Group group, Vec3 at, int count) {
            this(group, at, count, 0);
        }

    }

    /** What is known about one group in this raid. */
    private static final class Crowd {
        final Strength strength;
        /** How many there were to begin with. */
        final int full;
        /** Those who are out there, whether their chunk is loaded or not. */
        final Set<UUID> alive = new HashSet<>();

        Crowd(Strength strength, int full) {
            this.strength = strength;
            this.full = full;
        }
    }

    final List<Band> waiting = new ArrayList<>();
    private final Raid raid;
    private final Map<Group, Crowd> crowds = new EnumMap<>(Group.class);
    /** The ticks the raid has left when the Black Guard comes, -1 when it does not. */
    private int arrival = -1;

    RaidEnemies(Raid raid) {
        this.raid = raid;
        Random random = new Random(raid.level.getRandom().nextLong());
        Map<String, Strength> found = Loader.all.getOrDefault(raid.map, Map.of());
        for (Group boss : EnumSet.range(Group.FOREMAN, Group.CONDUCTOR)) {
            boss(boss, found, random);
        }
        for (Group group : ORDER) {
            Strength strength = found.get(group.id());
            if (strength != null && strength.most > 0) {
                Crowd crowd = new Crowd(strength, (int) Math.round(random.nextInt(strength.least, Math.max(strength.least, strength.most) + 1) * OtConfig.enemyNumbers.get()));
                crowds.put(group, crowd);
                List<Vec3> places = places(strength);
                Collections.shuffle(places, random);
                int left = crowd.full;
                for (Vec3 place : places) {
                    if (left == 0) {
                        break;
                    }
                    if (raid.members.values().stream().noneMatch(member -> member.start.distanceTo(place) < FROM_START) && room(group, place)) {
                        int count = strength.part(left, random);
                        waiting.add(new Band(group, place, count));
                        left -= count;
                    }
                }
            }
        }
        expect(found, random);
        perch(found, random);
        operators(random);
    }

    /** Small squads of computer operators at starts no player's squad took, as many as the raid has places left. */
    private void operators(Random random) {
        MapSettings settings = raid.settings;
        int places = Math.min(settings.players(), settings.squads() * settings.squadSize());
        int left = settings.pvp() ? Math.min(OtConfig.aiOperators.get(), places - raid.members.size()) : 0;
        if (left <= 0) {
            return;
        }
        crowds.put(Group.OPERATORS, new Crowd(new Strength(0, left, 1, 3, 0, 0, List.of(), Optional.empty()), left));
        List<Vec3> starts = new ArrayList<>(settings.spawns().stream().map(MapSettings.Spawn::pos)
            .filter(start -> raid.members.values().stream().noneMatch(member -> member.start.distanceTo(start) < FROM_START)).toList());
        Collections.shuffle(starts, random);
        for (Vec3 start : starts) {
            if (left <= 0) {
                break;
            }
            int count = Math.min(left, 1 + random.nextInt(Math.min(3, settings.squadSize())));
            waiting.add(new Band(Group.OPERATORS, start, count));
            left -= count;
        }
    }

    /** Some places all over the map, each the nearest to the one before. */
    private List<BlockPos> roam(Vec3 from) {
        List<Vec3> all = places(new Strength(0, 0, 1, 1, 0, 0, List.of(), Optional.empty()));
        Collections.shuffle(all, new Random(raid.level.getRandom().nextLong()));
        List<Vec3> chosen = new ArrayList<>(all.stream().limit(CORNERS * 2).map(raid::world).toList());
        List<BlockPos> walk = new ArrayList<>();
        for (Vec3 at = from; !chosen.isEmpty(); ) {
            Vec3 here = at;
            at = chosen.stream().min(Comparator.comparingDouble(here::distanceToSqr)).orElseThrow();
            chosen.remove(at);
            walk.add(BlockPos.containing(at));
        }
        return walk;
    }

    /** Gives an operator the way out they make for: one that is always open, some way into the raid. */
    private void leaving(Operator operator, long after) {
        List<MapSettings.Extract> open = raid.settings.extracts().stream()
            .filter(way -> way.chance() >= 1 && way.lever().isEmpty() && way.key().isEmpty() && way.price().isEmpty()).toList();
        if (!open.isEmpty()) {
            operator.leaveBy(BlockPos.containing(raid.world(open.get(raid.level.getRandom().nextInt(open.size())).middle())), raid.level.getGameTime() + after);
        }
    }

    private double bosses() {
        return OtConfig.bossChance.get() * (raid.dark() ? raid.night.bosses() * OtConfig.nightBosses.get() : 1);
    }

    /** Draws whether the boss of this map is at home. */
    private void boss(Group group, Map<String, Strength> found, Random random) {
        Strength strength = found.get(group.id());
        if (strength != null && strength.arrives.isPresent() && random.nextFloat() < strength.arrives.get().chance * bosses()) {
            List<Vec3> at = strength.arrives.get().at;
            int count = random.nextInt(strength.least, Math.max(strength.least, strength.most) + 1);
            crowds.put(group, new Crowd(strength, count));
            if (group == Group.CHURCH) {
                // she is in the tower, he below in the tunnel
                waiting.add(new Band(group, at.get(0), 1, 0));
                waiting.add(new Band(group, at.get(Math.min(1, at.size() - 1)), 1, 1));
            } else {
                waiting.add(new Band(group, at.get(random.nextInt(at.size())), count));
            }
        }
    }

    /** Draws whether snipers are out, and which of the high spots they have taken, one to a spot. */
    private void perch(Map<String, Strength> found, Random random) {
        Strength strength = found.get(Group.HUNTERS.id());
        if (strength != null && strength.arrives.isPresent() && random.nextFloat() < strength.arrives.get().chance * bosses()) {
            List<Vec3> spots = new ArrayList<>(strength.arrives.get().at);
            Collections.shuffle(spots, random);
            int count = Math.min(spots.size(), random.nextInt(strength.least, Math.max(strength.least, strength.most) + 1));
            crowds.put(Group.HUNTERS, new Crowd(strength, count));
            spots.subList(0, count).forEach(spot -> waiting.add(new Band(Group.HUNTERS, spot, 1)));
        }
    }

    /** Draws whether and when the Black Guard comes. */
    private void expect(Map<String, Strength> found, Random random) {
        Strength strength = found.get(Group.BLACK_GUARD.id());
        if (strength != null && strength.arrives.isPresent() && random.nextFloat() < strength.arrives.get().chance * bosses()) {
            Arrival arrives = strength.arrives.get();
            int after = arrives.from * 1200 + random.nextInt(Math.max(0, arrives.until - arrives.from) * 1200 + 1);
            arrival = Math.max(-1, raid.ticksLeft - after);
        }
    }

    /** The horn sounds, and they wait at the way in that is nearest to somebody. */
    private void arrive() {
        Strength strength = Loader.all.getOrDefault(raid.map, Map.of()).get(Group.BLACK_GUARD.id());
        List<ServerPlayer> players = players();
        if (strength == null || strength.arrives.isEmpty() || players.isEmpty()) {
            return;
        }
        Vec3 way = strength.arrives.get().at.stream().min(Comparator.comparingDouble(place -> players.stream().mapToDouble(player -> player.position().distanceToSqr(raid.world(place))).min().orElse(0))).orElseThrow();
        int count = raid.level.getRandom().nextInt(strength.least, Math.max(strength.least, strength.most) + 1);
        crowds.put(Group.BLACK_GUARD, new Crowd(strength, count));
        waiting.add(new Band(Group.BLACK_GUARD, way, count));
        players.forEach(player -> player.connection.send(new ClientboundSoundPacket(Holder.direct(Enemies.HORN), SoundSource.HOSTILE, player.getX(), player.getY(), player.getZ(), 1, 1, raid.level.getRandom().nextLong())));
    }

    private List<ServerPlayer> players() {
        return raid.level.players().stream().filter(player -> raid.members.containsKey(player.getUUID()) && !raid.members.get(player.getUUID()).done).toList();
    }

    /** Whether nobody else begins too near. */
    private boolean room(Group group, Vec3 place) {
        return waiting.stream().noneMatch(band -> band.group == group ? band.at.distanceTo(place) < (group == Group.STRAYS ? APART : POSTS) : ORDER.indexOf(band.group) < ORDER.indexOf(group) && band.at.distanceTo(place) < FROM_START);
    }

    /** Where somebody could be, from the corner of the map. Loot is only put where players can get to. */
    List<Vec3> places(Strength strength) {
        boolean anywhere = strength.places.isEmpty();
        List<Vec3> places = new ArrayList<>(anywhere ? raid.settings.spawns().stream().map(MapSettings.Spawn::pos).toList() : List.of());
        LootSpots spots = Markers.loot(raid.level.getServer(), raid.map);
        if (spots != null) {
            spots.containers().stream().filter(spot -> !spot.block() && (anywhere || strength.places.contains(spot.place()) || strength.places.contains(spot.kind()))).forEach(spot -> places.add(Vec3.atBottomCenterOf(spot.pos())));
            spots.loose().stream().filter(spot -> anywhere || strength.places.contains(spot.place())).forEach(spot -> places.add(spot.pos()));
        }
        return places;
    }

    /** Somebody of a raid in this level is dead. */
    void fell(UUID fighter) {
        crowds.values().forEach(crowd -> crowd.alive.remove(fighter));
    }

    void tick() {
        if (raid.ticksLeft == arrival) {
            arrive();
        }
        List<Group> more = crowds.entrySet().stream().filter(e -> e.getValue().strength.respawn > 0 && e.getKey().ordinal() < Group.FOREMAN.ordinal() && raid.ticksLeft % (int) Math.max(20, e.getValue().strength.respawn * 20 * OtConfig.enemyRespawn.get()) == 0).map(Map.Entry::getKey).toList();
        if (more.isEmpty() && (raid.ticksLeft % 10 != 0 || waiting.isEmpty())) {
            return;
        }
        List<ServerPlayer> players = players();
        for (Band band : List.copyOf(waiting)) {
            Vec3 at = raid.world(band.at);
            double wake = band.group == Group.OPERATORS ? WAKE_OPERATORS : WAKE;
            if (players.stream().anyMatch(player -> player.position().subtract(at).horizontalDistance() < wake) && raid.level.isPositionEntityTicking(BlockPos.containing(at))) {
                // with no room for them they wait on, instead of being lost for the raid
                if (appear(band.group, at, band.count, band.first, List.of()) > 0) {
                    waiting.remove(band);
                }
            }
        }
        for (Group group : more) {
            if (crowds.get(group).strength.around > 0) {
                players.forEach(player -> refill(group, player, players));
            } else {
                relieve(group, players);
            }
        }
    }

    /** How many of a group are around a player, or about to be. */
    int around(Group group, ServerPlayer player) {
        return raid.level.getEntitiesOfClass(Fighter.class, player.getBoundingBox().inflate(AROUND, 200, AROUND), one -> one.group() == group && one.isAlive() && near(player, one.position())).size()
            + waiting.stream().filter(band -> band.group == group && near(player, raid.world(band.at))).mapToInt(Band::count).sum();
    }

    /** How many of a group are on the map, or will be once somebody comes near. */
    int left(Group group) {
        return crowds.containsKey(group) ? crowds.get(group).alive.size() + waiting.stream().filter(band -> band.group == group).mapToInt(Band::count).sum() : 0;
    }

    private static boolean near(ServerPlayer player, Vec3 at) {
        return player.position().subtract(at).horizontalDistance() < AROUND;
    }

    /** One more band when there are too few around this player. */
    private void refill(Group group, ServerPlayer player, List<ServerPlayer> players) {
        Strength strength = crowds.get(group).strength;
        int missing = (int) Math.round(strength.around * OtConfig.enemiesNear.get()) - around(group, player);
        if (missing <= 0) {
            return;
        }
        Random random = new Random(raid.level.getRandom().nextLong());
        List<Vec3> places = new ArrayList<>(places(strength).stream().map(raid::world).filter(at -> near(player, at)).toList());
        Collections.shuffle(places, random);
        for (Vec3 at : places) {
            if (raid.level.isPositionEntityTicking(BlockPos.containing(at)) && players.stream().noneMatch(other -> other.position().distanceTo(at) < RESPAWN_MIN_DIST) && !guarded(group, at)
                && appear(group, at, Math.min(missing, strength.size(random)), 0, players) > 0) {
                return;
            }
        }
    }

    /** Whether a squad of another group is near it. */
    private boolean guarded(Group group, Vec3 at) {
        return waiting.stream().anyMatch(band -> band.group != group && raid.world(band.at).distanceTo(at) < FROM_START)
            || !raid.level.getEntitiesOfClass(Soldier.class, AABB.ofSize(at, FROM_START * 2, 20, FROM_START * 2), one -> one.isAlive() && one.group() != group).isEmpty();
    }

    /** A new squad for one that fell, at a place nobody is near. It waits there like those from the beginning. */
    private void relieve(Group group, List<ServerPlayer> players) {
        Crowd crowd = crowds.get(group);
        int missing = crowd.full - left(group);
        if (missing < crowd.strength.small) {
            return;
        }
        Random random = new Random(raid.level.getRandom().nextLong());
        List<Vec3> places = places(crowd.strength);
        Collections.shuffle(places, random);
        for (Vec3 place : places) {
            Vec3 at = raid.world(place);
            if (players.stream().noneMatch(player -> near(player, at)) && room(group, place)
                && raid.level.getEntitiesOfClass(Fighter.class, AABB.ofSize(at, POSTS, 30, POSTS), one -> one.group() == group && one.isAlive()).isEmpty()) {
                waiting.add(new Band(group, place, Math.min(missing, crowd.strength.size(random))));
                return;
            }
        }
    }

    /** Whether nothing solid is between a player and somebody standing there, wherever they look. */
    static boolean sees(ServerPlayer player, Vec3 place) {
        return Stream.of(.3, 1.7).anyMatch(up -> player.level().clip(new ClipContext(player.getEyePosition(), place.add(0, up, 0), ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, player))
            .getType() == HitResult.Type.MISS);
    }

    /** Puts a band there, except where one of {@code hidden} could see them come. Returns how many came. */
    private int appear(Group group, Vec3 at, int count, int first, List<ServerPlayer> hidden) {
        ServerLevel level = raid.level;
        UUID squad = UUID.randomUUID();
        double wide = (group == Group.CROWS ? LONG_ROUND : ROUND) * (raid.dark() ? raid.night.round() : 1);
        // every second squad of Wardens stands guard
        // the squad leaves together, somewhere past the middle of the raid
        long stays = (long) (raid.duration * (.4 + level.getRandom().nextDouble() * .4));
        List<BlockPos> round = group == Group.OPERATORS ? roam(at) : group == Group.BLACK_GUARD ? sweep(at) : group == Group.CROWS || group == Group.WARDENS && level.getRandom().nextDouble() < (raid.dark() ? raid.night.patrols() : .5) ? round(at, wide) : List.of();
        for (int came = 0; came < count; came++) {
            Vec3 place = stand(level, at);
            if (place == null || hidden.stream().anyMatch(player -> sees(player, place))) {
                return came;
            }
            // a boss comes first, then those who guard him
            Fighter fighter = member(group, first + came).create(level, EntitySpawnReason.EVENT);
            fighter.snapTo(place.x, place.y, place.z, level.getRandom().nextFloat() * 360, 0);
            fighter.setYHeadRot(fighter.getYRot());
            fighter.finalizeSpawn(level, level.getCurrentDifficultyAt(BlockPos.containing(place)), EntitySpawnReason.EVENT, null);
            fighter.setHomeTo(BlockPos.containing(place), round.isEmpty() ? HOME : (int) wide + 8);
            if (fighter instanceof Soldier soldier) {
                soldier.join(squad, round);
            }
            if (fighter instanceof Operator operator) {
                leaving(operator, stays);
            }
            double health = group.ordinal() >= Group.FOREMAN.ordinal() ? OtConfig.bossHealth.get() : OtConfig.enemyHealth.get();
            AttributeInstance most = fighter.getAttribute(Attributes.MAX_HEALTH);
            if (health != 1 && most != null) {
                most.setBaseValue(most.getBaseValue() * health);
                fighter.setHealth(fighter.getMaxHealth());
            }
            level.addFreshEntity(fighter);
            crowds.get(group).alive.add(fighter.getUUID());
        }
        return count;
    }

    private static EntityType<? extends Fighter> type(Group group) {
        return switch (group) {
            case STRAYS -> OtContent.STRAY;
            case WARDENS -> OtContent.WARDEN;
            case CROWS -> OtContent.CROW;
            case BLACK_GUARD -> OtContent.BLACK_GUARD;
            case HUNTERS -> OtContent.HUNTER;
            case FOREMAN -> OtContent.FOREMAN;
            case MARLOWES -> OtContent.JACK;
            case VARGA -> OtContent.VARGA;
            case CHURCH -> OtContent.WIDOW;
            case POWDERMAN -> OtContent.POWDERMAN;
            case CONDUCTOR -> OtContent.CONDUCTOR;
            case OPERATORS -> OtContent.OPERATOR;
        };
    }

    /** Where those who came in go: places all over the map, the nearest to the way in first. */
    private List<BlockPos> sweep(Vec3 from) {
        List<Vec3> spawns = new ArrayList<>(raid.settings.spawns().stream().map(MapSettings.Spawn::pos).map(raid::world).toList());
        Collections.shuffle(spawns, new Random(raid.level.getRandom().nextLong()));
        return spawns.stream().limit(CORNERS).sorted(Comparator.comparingDouble(from::distanceToSqr)).map(BlockPos::containing).toList();
    }

    /** Who is at this place of a band. A boss comes first, then those who are with them. */
    private static EntityType<? extends Fighter> member(Group group, int place) {
        return place == 0 ? type(group) : switch (group) {
            case FOREMAN -> OtContent.FOREMAN_GUARD;
            case MARLOWES -> place == 1 ? OtContent.RUTH : OtContent.DEAN;
            case VARGA -> OtContent.VARGA_GUARD;
            case CHURCH -> OtContent.SEXTON;
            default -> type(group);
        };
    }

    /** Some places around a post on about the same height, in the order of a walk around it. Empty when there are not enough. */
    private List<BlockPos> round(Vec3 post, double wide) {
        List<Vec3> near = new ArrayList<>(raid.settings.spawns().stream().map(MapSettings.Spawn::pos).toList());
        LootSpots spots = Markers.loot(raid.level.getServer(), raid.map);
        if (spots != null) {
            spots.containers().stream().filter(spot -> !spot.block()).forEach(spot -> near.add(Vec3.atBottomCenterOf(spot.pos())));
        }
        List<Vec3> found = new ArrayList<>();
        Collections.shuffle(near, new Random(raid.level.getRandom().nextLong()));
        for (Vec3 place : near) {
            Vec3 at = raid.world(place);
            double far = at.subtract(post).horizontalDistance();
            if (found.size() < CORNERS && far > 8 && far < wide && Math.abs(at.y - post.y) < 3 && found.stream().allMatch(other -> other.distanceTo(at) > wide / 3) && raid.level.isLoaded(BlockPos.containing(at)) && stand(raid.level, at) != null) {
                found.add(stand(raid.level, at));
            }
        }
        found.sort(Comparator.comparingDouble(at -> Math.atan2(at.z - post.z, at.x - post.x)));
        return found.size() < 2 ? List.of() : found.stream().map(BlockPos::containing).toList();
    }

    /** The nearest place with a floor and room for a person that nobody else stands in. Null when there is none. */
    static @Nullable Vec3 stand(ServerLevel level, Vec3 at) {
        BlockPos middle = BlockPos.containing(at.add(0, .1, 0));
        for (BlockPos pos : BlockPos.betweenClosedStream(middle.offset(-6, -2, -6), middle.offset(6, 2, 6)).map(BlockPos::immutable).sorted(Comparator.comparingDouble(middle::distSqr)).toList()) {
            for (double up : new double[] {0, .5}) {
                Vec3 place = Vec3.atBottomCenterOf(pos).add(0, up, 0);
                AABB body = OtContent.STRAY.getDimensions().makeBoundingBox(place);
                if (level.noCollision(body) && !level.noCollision(body.move(0, -.1, 0)) && !level.containsAnyLiquid(body) && level.getEntitiesOfClass(Fighter.class, body).isEmpty()) {
                    return place;
                }
            }
        }
        return null;
    }

    static final class Loader extends SimplePreparableReloadListener<Map<Identifier, Map<String, Strength>>> {
        private static final Logger LOG = LogUtils.getLogger();
        private static final FileToIdConverter FILES = FileToIdConverter.json("raid_enemies");
        private static final Codec<Map<String, Strength>> CODEC = Codec.unboundedMap(Codec.STRING, Strength.CODEC);
        static volatile Map<Identifier, Map<String, Strength>> all = Map.of();

        @Override
        protected Map<Identifier, Map<String, Strength>> prepare(ResourceManager manager, ProfilerFiller profiler) {
            Map<Identifier, Map<String, Strength>> found = new TreeMap<>();
            FILES.listMatchingResources(manager).forEach((file, resource) -> {
                try (Reader reader = resource.openAsReader()) {
                    CODEC.parse(JsonOps.INSTANCE, JsonParser.parseReader(reader))
                        .resultOrPartial(problem -> LOG.error("Raid enemies {}: {}", file, problem)).ifPresent(enemies -> found.put(FILES.fileToId(file), enemies));
                } catch (IOException | JsonParseException e) {
                    LOG.error("Raid enemies {} cannot be read", file, e);
                }
            });
            return found;
        }

        @Override
        protected void apply(Map<Identifier, Map<String, Strength>> found, ResourceManager manager, ProfilerFiller profiler) {
            all = found;
        }
    }
}
