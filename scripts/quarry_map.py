"""The quarry, 272 x 432: a pit 36 blocks deep with a lake at its bottom lies across the whole map. From the miners' village in the north to the
works in the south there are the two haul roads through the pit, the conveyor gallery above it and the old mine in the east ridge.

python scripts/quarry_map.py [--picture]
"""
import sys

import mapkit
from parts import *

W, L, FLOOR_Y, POND = 272, 432, 28, 25
CUT = [("cliff_rock", 0), ("cut_stone", .32), ("mossy_cliff_rock", .12)]
SWIM = []
w = None


def main():
    global w
    w = mapkit.World(W, L, 0, 128, 12)
    use(w)
    x, z = grids()
    n1, n2 = w.noise(11), w.noise(26)
    ridge = np.maximum.reduce([18 - x, x - (W - 19), 14 - z, z - (L - 15)])
    pit = np.minimum(np.minimum(z - 150, 290 - z) + np.round((n1 - .5) * 5), np.minimum(x - 18, W - 19 - x) + 3)
    height = np.where(pit >= 0, 63 - 9 * np.clip(pit // 9 + 1, 0, 4), 63.0)
    height = np.where(ridge > 0, 84 + np.clip(ridge, 0, 8) + n2 * 10, height)
    pond = (pit >= 27) & (np.abs(z - 220) < 20 + (n1 - .5) * 6) & (ridge <= 0) & (x > 30) & (x < W - 31)
    # the pond reaches from cliff to cliff, or everybody walks around it
    pond |= (np.abs(z - 220) < 15) & (pit >= 0) & (ridge <= 0)
    height[pond] = 18
    # haul roads, cut into both walls
    north = (z >= 150) & (z <= 158) & (x >= 40) & (x <= 192)
    height[north] = np.maximum(27, 63 - (x[north] - 40) // 4)
    height[(z > 158) & (z <= 184) & (x >= 182) & (x <= 192)] = 27
    south = (z >= 282) & (z <= 290) & (x <= 232) & (x >= 80)
    height[south] = np.maximum(27, 63 - (232 - x[south]) // 4)
    height[(z >= 256) & (z < 282) & (x >= 80) & (x <= 90)] = 27
    # the rim above the roads stays one height
    height[(z >= 144) & (z < 150) & (ridge <= 0)] = 63
    height[(z > 290) & (z < 297) & (ridge <= 0)] = 63
    height[(x >= 128) & (x <= 140) & ((z < 20) | (z > L - 21))] = 63
    height = height.astype(int)
    w.land(height, ROCK, ROCK, 1)
    w.paint((w.heights() <= height[:, None, :]) & (w.heights() > height[:, None, :] - 40) & ((pit >= 0) & (ridge <= 0))[:, None, :], CUT)
    flat = (height == 63) & (ridge <= 0) & (pit < 0)
    w.paint((w.heights() <= 63) & (w.heights() > 60) & flat[:, None, :], GRASS)
    w.paint((w.heights() == height[:, None, :]) & (ridge > 2)[:, None, :], GRASS)
    for road in (north, south):
        w.paint((w.heights() == height[:, None, :]) & road[:, None, :], [("packed_dirt", 0), ("ballast", .35)])
    w.paint((w.heights() == 27) & ((height == 27))[:, None, :], [("cut_stone", 0), ("packed_dirt", .3), ("shingle", .15)])
    w.flood(pond, POND)
    pit_floor()
    gallery()
    mine()
    village()
    works()
    ends()
    line()
    hidden()
    wrecks()
    lights()
    ground(FLOOR_Y)
    army(30, 176, 242, 264, ["armor", "carrier"])
    locked("quarry", 30, 176, 242, 264, "store")
    ground(64)
    army(22, 26, 248, 146, ["crash", "checkpoint", "battery", "carrier"])
    army(22, 292, 248, 415, ["camp", "checkpoint", "armor"])
    locked("quarry", 22, 292, 248, 415, "vault")
    yards(22, 88, 248, 146, 5)
    yards(22, 296, 248, 415, 4)
    relief(10, flat | (ridge > 0) & ((z < 142) | (z > 298)))
    x, z = grids()
    woods(ridge > 2, 700, .6, 2)
    for run in ((28, 87, 246, 87), (126, 30, 126, 128), (28, 342, 246, 342), (143, 360, 143, 414)):
        power_run(*run)
    thickets(flat, 520)
    woods(flat & ((z < 140) | (z > 300)), 260, .4, 3)
    flora(flat, 16000)
    flora(ridge > 1, 5000)
    flora(pit >= 0, 1600, ["dead_grass", "weeds", "dry_fern"], ("packed_dirt", "shingle"))
    w.connect()
    ivy(12)
    return finish("quarry", settings(35, 10, 4, 10), ((128, 20), (G + 4, 60), (FLOOR_Y + 4, 20), (76, 68)), [
        ("pit", (110, G, 130), (170, G, 312), [
            ("haul roads", ((34, 50, 148), (52, 70, 159)), ((220, 50, 281), (238, 70, 292))),
            ("conveyor gallery", ((128, 69, 216), (136, 76, 224))),
            ("mine", ((258, 63, 216), (270, 70, 224)))]),
        ("pond", (110, FLOOR_Y, 190), (110, FLOOR_Y, 250), [
            ("west causeway", ((60, 20, 218), (70, 40, 222))),
            ("east causeway", ((196, 20, 218), (206, 40, 222))),
            ("over the rim", ((34, 50, 148), (52, 70, 159)), ((220, 50, 281), (238, 70, 292))),
            ("the water", *SWIM)])])


def pit_floor():
    ground(FLOOR_Y)
    for x0, x1 in ((62, 67), (198, 203)):
        for xx in range(x0, x1 + 1):
            for zz in range(192, 250):
                if w.name(xx, POND, zz) == "water":
                    w.fill(xx, 15, zz, xx, 27, zz, CUT)
    chicane(62, 206, 67, 234, "z")
    # the east one is broken: planks lead over the gap
    w.fill(198, 18, 214, 203, 27, 224, AIR)
    w.fill(198, 18, 214, 203, POND, 224, "water[level=0]")
    w.fill(200, 27, 213, 201, 27, 225, "weathered_planks")
    # out of the water beyond them, up to the middle of each
    ladder(61, 220, 20, 27, "west")
    ladder(204, 220, 20, 27, "east")
    w.fill(202, 18, 220, 203, 27, 220, "cut_stone")
    # a ladder on both sides of the water, in the shade of the gallery
    for way, facing in ((1, "south"), (-1, "north")):
        zz = next(zz for zz in (range(180, 220) if way > 0 else range(262, 220, -1)) if w.name(131, POND, zz) == "water")
        w.fill(131, 16, zz - way, 131, 27, zz - way, "cut_stone")
        w.clear(131, FLOOR_Y, zz - way, 131, FLOOR_Y + 2, zz - way)
        ladder(131, zz, 20, 27, facing)
        SWIM.append(((130, 16, zz - 1), (132, 32, zz + 1)))
    # blocks left lying, two diggers' worth of iron, huts
    for _ in range(110):
        a, b = int(r_int(30, 240)), int(r_int(178, 262))
        n, m, h = (int(r_int(1, 4)) for _ in range(3))
        if all(w.free(a + i, FLOOR_Y, b + j) and w.name(a + i, 27, b + j) in ("cut_stone", "packed_dirt", "shingle", "cliff_rock") for i in range(-2, n + 3) for j in range(-2, m + 3)) and not any(lo < a < hi for lo, hi in ((55, 71), (124, 137), (190, 207))):
            w.fill(a, FLOOR_Y, b, a + n, FLOOR_Y + h - 1, b + m, "cut_stone")
    cover(34, 178, 238, 196, 20)
    cover(34, 246, 238, 262, 20)
    # a way out through the west wall, half of the time
    passage(6, 186, 38, 189, FLOOR_Y, 4, .5, ROCK)
    w.clear(34, FLOOR_Y, 186, 46, FLOOR_Y + 3, 189)
    w.fill(34, 27, 186, 46, 27, 189, "packed_dirt")
    for a in range(10, 36, 6):
        timber(a, 186, 189, FLOOR_Y, 4)
    exit_to("old_adit", (7, FLOOR_Y, 186), (14, FLOOR_Y + 2, 189), chance=.5)
    ROOMS.extend([("pit north", 150, FLOOR_Y, 188), ("pit south", 150, FLOOR_Y, 252)])
    ground(64)


def timber(x, z0, z1, y, tall):
    """A frame of beams across a tunnel along x."""
    for z in (z0, z1):
        w.fill(x, y, z, x, y + tall - 1, z, state("timber_beam", axis="y"))
    w.fill(x, y + tall - 1, z0, x, y + tall - 1, z1, state("timber_beam", axis="z"))


def r_int(a, b):
    import parts
    return parts.r.integers(a, b)


def gallery():
    """The conveyor's bridge: six blocks above the rim, closed in, three wide beside the belt."""
    x0, x1, z0, z1, y = 129, 135, 134, 306, 69
    for z in range(162, 290, 21):
        for x in (x0, x1):
            low = int(np.flatnonzero(w.a[x, :y, z])[-1]) + 1
            w.fill(x, low, z, x, y - 1, z, state("steel_beam", axis="y"))
        w.fill(x0 + 1, 58, z, x1 - 1, 58, z, state("steel_beam", axis="x")) if w.free(x0 + 1, 58, z) else None
    w.fill(x0, y, z0, x1, y, z1, [("steel_plate", 0), ("rusted_plate", .3)])
    for x in (x0, x1):
        w.fill(x, y + 1, z0, x, y + 5, z1, SHEET)
        for z in range(z0 + 5, z1 - 4, 6):
            w.fill(x, y + 2, z, x, y + 3, z + 2, WINDOW)
    w.fill(x0, y + 6, z0, x1, y + 6, z1, SHEET)
    w.clear(x0 + 1, y + 1, z0, x1 - 1, y + 5, z1)
    for z in range(z0 + 1, z1):
        if z % 23 > 3:
            w.set(x0 + 1, y + 1, z, state("conveyor", facing="north"))
            if chance(.14):
                prop(x0 + 1, y + 2, z, pick(["metal_scrap", "concrete_rubble", "wooden_crate"]))
        if z % 14 == 0:
            for q in range(3):
                w.set((x0 + 3 if z % 28 else x0 + 2) + q, y + 1, z, state(pick(["wooden_crate", "cable_reel", "rusted_drum"]), facing="north"))
        if z % 11 == 0:
            w.set(x0 + 3, y + 5, z, state("tube_light" if chance(.4) else "broken_tube_light", facing="north"))
    for z, way in ((z0 - 6, "south"), (z1 + 6, "north")):
        # stairs up to its ends
        w.flight(x0 + 5 if way == "south" else x0 + 3, G, z, way, 6, 3, "catwalk_stairs", "steel_plate")
    ROOMS.append(("gallery", 133, y + 1, 220))


def mine():
    """A level tunnel in the east ridge, with windows over the pit and a stretch under water."""
    y = G
    passage(259, 128, 263, 312, y, 5, .3, ROCK)
    w.clear(246, y, 128, 262, y + 3, 131)
    w.clear(246, y, 309, 262, y + 3, 312)
    for z in range(134, 308, 7):
        for x in (259, 263):
            w.fill(x, y, z, x, y + 4, z, state("timber_beam", axis="y"))
        w.fill(259, y + 4, z, 263, y + 4, z, state("timber_beam", axis="x"))
    for z in range(133, 308):
        if not 236 <= z <= 262:
            w.set(261, y, z, state("railway_track", axis="z"), over=False)
    for z in (152, 176, 200, 280):
        w.set(261, y, z, state("mine_cart", facing="north"))
    w.fill(259, y - 3, 238, 263, y - 1, 260, "water[level=0]")
    # Exit ladders at both ends of the flooded sump (clamped to y-1 so top rung stays backed by solid cliff_rock!)
    ladder(261, 238, y - 3, y - 1, "south")
    ladder(261, 260, y - 3, y - 1, "north")
    w.fill(258, y - 4, 237, 264, y - 4, 261, "cliff_rock")
    for x in (258, 264):
        w.fill(x, y - 4, 237, x, y - 1, 261, "cliff_rock")
    for z in (237, 261):
        w.fill(259, y - 4, z, 263, y - 1, z, "cliff_rock")
    for z in (188, 222, 268):
        w.clear(251, y + 1, z, 258, y + 3, z + 2)
    # side drifts with ore and rest places
    for z in (164, 292):
        passage(264, z, 269, z + 7, y, 4, .5, ROCK)
        w.clear(263, y, z + 2, 264, y + 2, z + 4)
        against(264, z, 269, z + 7, y, ["wooden_crate", "gas_cylinders", "metal_shelf", "workbench"], 20)
        ROOMS.append((f"drift {z}", 265, y, z + 3))
    ROOMS.append(("mine", 261, y, 230))


def village():
    w.fill(128, 63, 0, 140, 63, 30, YARD)
    w.fill(24, 63, 76, 247, 63, 85, YARD)
    w.fill(128, 63, 26, 140, 63, 128, YARD)
    w.fill(40, 63, 84, 48, 63, 150, YARD)
    w.fill(228, 63, 84, 236, 63, 130, YARD)
    spots = [(26, 24, "south"), (44, 24, "south"), (62, 24, "south"), (80, 24, "south"), (98, 24, "south"), (30, 56, "south"), (48, 56, "south"), (66, 56, "south"), (84, 56, "south"), (102, 56, "south"),
             (146, 24, "south"), (164, 24, "south"), (146, 56, "south"), (164, 56, "south"), (182, 56, "south"), (56, 90, "north"), (74, 90, "north"), (92, 90, "north"), (146, 90, "north"), (164, 90, "north")]
    for i, (x, z, front) in enumerate(spots):
        house(x, z + int(r_int(0, 3)), x + 11 + int(r_int(0, 3)), z + 14, 1 + (i % 3 == 0), pick(["town_stone", "weathered_planks", "whitewashed_brick", "town_stone"]), front, True, pick(["roof_tiles", "weathered_planks", "rusted_corrugated_metal"]), .25)
        ROOMS.append((f"house {i}", x + 6, G, z + 8))
    # winding tower over the old shaft
    x0, z0 = 206, 26
    for x in (x0, x0 + 12):
        for z in (z0, z0 + 12):
            w.fill(x, G, z, x, G + 30, z, state("steel_beam", axis="y"))
    for y in (G + 10, G + 20, G + 30):
        for a in range(1, 12):
            for z in (z0, z0 + 12):
                w.set(x0 + a, y, z, state("steel_beam", axis="x"))
                w.set(x0 + (0 if z == z0 else 12), y, z0 + a, state("steel_beam", axis="z"))
    w.fill(x0, G + 31, z0, x0 + 12, G + 31, z0 + 12, "steel_plate")
    w.fill(x0 + 4, G + 32, z0 + 4, x0 + 8, G + 36, z0 + 8, "rusted_corrugated_metal")
    w.fill(x0 + 3, G, z0 + 3, x0 + 9, G, z0 + 9, "stained_concrete")
    w.fill(x0 + 5, G + 1, z0 + 5, x0 + 7, G + 1, z0 + 7, "chain_link_fence")
    ladder(x0 + 1, z0 + 13, G, G + 31, "south")
    w.fill(x0 + 1, G, z0 + 12, x0 + 1, G + 31, z0 + 12, "steel_plate")
    hall(188, 92, 222, 120, 8, SHEET, [("north", 200, 205, True), ("west", 104, 107, True)], clutter=40)
    ROOMS.append(("winding hall", 204, G, 106))
    cover(24, 104, 240, 142, 26)
    cover(24, 74, 240, 86, 14)
    for x in range(56, 126):
        if x % 9 < 6:
            w.set(x, G, 148, state("concrete_barrier", facing="north"), over=False)
            w.set(x + 80, G, 148, state("concrete_barrier", facing="north"), over=False)


def works():
    w.fill(24, 63, 344, 247, 63, 355, YARD)
    w.fill(222, 63, 291, 232, 63, 350, YARD)
    w.fill(128, 63, 312, 140, 63, L - 1, YARD)
    hall(60, 304, 120, 340, 16, SHEET, [("south", 84, 89, True), ("east", 318, 323, True), ("west", 318, 323, False)], ["electrical_cabinet", "control_panel", "gas_cylinders", "metal_shelf"], JUNK, 70, None, ((6, 6),))
    for x in (74, 92, 108):
        w.fill(x, G, 314, x + 5, G + 4, 322, [("steel_plate", 0), ("rusted_plate", .5)])
        w.fill(x + 1, G + 5, 316, x + 4, G + 9, 320, "blue_corrugated_metal")
        for y in range(G + 10, G + 16):
            w.set(x + 2, y, 318, "air_duct")
    lever = switch(66, G, 309, "south")
    ROOMS.append(("crusher", 100, G, 330))
    for i, x in enumerate((160, 178, 196)):
        tank(x, 322, 7, 20 - i * 3)
    quarters(150, 362, 194, 396, 3, BRICK, OFFICE, ("west", "north"))
    hall(30, 364, 78, 396, 9, BLUE, [("north", 38, 43, True), ("north", 60, 65, True), ("east", 378, 383, False)], ["workbench", "tire_stack", "metal_shelf", "lathe"], ["tire_stack", "metal_scrap", "rusted_drum", "wooden_crate"], 60)
    ROOMS.extend([("offices", 170, G + 12, 379), ("garage", 54, G, 380)])
    for i, (x, z) in enumerate(((92, 366), (108, 366), (92, 388), (108, 388), (206, 366), (222, 366), (206, 388), (222, 388))):
        house(x, z, x + 11, z + 13, 1 + i % 2, pick(["weathered_planks", "corrugated_metal"]), "north", True, "rusted_corrugated_metal", .15)
        ROOMS.append((f"cabin {i}", x + 6, G, z + 7))
    for _ in range(26):
        a, b = int(r_int(146, 216)), int(r_int(298, 310))
        if all(w.free(a + i, G, b + j) for i in range(-1, 5) for j in range(-1, 4)):
            w.fill(a, G, b, a + 3, G + int(r_int(0, 3)), b + 2, "cut_stone")
    cover(24, 296, 240, 304, 8)
    cover(24, 342, 246, 357, 22)
    cover(24, 398, 246, 412, 14)
    return lever


def line():
    """The railway past the works; stone was loaded here."""
    z = 357
    railway(z, 17, W - 18)
    engine(150, z)
    for x, kind in ((168, "flat"), (184, "flat"), (200, "box")):
        wagon(x, z, 13, kind, True)
    wagon(60, z, 13, "tank")
    boxcar(80, z, 14)
    w.flight(77, G, z, "east", 3, 1, "catwalk_stairs", None)
    w.flight(96, G, z, "west", 3, 1, "catwalk_stairs", None)


def hidden():
    """Tight and dark: a crawlway beside the mine from drift to drift, and the cellar of the garage."""
    crawl(267, 172, 267, 291, G, ROCK)
    w.clear(267, G, 170, 267, G + 1, 293)
    cellar("garage cellar", 36, 370, 72, 390, (40, 68))


def lights():
    conexes(26, 104, 126, 142, 3)
    conexes(142, 104, 186, 142, 2)
    conexes(140, 398, 246, 412, 2)
    conexes(122, 306, 158, 340, 1)
    park(204, 332, 246, 355, 1, ["tanker_wreck"])
    lamp_line(28, 75, 244, 75, "south", 22)
    lamp_line(127, 34, 127, 126, "east", 22)
    lamp_line(28, 343, 244, 343, "south", 22)
    lamp_line(127, 362, 127, 414, "east", 22)
    for x, z, facing in ((122, 300, "south"), (196, 300, "south"), (84, 400, "north"), (226, 124, "west")):
        mast(x, z, facing, chance(.7))
    ground(FLOOR_Y)
    conexes(150, 176, 238, 198, 2)
    conexes(34, 244, 120, 264, 2)
    for x, z, facing in ((90, 192, "south"), (180, 250, "north")):
        mast(x, z, facing, chance(.7))
    ground(64)


def wrecks():
    w.vehicle("truck_wreck", 218, G, 129, "west")
    for box, n in (((26, 76, 246, 85), 6), ((128, 32, 140, 126), 3), ((40, 86, 48, 143), 2), ((228, 86, 236, 128), 1), ((26, 344, 246, 355), 6), ((222, 298, 232, 342), 2), ((128, 314, 140, 416), 3)):
        park(*box, n, CARS + ["truck_wreck"])
    park(34, 178, 238, 196, 4, ["truck_wreck", "forklift_wreck", "pickup_wreck"], FLOOR_Y)
    park(34, 246, 238, 262, 4, ["truck_wreck", "forklift_wreck", "burnt_car"], FLOOR_Y)
    park(62, 306, 118, 338, 2, ["forklift_wreck"])
    park(34, 367, 76, 393, 3, ["abandoned_car", "pickup_wreck", "forklift_wreck"])


def ends():
    for z, side in ((13, "north"), (L - 14, "south")):
        w.fill(126, 63, z, 142, 84, z, STONE)
        w.clear(128, G, z, 140, G + 5, z)
        w.gate(128, G, z, 140, G + 5, z, side, True)
    for z0, z1 in ((0, 13), (L - 14, L - 1)):
        w.fill(127, 63, z0, 141, G + 7, z1, ROCK)
        w.fill(128, 63, z0, 140, 63, z1, YARD)
        w.clear(128, G, z0, 140, G + 5, z1)
        lamps(131, z0 + 3, 138, z1, G + 5, 7, .7)
    # the gates again: the tunnel ate them
    for z, side in ((13, "north"), (L - 14, "south")):
        w.gate(128, G, z, 140, G + 5, z, side, True)
    van(236, 346)
    exit_to("north_tunnel", (128, G, 1), (140, G + 3, 8))
    exit_to("south_tunnel", (128, G, L - 9), (140, G + 3, L - 2), lever=[66, G + 1, 309])
    exit_to("van", (236, G + 1, 347), (241, G + 3, 348), 30, price={"item": "minecraft:emerald", "count": 5, "scrip": 300})
    passage(4, 110, 30, 112, G, 3, .4, ROCK)
    w.clear(18, G, 110, 31, G + 2, 112)
    exit_to("smugglers_hole", (5, G, 110), (11, G + 2, 112), 10)
    for x, z, yaw in ((24, 44, -90), (118, 24, 0), (244, 24, 45), (24, 128, -90), (244, 74, 90), (24, 300, -90), (244, 362, 90), (24, 410, -135), (118, 408, 180), (244, 408, 135)):
        spawn(x, z, yaw, G)


if __name__ == "__main__":
    sys.exit(main())
