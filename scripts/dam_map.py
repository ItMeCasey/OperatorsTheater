"""The dam, 256 x 480: a lake and a village above, a river valley 40 blocks below. Between the two are only the road down the west cliff, the
stairs inside the dam and the stairs in the east cliff; in the valley the river splits both banks again.

python scripts/dam_map.py [--picture]
"""
import sys

import mapkit
from parts import *

W, L, UP, LAKE, RIVER = 256, 480, 104, 100, 61
w = None


def road_height(z):
    return 103 - np.clip((z - 222) // 4, 0, 40)


def main():
    global w
    w = mapkit.World(W, L, 32, 144, 77)
    use(w)
    x, z = grids()
    n1, n2 = w.noise(14), w.noise(30)
    # above the dam: a plain with a lake in it, hills on three sides
    shore = np.minimum(np.minimum(x - 50, 206 - x), z - 60) + (n1 - .5) * 9
    upper = 103 - np.clip(shore * .6, 0, 26)
    side = np.maximum.reduce([22 - x, x - 234, 9 - z, np.zeros_like(x)])
    upper = upper + np.minimum(side * .7, 14) * (.4 + n2 * .9)
    # below it: the valley floor, the road along the west cliff, a high shelf in the east
    road = road_height(z)
    east = 223 + np.round((n1 - .5) * 5)
    middle = 168 - np.clip(z - 250, 0, 230) * .16 + 9 * np.sin(z / 31)
    river = (z >= 219) & (np.abs(x - middle) < 9.5) & (z > 250) | (z >= 219) & (z <= 252) & (x >= 156) & (x <= 179)
    lower = np.full((W, L), 63.0)
    lower[river] = 54 + (n1[river] * 3)
    lower = np.where(x <= 38, np.maximum(road, 63), lower)
    lower = np.where(x < 26, road + 5 + np.minimum((26 - x) * .5, 8) + n2 * 5, lower)
    lower = np.where(x > east, 103 + np.clip(x - 236, 0, 14) * .6 * (.3 + n2), lower)
    height = np.round(np.where(z <= 217, upper, lower)).astype(int)
    height[(x >= 120) & (x <= 131) & (z < 16)] = 103
    w.land(height, ROCK, GRASS)
    w.paint((height[:, None, :] == w.heights()) & ((height < 102) & (height > 90) & (z < 200))[:, None, :], SHORE)
    cliff = (x >= 34) & (x <= 38) & (z > 217) | (x < 26) & (z > 217)
    w.paint(cliff[:, None, :] & (w.a > 0) & (w.heights() > 60), ROCK)
    dam()
    w.flood((z < 200) & (height < LAKE), LAKE)
    w.flood(river, RIVER)
    upper_side()
    valley()
    w.fill(26, 63, 382, 33, 63, 440, YARD)
    line()
    ways_out()
    hidden()
    wrecks()
    lights()
    x, z = grids()
    ground(UP)
    army(24, 8, 232, 215, ["crash", "checkpoint", "carrier"])
    locked("dam", 24, 8, 232, 215, "vault")
    yards(24, 8, 232, 60, 3)
    relief(8, z < 192)
    power_run(42, 57, 222, 57)
    thickets((z < 196) & (height > 101), 260)
    ground(64)
    army(42, 240, 222, 440, ["camp", "armor", "battery", "checkpoint", "carrier"])
    locked("dam", 42, 240, 222, 440, "store")
    yards(44, 280, 140, 390, 4)
    yards(178, 280, 220, 430, 2)
    yards(60, 380, 170, 434, 2)
    relief(9, (z > 238) & (x > 42) & (x < 218))
    for run in ((42, 433, 160, 433), (92, 286, 92, 430)):
        power_run(*run)
    thickets((z > 236) & (x > 40) & (x < 222) & ~river, 420)
    rim = (side > 2) & (z < 200) | (x < 24) & (z > 218) | (x > 236)
    woods(rim, 700, .8, 2)
    woods((z > 240) & (x > 44) & (x < 218) & ~river, 190, .4, 4)
    woods((z < 60) & (x > 26) & (x < 230), 150, .6, 4)
    flora(z < 200, 14000)
    flora(z >= 200, 24000)
    near = np.zeros((W, L), bool)
    for d in (1, 2):
        for dx, dz in DIRS.values():
            near |= np.roll(river, (dx * d, dz * d), (0, 1))
    flora(near & ~river & (z > 252), 700, ["reeds", "reeds", "tall_dead_grass"])
    w.connect()
    ivy(14)
    return finish("dam", settings(40, 12, 4, 12), ((176, 40), (UP + 4, 90), (68, 58), (86, 78)), [
        ("lake and valley", (60, UP, 30), (100, G, 300), [
            ("west road", ((0, 60, 214), (41, 143, 224))),
            ("inside the dam", ((124, 103, 210), (131, 107, 210))),
            ("cliff stairs", ((225, 92, 228), (230, 107, 234)))]),
        ("river", (100, G, 300), (206, G, 330), [
            ("gallery", ((146, 61, 211), (152, 67, 214))),
            ("cliff stairs", ((225, 92, 228), (230, 107, 234))),
            ("footbridge", FOOT), ("road bridge", ROADB), ("the water", *SWIM)])])


FOOT = ROADB = None
SWIM = []


def dam():
    x, z = grids()
    body = (x >= 22) & (x <= 234)
    spill = (x >= 156) & (x <= 179)
    # straight down from the crest, so that nobody slides down the face, with a thick foot that holds the lower gallery
    slope = np.where(z <= 217, 103, 71)
    reach = body & (z >= 200) & (z <= np.where(spill, 218, 233))
    w.paint(reach[:, None, :] & (w.heights() <= np.where(spill, 103, slope)[:, None, :]) & (w.heights() >= 46), CONCRETE)
    w.fill(26, 103, 200, 230, 103, 217, YARD)
    # parapets, lamps and things to hide behind on the crest
    for zz in (200, 217):
        w.fill(26, UP, zz, 230, UP, zz, state("concrete_barrier", facing="north"))
    ground(UP)
    chicane(44, 202, 116, 215, "x")
    chicane(140, 202, 212, 215, "x")
    # buttresses on the face
    for a in range(30, 230, 14):
        if not 150 <= a <= 184:
            w.fill(a, 60, 218, a + 2, 99, 220, CONCRETE)
    # nobody jumps into the pool from here
    w.fill(148, UP, 217, 187, UP + 2, 217, "chain_link_fence")
    w.fill(148, UP + 3, 217, 187, UP + 3, 217, "barbed_wire")
    # spillway: water runs under the road, through a grate, and down
    for a in (155, 156, 179, 180):
        w.fill(a, 50, 218, a, 101, 221 if a in (155, 180) else 219, CONCRETE)
    w.fill(157, 98, 199, 178, 100, 218, AIR)
    w.fill(157, 98, 199, 178, LAKE, 218, "water[level=0]")
    w.fill(157, 98, 200, 178, LAKE, 200, "chain_link_fence")
    w.fill(157, 52, 219, 178, 99, 219, "water[level=8]")
    w.fill(157, LAKE, 219, 178, LAKE, 219, "water[level=0]")
    w.fill(156, 99, 220, 179, 101, 220, CONCRETE)
    w.fill(156, 101, 218, 179, 101, 219, CONCRETE)
    for a in (163, 171):
        w.fill(a, 50, 219, a, 101, 220, CONCRETE)
    # stairs from the crest to the galleries
    ground(62)
    stairwell(125, 201, 8, 6, CONCRETE)
    w.fill(124, 110, 200, 131, 110, 210, CONCRETE)
    passage(60, 211, 204, 214, 62)
    passage(84, 211, 146, 213, 80, lit=.15)
    for level in (62, 80, 104):
        for q, hinge in ((127, "left"), (128, "right")):
            w.door(q, level, 210, "north", hinge=hinge)
        w.clear(127, level, 211, 128, level + 1, 211)
    w.fill(129, 110, 206, 129, 116, 206, "thin_pipe")
    for a in range(64, 204):
        w.set(a, 65, 211, "painted_pipe", over=False)
        w.set(a, 65, 214, "rusted_pipe", over=False)
    for level, a, b in ((62, 62, 203), (80, 85, 145)):
        against(a, 214 if level == 62 else 213, b, 214 if level == 62 else 213, level, ["control_panel", "electrical_cabinet", "valve", "metal_shelf"], 90)
        scatter(a, 211, b, 213, level, ["metal_scrap", "wooden_crate", "concrete_rubble"], 40)
    nest(150, 211, "east", 62)
    # rooms off the upper gallery
    for a in (88, 104, 136):
        w.clear(a, 80, 204, a + 8, 83, 209)
        w.fill(a - 1, 79, 203, a + 9, 79, 210, FLOOR)
        w.clear(a + 4, 80, 210, a + 4, 81, 210)
        w.door(a + 4, 80, 210, "north")
        against(a, 204, a + 8, 209, 80, ["control_panel", "office_desk", "metal_shelf", "bunk_bed"], 40)
        w.set(a + 4, 83, 206, state("tube_light", facing="east"))
        ROOMS.append((f"control room {a}", a + 4, 80, 207))
    # out to the valley, one door on each bank
    for a in (99, 195):
        bore(a, 215, a + 2, 235, 62, 3)
        w.fill(a - 1, 62, 231, a - 1, 65, 236, "stained_concrete")
        w.fill(a + 3, 62, 231, a + 3, 65, 236, "stained_concrete")
        w.fill(a, 61, 215, a + 2, 61, 235, FLOOR)
        w.flight(a + 2, 62, 234, "south", 2, 3)
        w.clear(a, 64, 236, a + 2, 66, 240)
        w.door(a, 62, 215, "south")
        w.door(a + 1, 62, 215, "south")
        w.door(a + 2, 62, 215, "south")
    ROOMS.append(("gallery", 180, 62, 212))
    ground(G)


def upper_side():
    ground(UP)
    w.fill(120, 103, 0, 131, 103, 54, YARD)
    w.fill(28, 103, 46, 228, 103, 54, YARD)
    w.fill(28, 103, 46, 36, 103, 217, YARD)
    w.fill(220, 103, 46, 228, 103, 217, YARD)
    for i, (x, z, front) in enumerate(((36, 28, "south"), (54, 28, "south"), (72, 28, "south"), (90, 28, "south"), (106, 14, "east"), (86, 10, "south"), (62, 10, "south"), (40, 10, "south"), (208, 28, "south"), (208, 10, "south"))):
        w.fill(x - 1, 96, z - 1, x + 11, 103, z + 14, GRASS)
        w.clear(x - 1, UP, z - 1, x + 11, UP + 12, z + 14)
        house(x, z, x + 10, z + 13, 1 + i % 2, pick(["weathered_planks", "ochre_plaster", "town_stone"]), front, True, pick(["roof_tiles", "weathered_planks"]), .25)
        ROOMS.append((f"house {i}", x + 5, UP, z + 8))
    w.clear(142, UP, 11, 197, UP + 20, 44)
    w.fill(142, 96, 11, 197, 103, 44, GRASS)
    quarters(146, 12, 192, 42, 3, "ochre_plaster", ["bunk_bed", "bunk_bed", "office_desk", "metal_shelf", "radiator"], ("west", "south"))
    ROOMS.append(("hotel", 170, UP + 12, 27))
    # boathouse and jetty
    hall(66, 58, 88, 72, 5, "weathered_planks", [("north", 74, 79, True), ("east", 63, 66, True)], ["wooden_crate", "metal_shelf", "workbench"], ["wooden_crate", "blue_drum"], 8, windows=((2, 2),), holes=0)
    for zz in range(55, 98):
        for xx in range(102, 106):
            w.fill(xx, 101, zz, xx, 101, zz, "weathered_planks")
            w.clear(xx, 102, zz, xx, 105, zz)
            if zz % 6 == 0 and xx in (102, 105):
                w.fill(xx, 80, zz, xx, 100, zz, state("timber_beam", axis="y"))
    for xx in range(102, 106):
        w.set(xx, 102, 55, "weathered_planks_slab" + LOWER)
        w.fill(xx, 101, 52, xx, 103, 54, "weathered_planks")
        w.set(xx, 102, 56, "weathered_planks_slab" + LOWER)
        w.set(xx, 102, 55, "weathered_planks")
    boat(108, 86, LAKE, 9, "z")
    w.fill(106, 101, 88, 106, 101, 89, "weathered_planks")
    # Small wooded rocky island breaking up the open lake
    for a in range(-10, 11):
        for b in range(-8, 9):
            d = (a / 10.0) ** 2 + (b / 8.0) ** 2
            if d < 1.0:
                h_top = int(LAKE + 2 + (1.0 - d) * 3)
                w.fill(152 + a, 86, 134 + b, 152 + a, h_top, 134 + b, "cliff_rock" if d > 0.6 else "dead_turf")
    for tx, tz, aut, h_t in ((149, 132, True, 6), (155, 136, False, 7), (152, 130, False, 5)):
        for k in range(1, h_t + 1):
            w.set(tx, LAKE + 4 + k, tz, state("dead_log", axis="y"))
        canopy = "autumn_leaves" if aut else "green_leaves"
        for dy, rad in ((-1, 1.8), (0, 2.3), (1, 1.5), (2, 0.9)):
            for a in range(-2, 3):
                for b in range(-2, 3):
                    if a * a + b * b <= rad * rad:
                        w.set(tx + a, LAKE + 4 + h_t + dy, tz + b, canopy, over=False)
    for bx_i, bz_i in ((147, 135), (157, 132), (151, 138)):
        w.set(bx_i, LAKE + 4, bz_i, "bush")
    # intake tower in the lake, a catwalk to it from the crest
    for a in range(-6, 7):
        for b in range(-6, 7):
            d = (a * a + b * b) ** .5
            if d < 5.4:
                w.fill(70 + a, 70, 178 + b, 70 + a, 102, 178 + b, "stained_concrete")
    ring(70, 178, 70, 102, "round_concrete_6", "stained_concrete")
    ring(70, 178, 103, UP + 6, "round_concrete_6", AIR)
    ring(70, 178, 103, 103, "round_concrete_6", FLOOR[0][0])
    ring(70, 178, UP + 7, UP + 7, "round_concrete_6", "roof_felt")
    # Solid roof cap across the intake tower interior (fixes hollow pipe look!)
    for a in range(-6, 7):
        for b in range(-6, 7):
            if a * a + b * b <= 30:
                w.set(70 + a, UP + 7, 178 + b, "roof_felt")
    w.fill(69, UP + 8, 177, 71, UP + 8, 179, "steel_plate")
    w.set(70, UP + 9, 178, state("emergency_light", facing="north"))
    w.clear(70, UP, 182, 71, UP + 2, 185)
    for a in (-6, 6):
        w.fill(70 + a, UP + 1, 177, 70 + a, UP + 2, 179, WINDOW)
    w.fill(70, 103, 183, 71, 103, 200, "catwalk")
    for zz in range(185, 200):
        w.set(70, UP, zz, state("railing", west=True, east=False, north=False, south=False))
        w.set(71, UP, zz, state("railing", west=False, east=True, north=False, south=False))
    w.clear(70, UP, 200, 71, UP + 2, 200)
    against(66, 174, 74, 182, UP, ["control_panel", "valve", "electrical_cabinet", "wooden_crate"], 40)
    ROOMS.append(("intake tower", 70, UP, 178))
    cover(28, 46, 226, 54, 16)
    cover(27, 60, 40, 198, 16)
    cover(218, 60, 230, 198, 16)
    # head of the cliff stairs
    w.clear(220, UP, 218, 232, UP + 6, 232)
    w.fill(220, 101, 218, 232, 103, 232, CONCRETE)
    shell(222, 220, 231, 231, UP + 4, BRICK, None, 5, ((1, 2),))
    roof(222, 220, 231, 231, UP + 5)
    opening(226, 220, 227, 220, 3)
    w.gate(226, UP, 220, 227, UP + 2, 220, "north", True)
    a, b = descent(229, 226, "south", UP, 64, 3)
    passage(a - 2, b + 1, a, b + 3, 64)
    w.clear(a - 2, 64, b, a, 67, b)
    passage(214, b + 1, a - 3, b + 3, 64)
    w.clear(a - 3, 64, b + 1, a - 2, 67, b + 3)
    w.clear(212, 64, b, 222, 68, b + 4)
    w.fill(212, 63, b, 222, 63, b + 4, CONCRETE)
    ground(G)


def valley():
    global FOOT, ROADB, SWIM
    ground(64)
    wet = lambda z: [x for x in range(40, 222) if w.name(x, RIVER, z) == "water"]
    # railing and posts along the cliff road
    for z in range(222, 382):
        y = int(road_height(z)) + 1
        w.set(34, y, z, state("concrete_barrier", facing="east"))
        w.fill(26, y - 1, z, 33, y - 1, z, YARD)
        if (z - 222) % 4 == 3 and z < 381:
            for x in range(26, 34):
                w.set(x, y - 1, z, "asphalt")
    for z in (262, 300, 338):
        y = int(road_height(z)) + 1
        nest(27, z, "south", y)
        for k in range(3):
            w.set(31 + k, y, z + 6, AIR)
    # powerhouse
    hall(78, 241, 142, 276, 13, WHITE, [("north", 98, 102, True), ("south", 104, 109, True), ("west", 256, 261, False)], ["electrical_cabinet", "control_panel", "workbench", "gas_cylinders"], JUNK, 60, WHITE, ((3, 6),))
    for x in (90, 108, 126):
        ring(x, 258, G, G + 3, "round_blue_5", "steel_plate")
        ring(x, 258, G + 4, G + 5, "round_steel_3", "steel_plate")
        w.fill(x, G + 6, 258, x, G + 9, 258, state("steel_beam", axis="y"))
    ROOMS.append(("powerhouse", 116, G, 268))
    lever = switch(134, G, 272, "north")
    # switchyard on the other bank
    for x in range(188, 216, 9):
        for z in range(282, 312, 10):
            w.fill(x, G, z, x + 3, G + 2, z + 2, [("steel_plate", 0), ("rusted_plate", .3)])
            for a in (0, 3):
                w.fill(x + a, G + 3, z + 1, x + a, G + 5, z + 1, "thin_pipe")
    for x in (186, 216):
        for z in (278, 296, 314):
            w.fill(x, G, z, x, G + 12, z, state("steel_beam", axis="y"))
    for z in (278, 296, 314):
        w.fill(186, G + 12, z, 216, G + 12, z, state("steel_beam", axis="x"))
    # workers' huts, a barrack, a store
    for i, (x, z, front) in enumerate(((50, 296, "east"), (50, 314, "east"), (50, 332, "east"), (74, 296, "west"), (74, 314, "west"), (74, 332, "west"))):
        house(x, z, x + 12, z + 10, 1 + i % 2, pick(["weathered_planks", "town_stone"]), front, True, "weathered_planks", .2)
        ROOMS.append((f"hut {i}", x + 6, G, z + 5))
    quarters(48, 392, 88, 424, 2, BRICK, ["bunk_bed", "bunk_bed", "metal_shelf", "office_desk", "radiator"], ("west", "east"))
    hall(180, 392, 216, 426, 8, SHEET, [("west", 406, 411, True), ("south", 194, 199, True)], clutter=40)
    ROOMS.extend([("barrack", 60, G + 6, 408), ("store", 198, G, 408)])
    # footbridge of planks
    z = 342
    xs = wet(z) + wet(z + 1)
    a, b = min(xs) - 2, max(xs) + 2
    w.fill(a, G - 1, z, b, G - 1, z + 1, "weathered_planks")
    rail(a + 1, z, b - 1, z, G, "north")
    rail(a + 1, z + 1, b - 1, z + 1, G, "south")
    m = (a + b) // 2
    FOOT = ((m - 2, G - 2, z - 1), (m + 2, G + 8, z + 2))
    nest(a - 4, z - 1, "east")
    nest(b + 4, z - 1, "west")
    # valley road and its bridge
    w.fill(26, G - 1, 436, 222, G - 1, 445, YARD)
    xs = [x for z in range(436, 446) for x in wet(z)] or [x for z in (434, 447) for x in wet(z)]
    a, b = min(xs + wet(434) + wet(447)) - 1, max(xs + wet(434) + wet(447)) + 1
    w.fill(a, G - 1, 436, b, G - 1, 445, YARD)
    for z in (435, 446):
        w.fill(a, G - 1, z, b, G, z, CONCRETE)
    chicane(a, 436, b, 445, "x")
    m = (a + b) // 2
    ROADB = ((m - 2, G - 2, 434), (m + 2, G + 8, 447))
    # steps out of the river
    xs = wet(380)
    for x, facing in ((min(xs), "east"), (max(xs), "west")):
        back = x + (-1 if facing == "east" else 1)
        w.fill(back, 54, 380, back, G - 1, 380, CONCRETE)
        w.clear(back, G, 380, back, G + 2, 380)
        for y in range(56, G):
            w.set(x, y, 380, state("steel_ladder", facing=facing, waterlogged=False))
        SWIM.append(((x - 1, 54, 379), (x + 1, 68, 381)))
    cover(44, 280, 130, 292, 8)
    cover(44, 350, 120, 388, 14)
    cover(180, 320, 218, 388, 14)
    cover(60, 428, 218, 458, 14)
    ring_wall(27, 462, 221, 462, 4, CONCRETE, gaps=((58, 462, 69, 462),))
    w.fill(58, G - 1, 446, 69, G - 1, L - 1, YARD)
    w.gate(58, G, 462, 69, G + 3, 462, "south", True)
    exit_to("valley_gate", (58, G, 466), (69, G + 3, 476), lever=lever)


def line():
    """The railway along the south end. The river has taken the middle of its bridge."""
    z = 450
    xs = [x for q in range(z - 3, z + 4) for x in range(40, 222) if w.name(x, RIVER, q) == "water"]
    a, b = min(xs), max(xs)
    railway(z, 26, 226, (a, b))
    for x in range(a, b + 1):
        left = min(x - a, b - x)
        for q in range(-2, 3):
            if left < 4 or left == 4 and q % 2:
                w.set(x, G - 1, z + q, "rusted_plate" if chance(.4) else "steel_plate")
        if left < 4:
            w.set(x, G, z, state("railway_track", axis="x"))
        if left < 5:
            for q in (-3, 3):
                w.set(x, G - 1, z + q, state("steel_beam", axis="x"))
    m = (a + b) // 2
    # what fell lies on the bed, well under water
    w.fill(m - 3, 55, z - 2, m + 3, 56, z - 1, [("rusted_plate", 0), ("steel_plate", .4)])
    for x in (a - 1, b + 1):
        for q in (-2, 2):
            w.set(x, G, z + q, state("concrete_barrier", facing="east"))
    engine(a - 34, z, False)
    wagon(a - 50, z, 13, "box", True)
    wagon(a - 66, z, 13, "tank")
    wagon(b + 14, z, 13, "flat")


def hidden():
    """Tight and dark: a ladder in the wall between the galleries, the east end of the lower one, the cellar of the powerhouse."""
    w.clear(83, 62, 214, 83, 63, 215)
    w.clear(83, 62, 215, 83, 81, 215)
    w.clear(83, 80, 212, 83, 81, 215)
    w.clear(84, 80, 211, 85, 81, 213)
    ladder(83, 215, 62, 79, "north")
    dark(150, 62, 210, 204, 66, 215)
    ground(64)
    cellar("powerhouse cellar", 84, 246, 136, 270, (88, 132))


def lights():
    ground(UP)
    lamp_line(40, 201, 226, 201, "south", 26)
    lamp_line(37, 60, 37, 196, "west", 24)
    lamp_line(219, 60, 219, 196, "east", 24)
    lamp_line(38, 55, 218, 55, "north", 24)
    ground(64)
    conexes(150, 380, 218, 432, 2)
    conexes(44, 344, 130, 390, 2)
    park(120, 380, 178, 432, 1, ["tanker_wreck"])
    lamp_line(44, 434, 150, 434, "south", 19)
    for x, z, facing in ((74, 280, "east"), (184, 276, "south"), (176, 400, "east"), (150, 290, "west")):
        mast(x, z, facing, chance(.7))


def wrecks():
    ground(UP)
    w.vehicle("truck_wreck", 63, UP, 203, "north")
    w.vehicle("burnt_car", 95, UP, 210, "south")
    w.vehicle("van_wreck", 199, UP, 203, "south")
    park(120, 16, 131, 44, 2)
    park(38, 46, 218, 54, 5)
    park(28, 60, 36, 196, 4)
    park(220, 60, 228, 196, 3)
    ground(64)
    park(26, 386, 33, 432, 2)
    park(72, 436, 150, 445, 3)
    park(44, 350, 120, 388, 2)
    park(184, 396, 212, 422, 2, ["forklift_wreck"])
    park(180, 320, 218, 388, 2, ["truck_wreck", "pickup_wreck"])


def ways_out():
    exit_to("north_road", (120, UP, 1), (131, UP + 3, 9))
    exit_to("motorboat", (106, 101, 86), (110, 104, 94), 30, price={"item": "minecraft:emerald", "count": 5, "scrip": 300})
    passage(44, 211, 59, 214, 62, lit=0)
    w.clear(59, 62, 211, 60, 65, 214)
    exit_to("drain", (44, 62, 211), (52, 64, 214), chance=.5)
    exit_to("ridge_trail", (228, UP, 466), (240, UP + 14, 477))
    for x, z, yaw in ((30, 20, -45), (112, 60, 0), (224, 60, 45), (32, 120, -90), (224, 130, 90), (232, 330, 90)):
        spawn(x, z, yaw)
    for x, z, yaw in ((46, 240, -45), (46, 366, -90), (100, 456, 180), (212, 456, 135), (214, 350, 90), (190, 262, 0)):
        spawn(x, z, yaw)


if __name__ == "__main__":
    sys.exit(main())
