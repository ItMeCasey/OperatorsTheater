"""Old Town, 368 x 352: narrow streets inside a town wall, cut in two by a river with stone banks. Two bridges, the top of a weir, a tunnel from
the church to the market and one pair of steps out of the water join the halves.

python scripts/town_map.py [--picture]
"""
import sys

import mapkit
from parts import *

W, L, RIVER = 368, 352, 61
WALLS = ["ochre_plaster", "rose_plaster", "office_plaster", "town_stone", "whitewashed_brick", "factory_brick"]
ROOFS = ["roof_tiles"] * 5 + ["weathered_planks", "rusted_corrugated_metal"]
w = None


def main():
    global w
    w = mapkit.World(W, L, 32, 128, 5)
    use(w)
    x, z = grids()
    out = np.maximum.reduce([22 - x, x - (W - 23), 22 - z, z - (L - 23), np.zeros_like(x)])
    height = 63 + np.round(np.clip(out, 0, 12) * .5 * w.noise(18)).astype(int)
    middle = 179 + 5 * np.sin(x / 46)
    river = np.abs(z - middle) < 10.5
    height[river] = 52 + np.round(w.noise(10) * 4).astype(int)[river]
    for a, b in ((174, 187),):
        height[(x >= a) & (x <= b) & ~river] = 63
    w.land(height, ROCK, GRASS)
    bank = np.zeros_like(river)
    for dx, dz in DIRS.values():
        bank |= np.roll(river, (dx, dz), (0, 1))
    w.paint((bank & ~river)[:, None, :] & (w.heights() <= 63) & (w.heights() > 49), STONE)
    w.flood(river, RIVER)
    streets()
    rows()
    church()
    south_side()
    crossings()
    hidden()
    outside()
    wrecks()
    lights()
    army(26, 26, 340, 162, ["checkpoint", "armor", "carrier", "battery", "checkpoint"])
    locked("old_town", 26, 26, 340, 162, "vault")
    army(26, 196, 340, 326, ["crash", "checkpoint", "camp", "armor", "carrier"])
    locked("old_town", 26, 196, 340, 326, "store")
    yards(26, 26, 340, 160, 5, ("brick", "board", "hedge", "hedge", "chain"))
    yards(26, 200, 340, 326, 6, ("brick", "board", "hedge", "hedge", "sheet"))
    relief(13)
    for run in ((97, 30, 97, 160), (187, 30, 187, 160), (97, 204, 97, 320), (187, 204, 187, 320), (30, 153, 170, 153), (190, 204, 338, 204)):
        power_run(*run)
    x, z = grids()
    woods(out > 2, 500, .3, 3)
    thickets(~river & (out <= 2), 500)
    woods(~river & (out <= 2), 420, .1, 2)
    flora(~river, 26000)
    near = bank & ~river & (out > 0)
    flora(near, 200, ["reeds"])
    w.connect()
    ivy(12)
    return finish("old_town", settings(35, 12, 4, 12), ((128, 40), (G + 3, 60), (48, 43), (G + 8, G + 5)), [
        ("river", (180, G, 113), (180, G, 247), [
            ("old bridge", ((86, 60, 177), (98, 80, 180))),
            ("main bridge", ((172, 60, 177), (189, 80, 180))),
            ("weir", ((299, 60, 170), (304, 80, 173))),
            ("tunnel", ((131, 43, 160), (136, 50, 166))),
            ("the water", *SWIM)])])


SWIM = []


def streets():
    for x0, x1 in ((88, 95), (176, 185), (268, 275)):
        w.fill(x0, G - 1, 26, x1, G - 1, 162, STREET)
        w.fill(x0, G - 1, 196, x1, G - 1, L - 27, STREET)
    for z0, z1 in ((62, 70), (110, 116), (154, 163), (195, 203), (244, 250), (292, 298)):
        w.fill(26, G - 1, z0, W - 27, G - 1, z1, STREET)
    w.fill(97, G - 1, 71, 174, G - 1, 109, STREET)
    x, z = grids()
    # nothing of the street may lie on the water
    wet = np.abs(z - (179 + 5 * np.sin(x / 46))) < 10.5
    w.a[(wet[:, None, :]) & (w.heights() > RIVER)] = 0


def row(x0, x1, z0, z1, front, alley=.3):
    """Houses wall to wall, with a gap to squeeze through now and then."""
    x = x0
    while x1 - x >= 8:
        wide = int(r_int(9, 14))
        if x1 - x - wide < 8:
            wide = x1 - x if x1 - x <= 15 else (x1 - x) // 2
        n = len(ROOMS)
        house(x, z0 + int(r_int(0, 2)), x + wide - 1, z1, 2 + (chance(.3) and wide > 9), pick(WALLS), front, True, pick(ROOFS), .22)
        ROOMS.append((f"house {n}", x + wide // 2, G, (z0 + z1) // 2))
        x += wide
        if chance(alley):
            x += 2


def column(x0, x1, z0, z1, front):
    """The same along a street that runs north and south."""
    z = z0
    while z1 - z >= 8:
        long = int(r_int(9, 13))
        if z1 - z - long < 9:
            long = z1 - z if z1 - z <= 15 else (z1 - z) // 2
        n = len(ROOMS)
        house(x0, z, x1, z + long - 1, 2 + (chance(.4) and long > 9), pick(WALLS), front, True, pick(ROOFS), .22)
        ROOMS.append((f"house {n}", (x0 + x1) // 2, G, z + long // 2))
        z += long
        if chance(.3):
            z += 2


def court(x0, x1, z0, z1):
    """Houses around a yard; the way in is a gap on two sides."""
    column(x0, x0 + 11, z0, z1, "west")
    column(x1 - 11, x1, z0, z1, "east")
    row(x0 + 15, x1 - 15, z0, z0 + 10, "north")
    if z1 - z0 > 33:
        row(x0 + 15, x1 - 15, z1 - 10, z1, "south")


def r_int(a, b):
    import parts
    return parts.r.integers(a, b)


def rows():
    columns = ((28, 86), (98, 174), (188, 266), (278, 340))
    for i, (a, b) in enumerate(columns):
        if i % 2:
            row(a, b, 36, 47, "north")
        row(a, b, 49, 60, "south")
        if i in (0, 3):
            court(a, b, 72, 108)
        elif i == 2:
            row(a, b, 72, 83, "north")
            row(a, b, 97, 108, "south")
        if i in (1, 2):
            court(a, b, 118, 152)
        else:
            row(a, b, 118, 129, "north")
            row(a, b, 141, 152, "south")
        row(a, b, 300, 311, "north")
    court(28, 86, 205, 242)
    row(278, 340, 205, 216, "north")
    row(278, 340, 231, 242, "south")
    row(98, 174, 252, 263, "north")
    row(98, 174, 279, 290, "south")
    court(278, 340, 252, 290)
    # yards: washing lines, sheds, junk
    for a, b in columns:
        for z0, z1 in ((85, 95), (131, 139), (218, 229), (265, 277)):
            if z0 != 85 or a != 98:
                cover(a, z0, b, z1, 5)
    for z0, z1 in ((62, 70), (110, 116), (154, 163), (195, 203), (244, 250), (292, 298)):
        cover(28, z0, W - 30, z1, 9)


def church():
    x0, z0, x1, z1, high = 102, 74, 144, 94, G + 13
    w.fill(x0, G - 1, z0, x1, G - 1, z1, "town_stone")
    w.clear(x0, G, z0, x1, high + 14, z1)
    w.walls(x0, G, z0, x1, high, z1, STONE)
    for x in range(x0 + 4, x1 - 2, 6):
        for z, d in ((z0, -1), (z1, 1)):
            w.fill(x, G + 3, z, x + 1, G + 9, z, WINDOW)
            w.fill(x + 3, G, z + d, x + 3, high - 2, z + d, STONE)
    pitched(x0, z0, x1, z1, high + 1, "town_stone")
    for x in range(x0 + 8, x1 - 4, 7):
        for z in (z0 + 5, z1 - 5):
            w.fill(x, G, z, x, high, z, "town_stone")
    for x in range(x0 + 8, x1 - 12, 2):
        for z in [*range(z0 + 7, z0 + 10), *range(z1 - 9, z1 - 6)]:
            if chance(.85):
                prop(x, G, z, "park_bench", "west")
    # the tower at its west end, with a ladder to the bells
    a0, a1, b0, b1 = 100, 109, 79, 89
    w.fill(a0, G, b0, a1, G + 34, b1, STONE)
    w.clear(a0 + 1, G, b0 + 1, a1 - 1, G + 33, b1 - 1)
    for y in (G + 14, G + 25):
        w.fill(a0 + 1, y, b0 + 1, a1 - 1, y, b1 - 1, "wood_floor")
    ladder(a0 + 1, b0 + 2, G, G + 25, "south")
    w.fill(a0 + 1, G, b0 + 1, a0 + 1, G + 25, b0 + 1, "town_stone")
    for z in (b0, b1):
        w.clear(a0 + 3, G + 27, z, a1 - 3, G + 30, z)
    for x in (a0, a1):
        w.clear(x, G + 27, b0 + 3, x, G + 30, b1 - 3)
    w.fill(104, G + 28, 83, 106, G + 30, 85, "rusted_plate")
    pitched(a0, b0, a1, b1, G + 35, "town_stone")
    opening(a1, 83, a1, 85, 4)
    w.clear(a0, G, 84, a0, G + 1, 84)
    w.door(a0, G, 84, "west", "office_door")
    for x, z in ((126, z0), (118, z1)):
        w.clear(x, G, z, x + 1, G + 1, z)
        w.door(x, G, z, "north" if z == z0 else "south", "office_door")
        w.door(x + 1, G, z, "north" if z == z0 else "south", "office_door", "right")
    lamps(x0 + 12, z0 + 8, x1 - 4, z1 - 8, high, 9, .4)
    ROOMS.extend([("church", 124, G, 84), ("bells", 103, G + 26, 86)])
    # graves behind it, a fountain on the square
    for x in range(148, 172, 3):
        for z in (76, 80, 84):
            if chance(.8):
                w.set(x, G - 1, z, "dead_turf")
                prop(x, G, z, "headstone", "south")
    for a in range(-4, 5):
        for b in range(-4, 5):
            d = (a * a + b * b) ** .5
            if d < 4.5:
                w.set(160 + a, G - 1, 99 + b, "town_stone")
    ring(160, 99, G, G, "round_stone_4", "water[level=0]")
    w.set(160, G, 99, "town_stone")
    w.fill(160, G + 1, 99, 160, G + 3, 99, "town_stone")
    cover(98, 96, 150, 109, 6)


def south_side():
    # covered market with the way down in its middle
    x0, z0, x1, z1 = 100, 206, 172, 241
    hall(x0, z0, x1, z1, 9, BRICK, [("north", 110, 115, True), ("north", 156, 161, True), ("south", 132, 137, True), ("west", 222, 225, False), ("east", 222, 225, True)], ["metal_shelf", "wooden_crate", "workbench"],
         ["wooden_crate", "pallet", "blue_drum", "park_bench"], 70, windows=((4, 4),))
    ROOMS.append(("market", 120, G, 226))
    # school and two blocks of flats
    quarters(190, 206, 236, 240, 3, "ochre_plaster", ["office_desk", "office_chair", "metal_shelf"], ("west", "east", "south"))
    quarters(28, 254, 76, 288, 4, "office_plaster", HOME, ("west", "east"))
    quarters(196, 254, 252, 288, 5, "whitewashed_brick", HOME, ("west", "east"))
    ROOMS.extend([("school", 210, G + 12, 223), ("flats west", 50, G + 18, 271), ("flats east", 220, G + 24, 271)])
    w.fill(240, G - 1, 205, 266, G - 1, 242, STREET)
    cover(240, 206, 264, 240, 9)
    for x in range(243, 262, 6):
        prop(x, G, 212, "park_bench", "south")


def crossings():
    global SWIM
    middle = lambda x: 179 + 5 * np.sin(x / 46)
    def edges(x0, x1):
        return min(int(middle(x) - 10.5) for x in (x0, x1)) - 1, max(int(middle(x) + 10.5) for x in (x0, x1)) + 2
    # old bridge: stone, five wide
    a, b = edges(88, 96)
    w.fill(89, G - 1, a, 95, G - 1, b, STREET)
    for x in (88, 96):
        w.fill(x, G - 1, a, x, G, b, "town_stone")
    for z in (174, 186):
        w.fill(88, 50, z, 96, G - 2, z + 2, "town_stone")
    for z in (a + 4, b - 6):
        nest(89 if z == a + 4 else 92, z, "north")
    # main bridge: a road with a checkpoint
    a, b = edges(174, 187)
    w.fill(174, G - 1, a, 187, G - 1, b, ROAD)
    for x in (173, 188):
        w.fill(x, G - 2, a, x, G, b, CONCRETE)
    for z in (172, 184):
        w.fill(174, 50, z, 187, G - 2, z + 2, CONCRETE)
    chicane(174, a, 187, b, "z")
    prop(180, G, a - 4, "work_light", "north")
    prop(180, G, b + 4, "work_light", "south")
    # Escape ladders along both banks (registered in SWIM so the river verifier knows all climb-outs!)
    for lx in (50, 108, 148, 208, 260, 316):
        mid = int(middle(lx))
        ladder(lx, mid + 11, 54, G - 1, "north")
        SWIM.append(((lx - 2, 54, mid + 9), (lx + 2, G + 1, mid + 13)))
        if lx != 208:
            ladder(lx, mid - 11, 54, G - 1, "south")
            SWIM.append(((lx - 2, 54, mid - 13), (lx + 2, G + 1, mid - 9)))
    # weir: water stands on one side of a wall as wide as two feet
    a, b = edges(299, 304)
    w.fill(301, 50, a, 302, G - 1, b, CONCRETE)
    for z in range(a + 1, b):
        if z % 7 == 0:
            prop(302, G, z, "valve", "east")
    ladder(303, 172, 50, G - 1, "east")
    # the tunnel from the church to the market
    p, q = descent(134, 86, "south", G, 44, 3)
    s, t = descent(132, 236, "north", G, 44, 3)
    passage(132, q + 1, 134, t - 1, 44, lit=.15, lining=STONE)
    w.clear(132, 44, q, 134, 47, q)
    w.clear(132, 44, t, 134, 47, t)
    for z in range(140, 196):
        w.fill(131, 42, z, 135, 42, z, "town_stone")
        w.fill(132, 43, z, 134, 43, z, "water[level=0]")
    rail(131, 85, 131, 92, G, "east")
    rail(135, 85, 135, 92, G, "west")
    passage(40, 122, 131, 124, 44, lit=.1, lining=STONE)
    w.clear(131, 44, 122, 132, 47, 124)
    ROOMS.append(("tunnel", 133, 44, 160))
    # steps out of the river
    for side, facing in ((-1, "south"), (1, "north")):
        z = next(z for z in (range(150, 180) if side < 0 else range(210, 180, -1)) if w.name(230, RIVER, z) == "water")
        w.fill(230, 50, z + side, 230, G - 1, z + side, "town_stone")
        w.clear(230, G, z + side, 230, G + 2, z + side)
        for y in range(54, G):
            w.set(230, y, z, state("steel_ladder", facing=facing, waterlogged=False))
        SWIM.append(((229, 52, z - 1), (231, 68, z + 1)))


def hidden():
    """Tight and dark: a manhole and a duct down to the sewer, the cellar of the market."""
    shaft(56, 134, 44, G, "north")
    crawl(56, 126, 56, 132, 44, STONE)
    w.clear(56, 44, 125, 56, 45, 133)
    cellar("market cellar", 104, 212, 126, 236, (107, 123))


def lights():
    for x in (87, 175, 267):
        lamp_line(x, 28, x, 160, "east", 21)
        lamp_line(x, 200, x, 320, "east", 21)
    for z in (71, 117, 204, 251):
        lamp_line(30, z, 338, z, "north", 23)
    park(240, 206, 266, 240, 1, ["tanker_wreck"])


def wrecks():
    a = next(z for z in range(150, 190) if w.name(180, RIVER, z) == "water") - 1
    w.vehicle("burnt_car", 175, G, a + 3, "east")
    w.vehicle("van_wreck", 182, G, a + 12, "west")
    for box, n in (((176, 27, 185, 160), 6), ((176, 200, 185, 322), 6), ((88, 27, 95, 160), 3), ((88, 200, 95, 322), 3), ((268, 27, 275, 160), 3), ((268, 200, 275, 322), 3),
                   ((28, 62, 340, 70), 5), ((28, 110, 340, 116), 2), ((28, 195, 340, 203), 4), ((28, 244, 340, 250), 2), ((240, 206, 266, 240), 2), ((98, 96, 172, 109), 2)):
        park(*box, n)


def outside():
    gates = ((176, 24, 185, 24), (176, L - 25, 185, L - 25), (24, 110, 24, 116))
    ring_wall(24, 24, W - 25, L - 25, 7, STONE, gaps=gates, wire=False)
    for x, z in ((24, 24), (W - 25, 24), (24, L - 25), (W - 25, L - 25), (172, 24), (189, 24), (172, L - 25), (189, L - 25), (24, 106), (24, 120)):
        w.fill(x - 3, G - 1, z - 3, x + 3, G + 11, z + 3, STONE)
        w.fill(x - 3, G + 12, z - 3, x + 3, G + 12, z + 3, "town_stone_slab" + LOWER)
    w.fill(176, G - 1, 0, 185, G - 1, 26, STREET)
    w.fill(176, G - 1, L - 27, 185, G - 1, L - 1, STREET)
    w.fill(0, G - 1, 110, 26, G - 1, 116, STREET)
    x, z = grids()
    for a, b, c, d in ((176, 0, 185, 26), (176, L - 27, 185, L - 1), (0, 110, 26, 116)):
        w.clear(a, G, b, c, G + 6, d)
    lever = switch(168, G, 239, "north")
    w.gate(24, G, 110, 24, G + 4, 116, "west", True)
    van(177, L - 40)
    exit_to("north_gate", (176, G, 8), (185, G + 3, 19))
    exit_to("west_gate", (6, G, 110), (18, G + 3, 116), lever=lever)
    exit_to("van", (177, G + 1, L - 39), (182, G + 3, L - 38), 30, price={"item": "minecraft:emerald", "count": 5, "scrip": 300})
    exit_to("sewer", (40, 44, 122), (48, 46, 124), 10)
    zz = next(z for z in range(150, 200) if w.name(224, RIVER, z) == "water")
    boat(220, zz + 3, RIVER, 9)
    exit_to("rowboat", (220, 61, zz + 1), (229, 64, zz + 5), chance=.5)
    for x, z, yaw in ((30, 44, -90), (92, 32, 0), (222, 34, 0), (272, 30, 0), (336, 90, 90), (30, 90, -90), (338, 158, 90), (30, 199, -90), (92, 318, 180), (272, 318, 180), (338, 270, 90), (336, 198, 90)):
        spawn(x, z, yaw, G)


if __name__ == "__main__":
    sys.exit(main())
