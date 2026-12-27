"""The metro, 512 x 112: two stations and a depot on one line, mostly below ground. Between neighbors there are three tubes each: a train that
stands across the whole tunnel, a tunnel under water, a fall of rock with a gap in it, a checkpoint, and two service corridors.

python scripts/metro_map.py [--picture]
"""
import sys

import mapkit
from parts import *

W, L = 512, 112
STREET_Y, HALL_Y, TRACK_Y = 64, 54, 40
A, B = (40, 46), (64, 70)
w = None
TILES = [("metro_tiles", 0), ("cracked_concrete", .08)]
GREEN = [("green_metro_tiles", 0), ("metro_tiles", .06)]
PAVED = [("granite_paver", 0), ("floor_tiles", .28), ("cracked_floor_tiles", .14)]


def main():
    global w
    w = mapkit.World(W, L, 16, 96, 88)
    use(w)
    x, z = grids()
    plazas = (x >= 36) & (x <= 124) & (z >= 20) & (z <= 92) | (x >= 222) & (x <= 304) & (z >= 22) & (z <= 90)
    depot = (x >= 400) & (x <= 500) & (z >= 14) & (z <= 98)
    blocks = 80 + (np.kron(w.r.integers(0, 4, (W // 16, L // 16)), np.ones((16, 16), int)) * 4)
    height = np.where(depot, 39, np.where(plazas, 63, blocks))
    w.land(height, ROCK, "roof_felt", 1)
    w.paint((w.heights() == 63) & plazas[:, None, :], STREET)
    w.paint((w.heights() == 39) & depot[:, None, :], [("ballast", 0), ("dead_turf", .08), ("oily_concrete", .06)])
    facades(plazas, depot)
    for x0, x1, name in ((44, 140, "west station"), (214, 310, "middle station")):
        station(x0, x1, name)
    tubes()
    corridors()
    hidden()
    depot_yard()
    street()
    ways_out()
    roadblocks()
    ribs()
    wrecks()
    lights()
    ground(TRACK_Y)
    army(402, 16, 498, 97, ["battery", "carrier"])
    yards(402, 16, 498, 40, 1)
    yards(402, 70, 498, 97, 1)
    ground(STREET_Y)
    army(38, 22, 122, 90, ["checkpoint", "armor"])
    locked("metro", 38, 22, 122, 90, "vault", False)
    army(224, 24, 302, 88, ["checkpoint", "carrier"])
    locked("metro", 224, 24, 302, 88, "store", False)
    yards(40, 24, 120, 88, 2, ("brick", "hedge", "concrete"))
    yards(226, 26, 300, 86, 2, ("brick", "hedge", "chain"))
    relief(5, plazas, 30)
    thickets(plazas, 200)
    flora(plazas, 2600)
    flora(depot, 2200)
    w.connect()
    ivy(14)
    return finish("metro", settings(25, 8, 4, 8), ((112, 60), (HALL_Y + 3, 53), (TRACK_Y + 3, 38), (39, 33)), [
        ("west and middle", (100, 41, 55), (262, 41, 55), [
            ("train", ((176, 39, 38), (180, 47, 48))),
            ("flooded tunnel", ((176, 30, 62), (180, 47, 72))),
            ("service corridor", ((176, 53, 80), (180, 59, 86)))]),
        ("middle and depot", (262, 41, 55), (450, 40, 56), [
            ("rockfall", ((352, 39, 38), (358, 47, 48))),
            ("checkpoint", ((352, 39, 62), (358, 47, 72))),
            ("cable corridor", ((352, 53, 24), (358, 59, 30)))])])


def facades(plazas, depot):
    """House fronts that nobody can enter, around everything that is open to the sky."""
    x, z = grids()
    near = np.zeros_like(plazas)
    for dx, dz in DIRS.values():
        near |= np.roll(plazas, (dx, dz), (0, 1))
    near &= ~plazas
    y = w.heights()
    wall = near[:, None, :] & (y >= 63) & (w.a > 0)
    kinds = ["ochre_plaster", "rose_plaster", "factory_brick", "office_plaster", "town_stone"]
    part = ((x // 12 + z // 14) % len(kinds))
    for i, kind in enumerate(kinds):
        w.paint(wall & (part == i)[:, None, :], kind)
    along = np.where((z < 24) | (z > 86), x, z)
    window = wall & ((along % 4) < 2)[:, None, :] & (((y - 65) % 5) < 2) & (y >= 69)
    w.paint(window, WINDOW)
    w.paint(wall & (y == 63 + 1), "town_stone")
    near = np.zeros_like(depot)
    for dx, dz in DIRS.values():
        near |= np.roll(depot, (dx, dz), (0, 1))
    w.paint((near & ~depot)[:, None, :] & (y >= 36) & (w.a > 0), CONCRETE)
    w.paint((near & ~depot)[:, None, :] & (y > 63) & (w.a > 0), BRICK)


def ribs():
    """Buttresses and a pipe along the bare walls of the depot."""
    for n, a, b, along in ((14, 400, 500, "x"), (98, 400, 500, "x"), (400, 14, 98, "z"), (500, 14, 98, "z")):
        for at in range(a + 5, b - 3, 10):
            for q in (at, at + 1):
                x, z = (q, n) if along == "x" else (n, q)
                if all(w.free(x, y, z) for y in range(TRACK_Y, 63)):
                    w.fill(x, TRACK_Y, z, x, 60, z, "stained_concrete")
                    w.set(x, 61, z, "stained_concrete_slab" + LOWER)
        for at in range(a, b + 1):
            x, z = (at, n) if along == "x" else (n, at)
            w.set(x, 50, z, "rusted_pipe", over=False)


def station(x0, x1, name):
    """An island platform with two barrel-vaulted track bays, a flat coffered seating ceiling,
    parallel bench rows flanking a wide central walkway, and a hall with ticket gates above."""
    z0, z1 = A[0], B[1]
    # Solid backing shell up to y=52 so the upper ticket hall floor (y=53) sits solidly on top
    w.fill(x0, 38, z0 - 2, x1, 52, z1 + 2, CONCRETE)
    # Track beds & platform deck (ballast y=39, rails y=40, platform top y=40, standing y=41)
    w.fill(x0, 39, z0, x1, 39, z1, "ballast")
    w.clear(x0, TRACK_Y, z0, x1, 44, z1)
    # Carve central flat coffered seating bay (z=49..61, clear y=41..45 = 5 blocks headroom)
    w.clear(x0, 41, 49, x1, 45, 61)
    # Barrel-vault curve profile: (z, top_clear_y, block_y, kind_suffix, facing)
    vault = (
        # North track bay (z=40..47, crown at z=43..44, underside y=47.5)
        (40, 44, 45, "stairs", "north"),
        (41, 45, 46, "stairs", "north"),
        (42, 46, 47, "stairs", "north"),
        (43, 46, 47, "slab", None),
        (44, 46, 47, "slab", None),
        (45, 46, 47, "stairs", "south"),
        (46, 45, 46, "stairs", "south"),
        (47, 44, 45, "stairs", "south"),
        # South track bay (z=63..70, crown at z=66..67, underside y=47.5)
        (63, 44, 45, "stairs", "north"),
        (64, 45, 46, "stairs", "north"),
        (65, 46, 47, "stairs", "north"),
        (66, 46, 47, "slab", None),
        (67, 46, 47, "slab", None),
        (68, 46, 47, "stairs", "south"),
        (69, 45, 46, "stairs", "south"),
        (70, 44, 45, "stairs", "south"),
    )
    for z, clear_top, vy, kind, facing in vault:
        w.clear(x0, TRACK_Y, z, x1, clear_top, z)
        if kind == "stairs":
            body = state("stained_concrete_stairs", facing=facing, half="top", shape="straight", waterlogged=False)
        else:
            body = state("stained_concrete_slab", type="top", waterlogged=False)
        w.fill(x0, vy, z, x1, vy, z, body)
    # Recessed flat coffered ceiling over central seating area (y=46, top slab -> underside 46.5)
    w.fill(x0, 46, 49, x1, 46, 61, state("architectural_white_slab", type="top", waterlogged=False))
    # Longitudinal arch beams framing the two track vaults (z=48 and z=62 at y=45..46)
    for z in (48, 62):
        w.fill(x0, 45, z, x1, 45, z, "limestone_curb")
        w.fill(x0, 46, z, x1, 46, z, "charcoal_cladding")
    # Outer tiled track walls (z=39 and z=71) with dark curb and eye-level green stripe
    for z in (z0 - 1, z1 + 1):
        w.fill(x0, TRACK_Y, z, x1, 45, z, TILES)
        w.fill(x0, TRACK_Y, z, x1, TRACK_Y, z, "charcoal_cladding")
        w.fill(x0, 43, z, x1, 43, z, GREEN)
    # Station end walls with crisp tube portal trim
    for x in (x0 - 1, x1 + 1):
        w.fill(x, TRACK_Y, z0 - 1, x, 48, z1 + 1, TILES)
        w.fill(x, 43, z0 - 1, x, 43, z1 + 1, GREEN)
        for tz0, tz1 in (A, B):
            w.fill(x, TRACK_Y, tz0 - 1, x, 46, tz1 + 1, "charcoal_cladding")
    # Platform deck (granite paver & tiles) with yellow safety edges and central walkway trim
    w.fill(x0, TRACK_Y, A[1] + 1, x1, TRACK_Y, B[0] - 1, PAVED)
    for z in (A[1] + 1, B[0] - 1):
        w.fill(x0, TRACK_Y, z, x1, TRACK_Y, z, "platform_edge")
    for z in (53, 57):
        w.fill(x0 + 2, TRACK_Y, z, x1 - 2, TRACK_Y, z, "limestone_curb")
    # Structural columns, matching vault arch ribs, flat ceiling cross-beams, and parallel bench banks
    pillars = list(range(x0 + 6, x1 - 2, 10))
    for x in pillars:
        # Columns directly under the longitudinal arch beams (z=48 and z=62)
        for z in (48, 62):
            w.set(x, 41, z, "charcoal_cladding")
            w.fill(x, 42, z, x, 44, z, GREEN)
            w.set(x, 45, z, "limestone_curb")
        # Bright limestone coffer cross-beam spanning the flat central roof
        w.fill(x, 46, 48, x, 46, 62, "limestone_curb")
        # Matching limestone arch rib across both track barrel vaults
        for z, _, vy, kind, facing in vault:
            if kind == "stairs":
                rib = state("limestone_curb_stairs", facing=facing, half="top", shape="straight", waterlogged=False)
            else:
                rib = state("limestone_curb_slab", type="top", waterlogged=False)
            w.set(x, vy, z, rib)
        # Parallel bench rows (facing outward toward tracks) leaving z=53..57 central aisle clear!
        for bx in (x + 3, x + 4, x + 5):
            if bx >= x1 - 2:
                continue
            # Keep clear of platform roadblocks (x0+14, x0+80)
            if abs(bx - (x0 + 14)) <= 3 or abs(bx - (x0 + 80)) <= 3:
                continue
            prop(bx, 41, 51, "park_bench", "north")
            prop(bx, 41, 59, "park_bench", "south")
    ground(41)
    # Recessed linear lighting strips running parallel to the station on the flat coffered ceiling
    for x in range(x0 + 3, x1 - 2, 5):
        for z in (52, 55, 58):
            if w.free(x, 45, z):
                w.set(x, 45, z, state("tube_light" if chance(.65) else "broken_tube_light", facing="east"))
    # Subtle track-bay work lights under the vault crowns
    for x in range(x0 + 10, x1 - 5, 16):
        for z in (43, 67):
            w.set(x, 46, z, state("tube_light" if chance(.55) else "broken_tube_light", facing="east"))
    for z in (43, 67):
        for x in range(x0, x1 + 1):
            w.set(x, TRACK_Y, z, state("railway_track", axis="x"))
    # the hall over the west half
    hx0, hx1, hz0, hz1 = x0 + 4, x0 + 66, 38, 72
    w.fill(hx0 - 1, 53, hz0 - 1, hx1 + 1, 60, hz1 + 1, CONCRETE)
    w.clear(hx0, HALL_Y, hz0, hx1, 58, hz1)
    w.walls(hx0 - 1, HALL_Y, hz0 - 1, hx1 + 1, 58, hz1 + 1, TILES)
    w.walls(hx0 - 1, 55, hz0 - 1, hx1 + 1, 55, hz1 + 1, GREEN)
    w.fill(hx0, 53, hz0, hx1, 53, hz1, PAVED)
    for x in range(hx0 + 8, hx1 - 3, 9):
        for z in (45, 65):
            w.fill(x, HALL_Y, z, x, 58, z, GREEN)
    ground(HALL_Y)
    lamps(hx0 + 3, hz0 + 3, hx1 - 2, hz1 - 2, 58, 6, .5)
    # ticket gates: a line of them with three gaps
    gate = x0 + 32
    for z in range(hz0, hz1 + 1):
        if z not in (43, 55, 56, 67):
            w.set(gate, HALL_Y, z, state("turnstile", facing="west"))
            if z % 4 == 0 and z not in (44, 68):
                w.fill(gate, HALL_Y, z, gate, HALL_Y + 1, z, "steel_plate")
            else:
                w.set(gate, HALL_Y + 1, z, "industrial_window")
    # stairs to the platform centered in the central aisle (z=54..57)
    w.flight(x0 + 60, 41, 57, "west", 13, 4)
    for z in (53, 58):
        for x in range(x0 + 48, x0 + 61):
            w.set(x, HALL_Y, z, state("railing", north=z == 58, south=z == 53, east=False, west=False), over=False)
    w.clear(x0 + 47, HALL_Y, 54, x0 + 47, HALL_Y + 2, 57)
    w.set(x0 + 61, 44, 55, state("exit_sign", facing="east"), over=False)
    # and to the street in front of them
    for z, way in ((41, "west"), (66, "west")):
        w.flight(x0 + 20, HALL_Y, z, way, 10, 4)
        w.clear(x0 + 9, STREET_Y, z - 3, x0 + 10, STREET_Y + 2, z)
    against(hx0, hz0, hx1, hz1, HALL_Y, ["metal_shelf", "electrical_cabinet", "wooden_crate", "park_bench", "office_desk"], 60)
    scatter(hx0 + 1, hz0 + 1, hx1 - 1, hz1 - 1, HALL_Y, JUNK, 24)
    for z in (39, 69):
        w.set(hx0 + 14, 57, z, state("exit_sign", facing="east"), over=False)
    nest(gate + 6, 52, "west", HALL_Y)
    ground(41)
    # Keep the central walking aisle (z=53..57) free of junk clutter
    scatter(x0 + 2, 48, x1 - 2, 50, 41, JUNK, 8)
    scatter(x0 + 2, 60, x1 - 2, 62, 41, JUNK, 8)
    nest(x0 + 74, 50, "east", 41)
    nest(x0 + 74, 60, "east", 41)
    ROOMS.extend([(name, x1 - 6, 41, 55), (f"{name} hall", gate + 4, HALL_Y, 48)])


def tube(x0, x1, track):
    z0, z1 = track
    w.fill(x0, 38, z0 - 1, x1, 47, z1 + 1, CONCRETE)
    w.fill(x0, 39, z0, x1, 39, z1, "ballast")
    w.clear(x0, TRACK_Y, z0, x1, 45, z1)
    m = (z0 + z1) // 2
    for x in range(x0, x1 + 1):
        w.set(x, TRACK_Y, m, state("railway_track", axis="x"))
        w.set(x, 44, z0, "thin_pipe")
        w.set(x, 45, z1, "rusted_pipe")
        if x % 11 == 5:
            w.set(x, 45, m, state("tube_light" if chance(.35) else "broken_tube_light", facing="east"))


def car(x0, x1, track, seats=True):
    """A metro car as wide as the tunnel: the way leads through it."""
    z0, z1 = track
    m = (z0 + z1) // 2
    w.fill(x0, TRACK_Y, z0, x1, TRACK_Y, z1, "steel_plate")
    w.clear(x0, 41, z0, x1, 45, z1)
    for z in (z0, z1):
        w.fill(x0, 41, z, x1, 43, z, BLUE)
        for x in range(x0 + 2, x1 - 1, 4):
            w.fill(x, 42, z, x + 1, 42, z, WINDOW)
    for x in (x0, x1):
        w.fill(x, 41, z0, x, 43, z1, BLUE)
        w.clear(x, 41, m, x, 42, m)
    w.fill(x0, 44, z0, x1, 44, z1, "corrugated_metal")
    if seats:
        for x in range(x0 + 2, x1 - 1):
            for z, way in ((z0 + 1, "south"), (z1 - 1, "north")):
                if chance(.6):
                    w.set(x, 41, z, state("park_bench", facing=way))
        for x in range(x0 + 4, x1 - 2, 5):
            w.set(x, 43, m, state("tube_light" if chance(.4) else "broken_tube_light", facing="east"))


def tubes():
    for x0, x1 in ((8, 43), (141, 213), (311, 399)):
        for track in (A, B):
            tube(x0, x1, track)
    for x in (43, 141, 213, 311):
        for z0, z1 in (A, B):
            w.clear(x, TRACK_Y, z0, x, 45, z1)
            w.set(x, TRACK_Y, (z0 + z1) // 2, state("railway_track", axis="x"))
    # a train that stands across the tunnel to the middle station
    for x0 in (151, 170, 189):
        car(x0, x0 + 17, A)
    # the other tunnel dips under water; in its middle there is no air
    x0, x1 = 148, 206
    z0, z1 = B
    w.fill(x0 - 1, 32, z0 - 1, x1 + 1, 39, z1 + 1, CONCRETE)
    for x in range(x0, x1 + 1):
        deep = min(4, 1 + min(x - x0, x1 - x) // 3)
        w.clear(x, TRACK_Y, z0, x, TRACK_Y, z1)
        w.fill(x, 40 - deep, z0, x, 39, z1, "water[level=0]")
    w.fill(170, 39, z0, 184, 45, z1, [("mossy_concrete", 0), ("cracked_concrete", .3)])
    # rockfall: earth and concrete to the roof, one gap to squeeze through
    z0, z1 = A
    for x in range(344, 367):
        gap = 43 + round(2 * np.sin(x / 3.1))
        for z in range(z0, z1 + 1):
            for y in range(TRACK_Y, 46):
                if not (z in (gap, gap + 1) and y < 43):
                    w.set(x, y, z, pick(["packed_dirt", "cliff_rock", "cracked_concrete", "cliff_rock"]))
                else:
                    w.set(x, y, z, AIR)
    for x in (342, 368):
        for z in range(z0, z1 + 1):
            if chance(.6):
                w.set(x, TRACK_Y, z, state("concrete_rubble", facing="north"))
    # checkpoint in the other one
    z0, z1 = B
    for x in range(330, 380):
        w.set(x, TRACK_Y, 67, AIR)
    chicane(332, z0, 380, z1, "x", TRACK_Y)
    prop(341, TRACK_Y, 66, "work_light", "west")
    prop(373, TRACK_Y, 68, "work_light", "east")
    for x in (24, 324, 390):
        w.fill(x, TRACK_Y, 40, x, TRACK_Y, 41, state("cable_reel", facing="north"))


def corridors():
    # from hall to hall along the south side
    passage(112, 81, 224, 84, HALL_Y, 4, .4)
    w.clear(107, HALL_Y, 73, 109, HALL_Y + 2, 84)
    passage(107, 74, 109, 84, HALL_Y, 3)
    w.clear(107, HALL_Y, 72, 109, HALL_Y + 2, 74)
    w.clear(109, HALL_Y, 81, 112, HALL_Y + 2, 84)
    passage(225, 74, 227, 84, HALL_Y, 3)
    w.clear(225, HALL_Y, 72, 227, HALL_Y + 2, 74)
    w.clear(224, HALL_Y, 81, 225, HALL_Y + 2, 84)
    for x in (130, 152, 200, 214):
        w.fill(x, HALL_Y, 81, x, HALL_Y + 3, 84, "stained_concrete")
        w.clear(x, HALL_Y, 82, x, HALL_Y + 1, 82)
        w.door(x, HALL_Y, 82, "west")
    against(113, 81, 223, 81, HALL_Y, ["electrical_cabinet", "metal_shelf", "gas_cylinders"], 50)
    ROOMS.append(("service corridor", 180, HALL_Y, 83))
    # from the middle hall along the north side to a balcony over the depot
    passage(262, 25, 402, 28, HALL_Y, 4, .1)
    passage(258, 25, 260, 37, HALL_Y, 3)
    w.clear(258, HALL_Y, 36, 260, HALL_Y + 2, 38)
    w.clear(260, HALL_Y, 25, 262, HALL_Y + 2, 28)
    for x in (290, 330, 380):
        w.fill(x, HALL_Y, 25, x, HALL_Y + 3, 28, "stained_concrete")
        w.clear(x, HALL_Y, 26, x, HALL_Y + 1, 26)
        w.door(x, HALL_Y, 26, "west")
    against(263, 28, 398, 28, HALL_Y, ["electrical_cabinet", "metal_shelf", "valve"], 50)
    w.clear(399, HALL_Y, 25, 404, HALL_Y + 3, 28)
    w.fill(400, 53, 24, 406, 53, 29, "catwalk")
    w.flight(419, TRACK_Y, 28, "west", 14, 3, "catwalk_stairs", None)
    rail(400, 24, 405, 24, HALL_Y, "north")
    rail(400, 29, 405, 29, HALL_Y, "south")
    ROOMS.append(("cable corridor", 340, HALL_Y, 27))


def hidden():
    """Tight and dark: ducts with ladders between the tracks and the corridors above them, on this side of each divide."""
    shaft(320, 27, TRACK_Y, HALL_Y, "south")
    crawl(320, 30, 320, 38, TRACK_Y)
    w.clear(320, TRACK_Y, 28, 320, TRACK_Y + 1, 40)
    shaft(146, 82, TRACK_Y, HALL_Y, "north")
    crawl(146, 72, 146, 79, TRACK_Y)
    w.clear(146, TRACK_Y, 70, 146, TRACK_Y + 1, 81)
    # no light at all in the train and at the rockfall
    dark(148, TRACK_Y, 39, 207, 46, 47)
    dark(330, TRACK_Y, 39, 385, 46, 47)


def lights():
    ground(STREET_Y)
    for x0, x1, z0, z1 in ((38, 122, 23, 89), (224, 302, 25, 87)):
        lamp_line(x0, z0, x1, z0, "south", 20)
        lamp_line(x0, z1, x1, z1, "north", 20)
    ground(TRACK_Y)
    conexes(402, 16, 476, 34, 1)
    conexes(464, 44, 498, 84, 1)
    park(402, 16, 476, 34, 1, ["tanker_wreck"])
    for x, z, facing in ((404, 90, "east"), (496, 40, "west"), (470, 18, "south")):
        mast(x, z, facing, chance(.7))


def wrecks():
    ground(STREET_Y)
    park(40, 24, 120, 88, 5)
    park(226, 26, 300, 86, 5)
    ground(TRACK_Y)
    park(434, 89, 474, 96, 1, ["forklift_wreck"])
    park(402, 16, 476, 34, 2, ["truck_wreck", "pickup_wreck"])


def depot_yard():
    ground(TRACK_Y)
    # the tracks fan out into four
    for z in (43, 55, 67, 79):
        for x in range(400 if z in (43, 67) else 416, 494):
            w.set(x, TRACK_Y, z, state("railway_track", axis="x"))
        w.set(494, TRACK_Y, z, state("buffer_stop", facing="west"))
    for x, z in ((424, 43), (446, 43), (430, 55), (466, 55), (420, 79), (442, 79), (470, 67)):
        car(x, x + 17, (z - 2, z + 2))
        for side in (z - 2, z + 2):
            w.clear(x + 8, 41, side, x + 9, 42, side)
            w.set(x + 8, TRACK_Y, side + (1 if side > z else -1), "stained_concrete_slab" + LOWER)
    # a roof over the west part, a workshop in the south, a control tower in the north
    for x in range(404, 462, 14):
        for z in (36, 49, 61, 73, 86):
            w.fill(x, TRACK_Y, z, x, TRACK_Y + 11, z, state("steel_beam", axis="y"))
    w.fill(402, TRACK_Y + 12, 34, 462, TRACK_Y + 12, 88, [("corrugated_metal", 0), ("rusted_corrugated_metal", .3), (AIR, .1)])
    w.clear(462, TRACK_Y + 12, 34, 463, TRACK_Y + 12, 88)
    hall(432, 88, 476, 97, 6, BRICK, [("north", 440, 445, True), ("north", 462, 467, True)], ["workbench", "lathe", "metal_shelf", "gas_cylinders"], JUNK, 14, windows=((3, 2),), holes=0)
    w.fill(478, TRACK_Y, 20, 489, TRACK_Y + 14, 30, BRICK)
    for k in range(3):
        w.clear(479, TRACK_Y + 5 * k, 21, 488, TRACK_Y + 3 + 5 * k, 29)
        for x in (478, 489):
            w.fill(x, TRACK_Y + 1 + 5 * k, 23, x, TRACK_Y + 2 + 5 * k, 27, WINDOW)
        w.fill(480, TRACK_Y + 1 + 5 * k, 30, 487, TRACK_Y + 2 + 5 * k, 30, WINDOW)
    w.flight(481, TRACK_Y, 21, "east", 5, 1)
    w.flight(481, TRACK_Y + 5, 29, "east", 5, 1)
    w.fill(481, TRACK_Y, 22, 485, TRACK_Y + 3, 22, AIR)
    w.clear(483, TRACK_Y, 30, 484, TRACK_Y + 1, 30)
    w.door(483, TRACK_Y, 30, "south")
    w.door(484, TRACK_Y, 30, "south", hinge="right")
    for k in range(3):
        against(479, 21, 488, 29, TRACK_Y + 5 * k, ["control_panel", "office_desk", "office_chair", "electrical_cabinet"], 16)
    ROOMS.extend([("workshop", 454, TRACK_Y, 92), ("control room", 483, TRACK_Y + 10, 25)])
    cover(402, 16, 476, 34, 14)
    cover(464, 46, 498, 96, 14)
    scatter(402, 34, 498, 86, TRACK_Y, JUNK + ["cable_reel", "tire_stack"], 70)


def street():
    ground(STREET_Y)
    GLASS = [("industrial_window", 0), ("broken_industrial_window", .12)]
    GREEN_CANOPY = [("green_leaves", 0), ("autumn_leaves", .18)]
    AUTUMN_CANOPY = [("autumn_leaves", 0), ("green_leaves", .16)]

    def plaza_tree(tx, tz, autumn=False):
        w.fill(tx - 1, G, tz - 1, tx + 1, G, tz + 1, "stained_concrete")
        w.set(tx, G, tz, "dead_turf")
        h = 6 if autumn else 7
        for k in range(1, h + 1):
            w.set(tx, G + k, tz, state("dead_log", axis="y"))
        canopy = AUTUMN_CANOPY if autumn else GREEN_CANOPY
        for dy, rad in ((-1, 2.2), (0, 2.5), (1, 1.8), (2, 1.0)):
            for a in range(-3, 4):
                for b in range(-3, 4):
                    if a * a + b * b <= rad * rad:
                        w.set(tx + a, G + h + dy, tz + b, pick(canopy)[0], over=False)

    def kiosk(kx, kz, mat):
        w.fill(kx, G - 1, kz, kx + 6, G - 1, kz + 6, "floor_tiles")
        w.walls(kx, G, kz, kx + 6, G + 3, kz + 6, [(mat, 0), ("cracked_concrete", .08)])
        # Glass display windows on north & west sides
        w.fill(kx + 2, G + 1, kz, kx + 4, G + 2, kz, GLASS)
        w.fill(kx, G + 1, kz + 2, kx, G + 2, kz + 4, GLASS)
        w.fill(kx - 1, G + 4, kz - 1, kx + 7, G + 4, kz + 7, "rusted_corrugated_metal")
        opening(kx + 2, kz + 6, kx + 4, kz + 6, 3, G)
        opening(kx + 6, kz + 2, kx + 6, kz + 4, 3, G)
        scatter(kx + 1, kz + 1, kx + 5, kz + 5, G, ["metal_shelf", "wooden_crate", "cardboard_boxes"], 3)

    for x0, x1, z0, z1 in ((36, 124, 20, 92), (222, 304, 22, 90)):
        cover(x0 + 2, z0 + 2, x1 - 2, z1 - 2, 26)
        for x in range(x0 + 6, x1, 14):
            for z in (z0 + 1, z1 - 1):
                if w.free(x, G, z):
                    prop(x, G, z, "park_bench", "south" if z < 50 else "north")
                    prop(x + 2, G, z, "trash_bin", "south" if z < 50 else "north")
        # Corner kiosks & tree groves breaking up the open cobble (no duplicate lamp rows — lights() already handles lamps!)
        kiosk(x0 + 8, z0 + 8, "factory_brick")
        kiosk(x1 - 16, z0 + 8, "ochre_plaster")
        plaza_tree(x0 + 26, z0 + 14, autumn=True)
        plaza_tree(x1 - 26, z0 + 14, autumn=False)
        plaza_tree(x0 + 18, z1 - 14, autumn=False)
        plaza_tree(x1 - 18, z1 - 14, autumn=True)

    # Covered concrete & glass subway entrance canopies over all 4 stair openings
    for x0 in (44, 214):
        for z in (41, 66):
            for x in range(x0 + 10, x0 + 21):
                for q in (z - 4, z + 1):
                    w.fill(x, G, q, x, G, q, "town_stone")
            w.fill(x0 + 21, G, z - 4, x0 + 21, G, z + 1, "town_stone")
            cx0, cz0, cx1, cz1 = x0 + 10, z - 4, x0 + 21, z + 1
            w.fill(cx0, G + 4, cz0, cx1, G + 4, cz1, "stained_concrete")
            w.fill(cx0 + 1, G + 4, cz0 + 1, cx1 - 1, G + 4, cz1 - 1, GLASS)
            for sx in (cx0, cx1):
                for sz in (cz0, cz1):
                    w.fill(sx, G, sz, sx, G + 3, sz, state("steel_beam", axis="y"))
            w.fill(cx1, G, cz0, cx1, G + 3, cz1, GLASS)
            w.set((cx0 + cx1) // 2, G + 3, (cz0 + cz1) // 2, state("work_light", facing="north"))


def roadblocks():
    """The army held the line to the end: posts in the halls, on the platforms, in the tunnels, at the depot and on the streets."""
    for x0 in (44, 214):
        # between the stairs from the street and the ticket gates; then the far end of the platform
        roadblock(x0 + 22, 38, 72, HALL_Y, deep=5, flip=x0 > 100, traps=False)
        roadblock(x0 + 80, 47, 63, 41, flip=x0 < 100, traps=False)
        roadblock(x0 + 14, 47, 63, 41, flip=x0 > 100, traps=False)
    # the dead tunnels, the ways into the train and the water, and the way to the depot
    for at, (lo, hi), flip in ((30, A, False), (28, B, True), (316, A, True), (384, A, False)):
        roadblock(at, lo, hi, TRACK_Y, flip=flip, deep=5)
    # around the barriers that stood in the last tunnel before
    for x, z in ((328, 65), (328, 68), (384, 66), (384, 69)):
        prop(x, TRACK_Y, z, "tank_trap")
    for x, z, name in ((344, 70, "ammo_crates"), (345, 70, "field_radio"), (344, 69, "shell_casings"), (360, 64, "ammo_crates"), (361, 65, "shell_casings"), (369, 70, "jerry_cans")):
        prop(x, TRACK_Y, z, name)
    # the depot's gate, and both streets out of the squares
    roadblock(485, 50, 60, TRACK_Y, deep=5, flip=True)
    roadblock(24, 50, 60, STREET_Y, car="scout_car_wreck", traps=False)
    roadblock(14, 258, 268, STREET_Y, along="z", deep=4, traps=False)
    # sandbags in both service corridors
    for x, z, way, y in ((168, 83, "west", HALL_Y), (168, 84, "west", HALL_Y), (190, 83, "east", HALL_Y), (190, 84, "east", HALL_Y), (310, 25, "west", HALL_Y), (356, 25, "east", HALL_Y)):
        for h in (0, 1):
            w.set(x, y + h, z, state("sandbags", facing=way), over=False)
    ZONES.append(("checkpoint", 164, 81, 194, 84, HALL_Y - 1, HALL_Y + 4))


def ways_out():
    w.fill(478, TRACK_Y, 97, 486, TRACK_Y + 3, 97, "steel_plate")
    lever = switch(482, TRACK_Y, 95, "north")
    # the depot's gate: a tunnel to the east
    w.fill(501, 38, 48, 511, TRACK_Y + 7, 62, CONCRETE)
    w.clear(501, TRACK_Y, 50, 511, TRACK_Y + 5, 60)
    w.fill(501, 39, 50, 511, 39, 60, YARD)
    w.gate(501, TRACK_Y, 50, 501, TRACK_Y + 5, 60, "east", True)
    lamps(504, 52, 510, 59, TRACK_Y + 5, 5, .8, "east")
    # streets lead away from both squares
    for x0, x1, z0, z1 in ((0, 35, 50, 60), (258, 268, 0, 21)):
        w.fill(x0, 64, z0, x1, 95, z1, AIR)
        w.fill(x0, 63, z0, x1, 63, z1, STREET)
    van(290, 76)
    exit_to("west_street", (4, G, 50), (14, G + 3, 60))
    exit_to("north_street", (258, G, 3), (268, G + 3, 11), chance=.5)
    exit_to("van", (290, G + 1, 77), (295, G + 3, 78), 30, price={"item": "minecraft:emerald", "count": 5, "scrip": 300})
    exit_to("depot_gate", (503, TRACK_Y, 50), (510, TRACK_Y + 3, 60), lever=lever)
    exit_to("dead_tunnel", (8, TRACK_Y, 64), (14, TRACK_Y + 3, 70), 10)
    for x, z, yaw, y in ((40, 24, -45, 64), (118, 88, 135, 64), (24, 43, -90, 40), (226, 86, -135, 64), (300, 26, 45, 64), (320, 66, 90, 40), (496, 18, 45, 40), (496, 90, 135, 40)):
        spawn(x, z, yaw, y)


if __name__ == "__main__":
    sys.exit(main())
