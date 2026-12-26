"""The harbor, 512 x 256: a canal splits it, so that everybody who wants to the other side goes over the swing bridge, over the lock gate,
through a train that stands on the railway bridge, through the tunnel under the water, or swims in the open.

python scripts/harbor_map.py [--picture]
"""
import sys

from parts import *

W, L, SEA = 512, 256, 61
w = None


def main():
    global w
    import mapkit
    w = mapkit.World(W, L, 32, 144, 31)
    use(w)
    r = w.r
    x, z = grids()
    # ground: hills behind the wall, quays straight down to the sea and the canal
    out = np.maximum.reduce([24 - x, x - (W - 25), 26 - z, np.zeros_like(x)])
    height = 63 + np.round(np.minimum(out / 2.2, 9) * (.4 + w.noise(16) * .9)).astype(int)
    canal = (x >= 236) & (x <= 275)
    sea = z >= 176
    mole = (x >= 440) & (x <= 452) & (z < 227) | (x >= 384) & (x <= 452) & (z >= 214) & (z <= 226)
    wet = (canal | sea) & ~mole
    height[(x >= 97) & (x <= 108) & (z < 40)] = 63
    height[(x > W - 40) & (z >= 96) & (z <= 107)] = 63
    height[sea & mole] = 63
    height[wet] = 48 + np.round(w.noise(12) * 5).astype(int)[wet]
    w.land(height, ROCK, GRASS)
    edge = wet & False
    for dx, dz in DIRS.values():
        edge |= np.roll(wet, (dx, dz), (0, 1)) & ~wet
    edge[:, -1] = False
    w.paint(edge[:, None, :] & (w.heights() <= 63) & (w.heights() > 46), CONCRETE)
    w.flood(wet, SEA)
    woods(out > 3, 900, .4, 2)
    paved()
    freighter()
    west()
    east()
    crossings()
    hidden()
    line()
    outside()
    wrecks()
    lights()
    army(28, 28, 232, 174, ["crash", "checkpoint", "camp", "armor", "battery"])
    locked("harbor", 28, 28, 232, 174, "vault")
    army(278, 28, 484, 174, ["checkpoint", "carrier", "armor", "battery", "camp"])
    locked("harbor", 278, 28, 484, 174, "store")
    park(110, 97, 200, 172, 2, ARMY)
    yards(28, 28, 230, 94, 3)
    yards(278, 28, 484, 94, 3)
    yards(400, 108, 484, 174, 3)
    relief(11)
    for run in ((40, 93, 230, 93), (290, 93, 484, 93), (94, 30, 94, 94), (408, 110, 408, 172)):
        power_run(*run)
    x, z = grids()
    thickets(z < 174, 420)
    woods((out <= 0) & (z < 172), 260, .3, 3)
    w.connect()
    ivy()
    x, z = grids()
    return finish("harbor", settings(40, 12, 4, 12), ((176, 40), (G + 4, 60), (48, 43), (84, 72)), [
        ("canal", (150, G, 88), (330, G, 84), [
            ("swing bridge", ((250, 60, 138), (260, 80, 149))),
            ("lock gate", ((250, 60, 56), (260, 80, 62))),
            ("train", ((250, 60, 82), (260, 80, 90))),
            ("tunnel", ((250, 40, 96), (260, 50, 104))),
            ("the water", ((234, 58, 119), (237, 66, 121)), ((274, 58, 119), (277, 66, 121)), ((196, 58, 176), (215, 66, 200)))])])


def paved():
    for x0, x1 in ((26, 235), (276, W - 27)):
        w.fill(x0, G - 1, 164, x1, G - 1, 175, CONCRETE)
        w.fill(x0, G - 1, 80, x1, G - 1, 91, YARD)
    w.fill(97, G - 1, 0, 108, G - 1, 90, YARD)
    w.fill(300, G - 1, 96, W - 1, G - 1, 107, YARD)
    w.fill(32, G - 1, 96, 200, G - 1, 163, YARD)
    w.fill(212, G - 1, 110, 235, G - 1, 175, CONCRETE)
    w.fill(276, G - 1, 110, 300, G - 1, 175, CONCRETE)
    w.fill(440, G - 1, 176, 452, G - 1, 226, CONCRETE)
    w.fill(384, G - 1, 214, 452, G - 1, 226, CONCRETE)
    for x in range(30, 232, 11):
        prop(x, G, 175, "bollard", "north")
    for x in range(282, 310, 9):
        prop(x, G, 175, "bollard", "north")
    for z in range(115, 172, 12):
        for x in (235, 276):
            if abs(z - 143) > 8 and abs(z - 120) > 3:
                prop(x, G, z, "bollard", "east")


def freighter():
    """Moored along the west quay. Its deck is seven blocks above the quay, its hold below the water."""
    x0, x1, mid, deck = 58, 166, 190, 70
    half = lambda x: 9 if x < 146 else max(0, round(9 * (1 - ((x - 146) / 21) ** 1.8)))
    for x in range(x0, x1 + 1):
        n = half(x)
        for z in range(mid - n, mid + n + 1):
            side = abs(z - mid) == n or x in (x0, x1) or half(x + 1) < abs(z - mid)
            w.fill(x, 54, z, x, 55, z, "hull_plate")
            for y in range(56, deck):
                w.set(x, y, z, ("hull_plate" if y < 63 else "blue_corrugated_metal") if side else AIR)
            w.set(x, 56, z, "hull_plate" if side else "diamond_plate")
            w.set(x, deck, z, "steel_plate")
            if side:
                w.set(x, deck + 1, z, "steel_plate" if x > 146 or x == x0 else state("steel_plate_slab", type="bottom", waterlogged=False))
    # bulkheads with doors, and cargo between them
    for x in (84, 108, 132):
        w.fill(x, 57, mid - 8, x, deck - 1, mid + 8, "steel_plate")
        for z in (mid - 5, mid + 5):
            w.door(x, 57, z, "west")
    scatter(61, mid - 7, 144, mid + 7, 57, ["wooden_crate", "pallet_stack", "rusted_drum", "cable_reel", "metal_scrap", "blue_drum"], 220)
    against(60, mid - 8, 145, mid + 8, 57, STORE, 160)
    lamps(63, mid - 6, 142, mid + 6, deck - 1, 7, .35)
    # two hatches with stairs down, boxes on the deck between them
    for x in (90, 116):
        w.clear(x, deck, mid - 3, x + 13, deck, mid + 3)
        w.flight(x + 13, 57, mid + 3, "west", 14, 2, "catwalk_stairs", None)
        w.clear(x, deck + 1, mid + 2, x + 1, deck + 3, mid + 3)
        w.walls(x - 1, deck + 1, mid - 4, x + 14, deck + 1, mid + 4, state("concrete_barrier", facing="north"))
        w.clear(x - 1, deck + 1, mid + 1, x - 1, deck + 1, mid + 3)
    container(134, mid - 6, deck + 1, "z", BLUE)
    container(140, mid - 5, deck + 1, "z", SHEET)
    w.clear(134 + 1, deck + 2, mid + 5, 137, deck + 4, mid + 5)
    # the house at the stern: three floors and the bridge
    for k in range(4):
        y = deck + 1 + 5 * k
        w.fill(62, y - 1, mid - 7, 82, y - 1, mid + 7, "steel_plate")
        w.walls(62, y, mid - 7, 82, y + 4, mid + 7, "office_plaster" if k < 3 else "steel_plate")
        w.clear(63, y, mid - 6, 81, y + 3, mid + 6)
        w.fill(62, y + 4, mid - 7, 82, y + 4, mid + 7, "steel_plate")
        for z in range(mid - 5, mid + 5, 3):
            w.fill(82, y + 1, z, 82, y + 2, z + (2 if k == 3 else 0), "industrial_window")
            w.set(62, y + 2, z, "broken_industrial_window")
        if k < 3:
            w.fill(63, y, mid, 81, y + 3, mid, "office_plaster")
            for x in (68, 76):
                w.door(x, y, mid, "north", "office_door", is_open=chance(.4))
    for k in range(3):
        y = deck + 1 + 5 * k
        zz = mid + 5 if k % 2 == 0 else mid - 6
        w.flight(66, y, zz, "east", 5, 2, "catwalk_stairs", None)
    for k in range(4):
        against(63, mid - 6, 81, mid + 6, deck + 1 + 5 * k, OFFICE + ["bunk_bed"] if k < 3 else ["control_panel", "electrical_cabinet"], 40)
        lamps(66, mid - 4, 80, mid + 5, deck + 4 + 5 * k, 6, .5)
    for z in (mid - 4, mid + 3):
        w.clear(82, deck + 1, z, 82, deck + 2, z)
        w.door(82, deck + 1, z, "east")
        w.clear(83, deck + 1, z, 84, deck + 2, z)
    w.fill(68, deck + 21, mid - 2, 73, deck + 29, mid + 2, "blue_corrugated_metal")
    w.fill(68, deck + 28, mid - 2, 73, deck + 29, mid + 2, "rusted_plate")
    # gangway: stairs along the quay, then across the gap
    w.flight(128, G, 173, "west", 7, 2, "catwalk_stairs", None)
    w.fill(119, deck, 172, 121, deck, 182, "catwalk")
    w.clear(119, deck + 1, 172, 121, deck + 3, 182)
    for zz in range(174, 181):
        w.set(119, deck + 1, zz, state("railing", north=False, south=False, east=False, west=True))
        w.set(121, deck + 1, zz, state("railing", north=False, south=False, east=True, west=False))
    for a, b in ((119, 172), (121, 174)):
        w.fill(a, G, b, a, deck - 1, b, state("steel_beam", axis="y"))
    ROOMS.extend([("hold", 100, 57, mid), ("ship's bridge", 74, deck + 16, mid), ("deck", 126, deck + 1, mid - 6)])


def crane(x, reach=46):
    """A container crane on the quay, its arm out over the ship."""
    for a in (x, x + 14):
        for b in (150, 170):
            w.fill(a, G, b, a, G + 34, b, state("steel_beam", axis="y"))
            w.fill(a, G, b, a, G + 1, b, "blue_corrugated_metal")
        w.fill(a, G + 16, 150, a, G + 16, 170, state("steel_beam", axis="z"))
        w.fill(a, G + 35, 140, a, G + 35, 140 + reach + 14, state("steel_beam", axis="z"))
    for b in (150, 170):
        w.fill(x, G + 34, b, x + 14, G + 34, b, state("steel_beam", axis="x"))
    for b in range(140, 140 + reach + 15, 6):
        w.fill(x, G + 35, b, x + 14, G + 35, b, state("steel_beam", axis="x"))
    w.fill(x + 1, G + 36, 142, x + 13, G + 40, 150, "blue_corrugated_metal")
    ladder(x, 149, G, G + 34, "north")


def west():
    hall(36, 38, 90, 74, 11, BLUE, [("south", 44, 49, True), ("south", 74, 79, False), ("east", 54, 59, True)], clutter=70)
    hall(116, 38, 172, 74, 11, BRICK, [("south", 122, 127, False), ("south", 158, 163, True), ("west", 54, 59, True)], clutter=70)
    for x in range(122, 168, 7):
        for z in range(44, 68):
            if z not in (55, 56, 57) and chance(.95):
                for y in range(G, G + 3):
                    w.set(x, y, z, state("metal_shelf", facing="west"))
    quarters(184, 36, 226, 70, 3, WHITE, OFFICE)
    ROOMS.extend([("shed A", 60, G, 56), ("shed B", 144, G, 56), ("customs", 200, G + 12, 53)])
    # rows of containers with lanes between them that see each other only at the crossings
    kinds = [BLUE, SHEET, [("rusted_corrugated_metal", 0), ("corrugated_metal", .2)]]
    for row, z in enumerate((99, 107, 115, 123, 131, 139)):
        for col, x in enumerate(range(36, 196, 15)):
            if (row * 3 + col) % 7 == 0 or 96 < x < 110 and row < 5:
                continue
            for level in range(1 + int(r_int(3))):
                container(x, z, G + 5 * level, "x", pick(kinds))
            if chance(.4):
                w.clear(x, G + 1, z + 1, x + 11, G + 3, z + 3)
                for a in (x - 1, x + 12):
                    w.set(a, G, z + 2, "stained_concrete_slab" + LOWER, over=False)
                prop(x + 5, G + 1, z + int(r_int(3)) + 1, "wooden_crate")
    crane(70)
    crane(140)
    cover(30, 146, 200, 172, 40)
    cover(28, 80, 232, 92, 24)
    cover(204, 112, 234, 172, 16)
    # the fishing pier: the only way out of the water on this side of the harbor
    for x in range(196, 212):
        for z in range(176, 199):
            if x < 200 or z > 194 or x > 207:
                w.set(x, G - 1, z, "weathered_planks")
                if (x + z) % 6 == 0 and z % 2 == 0:
                    w.fill(x, 48, z, x, G - 2, z, state("timber_beam", axis="y"))
    w.clear(197, G - 1, 194, 197, G - 1, 194)
    w.fill(197, 50, 195, 197, G - 2, 195, state("timber_beam", axis="y"))
    for y in range(SEA, G):
        w.set(197, y, 194, state("steel_ladder", facing="north", waterlogged=False))
    for x in (198, 209):
        prop(x, G, 196, "bollard", "north")


def r_int(n):
    import parts
    return parts.r.integers(n)


def east():
    hall(300, 36, 360, 76, 10, WHITE, [("south", 306, 311, True), ("south", 344, 349, True), ("west", 52, 57, False)], ["workbench", "metal_shelf", "wooden_crate"], ["wooden_crate", "pallet", "pallet_stack", "blue_drum"], 90)
    quarters(374, 34, 418, 70, 4, BRICK, OFFICE)
    ROOMS.extend([("fish hall", 330, G, 56), ("harbor master", 390, G + 18, 52)])
    for x, z, n, tall in ((438, 46, 9, 10), (464, 46, 9, 12), (451, 68, 7, 8)):
        tank(x, z, n, tall)
    # dry dock with a hull in it
    x0, x1, z0, z1, floor = 312, 396, 122, 174, 51
    w.fill(x0 - 2, floor - 2, z0 - 2, x1 + 2, G - 1, z1 + 1, CONCRETE)
    w.clear(x0, floor, z0, x1, G - 1, z1 - 2)
    for k in range(3):
        a = 4 * (3 - k)
        w.fill(x0, floor, z0, x1, floor + 3 + 4 * k, z0 + a // 4 - 1, CONCRETE)
    w.fill(x0, floor - 1, z0, x1, floor - 1, z1 - 2, FLOOR)
    for i in range(13):
        for k in range(2):
            w.set(x0 + k, floor + i, z1 - 3 - i, state("stained_concrete_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
            w.fill(x0 + k, floor, z1 - 3 - i, x0 + k, floor + i - 1, z1 - 3 - i, "stained_concrete") if i else None
    ladder(x1, 150, floor, G - 1, "west")
    for x in range(330, 382, 6):
        w.fill(x, floor, 144, x, floor + 1, 150, state("timber_beam", axis="z"))
    for x in range(326, 388):
        n = 6 if x < 372 else max(0, 6 - (x - 372) * 6 // 15)
        for z in range(147 - n, 148 + n):
            for y in range(floor + 2, G + 3):
                flare = n - max(0, 3 - (y - floor - 2))
                if abs(z - 147) > flare:
                    continue
                shell_here = abs(z - 147) >= flare or y == floor + 2 or x == 326 or n < 2
                w.set(x, y, z, "hull_plate" if shell_here else AIR)
            w.set(x, G + 2, z, AIR if n > 2 and 332 < x < 366 and abs(z - 147) < 4 else "steel_plate")
    w.clear(340, floor + 3, 141, 342, floor + 6, 143)
    w.clear(352, floor + 3, 151, 354, floor + 6, 153)
    for x, z, way in ((341, 141, 1), (353, 153, -1)):
        for k in range(3):
            for h in range(k + 1):
                w.set(x, floor + h, z + k * way, state("wooden_crate", facing="north"))
    scatter(330, 143, 364, 151, floor + 3, JUNK, 14)
    scatter(x0 + 4, z0 + 6, x1 - 2, z1 - 4, floor, JUNK + ["cable_reel", "gas_cylinders"], 60)
    rail(x0 - 1, z0 - 3, x1 + 1, z0 - 3, G, "south")
    ROOMS.extend([("dry dock", 340, floor, 132), ("hull", 350, floor + 3, 147)])
    # net lofts and huts on the east shore
    for i, (x, z) in enumerate(((414, 116), (430, 116), (446, 116), (462, 116), (414, 140), (462, 140), (446, 140))):
        house(x, z, x + 10, z + 12, 1 + (i % 3 == 1), "weathered_planks", "south" if z == 116 else "north", True, "weathered_planks")
        ROOMS.append((f"hut {i}", x + 5, G, z + 6))
    cover(280, 80, 480, 92, 26)
    cover(410, 130, 480, 139, 6)
    cover(400, 156, 480, 174, 12)
    cover(278, 112, 306, 172, 14)
    # the mole and its light
    for z in range(184, 212, 9):
        chicane(441, z, 451, z, "z")
    for x in range(400, 436, 8):
        nest(x, 218 + int(r_int(4)), "east")
    for a in range(-5, 6):
        for b in range(-5, 6):
            d = (a * a + b * b) ** .5
            if d < 4:
                w.set(392 + a, G - 1, 220 + b, "stained_concrete")
    ring(392, 220, G, G + 26, lambda y: f"round_{'painted' if (y - G) // 6 % 2 else 'white'}_brick_{5 if y < G + 12 else 4}", AIR)
    # the gallery and the room of the light
    ring(392, 220, G + 27, G + 27, "round_steel_5", "steel_plate")
    w.walls(390, G + 28, 218, 394, G + 32, 222, "industrial_window")
    for a in (390, 394):
        for b in (218, 222):
            w.fill(a, G + 28, b, a, G + 32, b, "steel_plate")
    w.clear(392, G + 28, 218, 392, G + 29, 218)
    ring(392, 220, G + 33, G + 33, "round_steel_3", "steel_plate")
    w.fill(392, G + 28, 220, 392, G + 29, 220, state("work_light", facing="east"))
    w.fill(392, G, 217, 392, G + 27, 217, "whitewashed_brick")
    ladder(392, 218, G, G + 27, "south")
    w.door(397, G, 220, "east")
    w.clear(395, G, 220, 396, G + 1, 220)
    ROOMS.append(("lighthouse", 392, G + 28, 219))


def crossings():
    # swing bridge: a road eight wide, blocked in turns
    w.fill(232, G - 1, 139, 279, G - 1, 148, "steel_plate")
    w.fill(232, G - 1, 140, 279, G - 1, 147, YARD)
    w.fill(253, 48, 141, 258, G - 2, 146, CONCRETE)
    for z in (138, 149):
        prev_y = None
        for x in range(236, 276):
            y = G + round(6 - abs(x - 255.5) / 4)
            if prev_y is not None and abs(y - prev_y) > 0:
                w.fill(x, min(y, prev_y), z, x, max(y, prev_y), z, state("steel_beam", axis="y"))
            w.set(x, y, z, state("steel_beam", axis="x"))
            w.set(x, G - 1, z, state("steel_beam", axis="x"))
            if x % 4 == 0 or x == 275:
                w.fill(x, G, z, x, y - 1, z, state("steel_beam", axis="y"))
            prev_y = y
    # Overhead lateral cross-bracing joining both bridge truss arches
    for x in range(244, 268, 4):
        yb = G + round(6 - abs(x - 255.5) / 4)
        w.fill(x, yb, 138, x, yb, 149, state("steel_beam", axis="z"))
    chicane(236, 140, 275, 147, "x")
    for x, way in ((228, "west"), (283, "east")):
        nest(x, 138, way)
        nest(x, 146, way)
        prop(x, G, 143, "work_light", way)
    # lock: two pairs of gates with a walkway on top, one player wide
    for z in (58, 60):
        w.fill(236, 47, z, 275, G - 1, z, "rusted_plate")
    w.fill(236, G - 1, 59, 275, G - 1, 59, "catwalk")
    rail(236, 58, 275, 58, G, "north")
    rail(236, 60, 275, 60, G, "south")
    for x in (246, 264):
        prop(x, G, 60, "electrical_cabinet", "north")
    w.fill(236, 47, 59, 275, 60, 59, "stained_concrete")
    # out of the water behind it, up to the middle of the walkway
    w.set(255, G, 58, AIR)
    ladder(255, 57, 50, G - 1, "north")
    # tunnel: stairs in a pump house on each bank
    for x0, x1, side in ((205, 231, "west"), (280, 306, "east")):
        shell(x0, 94, x1, 106, G + 5, BRICK, None, 6, ((2, 2),))
        roof(x0, 94, x1, 106, G + 6)
        x = x0 if side == "west" else x1
        w.clear(x, G, 99, x, G + 2, 101)
        w.gate(x, G, 99, x, G + 2, 101, side, True)
        for z in (95, 105):
            for k in range(3):
                prop(x0 + 5 + 6 * k, G, z, "electrical_cabinet", "south" if z == 95 else "north")
    a, _ = descent(208, 99, "east", G, 44, 3)
    b, _ = descent(303, 101, "west", G, 44, 3)
    passage(a + 1, 98, b - 1, 102, 44, lit=.2)
    w.clear(a, 44, 99, a, 47, 101)
    w.clear(b, 44, 99, b, 47, 101)
    w.fill(246, 42, 98, 266, 42, 102, "mossy_concrete")
    w.fill(247, 43, 98, 265, 43, 102, "water[level=0]")
    nest(238, 98, "west", 44)
    nest(272, 99, "east", 44)
    for z in (98, 102):
        for x in range(a, b + 1):
            if not 247 <= x <= 265:
                w.set(x, 47, z, "rusted_pipe", over=False)
    ROOMS.append(("tunnel", 256, 44, 100))
    # steps out of the canal, one on each bank
    for x, facing in ((236, "east"), (275, "west")):
        for y in range(50, G):
            w.set(x, y, 120, state("steel_ladder", facing=facing, waterlogged=False))


def hidden():
    """Tight and dark: a cable duct between the two sheds, the cellar of the fish hall, the aft holds."""
    crawl(41, 47, 118, 47, 54)
    for x in (40, 119):
        shaft(x, 46, 54, G)
    w.clear(40, 54, 47, 119, 55, 47)
    # a place to hide things halfway
    w.fill(99, 53, 48, 105, 57, 53, CONCRETE)
    w.clear(100, 54, 49, 104, 55, 52)
    w.clear(102, 54, 48, 102, 55, 48)
    against(100, 49, 104, 52, 54, STORE, 14)
    ROOMS.append(("duct", 102, 54, 50))
    cellar("fish cellar", 306, 46, 342, 66, (310, 338))
    dark(58, 56, 181, 108, 70, 199)


def line():
    """The railway. Its bridge is as wide as the train that was left on it."""
    z = 86
    railway(z, 24, W - 25, (236, 275))
    w.fill(236, G - 1, z - 2, 275, G - 1, z + 2, "steel_plate")
    for x in range(236, 276):
        w.set(x, G, z, state("railway_track", axis="x"))
        for b in (z - 3, z + 3):
            w.set(x, G - 1, b, state("steel_beam", axis="x"))
            w.set(x, G + 8, b, state("steel_beam", axis="x"))
            if (x - 236) % 6 in (0, 1):
                w.fill(x, G, b, x, G + 7, b, state("steel_beam", axis="y")) if (x - 236) % 6 == 0 else None
        if (x - 236) % 6 == 0:
            w.fill(x, G + 8, z - 2, x, G + 8, z + 2, state("steel_beam", axis="z"))
    for x in (248, 262):
        w.fill(x, 47, z - 2, x + 2, G - 2, z + 2, CONCRETE)
    for k, x in enumerate((230, 246, 262)):
        boxcar(x, z, 15, k != 1)
        if k:
            w.fill(x - 1, G + 2, z, x - 1, G + 2, z, "steel_plate")
    # up into the first and out of the last
    w.flight(227, G, z, "east", 3, 1, "catwalk_stairs", None)
    w.flight(279, G, z, "west", 3, 1, "catwalk_stairs", None)
    engine(212, z)
    wagon(120, z, 13, "tank")
    wagon(136, z, 13, "box", True)
    wagon(330, z, 12, "flat")
    wagon(400, z, 13, "box", True)


def lights():
    park(430, 60, 485, 80, 1, ["tanker_wreck"])
    park(278, 78, 485, 84, 1, ["tanker_wreck"])
    conexes(284, 110, 308, 172, 2)
    conexes(400, 154, 484, 174, 3)
    conexes(204, 110, 233, 172, 1)
    for x0, z0, x1, z1, facing in ((112, 30, 112, 78, "west"), (300, 95, 484, 95, "south"), (232, 114, 232, 172, "west"), (279, 114, 279, 172, "east"), (440, 178, 440, 224, "east")):
        lamp_line(x0, z0, x1, z1, facing)
    for x, z, facing in ((34, 148, "east"), (110, 148, "south"), (202, 148, "west"), (310, 118, "south"), (400, 118, "west"), (310, 176, "north")):
        mast(x, z, facing, chance(.7))


def wrecks():
    w.vehicle("burnt_car", 239, G, 140, "north")
    w.vehicle("van_wreck", 264, G, 143, "south")
    w.vehicle("truck_wreck", 101, G, 60, "south")
    w.vehicle("truck_wreck", 470, G, 97, "west")
    park(97, 30, 108, 95, 3)
    park(300, 96, 485, 107, 6)
    park(204, 112, 232, 172, 4)
    park(28, 80, 232, 92, 5)
    park(278, 112, 306, 172, 3)
    park(32, 146, 200, 172, 4, ["forklift_wreck", "forklift_wreck", "pickup_wreck", "truck_wreck"])
    for box in ((40, 40, 86, 72), (304, 40, 356, 72)):
        park(*box, 2, ["forklift_wreck"])


def outside():
    ring_wall(24, 26, W - 25, 200, 5, CONCRETE, gaps=((97, 26, 108, 26), (24, 176, W - 25, 200), (W - 25, 96, W - 25, 107), (236, 26, 275, 26), (24, 83, 24, 89), (W - 25, 83, W - 25, 89)))
    # Frame both z=86 railway wall entries with concrete/steel arch headers
    for wx in (24, W - 25):
        w.fill(wx, G, 82, wx, G + 6, 82, CONCRETE)
        w.fill(wx, G, 90, wx, G + 6, 90, CONCRETE)
        w.fill(wx, G + 5, 82, wx, G + 6, 90, "steel_plate")
    for x in (95, 96, 109, 110):
        w.fill(x, G, 25, x, G + 6, 27, BRICK)
    for x in list(range(97, 101)) + list(range(105, 109)):
        w.fill(x, G, 26, x, G + 2, 26, "chain_link_fence")
    w.gate(W - 25, G, 96, W - 25, G + 4, 107, "east", True)
    lever = switch(330, G, 41, "south")
    w.fill(327, G, 40, 333, G + 3, 40, "steel_plate")
    exit_to("road_gate", (97, G, 8), (108, G + 3, 20))
    exit_to("fishing_boat", (201, 61, 184), (206, G + 1, 191), 30, price={"item": "minecraft:emerald", "count": 5, "scrip": 300})
    exit_to("lighthouse", (385, G, 214), (398, G + 2, 226))
    exit_to("container_gate", (W - 22, G, 96), (W - 8, G + 3, 107), lever=lever)
    exit_to("lifeboat", (59, 71, 181), (61, 74, 199), chance=.5)
    # the boat that takes money lies in the pier's crook
    boat(203, 184, 61, 9, "z")
    w.set(203, 62, 184, AIR)
    w.fill(200, 61, 187, 200, 61, 187, "weathered_planks")
    for a, b, yaw in ((30, 34, -45), (30, 94, -90), (28, 160, -90), (112, 34, 0), (178, 32, 0), (231, 34, 60), (282, 34, -45), (366, 32, 0), (482, 34, 45), (482, 90, 90), (482, 150, 90), (446, 182, 180)):
        spawn(a, b, yaw)
    x, z = grids()
    flora((z < 176), 28000)
    # Channel marker pilings anchored straight down to seabed (y=47) so none float underwater
    for a, b in ((244, 198), (268, 198), (298, 224), (350, 212), (48, 214)):
        w.fill(a, 47, b, a + 1, 64, b + 1, "rusted_plate")
        w.set(a, 65, b, state("emergency_light", facing="north"))


if __name__ == "__main__":
    sys.exit(main())
