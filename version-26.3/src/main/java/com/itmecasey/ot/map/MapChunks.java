package com.itmecasey.ot.map;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.List;
import java.util.function.UnaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.level.chunk.PalettedContainerFactory;
import net.minecraft.world.level.chunk.ProtoChunk;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Packs a chunk for a map file and lays it down again somewhere else. Positions in the file count from the corner of the map. */
public final class MapChunks {
    private static final java.util.Map<String, String> LEGACY_BLOCKS = java.util.Map.of(
        "ot:rusted_plate_conex_door", "ot:gray_conex_door",
        "ot:shelf", "ot:metal_shelf",
        "ot:cash_register", "ot:reception_counter"
    );

    private MapChunks() {
    }

    /** Rewrites removed/renamed block IDs in a chunk section's palette tag before parsing (supports both 26.x "id" and legacy "Name"). */
    public static net.minecraft.nbt.Tag remapLegacyBlocks(net.minecraft.nbt.Tag blocks) {
        if (blocks instanceof CompoundTag tag) {
            tag.getListOrEmpty("palette").compoundStream().forEach(entry -> {
                for (String key : List.of("id", "Name")) {
                    String name = entry.getStringOr(key, "");
                    String replacement = LEGACY_BLOCKS.get(name);
                    if (replacement != null) {
                        entry.putString(key, replacement);
                        if (replacement.equals("ot:gray_conex_door") || replacement.equals("ot:reception_counter")) {
                            entry.remove("properties");
                            entry.remove("Properties");
                        }
                    }
                }
            });
        }
        return blocks;
    }

    /** Blocks, biomes, block entities and entities of a loaded chunk, or null when there is nothing in it. */
    static byte[] pack(ServerLevel level, LevelChunk chunk, int mapX, int mapZ) throws IOException {
        PalettedContainerFactory containers = level.palettedContainerFactory();
        int dx = -mapX * 16;
        int dz = -mapZ * 16;
        ListTag sections = new ListTag();
        LevelChunkSection[] from = chunk.getSections();
        for (int i = 0; i < from.length; i++) {
            if (!from[i].hasOnlyAir()) {
                CompoundTag section = new CompoundTag();
                section.putInt("y", chunk.getSectionYFromSectionIndex(i));
                section.put("blocks", containers.blockStatesContainerCodec().encodeStart(NbtOps.INSTANCE, from[i].getStates()).getOrThrow());
                section.put("biomes", containers.biomeContainerCodec().encodeStart(NbtOps.INSTANCE, from[i].getBiomes()).getOrThrow());
                sections.add(section);
            }
        }
        ListTag blockEntities = new ListTag();
        for (BlockPos pos : chunk.getBlockEntitiesPos()) {
            CompoundTag tag = chunk.getBlockEntityNbtForSaving(pos, level.registryAccess());
            if (tag != null) {
                blockEntities.add(moveBlock(tag, dx, dz));
            }
        }
        ListTag entities = new ListTag();
        ChunkPos at = chunk.getPos();
        AABB box = new AABB(at.getMinBlockX(), chunk.getMinY(), at.getMinBlockZ(), at.getMinBlockX() + 16, chunk.getMaxY() + 1, at.getMinBlockZ() + 16);
        for (Entity entity : level.getEntities((Entity) null, box, e -> !(e instanceof Player) && e.chunkPosition().equals(at))) {
            TagValueOutput out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            if (entity.save(out)) {
                entities.add(moveEntity(out.buildResult(), dx, dz));
            }
        }
        if (sections.isEmpty() && entities.isEmpty()) {
            return null;
        }
        CompoundTag all = new CompoundTag();
        all.put("sections", sections);
        all.put("block_entities", blockEntities);
        all.put("entities", entities);
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        NbtIo.writeCompressed(all, bytes);
        return bytes.toByteArray();
    }

    /** Runs on a chunk thread. Scenery outside of the map has no entities. */
    static void unpack(ServerLevel level, ChunkAccess chunk, byte[] packed, int mapX, int mapZ, boolean entities) throws IOException {
        CompoundTag all = NbtIo.readCompressed(new ByteArrayInputStream(packed), NbtAccounter.unlimitedHeap());
        PalettedContainerFactory containers = level.palettedContainerFactory();
        int dx = mapX * 16;
        int dz = mapZ * 16;
        LevelChunkSection[] sections = chunk.getSections();
        for (CompoundTag section : tags(all, "sections")) {
            int index = chunk.getSectionIndexFromSectionY(section.getIntOr("y", 0));
            if (index >= 0 && index < sections.length) {
                sections[index] = new LevelChunkSection(
                    containers.blockStatesContainerCodec().parse(NbtOps.INSTANCE, remapLegacyBlocks(section.get("blocks"))).getOrThrow(IOException::new),
                    containers.biomeContainerCodec().parse(NbtOps.INSTANCE, section.get("biomes")).getOrThrow(IOException::new));
            }
        }
        for (CompoundTag tag : tags(all, "block_entities")) {
            chunk.setBlockEntityNbt(moveBlock(tag, dx, dz));
        }
        if (entities && chunk instanceof ProtoChunk proto) {
            for (CompoundTag tag : tags(all, "entities")) {
                proto.addEntity(moveEntity(tag, dx, dz));
            }
        }
    }

    private static List<CompoundTag> tags(CompoundTag all, String name) {
        return all.getListOrEmpty(name).compoundStream().toList();
    }

    private static CompoundTag moveBlock(CompoundTag tag, int dx, int dz) {
        tag.putInt("x", tag.getIntOr("x", 0) + dx);
        tag.putInt("z", tag.getIntOr("z", 0) + dz);
        return tag;
    }

    /** Every copy is a new entity, so it loses its UUID. */
    private static CompoundTag moveEntity(CompoundTag tag, int dx, int dz) {
        tag.remove(Entity.TAG_UUID);
        UnaryOperator<Vec3> move = at -> at.add(dx, 0, dz);
        tag.read(Entity.TAG_POS, Vec3.CODEC).map(move).ifPresent(at -> tag.store(Entity.TAG_POS, Vec3.CODEC, at));
        // what paintings and item frames hang on
        tag.read("block_pos", BlockPos.CODEC).ifPresent(at -> tag.store("block_pos", BlockPos.CODEC, at.offset(dx, 0, dz)));
        for (CompoundTag rider : tags(tag, Entity.TAG_PASSENGERS)) {
            moveEntity(rider, dx, dz);
        }
        return tag;
    }
}
