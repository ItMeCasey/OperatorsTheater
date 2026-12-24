package com.itmecasey.ot.map;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class MapTest {
    @Test
    void everyPlotHasItsOwnPlaceAndIsFoundFromAnyOfItsChunks() {
        Set<Long> seen = new HashSet<>();
        for (int plot = 0; plot < 20_000; plot++) {
            int x = Plots.mapX(plot);
            int z = Plots.mapZ(plot);
            assertTrue(seen.add((long) x << 32 ^ z & 0xffffffffL), "plot " + plot);
            assertEquals(plot, Plots.at(x, z));
            assertEquals(plot, Plots.at(x - Plots.MARGIN, z - Plots.MARGIN));
            assertEquals(plot, Plots.at(x + Plots.LARGEST_MAP + Plots.MARGIN - 1, z + Plots.LARGEST_MAP + Plots.MARGIN - 1));
        }
    }

    @Test
    void aThousandRaidsStayWithinTheWorld() {
        for (int plot = 0; plot < 1000; plot++) {
            assertTrue(Math.abs(Plots.mapX(plot) * 16) < 100_000 && Math.abs(Plots.mapZ(plot) * 16) < 100_000);
        }
    }

    @Test
    void aPlotIsOnlyUsedAgainOnceItIsClean() {
        PlotBook book = new PlotBook();
        UUID a = UUID.randomUUID();
        UUID b = UUID.randomUUID();
        assertEquals(1, book.open(a));
        assertEquals(2, book.open(b));
        assertThrows(IllegalStateException.class, () -> book.open(a));
        assertEquals(1, book.close(a).orElseThrow());
        assertTrue(book.close(a).isEmpty());
        assertEquals(3, book.open(UUID.randomUUID()));
        book.cleaned(1);
        assertEquals(1, book.open(a));
    }

    @Test
    void aRestartEndsEveryRaid() {
        UUID a = UUID.randomUUID();
        PlotBook book = new PlotBook(Map.of(1, a, 4, UUID.randomUUID()), List.of(2));
        book.closeAll();
        assertTrue(book.open().isEmpty());
        assertEquals(Set.of(1, 2, 4), book.dirty());
        assertFalse(book.isDirty(PlotBook.WORKSHOP));
        assertEquals(3, book.open(a));
    }

    @Test
    void aMapFileReadsBackTheSame() throws IOException {
        MapFile map = new MapFile(3, 2, Map.of(0, new byte[] {1, 2}, 5, new byte[] {3}));
        byte[] bytes = bytes(map);
        MapFile back = MapFile.read(new ByteArrayInputStream(bytes));
        assertEquals(3, back.width());
        assertEquals(2, back.length());
        assertArrayEquals(new byte[] {3}, back.chunk(2, 1));
        assertNull(back.chunk(1, 1));
        assertNull(back.chunk(3, 0));
        assertNull(back.chunk(-1, 1));
        assertArrayEquals(bytes, bytes(back));
    }

    @Test
    void badMapFilesAreRefused() {
        assertThrows(IllegalArgumentException.class, () -> new MapFile(129, 1, Map.of()));
        assertThrows(IllegalArgumentException.class, () -> new MapFile(2, 2, Map.of(4, new byte[0])));
        assertThrows(IOException.class, () -> MapFile.read(new ByteArrayInputStream(new byte[] {1, 2, 3})));
    }

    private static byte[] bytes(MapFile map) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        map.write(out);
        return out.toByteArray();
    }
}
