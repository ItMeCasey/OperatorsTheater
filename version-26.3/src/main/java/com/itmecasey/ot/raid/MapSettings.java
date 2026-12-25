package com.itmecasey.ot.raid;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;
import net.minecraft.world.phys.Vec3;

/**
 * How raids on a map work, from {@code data/<namespace>/raid_settings/<map>.json}. Positions count from the lowest corner of the map; the
 * height is the real one.
 */
public record MapSettings(int minutes, int squads, int squadSize, int players, int countdown, boolean pvp, boolean friendlyFire, List<Spawn> spawns, List<Extract> extracts, List<Lock> locks) {
    public static final Codec<MapSettings> CODEC = RecordCodecBuilder.create(i -> i.group(
        Codec.intRange(1, 1440).fieldOf("minutes").forGetter(MapSettings::minutes),
        Codec.intRange(1, 100).optionalFieldOf("squads", 1).forGetter(MapSettings::squads),
        Codec.intRange(1, 20).optionalFieldOf("squad_size", 4).forGetter(MapSettings::squadSize),
        Codec.intRange(1, 1000).optionalFieldOf("players", 1000).forGetter(MapSettings::players),
        Codec.intRange(0, 600).optionalFieldOf("countdown", 15).forGetter(MapSettings::countdown),
        Codec.BOOL.optionalFieldOf("pvp", true).forGetter(MapSettings::pvp),
        Codec.BOOL.optionalFieldOf("friendly_fire", true).forGetter(MapSettings::friendlyFire),
        Spawn.CODEC.listOf(1, 1000).fieldOf("spawns").forGetter(MapSettings::spawns),
        Extract.CODEC.listOf(1, 100).fieldOf("extracts").forGetter(MapSettings::extracts),
        Lock.CODEC.listOf().optionalFieldOf("locks", List.of()).forGetter(MapSettings::locks)
    ).apply(i, MapSettings::new));

    /** A locked door, the lower of its two blocks, and the key that opens it. {@code chance} is that the key lies somewhere in a raid. */
    public record Lock(BlockPos at, Item key, float chance) {
        static final Codec<Lock> CODEC = RecordCodecBuilder.create(i -> i.group(
            BlockPos.CODEC.fieldOf("at").forGetter(Lock::at),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("key").forGetter(Lock::key),
            Codec.floatRange(0, 1).optionalFieldOf("chance", 0.5f).forGetter(Lock::chance)
        ).apply(i, Lock::new));
    }

    /** Where a squad starts. */
    public record Spawn(Vec3 pos, float yaw) {
        static final Codec<Spawn> CODEC = RecordCodecBuilder.create(i -> i.group(
            Vec3.CODEC.fieldOf("pos").forGetter(Spawn::pos),
            Codec.FLOAT.optionalFieldOf("yaw", 0f).forGetter(Spawn::yaw)
        ).apply(i, Spawn::new));
    }

    /**
     * A way out: stand between the two corners for some seconds. It can be open only in some raids, need a lever elsewhere to be on, need a
     * key that is carried and kept, or need a price, after which it leaves once with everybody in it.
     */
    public record Extract(String id, BlockPos from, BlockPos to, int seconds, float chance, Optional<BlockPos> lever, Optional<Item> key, Optional<Price> price) {
        static final Codec<Extract> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("id").forGetter(Extract::id),
            BlockPos.CODEC.fieldOf("from").forGetter(Extract::from),
            BlockPos.CODEC.fieldOf("to").forGetter(Extract::to),
            Codec.intRange(0, 600).optionalFieldOf("seconds", 7).forGetter(Extract::seconds),
            Codec.floatRange(0, 1).optionalFieldOf("chance", 1f).forGetter(Extract::chance),
            BlockPos.CODEC.optionalFieldOf("lever").forGetter(Extract::lever),
            BuiltInRegistries.ITEM.byNameCodec().optionalFieldOf("key").forGetter(Extract::key),
            Price.CODEC.optionalFieldOf("price").forGetter(Extract::price)
        ).apply(i, Extract::new));

        /** The position is counted from the corner of the map. */
        boolean contains(Vec3 at) {
            return at.x >= Math.min(from.getX(), to.getX()) && at.x < Math.max(from.getX(), to.getX()) + 1
                && at.y >= Math.min(from.getY(), to.getY()) && at.y < Math.max(from.getY(), to.getY()) + 1
                && at.z >= Math.min(from.getZ(), to.getZ()) && at.z < Math.max(from.getZ(), to.getZ()) + 1;
        }

        Vec3 middle() {
            return new Vec3((from.getX() + to.getX() + 1) / 2.0, Math.min(from.getY(), to.getY()), (from.getZ() + to.getZ() + 1) / 2.0);
        }
    }

    /** What a way out costs: the item, or with Operator's Exchange installed this much of its money where {@code scrip} says so. */
    public record Price(Item item, int count, int scrip) {
        static final Codec<Price> CODEC = RecordCodecBuilder.create(i -> i.group(
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(Price::item),
            Codec.intRange(1, 1000).optionalFieldOf("count", 1).forGetter(Price::count),
            Codec.intRange(0, 1000000).optionalFieldOf("scrip", 0).forGetter(Price::scrip)
        ).apply(i, Price::new));
    }
}
