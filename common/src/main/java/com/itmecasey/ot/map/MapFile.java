package com.itmecasey.ot.map;

import java.io.ByteArrayInputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.time.LocalDateTime;
import java.util.Map;
import java.util.TreeMap;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

/**
 * A saved map: its size in chunks and the packed data of every chunk that has something in it. One zip file, the same bytes for the same
 * map. It is never changed after it is made, so chunk threads can read it freely.
 */
public final class MapFile {
    private static final int FORMAT = 1;
    private static final String HEAD = "map";
    private static final LocalDateTime TIME = LocalDateTime.of(2000, 1, 1, 0, 0);

    private final int width;
    private final int length;
    private final Map<Integer, byte[]> chunks;

    public MapFile(int width, int length, Map<Integer, byte[]> chunks) {
        if (width < 1 || length < 1 || width > Plots.LARGEST_MAP || length > Plots.LARGEST_MAP) {
            throw new IllegalArgumentException("A map is 1 to " + Plots.LARGEST_MAP + " chunks on each side, not " + width + " x " + length);
        }
        this.width = width;
        this.length = length;
        this.chunks = Map.copyOf(chunks);
        for (int key : this.chunks.keySet()) {
            if (key < 0 || key >= width * length) {
                throw new IllegalArgumentException("Chunk " + key + " is outside the map");
            }
        }
    }

    public int width() {
        return width;
    }

    public int length() {
        return length;
    }

    public boolean contains(int x, int z) {
        return x >= 0 && z >= 0 && x < width && z < length;
    }

    /** The key of a chunk, counted from the corner of the map. */
    public int key(int x, int z) {
        return z * width + x;
    }

    /** Packed data of a chunk, or null when it is empty or outside the map. */
    public byte[] chunk(int x, int z) {
        return contains(x, z) ? chunks.get(key(x, z)) : null;
    }

    public void write(OutputStream to) throws IOException {
        ZipOutputStream zip = new ZipOutputStream(to);
        entry(zip, HEAD);
        DataOutputStream head = new DataOutputStream(zip);
        head.writeInt(FORMAT);
        head.writeInt(width);
        head.writeInt(length);
        head.flush();
        for (Map.Entry<Integer, byte[]> chunk : new TreeMap<>(chunks).entrySet()) {
            entry(zip, Integer.toString(chunk.getKey()));
            zip.write(chunk.getValue());
        }
        zip.finish();
    }

    private static void entry(ZipOutputStream zip, String name) throws IOException {
        ZipEntry entry = new ZipEntry(name);
        entry.setTimeLocal(TIME);
        zip.putNextEntry(entry);
    }

    public static MapFile read(InputStream from) throws IOException {
        ZipInputStream zip = new ZipInputStream(from);
        ZipEntry first = zip.getNextEntry();
        if (first == null || !first.getName().equals(HEAD)) {
            throw new IOException("Not a map file");
        }
        DataInputStream head = new DataInputStream(new ByteArrayInputStream(zip.readAllBytes()));
        int format = head.readInt();
        if (format != FORMAT) {
            throw new IOException("Map format " + format + " is newer than this version of the mod");
        }
        int width = head.readInt();
        int length = head.readInt();
        Map<Integer, byte[]> chunks = new TreeMap<>();
        try {
            for (ZipEntry entry = zip.getNextEntry(); entry != null; entry = zip.getNextEntry()) {
                chunks.put(Integer.parseInt(entry.getName()), zip.readAllBytes());
            }
            return new MapFile(width, length, chunks);
        } catch (IllegalArgumentException e) {
            throw new IOException("Damaged map file", e);
        }
    }
}
