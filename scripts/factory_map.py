"""The abandoned factory, 320 x 320: terrain, buildings, tunnels and everything in them, with its spawns and extracts.

python scripts/factory_map.py             writes the map and its settings
python scripts/factory_map.py --picture   also draws it from above and in slices, to build/factory_map.png

Once Casey has changed and saved this map in the game, the saved one is the master: do not run this over it.
X goes east, Z goes south. The yard is at height 64: its blocks are at 63 and players stand at 64.
"""
import json
import sys

import numpy as np

from mapkit import AIR, DIRS, OPPOSITE, World, state
from models import ROOT

S, G = 320, 64
TUNNEL = 54
w = World(S, S, 32, 144, 26)
r = w.r
DATA = ROOT / "version-26.3/src/main/resources/data/ot"

CONCRETE = [("stained_concrete", 0), ("cracked_concrete", .10), ("mossy_concrete", .05)]
FLOOR = [("stained_concrete", 0), ("oily_concrete", .16), ("cracked_concrete", .12)]
BRICK = [("factory_brick", 0), ("cracked_factory_brick", .14)]
PAINT = [("painted_brick", 0), ("factory_brick", .12), ("cracked_factory_brick", .06)]
WHITE = [("whitewashed_brick", 0), ("factory_brick", .08), ("cracked_factory_brick", .05)]
YARD = [("asphalt", 0), ("cracked_asphalt", .22), ("dead_turf", .05)]
GROUND = [("dead_turf", 0), ("packed_dirt", .30)]
SHEET = [("corrugated_metal", 0), ("rusted_corrugated_metal", .26)]
BLUE = [("blue_corrugated_metal", 0), ("rusted_corrugated_metal", .16)]
WINDOW = [("industrial_window", 0), ("broken_industrial_window", .55)]
TILE = [("floor_tiles", 0), ("cracked_floor_tiles", .25)]
PLASTER = [("office_plaster", 0), ("factory_brick", .06)]
SIDES = list(DIRS)

SPAWNS, EXTRACTS, ROOMS = [], [], []


def chance(p):
    return r.random() < p


def pick(options):
    return options[r.integers(len(options))]


def prop(x, y, z, name, facing=None):
    return w.set(x, y, z, state(name, facing=facing or pick(SIDES)), over=False)


def floor_at(x, z, top=G + 20):
    for y in range(top, 40, -1):
        if not w.free(x, y, z):
            return y + 1
    return G


# ------------------------------------------------------------------ ground

def terrain():
    """Flat inside the wall, hills with a dead wood outside of it."""
    grid = r.random((22, 22))
    at = np.arange(S) / 16
    i, f = at.astype(int), at - at.astype(int)
    f = f * f * (3 - 2 * f)
    h = np.take(grid, i, 0) * (1 - f)[:, None] + np.take(grid, i + 1, 0) * f[:, None]
    h = np.take(h, i, 1) * (1 - f)[None] + np.take(h, i + 1, 1) * f[None]
    x, z = np.meshgrid(np.arange(S), np.arange(S), indexing="ij")
    out = np.maximum.reduce([25 - x, x - (S - 26), 25 - z, z - (S - 26), np.zeros_like(x)])
    height = np.round(np.minimum(out / 2.2, 9) * (0.45 + h * 0.8)).astype(int)
    # the railway and the road cut through the hills
    height[:, 44:79] = np.minimum(height[:, 44:79], np.maximum(0, np.minimum(np.abs(np.arange(44, 79) - 44), np.abs(np.arange(44, 79) - 78))[None] * 0))
    height[148:172, 200:] = 0
    w.fill(0, 40, 0, S - 1, 60, S - 1, "stone")
    w.fill(0, 61, 0, S - 1, G - 1, S - 1, GROUND)
    for up in range(1, 12):
        for px, pz in np.argwhere(height >= up):
            w.set(px, G - 1 + up, pz, "packed_dirt" if height[px, pz] > up else "dead_turf")
    return height


def tree(x, z, y):
    tall = int(r.integers(6, 12))
    for k in range(tall):
        w.set(x, y + k, z, state("dead_log", axis="y"))
    for k in range(3, tall):
        for side, (dx, dz) in DIRS.items():
            if chance(0.42):
                for n in range(1, int(r.integers(2, 4)) + (k < tall - 2)):
                    w.set(x + dx * n, y + k, z + dz * n, "dead_branch", over=False)
                    if n > 1 and chance(0.5):
                        w.set(x + dx * n, y + k + 1, z + dz * n, "dead_branch", over=False)
    w.set(x, y + tall, z, "dead_branch", over=False)


def wood(height):
    for _ in range(2600):
        x, z = (int(v) for v in r.integers(2, S - 2, 2))
        if 26 <= x < S - 26 and 26 <= z < S - 26 or 42 <= z <= 80 or 146 <= x <= 174 and z > 200:
            continue
        y = G + height[x, z]
        if w.free(x, y, z) and all(w.name(x + a, y + 1, z + b) != "dead_log" for a in range(-2, 3) for b in range(-2, 3)):
            tree(x, z, y)
    for _ in range(16000):
        x, z = (int(v) for v in r.integers(0, S, 2))
        if not (26 <= x < S - 26 and 26 <= z < S - 26):
            y = G + height[x, z]
            if w.free(x, y, z) and w.name(x, y - 1, z) in ("dead_turf", "packed_dirt"):
                w.set(x, y, z, pick(["dead_grass"] * 5 + ["tall_dead_grass"] * 3 + ["bare_shrub", "brambles"]))


def paving():
    w.fill(152, G - 1, 240, 167, G - 1, S - 1, YARD)              # road from the main gate
    w.fill(36, G - 1, 88, 283, G - 1, 99, YARD)                   # north road
    w.fill(36, G - 1, 188, 283, G - 1, 199, YARD)                 # middle road
    w.fill(36, G - 1, 262, 283, G - 1, 273, YARD)                 # south road
    for x in (84, 210, 272):
        w.fill(x, G - 1, 88, x + 9 if x != 84 else x + 7, G - 1, 273, YARD)
    w.fill(152, G - 1, 200, 167, G - 1, 262, YARD)
    w.fill(172, G - 1, 204, 270, G - 1, 260, YARD)                # container yard
    w.fill(0, G - 1, 46, S - 1, G - 1, 77, [("ballast", 0), ("dead_turf", .10), ("packed_dirt", .06)])


# ------------------------------------------------------------------ outer wall

def outer_wall():
    a, b = 28, S - 29
    for n in range(a, b + 1):
        for x, z, side in ((n, a, "north"), (n, b, "south"), (a, n, "west"), (b, n, "east")):
            if side in ("west", "east") and 47 <= z <= 76 or side == "south" and 152 <= x <= 167:
                continue
            post = (n - a) % 8 == 0
            if side in ("west", "north") and n > 150:
                # chain link where nobody cared
                for y in range(G, G + 3):
                    w.set(x, y, z, state("steel_beam", axis="y") if post else "chain_link_fence")
                w.set(x, G + 3, z, "barbed_wire")
            else:
                w.fill(x, G, z, x, G + 3, z, CONCRETE)
                if post:
                    dx, dz = DIRS[OPPOSITE[side]]
                    w.fill(x + dx, G, z + dz, x + dx, G + 3, z + dz, "stained_concrete")
                w.set(x, G + 4, z, "barbed_wire")
    # holes in it: one of them is a way out
    w.clear(a, G, 226, a, G + 4, 228)
    w.set(a, G, 225, state("concrete_rubble", facing="east"))
    # main gate
    for x in (150, 151, 168, 169):
        w.fill(x, G, b - 1, x, G + 6, b + 1, BRICK)
        w.fill(x, G + 7, b - 1, x, G + 7, b + 1, "stained_concrete")
    for x in list(range(152, 158)) + list(range(163, 168)):
        w.fill(x, G, b, x, G + 2, b, "chain_link_fence")
    for x in range(150, 170):
        w.set(x, G + 8, b, state("steel_beam", axis="x"))
    for x in (154, 157, 160, 164):
        prop(x, G, b - 8 + int(r.integers(0, 3)), "concrete_barrier", "north")


# ------------------------------------------------------------------ building parts

def shell(x0, z0, x1, z1, top, outside, inside=None, every=7, windows=((3, 4),), floor=FLOOR, wide=4):
    """Two blocks of wall, pillars that stand out, and bands of windows set into it."""
    w.fill(x0, G - 1, z0, x1, G - 1, z1, floor)
    w.clear(x0, G, z0, x1, top, z1)
    w.walls(x0, G, z0, x1, top, z1, outside)
    if inside:
        w.walls(x0 + 1, G, z0 + 1, x1 - 1, top, z1 - 1, inside)
    w.walls(x0, G, z0, x1, G, z1, CONCRETE)
    for lo, hi, axis in ((x0, x1, "x"), (z0, z1, "z")):
        n = max(1, (hi - lo) // every)
        marks = [lo + round(k * (hi - lo) / n) for k in range(n + 1)]
        for k, at in enumerate(marks):
            for edge, out in ((z0, -1), (z1, 1)) if axis == "x" else ((x0, -1), (x1, 1)):
                px, pz = (at, edge + out) if axis == "x" else (edge + out, at)
                w.fill(px, G, pz, px, top, pz, outside)
                w.set(px, G, pz, "stained_concrete")
                w.set(px, top + 1, pz, state("stained_concrete_slab", type="bottom", waterlogged=False))
                if k + 1 < len(marks):
                    mid = (at + marks[k + 1]) // 2 - wide // 2 + 1
                    for low, tall in windows:
                        for d in range(2 if inside else 1):
                            for q in range(wide):
                                ax, az = (mid + q, edge - out * d) if axis == "x" else (edge - out * d, mid + q)
                                if d == 0 and inside:
                                    w.clear(ax, G + low, az, ax, G + low + tall - 1, az)
                                else:
                                    w.fill(ax, G + low, az, ax, G + low + tall - 1, az, WINDOW if chance(.95) else BRICK)
                                if d == 0:
                                    w.set(ax, G + low - 1, az, "stained_concrete")


def opening(x0, z0, x1, z1, tall, bottom=G):
    """A way through a wall, with a steel frame."""
    w.clear(x0, bottom, z0, x1, bottom + tall - 1, z1)


def roof(x0, z0, x1, z1, y, kind=(("roof_felt", 0),), holes=0):
    w.fill(x0, y, z0, x1, y, z1, list(kind))
    w.walls(x0 - 1, y, z0 - 1, x1 + 1, y + 1, z1 + 1, CONCRETE)
    for _ in range(holes):
        x, z, n = int(r.integers(x0 + 6, x1 - 6)), int(r.integers(z0 + 6, z1 - 6)), int(r.integers(2, 5))
        for a in range(-n, n + 1):
            for b in range(-n, n + 1):
                if a * a + b * b < n * n * r.uniform(.5, 1.1):
                    w.set(x + a, y, z + b, AIR)
                    f = floor_at(x + a, z + b, y - 1)
                    if chance(.4) and w.name(x + a, f - 1, z + b) in ("stained_concrete", "oily_concrete", "cracked_concrete"):
                        prop(x + a, f, z + b, "concrete_rubble" if chance(.6) else "metal_scrap")


def lamps(x0, z0, x1, z1, y, step=7, lit=.45, facing="north"):
    for x in range(x0, x1 + 1, step):
        for z in range(z0, z1 + 1, step):
            if w.free(x, y, z) and not w.free(x, y + 1, z):
                w.set(x, y, z, state("tube_light" if chance(lit) else "broken_tube_light", facing=facing))


def scatter(x0, z0, x1, z1, y, things, count):
    """Clutter on a floor, never in a doorway: every place keeps a free way around it."""
    for _ in range(count):
        x, z = int(r.integers(x0, x1 + 1)), int(r.integers(z0, z1 + 1))
        around = [w.free(x + a, y, z + b) and w.free(x + a, y + 1, z + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        if all(around) and not w.free(x, y - 1, z):
            prop(x, y, z, pick(things))


def against(x0, z0, x1, z1, y, things, count):
    """Furniture with its back to a wall."""
    for _ in range(count):
        x, z = int(r.integers(x0, x1 + 1)), int(r.integers(z0, z1 + 1))
        if not w.free(x, y, z) or w.free(x, y - 1, z):
            continue
        backs = [s for s, (dx, dz) in DIRS.items() if not w.free(x + dx, y, z + dz) and not w.free(x + dx, y + 1, z + dz) and w.name(x + dx, y, z + dz) not in ("steel_door", "office_door")]
        doors = any("door" in w.name(x + a, y, z + b) or "stairs" in w.name(x + a, y, z + b) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2))
        if backs and not doors:
            back = pick(backs)
            name = pick(things)
            prop(x, y, z, name, OPPOSITE[back])
            if name in ("metal_shelf", "electrical_cabinet") and w.free(x, y + 1, z):
                prop(x, y + 1, z, name, OPPOSITE[back])


JUNK = ["concrete_rubble", "metal_scrap", "pallet", "fallen_drum", "cinder_blocks", "wooden_crate", "rusted_drum"]
OFFICE = ["office_desk", "metal_shelf", "office_chair", "wooden_crate", "radiator"]
STORE = ["metal_shelf", "wooden_crate", "pallet_stack", "blue_drum", "rusted_drum", "gas_cylinders"]


# ------------------------------------------------------------------ main hall

def main_hall():
    x0, z0, x1, z1, top = 96, 104, 207, 183, G + 17
    shell(x0, z0, x1, z1, top, BRICK, WHITE, 8, ((3, 5), (11, 4)))
    w.walls(x0 + 1, G, z0 + 1, x1 - 1, G + 1, z1 - 1, PAINT)
    # columns and trusses
    for x in range(x0 + 14, x1 - 6, 14):
        for z in (z0 + 26, z0 + 53):
            w.fill(x, G, z, x, top, z, state("steel_beam", axis="y"))
            for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                w.set(x + a, top - 1, z + b, state("steel_beam", axis="x" if a else "z"))
            w.set(x, G, z, "stained_concrete")
        for z in range(z0 + 2, z1 - 1):
            w.set(x, top, z, state("steel_beam", axis="z"))
    # sawtooth roof: glass to the north, a slope down to the south
    for k, z in enumerate(range(z0, z1 + 1, 10)):
        for d in range(10):
            if z + d > z1:
                break
            y = top + 5 - (d + 1) // 2
            for x in range(x0, x1 + 1):
                gap = w.patch[x, y - w.low, z + d] > .93 and d > 1
                kind = "rusted_corrugated_metal" if w.patch[x, 40, z + d] < .3 else "corrugated_metal"
                if not gap:
                    w.set(x, y, z + d, state(kind + "_slab", type="top" if d % 2 else "bottom", waterlogged=False) if d % 2 == 0 else kind)
        for x in range(x0, x1 + 1):
            for y in range(top + 1, top + 5):
                w.set(x, y, z, state("steel_beam", axis="y") if (x - x0) % 7 == 0 else ("broken_industrial_window" if w.patch[x, y - w.low, z] < .5 else "industrial_window"))
        for y in range(top + 1, top + 5):
            for d in range(1, 10):
                if y < top + 5 - (d + 1) // 2 and z + d <= z1:
                    for x in (x0, x1):
                        w.set(x, y, z + d, "corrugated_metal")
    # big doors to every side, small ones beside them
    for z, facing in ((z0, "north"), (z1, "south")):
        inner = z + (1 if facing == "north" else -1)
        for x, is_open in ((120, True), (176, False)):
            opening(x - 1, min(z, inner), x + 6, max(z, inner), 7)
            w.gate(x - 1, G, z, x + 6, G + 6, z, facing, is_open)
        opening(150, min(z, inner), 151, max(z, inner), 2)
        w.door(150, G, z, facing)
        w.door(151, G, z, facing, hinge="right")
        w.set(150, G + 3, z + (2 if facing == "north" else -2), state("exit_sign", facing=OPPOSITE[facing]))
    for x, facing in ((x0, "west"), (x1, "east")):
        inner = x + (1 if facing == "west" else -1)
        opening(min(x, inner), 143, max(x, inner), 146, 5)
        w.gate(x, G, 143, x, G + 4, 146, facing, facing == "east")
        opening(min(x, inner), 172, max(x, inner), 172, 2)
        w.door(x, G, 172, facing)
    # north nave: two conveyor lines with presses
    for z in (112, 120):
        for x in range(104, 198):
            if not 118 <= x <= 128 and not 148 <= x <= 153 and not 174 <= x <= 184:
                w.set(x, G, z, state("conveyor", facing="east"))
                if x % 12 == 0:
                    for q in (z - 1, z + 1):
                        w.set(x, G, q, state("press", facing="south" if q < z else "north"), over=False)
                        w.set(x, G + 1, q, state("electrical_cabinet" if chance(.3) else "press", facing="south" if q < z else "north"), over=False)
                elif chance(.13):
                    prop(x, G + 1, z, pick(["wooden_crate", "metal_scrap", "tire_stack"]))
    # middle nave: a gantry crane over an open floor
    for z in (131, 156):
        for x in range(x0 + 2, x1 - 1):
            w.set(x, G + 12, z, state("steel_beam", axis="x"))
    for z in range(131, 157):
        for x in (160, 163):
            w.set(x, G + 13, z, state("steel_beam", axis="z"))
    w.fill(161, G + 13, 141, 162, G + 14, 144, "blue_corrugated_metal")
    for y in range(G + 5, G + 13):
        w.set(161, y, 142, "thin_pipe")
    w.fill(160, G + 3, 141, 163, G + 4, 144, "rusted_plate")
    # south nave: lathes and benches in rows
    for z in (164, 170, 176):
        for x in range(110, 196, 4):
            if 146 <= x <= 156 or abs(x - 123) < 6 or abs(x - 179) < 6 and z == 176:
                continue
            prop(x, G, z, pick(["lathe", "lathe", "workbench", "press", "lathe"]), "north" if z != 170 else "south")
            if chance(.3):
                prop(x + 1, G, z, pick(["rusted_drum", "wooden_crate", "metal_scrap"]))
    # machine islands to hide behind
    for x, z in ((108, 137), (134, 150), (188, 138), (142, 136), (176, 151)):
        w.fill(x, G, z, x + 5, G + 2, z + 3, [("steel_plate", 0), ("rusted_plate", .4)])
        w.fill(x + 1, G + 3, z + 1, x + 3, G + 4, z + 2, "blue_corrugated_metal")
        for y in range(G + 5, G + 12):
            w.set(x + 2, y, z + 1, "rusted_pipe")
        prop(x + 6, G, z + 1, "control_panel", "east")
        prop(x + 2, G, z - 1, "electrical_cabinet", "north")
    # pipes and ducts along the walls
    for x in range(x0 + 2, x1 - 1):
        w.set(x, G + 10, z0 + 2, "rusted_pipe", over=False)
        w.set(x, G + 15, 144, "air_duct", over=False)
    # walkway around the hall at the height of the second windows
    y = G + 8
    for x in range(x0 + 2, x1 - 1):
        for z in (106, 107, 180, 181):
            w.set(x, y, z, "catwalk")
    for z in range(108, 180):
        for x in (98, 99, 204, 205):
            w.set(x, y, z, "catwalk")
    for x in range(98, 206):
        for z in range(130, 132):
            w.set(x, y, z, "catwalk")
    for x in range(100, 204):
        w.set(x, y + 1, 107, state("railing", north=False, east=False, south=True, west=False)) if not 100 <= x <= 101 else None
        w.set(x, y + 1, 180, state("railing", north=True, east=False, south=False, west=False))
        w.set(x, y + 1, 131, state("railing", north=False, east=False, south=True, west=False), over=False)
        w.set(x, y + 1, 130, state("railing", north=True, east=False, south=False, west=False), over=False)
    for z in range(108, 180):
        if z not in (130, 131):
            w.set(99, y + 1, z, state("railing", north=False, east=True, south=False, west=False))
            w.set(204, y + 1, z, state("railing", north=False, east=False, south=False, west=True))
    # up to it: stairs in two corners, a ladder in the middle
    w.clear(100, G, 108, 101, y + 3, 117)
    w.flight(100, G, 117, "north", 9, 2, "catwalk_stairs", None)
    w.clear(202, G, 170, 203, y + 3, 179)
    w.flight(203, G, 171, "south", 9, 2, "catwalk_stairs", None)
    for x in (100, 101):
        w.set(x, y, 108, "catwalk")
        w.set(x, y + 1, 107, AIR)
        w.set(x, y + 1, 108, AIR)
    for x in (202, 203):
        w.set(x, y, 179, "catwalk")
        w.set(x, y + 1, 180, AIR)
        w.set(x, y + 1, 179, AIR)
    # foreman's rooms on the walkway
    w.fill(98, y, 150, 111, y, 166, [("steel_plate", 0)])
    w.walls(100, y + 1, 150, 111, y + 5, 166, SHEET)
    w.fill(98, y + 5, 150, 111, y + 5, 166, SHEET)
    w.clear(101, y + 1, 151, 110, y + 4, 165)
    w.fill(111, y + 2, 153, 111, y + 3, 163, WINDOW)
    w.fill(101, y + 1, 158, 110, y + 4, 158, SHEET)
    w.door(105, y + 1, 158, "north", "office_door")
    for z in (154, 162):
        w.door(100, y + 1, z, "west")
        w.set(99, y + 1, z, AIR)
    for z in range(150, 167):
        w.set(99, y + 1, z, AIR)
    against(101, 151, 110, 165, y + 1, OFFICE, 40)
    lamps(103, 153, 110, 165, y + 4, 5, .7)
    for x, z in ((104, 150), (104, 166), (111, 150), (111, 166)):
        w.fill(x, G, z, x, y - 1, z, state("steel_beam", axis="y"))
    scatter(100, 107, 203, 180, G, JUNK, 260)
    against(98, 106, 205, 181, G, STORE + ["workbench", "electrical_cabinet", "tire_stack"], 420)
    for x, z in ((130, 142), (170, 134), (150, 160), (116, 128), (196, 160)):
        prop(x, G, z, "work_light")
    ROOMS.append(("hall", 150, G, 140))


# ------------------------------------------------------------------ other buildings

def storeys(x0, z0, x1, z1, floors, tall, outside, hall_axis, rooms, floor=TILE, stair_at=None):
    """Floors with a corridor along the middle and rooms on both sides of it."""
    top = G + floors * tall
    shell(x0, z0, x1, z1, top - 1, outside, PLASTER, 6, tuple((2 + k * tall, 2) for k in range(floors)), floor, 3)
    mid = (z0 + z1) // 2
    for k in range(floors):
        y = G + k * tall
        if k:
            w.fill(x0 + 2, y - 1, z0 + 2, x1 - 2, y - 1, z1 - 2, floor)
        w.fill(x0 + 2, y + tall - 2, z0 + 2, x1 - 2, y + tall - 2, z1 - 2, [("ceiling_panel", 0), (AIR, .12)] if k + 1 < floors else [("ceiling_panel", 0), (AIR, .2)])
        for z in (mid - 2, mid + 2):
            w.fill(x0 + 2, y, z, x1 - 2, y + tall - 2, z, PLASTER)
        cuts = [x0 + 1 + round(q * (x1 - x0 - 2) / rooms) for q in range(1, rooms)]
        for x in cuts:
            for a, b in ((z0 + 2, mid - 3), (mid + 3, z1 - 2)):
                w.fill(x, y, a, x, y + tall - 2, b, PLASTER)
        edges = [x0 + 1, *cuts, x1 - 1]
        for q in range(rooms):
            middle = (edges[q] + edges[q + 1]) // 2
            for z, facing in ((mid - 2, "south"), (mid + 2, "north")):
                w.door(middle, y, z, facing, "office_door", is_open=chance(.35))
                if chance(.18):
                    # a wall that came down
                    w.clear(edges[q] + 2, y, z, edges[q] + 3, y + 2, z)
                    prop(edges[q] + 2, y, z, "brick_rubble")
    roof(x0, z0, x1, z1, top, holes=2)
    return mid


def furnish(x0, z0, x1, z1, floors, tall, things, count):
    for k in range(floors):
        y = G + k * tall
        against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, y, things, count)
        scatter(x0 + 2, z0 + 2, x1 - 2, z1 - 2, y, ["office_chair", "concrete_rubble", "cinder_blocks", "wooden_crate"], count // 5)
        lamps(x0 + 4, z0 + 4, x1 - 3, z1 - 3, y + tall - 3, 5, .4)


def stairwell(x, z, floors, tall, wall, basement=0):
    """A tower of two flights a floor, 6 x 9 inside; (x, z) is its north-west corner. Doors are made by the caller."""
    low = G - basement
    w.clear(x, low, z, x + 5, G + (floors - 1) * tall + tall - 2, z + 8)
    w.walls(x - 1, low - 1, z - 1, x + 6, G + floors * tall - 1, z + 9, wall)
    w.fill(x, low - 1, z, x + 5, low - 1, z + 8, "stained_concrete")
    levels = ([(low, basement)] if basement else []) + [(G + k * tall, tall) for k in range(floors - 1)]
    for base, rise in levels:
        half = (rise + 1) // 2
        # up the west side to the north, then up the east side to the south
        for i in range(half):
            for a in (0, 1):
                w.set(x + a, base + i, z + 7 - i, state("stained_concrete_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
        landing = z + 7 - half
        w.fill(x, base + half - 1, z, x + 5, base + half - 1, landing, "stained_concrete")
        for i in range(rise - half):
            for a in (4, 5):
                w.set(x + a, base + half + i, landing + 1 + i, state("stained_concrete_stairs", facing="south", half="bottom", shape="straight", waterlogged=False))
        end = landing + 1 + rise - half
        w.fill(x + 2, base + rise - 1, end, x + 5, base + rise - 1, z + 8, "stained_concrete")
        w.fill(x, base + rise - 1, z + 8, x + 5, base + rise - 1, z + 8, "stained_concrete")


def office():
    x0, z0, x1, z1 = 222, 104, 263, 137
    mid = storeys(x0, z0, x1, z1, 3, 6, WHITE, "x", 5)
    stairwell(224, 106, 3, 6, PLASTER, G - TUNNEL)
    for k in range(3):
        y = G + 6 * k
        w.clear(227, y, 115, 228, y + 1, 115)
        w.door(227, y, 115, "north", "steel_door")
        w.door(228, y, 115, "north", "steel_door", "right")
        w.clear(224, y, 116, 230, y + 2, mid - 2)
    furnish(x0, z0, x1, z1, 3, 6, OFFICE, 150)
    # way in from the yard and a bridge to the hall
    for x, facing in ((x0, "west"), (x1, "east")):
        a = min(x, x + (1 if facing == "west" else -1))
        opening(a, mid, a + 1, mid + 1, 2)
        w.door(x, G, mid, facing)
        w.door(x, G, mid + 1, facing, hinge="right")
    opening(240, z1 - 1, 241, z1, 2)
    w.door(240, G, z1, "south")
    w.door(241, G, z1, "south", hinge="right")
    y = G + 8
    for x in range(206, 224):
        w.fill(x, y, 122, x, y, 125, "steel_plate")
        w.fill(x, y + 1, 121, x, y + 4, 121, "blue_corrugated_metal")
        w.fill(x, y + 1, 126, x, y + 4, 126, "blue_corrugated_metal")
        w.fill(x, y + 5, 121, x, y + 5, 126, SHEET)
        w.clear(x, y + 1, 122, x, y + 4, 125)
        if x % 4 == 0:
            for z in (121, 126):
                w.set(x, y + 2, z, "broken_industrial_window")
                w.set(x, y + 3, z, "industrial_window")
    w.set(205, y + 1, 123, AIR)
    w.clear(204, y + 1, 122, 206, y + 3, 124)
    for x in (212, 218):
        for z in (121, 126):
            w.fill(x, G, z, x, y - 1, z, state("steel_beam", axis="y"))
    # its floor is two blocks above the second one inside
    w.clear(224, G + 6, 122, 226, G + 10, 125)
    w.fill(224, G + 5, 122, 226, G + 5, 125, "stained_concrete")
    for z in range(122, 126):
        w.set(224, G + 7, z, state("stained_concrete_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
        w.set(224, G + 6, z, "stained_concrete")
        w.set(225, G + 6, z, state("stained_concrete_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
    ROOMS.extend([("office", 244, G, mid), ("office top", 244, G + 12, mid)])


def dorm():
    x0, z0, x1, z1 = 38, 206, 77, 239
    mid = storeys(x0, z0, x1, z1, 2, 6, BRICK, "x", 5)
    stairwell(70, 208, 2, 6, PLASTER)
    for k in range(2):
        y = G + 6 * k
        w.door(73, y, 217, "north")
        w.door(74, y, 217, "north", hinge="right")
        w.clear(69, y, 218, 75, y + 2, mid - 2)
    furnish(x0, z0, x1, z1, 2, 6, ["bunk_bed", "bunk_bed", "metal_shelf", "radiator", "office_chair", "wooden_crate"], 170)
    for x, facing in ((x0, "west"), (x1, "east")):
        a = min(x, x + (1 if facing == "west" else -1))
        opening(a, mid, a + 1, mid + 1, 2)
        w.door(x, G, mid, facing)
        w.door(x, G, mid + 1, facing, hinge="right")
    ROOMS.extend([("dorm", 56, G, mid), ("dorm top", 56, G + 6, mid)])


def boiler_house():
    x0, z0, x1, z1, top = 44, 112, 79, 151, G + 15
    shell(x0, z0, x1, z1, top, BRICK, BRICK, 8, ((4, 6),))
    roof(x0, z0, x1, z1, top + 1, SHEET, 3)
    for z in (118, 130, 142):
        # a boiler: a brick bed, a rusted body, a front with its fire door and pipes to the flue
        w.fill(52, G, z, 66, G + 1, z + 6, BRICK)
        w.fill(52, G + 2, z, 66, G + 6, z + 6, [("rusted_plate", 0), ("steel_plate", .3)])
        w.fill(53, G + 7, z + 1, 65, G + 7, z + 5, "rusted_plate")
        w.fill(67, G + 1, z + 1, 67, G + 5, z + 5, "steel_plate")
        w.set(68, G + 2, z + 3, state("control_panel", facing="east"), over=False)
        w.set(68, G + 1, z + 3, "stained_concrete")
        w.set(68, G, z + 3, "stained_concrete")
        for zz in (z + 1, z + 5):
            w.set(68, G + 3, zz, state("valve", facing="east"))
        for y in range(G + 8, G + 12):
            w.set(56, y, z + 3, "rusted_pipe")
            w.set(62, y, z + 3, "rusted_pipe")
        for x in range(48, 63):
            w.set(x, G + 12, z + 3, "rusted_pipe")
    for z in range(116, 149):
        w.set(48, G + 12, z, "rusted_pipe")
    # the chimney stands in the south-west corner of the yard beside it
    for y in range(G, G + 48):
        n = 4 if y < G + 6 else 3
        for a in range(-n, n + 1):
            for b in range(-n, n + 1):
                if max(abs(a), abs(b)) == n and not (abs(a) == n and abs(b) == n):
                    w.set(56 + a, y, 162 + b, "stained_concrete" if (y - G) % 12 == 11 else "cracked_factory_brick" if w.patch[56 + a, y - w.low, 162 + b] < .16 else "factory_brick")
    w.fill(52, G - 1, 158, 60, G - 1, 166, "stained_concrete")
    opening(60, 161, 60, 162, 2)
    for z, a, facing in ((z0, z0, "north"), (z1, z1 - 1, "south")):
        opening(72, a, 75, a + 1, 5)
        w.gate(72, G, z, 75, G + 4, z, facing, facing == "south")
    opening(x1 - 1, 126, x1, 127, 2)
    w.door(x1, G, 126, "east")
    w.door(x1, G, 127, "east", hinge="right")
    # the power switch, on a panel wall by the door
    w.fill(77, G, 134, 77, G + 3, 139, "steel_plate")
    for z in (135, 138):
        w.set(76, G, z, state("electrical_cabinet", facing="west"))
        w.set(76, G + 1, z, state("electrical_cabinet", facing="west"))
    w.set(76, G + 1, 136, state("lever", face="wall", facing="west", powered=False))
    w.set(76, G + 3, 136, state("warning_sign", facing="west"))
    prop(74, G, 137, "work_light", "east")
    # down to the tunnels
    w.clear(46, TUNNEL, 114, 47, G + 2, 125)
    w.fill(45, TUNNEL - 1, 113, 48, G - 2, 126, CONCRETE)
    w.clear(46, TUNNEL, 114, 47, G + 2, 125)
    w.flight(47, TUNNEL, 125, "north", 10, 2)
    w.clear(46, G, 114, 47, G + 2, 115)
    w.fill(46, G - 1, 114, 47, G - 1, 115, "stained_concrete")
    for z in range(116, 126):
        w.set(48, G, z, state("railing", north=False, east=False, south=False, west=True))
        w.set(48, G - 1, z, "stained_concrete")
    for x in (46, 47):
        w.set(x, G, 126, state("railing", north=True, east=False, south=False, west=False), over=False)
    against(46, 114, 77, 149, G, STORE + ["metal_shelf", "workbench", "gas_cylinders"], 200)
    scatter(49, 114, 77, 149, G, JUNK, 60)
    lamps(50, 116, 76, 148, top, 8, .3)
    ROOMS.append(("boiler house", 73, G, 137))


def warehouse():
    x0, z0, x1, z1, top = 96, 208, 147, 257, G + 11
    shell(x0, z0, x1, z1, top, BLUE, None, 8, ((8, 2),))
    w.walls(x0, G, z0, x1, G + 2, z1, CONCRETE)
    roof(x0, z0, x1, z1, top + 1, SHEET, 3)
    for z in range(z0 + 8, z1, 8):
        w.fill(x0 + 1, top, z, x1 - 1, top, z, state("steel_beam", axis="x"))
    # rows of racks with gaps to slip through
    for x in range(102, 143, 6):
        for z in range(214, 252):
            if z in (225, 226, 239, 240):
                continue
            for a, facing in ((0, "west"), (1, "east")):
                for y in range(G, G + 5):
                    if y == G or w.name(x + a, y - 1, z) == "metal_shelf" and chance(.93):
                        w.set(x + a, y, z, state("metal_shelf", facing=facing))
            if z % 7 == 3:
                for y in range(G, G + 6):
                    w.set(x, y, z, "steel_plate")
    for x in (104, 116, 130, 139):
        opening(x, z0, x + 3, z0, 4)
        w.gate(x, G, z0, x + 3, G + 3, z0, "north", x in (116, 139))
        for a in (-1, 4):
            w.set(x + a, G, z0 - 1, state("concrete_barrier", facing="east"), over=False)
    opening(x1, 230, x1, 235, 5)
    w.gate(x1, G, 230, x1, G + 4, 235, "east", True)
    w.door(x0, G, 232, "west")
    # hatch to the tunnels: a ladder in the corner
    w.fill(97, TUNNEL - 1, 253, 100, G - 2, 256, CONCRETE)
    w.clear(98, TUNNEL, 254, 99, G + 1, 255)
    for y in range(TUNNEL, G):
        w.set(98, y, 254, state("steel_ladder", facing="south", waterlogged=False))
    w.set(99, G - 1, 254, state("steel_plate_slab", type="top", waterlogged=False))
    w.set(99, G - 1, 255, state("steel_plate_slab", type="top", waterlogged=False))
    w.set(98, G - 1, 255, state("steel_plate_slab", type="top", waterlogged=False))
    scatter(98, 210, 145, 255, G, ["pallet", "pallet_stack", "wooden_crate", "cinder_blocks", "cable_reel"], 110)
    lamps(99, 212, 144, 254, top, 6, .4)
    ROOMS.append(("warehouse", 124, G, 226))


def wagon(x, z, long, kind, is_open=False):
    """A goods wagon along the track, three wide on the inside."""
    for a in (x + 1, x + 2, x + long - 3, x + long - 2):
        for b in (z - 1, z + 1):
            w.set(a, G + 1, b, "rusted_plate")
    w.fill(x, G + 2, z - 2, x + long - 1, G + 2, z + 2, "wood_floor")
    if kind == "flat":
        for a in range(x, x + long, 3):
            prop(a, G + 3, z + int(r.integers(-1, 2)), pick(["wooden_crate", "cable_reel", "pallet_stack", "blue_drum"]))
        return
    if kind == "tank":
        w.fill(x + 1, G + 3, z - 1, x + long - 2, G + 5, z + 1, [("rusted_plate", 0), ("steel_plate", .3)])
        w.fill(x + 2, G + 6, z, x + long - 3, G + 6, z, "rusted_plate")
        w.set(x + long // 2, G + 7, z, "steel_plate")
        return
    sheet = [("blue_corrugated_metal" if chance(.5) else "rusted_corrugated_metal", 0), ("rusted_corrugated_metal", .3)]
    w.walls(x, G + 3, z - 2, x + long - 1, G + 5, z + 2, sheet)
    w.fill(x, G + 6, z - 2, x + long - 1, G + 6, z + 2, sheet)
    w.clear(x + 1, G + 3, z - 1, x + long - 2, G + 5, z + 1)
    m = x + long // 2
    for b in (z - 2, z + 2):
        if is_open or b == z + 2:
            w.clear(m - 1, G + 3, b, m + 1, G + 5, b)
            step = b + (1 if b > z else -1)
            w.set(m, G, step, state("wooden_crate", facing="north"))
            w.set(m, G + 1, step, "stained_concrete_slab[type=bottom,waterlogged=false]")
    for a in (x + 1, x + long - 2):
        prop(a, G + 3, z + int(r.integers(-1, 2)), "wooden_crate")


def rail_yard():
    for z in (50, 58, 66, 73):
        for x in range(0, S):
            if z == 73 and x > 214 or z == 66 and x > 277 or z == 58 and x < 60:
                continue
            w.set(x, G, z, state("railway_track", axis="x"))
    w.set(59, G, 58, state("buffer_stop", facing="east"))
    for x, z, n, kind, both in ((62, 50, 14, "box", True), (78, 50, 14, "tank", False), (120, 50, 14, "box", False), (182, 50, 15, "flat", False), (70, 58, 14, "flat", False), (104, 58, 14, "box", True),
                                (134, 58, 14, "tank", False), (150, 58, 14, "box", True), (40, 66, 14, "box", False), (92, 66, 14, "tank", False), (160, 66, 14, "box", True), (128, 73, 14, "flat", False)):
        wagon(x, z, n, kind, both)
    # platform with a roof
    w.fill(90, G, 79, 205, G, 84, CONCRETE)
    w.fill(90, G + 1, 79, 205, G + 1, 84, AIR)
    for x in (88, 206):
        for z in range(79, 85):
            w.set(89 if x == 88 else 206, G, z, state("stained_concrete_slab", type="bottom", waterlogged=False))
    for x in range(94, 205, 10):
        w.fill(x, G + 1, 82, x, G + 5, 82, state("steel_beam", axis="y"))
    w.fill(90, G + 6, 78, 205, G + 6, 85, [("corrugated_metal", 0), ("rusted_corrugated_metal", .3), (AIR, .08)])
    scatter(91, 80, 204, 83, G + 1, ["wooden_crate", "pallet_stack", "cable_reel", "rusted_drum", "pallet"], 50)
    # engine shed at the end of the short track
    x0, z0, x1, z1, top = 222, 62, 277, 83, G + 10
    shell(x0, z0, x1, z1, top, BRICK, BRICK, 8, ((4, 4),))
    roof(x0, z0, x1, z1, top + 1, SHEET, 2)
    for z in (66, 76):
        opening(x0, z - 2, x0 + 1, z + 2, 7)
        w.gate(x0, G, z - 2, x0, G + 6, z + 2, "west", z == 66)
        for x in range(x0 - 7 if z == 76 else x0, x1 - 6):
            w.set(x, G, z, state("railway_track", axis="x"))
        w.set(x1 - 6, G, z, state("buffer_stop", facing="west"))
    w.fill(240, G + 1, 65, 252, G + 1, 67, "rusted_plate")
    w.fill(240, G + 2, 64, 256, G + 3, 68, [("steel_plate", 0), ("rusted_plate", .4)])
    w.fill(240, G + 4, 65, 251, G + 5, 67, "blue_corrugated_metal")
    w.walls(252, G + 4, 64, 256, G + 6, 68, "blue_corrugated_metal")
    w.fill(253, G + 5, 64, 255, G + 5, 68, "industrial_window")
    w.clear(253, G + 4, 65, 255, G + 6, 67)
    w.fill(252, G + 7, 64, 256, G + 7, 68, "steel_plate")
    opening(240, z1 - 1, 241, z1, 2)
    w.door(240, G, z1, "south")
    w.door(241, G, z1, "south", hinge="right")
    against(224, 64, 275, 81, G, STORE + ["workbench", "lathe", "tire_stack"], 160)
    scatter(224, 69, 275, 73, G, JUNK, 25)
    lamps(226, 65, 274, 80, top, 8, .4)
    ROOMS.append(("engine shed", 246, G, 72))
    # the tunnel the trains came from: portals in both hills
    for x0, x1 in ((0, 25), (S - 26, S - 1)):
        w.fill(x0, G, 45, x1, G + 8, 78, [("packed_dirt", 0)])
        w.fill(x0, G + 9, 46, x1, G + 10, 77, [("dead_turf", 0)])
        w.fill(x0, G + 11, 50, x1, G + 11, 73, [("dead_turf", 0)])
        w.walls(x0, G, 47, x1, G + 7, 76, CONCRETE)
        w.fill(x0, G + 7, 47, x1, G + 7, 76, CONCRETE)
        w.clear(x0, G, 48, x1, G + 6, 75)
        for z in (50, 58, 66, 73):
            if not (z in (66, 73) and x0 > 0) and not (z == 58 and x0 == 0):
                for x in range(x0, x1 + 1):
                    w.set(x, G, z, state("railway_track", axis="x"))
        mouth = x1 if x0 == 0 else x0
        w.fill(mouth, G + 7, 45, mouth, G + 10, 78, CONCRETE)
        w.fill(mouth, G, 45, mouth, G + 10, 47, CONCRETE)
        w.fill(mouth, G, 76, mouth, G + 10, 78, CONCRETE)
        lamps(x0 + 4, 54, x1 - 2, 70, G + 6, 8, .6, "east")


def tank_farm():
    for x, z, n, tall in ((232, 158, 9, 11), (256, 158, 9, 13), (232, 178, 7, 9)):
        for a in range(-n, n + 1):
            for b in range(-n, n + 1):
                d = (a * a + b * b) ** .5
                if d <= n + .4:
                    w.set(x + a, G - 1, z + b, "stained_concrete")
                    if d > n - .75:
                        w.fill(x + a, G, z + b, x + a, G + tall, z + b, [("steel_plate", 0), ("rusted_plate", .35)])
                    w.set(x + a, G + tall, z + b, "rusted_plate" if w.patch[x + a, 50, z + b] < .3 else "steel_plate")
                    if n - .75 < d and (a + b) % 3:
                        w.set(x + a, G + tall + 1, z + b, "chain_link_fence")
        for y in range(G, G + tall + 1):
            w.set(x, y, z + n + 1, state("steel_ladder", facing="south", waterlogged=False))
        w.set(x, G + tall + 1, z + n, AIR)
        for q in range(4):
            w.set(x + n + 1, G + 1, z + q - 1, "painted_pipe")
        prop(x + n + 1, G, z, "valve", "east")
    # a low wall around them, with gaps
    w.walls(219, G, 146, 270, G + 1, 187, CONCRETE)
    for x, z in ((244, 146), (244, 187), (219, 166), (270, 170)):
        w.clear(x, G, z, x + (3 if z in (146, 187) else 0), G + 1, z + (0 if z in (146, 187) else 3))
    for x in range(208, 219):
        w.set(x, G + 3, 168, "painted_pipe")
        w.set(x, G + 3, 169, "painted_pipe")
    for x in range(219, 242):
        w.set(x, G + 1, 168, "painted_pipe", over=False)
    scatter(221, 148, 268, 185, G, ["rusted_drum", "blue_drum", "fallen_drum", "metal_scrap", "cable_reel"], 50)
    ROOMS.append(("tank farm", 245, G, 168))


def container(x, z, y, along, colors):
    long, across = (12, 5)
    x1, z1 = (x + long - 1, z + across - 1) if along == "x" else (x + across - 1, z + long - 1)
    w.fill(x, y, z, x1, y, z1, "steel_plate")
    w.walls(x, y + 1, z, x1, y + 3, z1, colors)
    w.fill(x, y + 4, z, x1, y + 4, z1, colors)
    w.clear(x + 1, y + 1, z + 1, x1 - 1, y + 3, z1 - 1)
    return x1, z1


def container_yard():
    spots = [(176, 206, "x"), (192, 206, "x"), (208, 206, "z"), (216, 206, "x"), (234, 206, "x"), (252, 206, "z"), (260, 208, "z"), (176, 215, "z"), (185, 216, "x"), (184, 226, "z"), (193, 226, "x"),
             (217, 215, "z"), (226, 218, "x"), (242, 216, "z"), (226, 227, "x"), (212, 232, "x"), (228, 236, "z"), (237, 234, "x"), (252, 224, "z"), (176, 242, "x"), (194, 236, "z"), (203, 244, "x"),
             (238, 244, "x"), (258, 240, "z"), (176, 252, "x"), (192, 253, "x"), (218, 252, "x"), (234, 253, "x")]
    kinds = [[("blue_corrugated_metal", 0), ("rusted_corrugated_metal", .2)], [("rusted_corrugated_metal", 0), ("corrugated_metal", .2)], [("corrugated_metal", 0), ("rusted_corrugated_metal", .25)]]
    for x, z, along in spots:
        colors = pick(kinds)
        x1, z1 = container(x, z, G, along, colors)
        ends = [(x, z, "w"), (x1, z1, "e")] if along == "x" else [(x, z, "n"), (x1, z1, "s")]
        for i, (a, b, end) in enumerate(ends):
            if chance(.62) or i == 1 and chance(.3):
                if along == "x":
                    w.clear(a, G + 1, z + 1, a, G + 3, z + 3)
                    w.set(a + (-1 if end == "w" else 1), G, z + 2, "stained_concrete_slab[type=bottom,waterlogged=false]", over=False)
                else:
                    w.clear(x + 1, G + 1, b, x + 3, G + 3, b)
                    w.set(x + 2, G, b + (-1 if end == "n" else 1), "stained_concrete_slab[type=bottom,waterlogged=false]", over=False)
        for _ in range(4):
            prop(int(r.integers(x + 1, x1)), G + 1, pick([z + 1, z1 - 1]), pick(["wooden_crate", "pallet_stack", "metal_scrap"]))
        if chance(.4):
            container(x, z, G + 5, along, pick(kinds))
    # a tower crane's leg and the van that takes money
    for x in (246, 249):
        for z in (230, 233):
            w.fill(x, G, z, x, G + 26, z, state("steel_beam", axis="y"))
    w.fill(246, G + 26, 230, 249, G + 26, 233, "steel_plate")
    w.fill(214, G + 27, 231, 262, G + 27, 231, state("steel_beam", axis="x"))
    w.fill(214, G + 27, 232, 262, G + 27, 232, state("steel_beam", axis="x"))
    w.fill(257, G + 25, 230, 262, G + 28, 233, "stained_concrete")
    scatter(174, 204, 268, 259, G, JUNK + ["cable_reel", "tire_stack", "concrete_barrier"], 90)
    ROOMS.append(("container yard", 214, G, 226))


def van(x, z):
    """A panel van facing east: cab in front, open at the back."""
    for a in (x + 1, x + 7):
        for b in (z, z + 3):
            w.set(a, G, b, state("tire_stack", facing="north"))
    w.fill(x, G + 1, z, x + 9, G + 1, z + 3, "steel_plate")
    w.walls(x, G + 2, z, x + 6, G + 3, z + 3, "blue_corrugated_metal")
    w.clear(x, G + 2, z + 1, x + 5, G + 3, z + 2)
    w.fill(x, G + 4, z, x + 6, G + 4, z + 3, "blue_corrugated_metal")
    w.fill(x + 7, G + 2, z, x + 8, G + 2, z + 3, "blue_corrugated_metal")
    w.fill(x + 7, G + 3, z, x + 8, G + 3, z + 3, "industrial_window")
    w.set(x + 9, G + 2, z + 1, "steel_plate_slab[type=bottom,waterlogged=false]")
    w.set(x + 9, G + 2, z + 2, "steel_plate_slab[type=bottom,waterlogged=false]")
    for b in (z + 1, z + 2):
        w.set(x - 1, G, b, "stained_concrete_slab[type=bottom,waterlogged=false]")
        w.set(x - 1, G + 1, b, AIR)


def small_buildings():
    # guard house by the gate
    shell(172, 276, 183, 286, G + 4, BRICK, None, 6, ((1, 2),), TILE)
    roof(172, 276, 183, 286, G + 5)
    w.door(172, G, 281, "west")
    w.fill(178, G, 277, 178, G + 4, 285, PLASTER)
    w.door(178, G, 282, "west", "office_door", is_open=True)
    against(173, 277, 182, 285, G, OFFICE + ["bunk_bed"], 30)
    lamps(174, 279, 182, 285, G + 4, 4, .7)
    # water tower
    for x in (46, 54):
        for z in (32, 40):
            w.fill(x, G, z, x, G + 20, z, state("steel_beam", axis="y"))
    w.fill(44, G + 21, 30, 56, G + 21, 42, "steel_plate")
    for a in range(-5, 6):
        for b in range(-5, 6):
            if (a * a + b * b) ** .5 < 5.4:
                w.fill(50 + a, G + 22, 36 + b, 50 + a, G + 30, 36 + b, [("rusted_plate", 0), ("steel_plate", .3)])
            if (a * a + b * b) ** .5 < 3.5:
                w.set(50 + a, G + 31, 36 + b, "rusted_plate")
    for y in range(G, G + 22):
        w.set(50, y, 36, "rusted_pipe")
    # pump house, transformer yard, sheds
    for x0, z0, x1, z1, wall, side in ((36, 168, 47, 179, BRICK, "east"), (66, 246, 79, 256, SHEET, "north"), (100, 276, 113, 286, SHEET, "north"), (232, 276, 247, 286, BRICK, "north"), (266, 102, 282, 114, SHEET, "south")):
        shell(x0, z0, x1, z1, G + 5, wall, None, 7, ((2, 2),))
        roof(x0, z0, x1, z1, G + 6, SHEET, 0)
        mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
        for k in range(3):
            if side == "east":
                w.clear(x1, G, mz + k, x1, G + 2, mz + k)
                w.gate(x1, G, mz + k, x1, G + 2, mz + k, side, True)
            else:
                z = z0 if side == "north" else z1
                w.clear(mx + k, G, z, mx + k, G + 2, z)
                w.gate(mx + k, G, z, mx + k, G + 2, z, side, True)
        against(x0 + 1, z0 + 1, x1 - 1, z1 - 1, G, STORE + ["workbench", "tire_stack"], 50)
        lamps(x0 + 3, z0 + 3, x1 - 2, z1 - 2, G + 5, 5, .5)
        ROOMS.append((f"shed {x0}", mx, G, mz))
    for x in range(118, 142):
        for z in (277, 286):
            w.fill(x, G, z, x, G + 2, z, "chain_link_fence")
    for z in range(277, 287):
        for x in (118, 141):
            if not (x == 141 and 280 <= z <= 281):
                w.fill(x, G, z, x, G + 2, z, "chain_link_fence")
    for x in (122, 128, 134):
        w.fill(x, G, 280, x + 2, G + 2, 283, [("steel_plate", 0), ("rusted_plate", .3)])
        for a in (0, 2):
            for y in range(G + 3, G + 6):
                w.set(x + a, y, 281, "thin_pipe")
        w.set(x + 1, G + 1, 279, state("warning_sign", facing="north"))


# ------------------------------------------------------------------ below

def tunnel(x0, z0, x1, z1):
    """A straight passage four wide and four high between two points on a line."""
    if z0 == z1:
        w.fill(min(x0, x1) - 1, TUNNEL - 1, z0 - 2, max(x0, x1) + 1, TUNNEL + 4, z0 + 3, CONCRETE)
    else:
        w.fill(x0 - 2, TUNNEL - 1, min(z0, z1) - 1, x0 + 3, TUNNEL + 4, max(z0, z1) + 1, CONCRETE)


def tunnels():
    ways = [(3, 128, 252, 128), (150, 128, 150, 240), (98, 240, 240, 240), (98, 240, 98, 256), (47, 122, 47, 128), (226, 108, 226, 128), (200, 128, 200, 160), (240, 214, 240, 240)]
    for way in ways:
        tunnel(*way)
    for x0, z0, x1, z1 in ways:
        if z0 == z1:
            w.clear(min(x0, x1), TUNNEL, z0 - 1, max(x0, x1), TUNNEL + 3, z0 + 2)
            for x in range(min(x0, x1), max(x0, x1) + 1):
                w.set(x, TUNNEL + 3, z0 - 1, "rusted_pipe", over=False)
                w.set(x, TUNNEL + 3, z0 + 2, "thin_pipe", over=False)
                if x % 9 == 4:
                    w.set(x, TUNNEL + 3, z0, state("tube_light" if chance(.5) else "broken_tube_light", facing="east"))
        else:
            w.clear(x0 - 1, TUNNEL, min(z0, z1), x0 + 2, TUNNEL + 3, max(z0, z1))
            for z in range(min(z0, z1), max(z0, z1) + 1):
                w.set(x0 - 1, TUNNEL + 3, z, "rusted_pipe", over=False)
                if z % 9 == 4:
                    w.set(x0, TUNNEL + 3, z, state("tube_light" if chance(.5) else "broken_tube_light", facing="north"))
    # rooms: a store under the hall, a shelter, a pump room
    for name, x0, z0, x1, z1, things, doors in (("cellar", 160, 134, 190, 150, STORE, [(200 - 9, 141)]), ("shelter", 104, 112, 132, 124, ["bunk_bed", "metal_shelf", "office_desk", "wooden_crate"], [(118, 125)]),
                                                ("pump room", 158, 212, 184, 234, STORE + ["control_panel", "electrical_cabinet"], [(170, 236)])):
        w.fill(x0 - 1, TUNNEL - 1, z0 - 1, x1 + 1, TUNNEL + 5, z1 + 1, CONCRETE)
        w.clear(x0, TUNNEL, z0, x1, TUNNEL + 4, z1)
        for x in range(x0 + 6, x1 - 3, 8):
            for z in range(z0 + 5, z1 - 2, 7):
                w.fill(x, TUNNEL, z, x, TUNNEL + 4, z, "stained_concrete")
        against(x0, z0, x1, z1, TUNNEL, things, 90)
        scatter(x0, z0, x1, z1, TUNNEL, JUNK, 22)
        lamps(x0 + 2, z0 + 2, x1, z1, TUNNEL + 4, 7, .5)
        ROOMS.append((name, x0 + 1, TUNNEL, z0 + 1))
    # their doors: through the wall to the nearest passage
    w.clear(190, TUNNEL, 141, 199, TUNNEL + 2, 142)
    w.fill(192, TUNNEL - 1, 141, 197, TUNNEL - 1, 142, "stained_concrete")
    w.walls(192, TUNNEL - 1, 140, 197, TUNNEL + 3, 143, CONCRETE)
    w.clear(191, TUNNEL, 141, 198, TUNNEL + 2, 142)
    w.door(191, TUNNEL, 141, "east")
    w.door(191, TUNNEL, 142, "east", hinge="right")
    w.clear(118, TUNNEL, 125, 119, TUNNEL + 2, 127)
    w.door(118, TUNNEL, 125, "north")
    w.door(119, TUNNEL, 125, "north", hinge="right")
    w.clear(170, TUNNEL, 235, 171, TUNNEL + 2, 239)
    w.door(170, TUNNEL, 235, "north")
    w.door(171, TUNNEL, 235, "north", hinge="right")
    # stairs from the hall down to the passage that goes south, beside the one that goes west
    w.fill(138, TUNNEL - 1, 132, 148, G - 2, 135, CONCRETE)
    for i in range(10):
        for z in (133, 134):
            x = 148 - i
            w.set(x, TUNNEL + i, z, state("stained_concrete_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
            w.clear(x, TUNNEL + i + 1, z, x, max(TUNNEL + i + 3, G + 2 if i > 4 else 0), z)
    w.clear(135, G, 133, 138, G + 2, 134)
    for x in range(139, 145):
        w.set(x, G, 132, state("railing", north=False, east=False, south=True, west=False))
        w.set(x, G, 135, state("railing", north=True, east=False, south=False, west=False))
    # a hatch between the containers
    w.fill(238, TUNNEL - 1, 212, 243, G - 2, 214, CONCRETE)
    w.clear(239, TUNNEL, 213, 242, TUNNEL + 3, 214)
    w.clear(240, TUNNEL, 213, 241, G + 1, 213)
    for y in range(TUNNEL, G):
        w.set(240, y, 213, state("steel_ladder", facing="south", waterlogged=False))
    w.set(241, G - 1, 213, state("steel_plate_slab", type="top", waterlogged=False))
    ROOMS.append(("container hatch", 240, G, 214))
    scatter(4, 127, 250, 130, TUNNEL, ["concrete_rubble", "pallet", "metal_scrap"], 40)
    ROOMS.append(("tunnels", 100, TUNNEL, 128))


# ------------------------------------------------------------------ yard, plants, spawns, extracts

def yard():
    for _ in range(30000):
        x, z = (int(v) for v in r.integers(29, S - 29, 2))
        if not w.free(x, G, z):
            continue
        ground = w.name(x, G - 1, z)
        if ground in ("dead_turf", "packed_dirt"):
            w.set(x, G, z, pick(["dead_grass"] * 6 + ["tall_dead_grass"] * 3 + ["weeds"] * 3 + ["bare_shrub"]))
        elif ground in ("cracked_asphalt", "cracked_concrete", "mossy_concrete", "ballast") and w.free(x, G + 5, z) and chance(.3):
            w.set(x, G, z, pick(["weeds", "weeds", "dead_grass"]))
    for _ in range(90):
        x, z = (int(v) for v in r.integers(32, S - 32, 2))
        if w.name(x, G - 1, z) in ("dead_turf", "packed_dirt") and all(w.name(x + a, G + k, z + b) in ("air", "dead_grass", "weeds", "tall_dead_grass", "bare_shrub") for a in range(-3, 4) for b in range(-3, 4) for k in (0, 2, 6)):
            tree(x, z, G)
    # cover along the roads
    for x0, z0, x1, z1 in ((36, 88, 283, 99), (36, 188, 283, 199), (36, 262, 283, 273), (84, 100, 91, 260), (210, 100, 219, 200), (272, 100, 281, 260), (152, 200, 167, 285)):
        n = (x1 - x0 + z1 - z0) // 16
        for _ in range(n):
            x, z = int(r.integers(x0 + 1, x1 - 3)), int(r.integers(z0 + 1, z1 - 3))
            if all(w.free(x + a, G + k, z + b) or w.name(x + a, G + k, z + b) in ("weeds", "dead_grass") for a in range(-1, 5) for b in range(-1, 4) for k in (0, 1)):
                kind = r.integers(5)
                if kind == 0:
                    for a in range(int(r.integers(2, 5))):
                        w.set(x + a, G, z, state("concrete_barrier", facing="north"))
                elif kind == 1:
                    for a, b in ((0, 0), (1, 0), (0, 1)):
                        w.set(x + a, G, z + b, state(pick(["rusted_drum", "blue_drum"]), facing="north"))
                elif kind == 2:
                    wreck(x, z)
                elif kind == 3:
                    for a, b, c in ((0, 0, 0), (1, 0, 0), (1, 0, 1), (1, 1, 0)):
                        w.set(x + a, G + c, z + b, state("wooden_crate", facing=pick(SIDES)))
                else:
                    for a, b in ((0, 0), (1, 1), (2, 0)):
                        w.set(x + a, G, z + b, state(pick(["tire_stack", "cable_reel", "pallet_stack"]), facing=pick(SIDES)))


def wreck(x, z):
    """What is left of a car."""
    w.fill(x, G, z, x + 3, G, z + 1, "rusted_plate")
    for a in (1, 2):
        for b in (0, 1):
            w.set(x + a, G + 1, z + b, "rusted_corrugated_metal_slab[type=bottom,waterlogged=false]")


def ivy():
    """Climbs what faces the open air, in patches."""
    walls = {"factory_brick", "cracked_factory_brick", "stained_concrete", "mossy_concrete", "cracked_concrete", "whitewashed_brick"}
    solid = np.isin(w.a, [i for i, s in enumerate(w.states) if s in walls])
    for side, (dx, dz) in DIRS.items():
        near = np.roll(solid, (-dx, -dz), (0, 2)) & (w.a == 0) & (w.patch < .075)
        near[:, :G - w.low] = False
        near[:, G - w.low + 10:] = False
        for x, y, z in np.argwhere(near):
            if 0 < x < S - 1 and 0 < z < S - 1 and w.a[x, y, z] == 0 and not w.a[x, y:y + 24, z].any():
                props = dict.fromkeys(("north", "south", "east", "west", "up"), False)
                props[side] = True
                w.a[x, y, z] = w.id(state("ivy", **props))


def markers():
    van(196, 266)
    # where squads start: at the edge, far from each other
    for x, z, yaw in ((32, 34, -45), (34, 84, -90), (34, 150, -90), (34, 196, -60), (40, 284, -135), (92, 284, 180), (222, 284, 180), (284, 284, 135), (286, 206, 90), (286, 120, 90), (286, 92, 60), (200, 36, 0), (110, 34, 0)):
        for y in range(G, G + 3):
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if w.name(x + a, y, z + b) not in ("air", "dead_grass", "weeds", "tall_dead_grass"):
                        w.set(x + a, y, z + b, AIR)
        SPAWNS.append({"pos": [x + .5, G, z + .5], "yaw": yaw})
    EXTRACTS.extend([
        {"id": "rail_tunnel", "from": [300, G, 48], "to": [316, G + 3, 75], "seconds": 7},
        {"id": "storm_drain", "from": [3, TUNNEL, 127], "to": [10, TUNNEL + 2, 130], "seconds": 7},
        {"id": "wall_breach", "from": [18, G, 222], "to": [27, G + 6, 232], "seconds": 7, "chance": 0.5},
        {"id": "main_gate", "from": [152, G, 292], "to": [167, G + 3, 300], "seconds": 7, "lever": [76, G + 1, 136]},
        {"id": "van", "from": [196, G + 1, 267], "to": [201, G + 3, 268], "seconds": 30, "price": {"item": "minecraft:emerald", "count": 5}},
    ])
    # the drain's end: a grate with daylight behind it
    w.fill(2, TUNNEL, 127, 2, TUNNEL + 3, 130, "chain_link_fence")


def picture(path):
    from PIL import Image
    from models import ASSETS
    colors = np.zeros((len(w.states), 3), np.float32)
    for i, s in enumerate(w.states[1:], 1):
        name = s.partition("[")[0]
        for part in (name, name.removesuffix("_slab"), name.removesuffix("_stairs")):
            file = ASSETS / f"textures/block/{part}.png"
            if file.exists():
                a = np.asarray(Image.open(file).convert("RGBA"), np.float32).reshape(-1, 4)
                colors[i] = a[a[:, 3] > 0][:, :3].mean(0)
                break
    views = []
    for top, bottom in ((144, 40), (G + 7, 62), (TUNNEL + 3, TUNNEL - 1), (G + 11, G + 7)):
        part = w.a[:, bottom - w.low:top - w.low]
        full = part > 0
        first = part.shape[1] - 1 - np.argmax(full[:, ::-1], axis=1)
        image = np.take_along_axis(part, first[:, None], 1)[:, 0]
        light = .55 + .45 * (first - first.min()) / max(1, np.ptp(first))
        shade = np.clip(1 + (first - np.roll(first, 1, 0)) * .12, .7, 1.3)
        views.append(np.clip(colors[image] * (light * shade)[..., None] * full.any(1)[..., None], 0, 255).transpose(1, 0, 2))
    sheet = np.vstack([np.hstack(views[:2]), np.hstack(views[2:])]).astype(np.uint8)
    Image.fromarray(sheet).resize((1280, 1280), Image.NEAREST).save(path)


def main():
    height = terrain()
    paving()
    wood(height)
    rail_yard()
    main_hall()
    office()
    dorm()
    boiler_house()
    warehouse()
    tank_farm()
    container_yard()
    small_buildings()
    outer_wall()
    tunnels()
    markers()
    yard()
    w.connect()
    ivy()
    # everything has to be within reach of everybody
    problems = []
    seen = w.reach(tuple(int(v) for v in (SPAWNS[0]["pos"][0], G, SPAWNS[0]["pos"][2])))
    for i, spawn in enumerate(SPAWNS):
        at = tuple(int(v) for v in spawn["pos"])
        if at not in seen:
            problems.append(f"spawn {i} at {at} is cut off")
    for e in EXTRACTS:
        if not any((x, y, z) in seen for x in range(e["from"][0], e["to"][0] + 1) for y in range(e["from"][1], e["to"][1] + 1) for z in range(e["from"][2], e["to"][2] + 1)):
            problems.append(f"extract {e['id']} cannot be reached")
    for name, x, y, z in ROOMS:
        if not any((x + a, y + c, z + b) in seen for a in range(-3, 4) for b in range(-3, 4) for c in (0, 1)):
            problems.append(f"{name} at {x} {y} {z} cannot be reached")
    lx, ly, lz = EXTRACTS[3]["lever"]
    if w.name(lx, ly, lz) != "lever" or not any((lx + a, y, lz + b) in seen for a in range(-3, 1) for b in range(-2, 3) for y in (G,)):
        problems.append("the power switch cannot be reached")
    solid = int((w.a > 0).sum())
    print(f"{solid} blocks, {len(w.states)} states, {len(seen)} places to stand, {len(SPAWNS)} spawns, {len(EXTRACTS)} extracts")
    for p in problems:
        print("  ", p)
    if "--picture" in sys.argv:
        (ROOT / "build").mkdir(exist_ok=True)
        picture(ROOT / "build/factory_map.png")
    if problems:
        return 1
    (DATA / "raid_map").mkdir(parents=True, exist_ok=True)
    w.save(DATA / "raid_map/factory.zip")
    settings = {"minutes": 30, "squads": 10, "squad_size": 4, "players": 10, "countdown": 20, "pvp": True, "friendly_fire": True, "spawns": SPAWNS, "extracts": EXTRACTS}
    (DATA / "raid_settings").mkdir(exist_ok=True)
    (DATA / "raid_settings/factory.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("factory.zip", (DATA / "raid_map/factory.zip").stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
