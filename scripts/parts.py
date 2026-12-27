"""What the maps are put together from: walls, roofs, floors, stairs, rooms, trees, wagons and their contents, and the last checks.

A map's script makes a World, hands it over with use(), and calls finish() at the end. G is the height players stand at; ground() moves it.
"""
import json
import sys

import numpy as np
from scipy import ndimage

import rounds
from mapkit import AIR, CLUTTER, DIRS, GEAR, GREEN, LAMPS, PANES, OPPOSITE, PLANTS, VEHICLES, state
from models import ROOT

DATA = ROOT / "version-26.3/src/main/resources/data/ot"
SPAWNS, EXTRACTS, ROOMS, UNLIT, ZONES = [], [], [], [], []
w = r = None
G = 64


def use(world):
    global w, r
    w, r = world, world.r


def ground(y):
    global G
    G = y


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
JUNK = ["concrete_rubble", "metal_scrap", "pallet", "fallen_drum", "cinder_blocks", "wooden_crate", "rusted_drum", "red_drum", "drum_pallet", "trash_bags"]
OFFICE = ["office_desk", "office_desk", "metal_shelf", "office_chair", "office_chair", "wooden_crate", "radiator", "filing_cabinet", "filing_cabinet", "lockers", "bookcase", "television", "armchair", "broken_floor_lamp", "cardboard_boxes"]
STORE = ["metal_shelf", "metal_shelf", "wooden_crate", "pallet_stack", "blue_drum", "rusted_drum", "yellow_drum", "green_drum", "drum_pallet", "gas_cylinders", "ibc_tote", "dirty_ibc_tote", "lockers", "cardboard_boxes", "jerry_cans"]


def chance(p):
    return r.random() < p


def pick(options):
    return options[r.integers(len(options))]


def prop(x, y, z, name, facing=None):
    return w.set(x, y, z, state(name, facing=facing or pick(SIDES)), over=False)


def floor_at(x, z, top=None):
    for y in range(G + 20 if top is None else top, 40, -1):
        if not w.free(x, y, z):
            return y + 1
    return G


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
            if name in VEHICLES:
                # its corner, with the back row at the wall
                deep = VEHICLES[name][1] - 1
                w.vehicle(name, x - deep * (back == "east"), y, z - deep * (back == "south"), OPPOSITE[back])
                continue
            prop(x, y, z, name, OPPOSITE[back])
            if name in ("metal_shelf", "electrical_cabinet") and w.free(x, y + 1, z):
                prop(x, y + 1, z, name, OPPOSITE[back])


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


def railway(z, west, east, wet=()):
    """
    The line that joins the maps: one track from edge to edge, out of a tunnel in the west and into one in the east, each shut by a gate. Tunnels end at
    {@code west} and {@code east}. Between the x of {@code wet} the ground is left alone; that is for a bridge.
    """
    end = w.w - 1
    for x0, x1, mouth, gate, side in ((0, west, west, 5, "west"), (east, end, east, end - 5, "east")):
        w.fill(x0, G - 2, z - 4, x1, G + 7, z + 4, ROCK)
        w.fill(x0, G - 1, z - 3, x1, G + 6, z + 3, STONE)
        w.fill(mouth, G - 1, z - 5, mouth, G + 8, z + 5, STONE)
        w.clear(x0, G, z - 2, x1, G + 5, z + 2)
        w.gate(gate, G, z - 2, gate, G + 5, z + 2, side)
        for x in range(x0 + 7, x1, 6):
            w.set(x, G + 5, z, state("broken_tube_light", facing="east"))
        scatter(x0 + 7, z - 2, x1 - 2, z + 2, G, JUNK, 4)
    for x in range(end + 1):
        if wet and wet[0] <= x <= wet[1]:
            continue
        if west < x < east:
            w.clear(x, G, z - 3, x, G + 7, z + 3)
            for q in range(-2, 3):
                # roads keep their surface, level with the rails
                if w.name(x, G - 1, z + q) not in ("asphalt", "cracked_asphalt"):
                    w.set(x, G - 1, z + q, "ballast" if chance(.93) else "dead_turf")
        if w.free(x, G, z):
            w.set(x, G, z, state("railway_track", axis="x"))


def boxcar(x, z, long, seen=False):
    """A goods wagon with its ends knocked out, so that a train of them is a passage. Without {@code seen} light comes in only at the ends."""
    x1 = x + long - 1
    for a in (x + 1, x + 2, x1 - 2, x1 - 1):
        for b in (z - 1, z + 1):
            w.set(a, G + 1, b, "rusted_plate")
    sheet = [(pick(["blue_corrugated_metal", "rusted_corrugated_metal", "corrugated_metal"]), 0), ("rusted_corrugated_metal", .3)]
    w.fill(x, G + 2, z - 2, x1, G + 2, z + 2, "wood_floor")
    w.fill(x, G + 3, z - 2, x1, G + 6, z + 2, sheet)
    w.clear(x + 1, G + 3, z - 1, x1 - 1, G + 5, z + 1)
    for a in (x, x1):
        w.clear(a, G + 3, z, a, G + 4, z)
    if seen:
        for b in (z - 2, z + 2):
            w.clear(x + long // 2, G + 4, b, x + long // 2, G + 4, b)
    # load on alternating sides: nobody runs straight through
    for k, a in enumerate(range(x + 2, x1 - 1, 3)):
        for b in ((z - 1, z) if k % 2 else (z, z + 1)):
            prop(a, G + 3, b, pick(["wooden_crate", "wooden_crate", "pallet_stack", "blue_drum"]))
        if chance(.5):
            prop(a, G + 4, z - 1 if k % 2 else z + 1, "wooden_crate")


def engine(x, z, west=True):
    """A dead shunter, fourteen long: a cab one can climb into, a low hood in front of it."""
    at = (lambda k: x + 13 - k) if west else (lambda k: x + k)
    def fill(a, y, b, c, d, e, what):
        w.fill(at(a), G + y, z + b, at(c), G + d, z + e, what)
    for a in (1, 2, 4, 9, 11, 12):
        for b in (-1, 1):
            w.set(at(a), G, z + b, "rusted_plate")
    fill(0, 1, -2, 13, 1, 2, "steel_plate")
    fill(6, 2, -1, 12, 3, 1, [("blue_corrugated_metal", 0), ("rusted_corrugated_metal", .25)])
    fill(6, 4, -1, 12, 4, 1, "steel_plate_slab" + LOWER)
    fill(13, 2, -1, 13, 2, 1, "rusted_plate")
    fill(8, 5, 0, 8, 5, 0, "rusted_plate")
    fill(1, 2, -2, 5, 5, 2, [("blue_corrugated_metal", 0), ("rusted_corrugated_metal", .25)])
    fill(2, 2, -1, 4, 5, 1, AIR)
    fill(1, 6, -2, 5, 6, 2, "steel_plate")
    fill(1, 4, -1, 1, 4, 1, WINDOW)
    fill(5, 4, -1, 5, 4, 1, WINDOW)
    for b in (-2, 2):
        fill(3, 4, b, 4, 4, b, WINDOW)
        fill(2, 2, b, 2, 3, b, AIR)
        w.set(at(2), G, z + b + (1 if b > 0 else -1), "steel_plate")
    prop(at(4), G + 2, z, "control_panel", "east" if west else "west")


def container(x, z, y, along, colors=None):
    """A Conex box: ribbed walls, a steel frame, two doors with lock bars at its far end. Honors custom weathered palettes."""
    long, across = (12, 5)
    x1, z1 = (x + long - 1, z + across - 1) if along == "x" else (x + across - 1, z + long - 1)
    if colors:
        # Caller passed either a single palette [(block, share), ...] or a list of color names ["gray", "green"]
        if isinstance(colors[0], tuple):
            body = colors
            first = colors[0][0]
            door = f"{first}_door" if first.endswith("_conex") else "steel_plate"
        elif isinstance(colors[0], str):
            choice = colors[(x * 5 + z * 3 + y) % len(colors)]
            body = [(f"{choice}_conex", 0), ("rusted_plate", .18)]
            door = f"{choice}_conex_door"
        else:
            body = colors[(x * 5 + z * 3 + y) % len(colors)]
            first = body[0][0]
            door = f"{first}_door" if first.endswith("_conex") else "steel_plate"
    else:
        color = ["gray", "green", "gray", "blue", "green", "red"][(x * 5 + z * 3 + y) % 6]
        body = [(f"{color}_conex", 0), ("rusted_plate", .16)]
        door = f"{color}_conex_door"
    w.fill(x, y, z, x1, y, z1, "steel_plate")
    w.walls(x, y + 1, z, x1, y + 3, z1, body)
    w.fill(x, y + 4, z, x1, y + 4, z1, body)
    for a, b in ((x, z), (x, z1), (x1, z), (x1, z1)):
        w.fill(a, y, b, a, y + 4, b, "rusted_plate" if (x + z) % 2 else "steel_plate")
    if along == "x":
        w.fill(x1, y + 1, z + 1, x1, y + 3, z1 - 1, door)
    else:
        w.fill(x + 1, y + 1, z1, x1 - 1, y + 3, z1, door)
    w.clear(x + 1, y + 1, z + 1, x1 - 1, y + 3, z1 - 1)
    return x1, z1


def conexes(x0, z0, x1, z1, count):
    """Conex boxes somewhere on a yard: some shut, some open with goods, some lived in, some with a second one on top."""
    for _ in range(count * 40):
        if count <= 0:
            return
        along = pick(["x", "z"])
        a, b = (12, 5) if along == "x" else (5, 12)
        if x1 - x0 < a + 2 or z1 - z0 < b + 2:
            continue
        x, z = int(r.integers(x0, x1 - a + 2)), int(r.integers(z0, z1 - b + 2))
        if not all(not w.free(i, G - 1, k) and w.name(i, G - 1, k) != "water" and all(w.free(i, h, k) or w.name(i, h, k) in PLANTS for h in range(G, G + 6)) for i in range(x - 2, x + a + 2) for k in range(z - 2, z + b + 2)):
            continue
        ex, ez = container(x, z, G, along)
        color = w.name(ex - 1, G + 1, z).removesuffix("_conex") if along == "x" else w.name(x, G + 1, ez - 1).removesuffix("_conex")
        kind = int(r.integers(5))
        if kind:
            # its doors stand open, and there is a step up
            for k in (1, 2, 3):
                px, pz = (ex, z + k) if along == "x" else (x + k, ez)
                w.clear(px, G + 1, pz, px, G + 3, pz)
                w.set(px + (along == "x"), G, pz + (along == "z"), "steel_plate_slab" + LOWER)
            for k in (0, 4):
                px, pz = (ex + 1, z + k) if along == "x" else (x + k, ez + 1)
                w.fill(px, G + 1, pz, px, G + 3, pz, f"{color}_conex_door")
            if kind == 1:
                # somebody lives here
                against(x + 1, z + 1, ex - 1, ez - 1, G + 1, ["single_bed", "mattress", "wooden_chair", "jerry_cans", "television", "lockers"], 14)
            else:
                against(x + 1, z + 1, ex - 1, ez - 1, G + 1, STORE, 12)
            mx, mz = (x + ex) // 2, (z + ez) // 2
            w.set(mx, G + 3, mz, state("hanging_lamp" if chance(.35) else "broken_hanging_lamp", facing="north"), over=False)
        if chance(.3):
            container(x, z, G + 5, along)
        count -= 1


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


CARS = ["burnt_car", "abandoned_car", "burnt_car", "pickup_wreck", "van_wreck"]


def wreck(x, z):
    """What is left of a car, four long to the east. Which one depends on the place alone."""
    n = x * 7 + z * 3
    w.vehicle(CARS[n % 2], x, G, z, "east" if n % 3 else "west")


def park(x0, z0, x1, z1, count, kinds=CARS, y=None):
    """Wrecks somewhere in a rectangle, each with room to walk all around it."""
    y = G if y is None else y
    for _ in range(count * 40):
        if count <= 0:
            return
        name, facing = pick(kinds), pick(SIDES)
        wide, long, high, _ = VEHICLES[name]
        a, b = (wide, long) if facing in ("north", "south") else (long, wide)
        if x1 - x0 < a or z1 - z0 < b:
            continue
        x, z = int(r.integers(x0, x1 - a + 2)), int(r.integers(z0, z1 - b + 2))
        around = [(x + i, z + k) for i in range(-1, a + 1) for k in range(-1, b + 1)]
        if all(not w.free(i, y - 1, k) and w.name(i, y - 1, k) != "water" and all(w.free(i, y + h, k) or w.name(i, y + h, k) in PLANTS for h in range(high)) for i, k in around):
            count -= w.vehicle(name, x, y, z, facing)


def dark(x0, y0, z0, x1, y1, z1):
    """Every lamp in a box is broken."""
    UNLIT.append((x0, y0, z0, x1, y1, z1))


def put_out():
    """The marked places go dark, after everything that brings lamps."""
    for x0, y0, z0, x1, y1, z1 in UNLIT:
        part = w.a[x0:x1 + 1, y0 - w.low:y1 - w.low + 1, z0:z1 + 1]
        for i, s in enumerate(list(w.states)):
            if s.partition("[")[0] in LAMPS:
                part[part == i] = w.id("broken_" + s)


def lamppost(x, z, facing, lit=None, tall=5, head="street_lamp"):
    """A lamp on a post where the ground is free and nothing is above it."""
    dx, dz = DIRS[facing]
    if w.free(x, G - 1, z) or not all(w.free(x, y, z) or y == G and w.name(x, y, z) in PLANTS for y in range(G, G + tall + 2)) or w.name(x, G - 1, z) in ("water", "ballast"):
        return False
    w.fill(x, G, z, x, G + tall - 1, z, "lamp_post[facing=north]")
    w.set(x, G + tall, z, state(("" if (chance(.45) if lit is None else lit) else "broken_") + head, facing=facing))
    return True


def lamp_line(x0, z0, x1, z1, facing, step=17):
    """Street lamps along one side of a road; less than half of them still burn."""
    for k in range(0, max(abs(x1 - x0), abs(z1 - z0)) + 1, step):
        x, z = (min(x1, x0 + k), z0) if x1 - x0 >= z1 - z0 else (x0, min(z1, z0 + k))
        for nudge in (0, 1, -1, 2, -2):
            if lamppost(x + (nudge if x1 - x0 >= z1 - z0 else 0), z + (0 if x1 - x0 >= z1 - z0 else nudge), facing):
                break


def mast(x, z, facing, lit=True):
    """Floodlights high over a yard."""
    return lamppost(x, z, facing, lit, 10, "flood_light")


def crawl(x0, z0, x1, z1, y, lining=CONCRETE):
    """A duct one wide and two high along one axis, without a light."""
    w.fill(min(x0, x1) - 1, y - 1, min(z0, z1) - 1, max(x0, x1) + 1, y + 2, max(z0, z1) + 1, lining)
    w.clear(x0, y, z0, x1, y + 1, z1) if x0 <= x1 and z0 <= z1 else w.clear(min(x0, x1), y, min(z0, z1), max(x0, x1), y + 1, max(z0, z1))


def cellar(name, x0, z0, x1, z1, hatches, wall=BRICK):
    """A low dark room under a building: walls across it with one narrow gap each. Hatches are x positions of ladders along its north side, two blocks outside z0."""
    low = G - 7
    w.fill(x0 - 1, low - 1, z0 - 1, x1 + 1, low + 3, z1 + 1, wall)
    w.fill(x0, low - 1, z0, x1, low - 1, z1, FLOOR)
    w.clear(x0, low, z0, x1, low + 2, z1)
    for k, x in enumerate(range(x0 + 4, x1 - 2, 4)):
        w.fill(x, low, z0, x, low + 2, z1, wall)
        gaps = [z1 - 1 if k % 2 else z0 + 1] + ([int(r.integers(z0 + 2, z1 - 1))] if chance(.5) else [])
        for z in gaps:
            w.clear(x, low, z, x, low + 1, z)
    for x in hatches:
        # never in line with one of the walls
        x -= (x - x0) % 4 == 0
        shaft(x, z0 - 2, low, G)
        w.clear(x, low, z0, x, low + 1, z0)
    against(x0, z0 + 1, x1, z1, low, STORE, (x1 - x0) * 5)
    for x in range(x0 + 2, x1, 4):
        w.set(x, low + 2, (z0 + z1) // 2, state("thin_pipe"))
    if chance(.8):
        w.set(x1 - 1, low + 2, z1, state("tube_light", facing="north"))
    ROOMS.append((name, x0 + 2, low, z1 - 1))


def tunnel(x0, z0, x1, z1, y):
    """A straight passage four wide and four high between two points on a line."""
    if z0 == z1:
        w.fill(min(x0, x1) - 1, y - 1, z0 - 2, max(x0, x1) + 1, y + 4, z0 + 3, CONCRETE)
    else:
        w.fill(x0 - 2, y - 1, min(z0, z1) - 1, x0 + 3, y + 4, max(z0, z1) + 1, CONCRETE)


def ivy(high=10):
    """Climbs what faces the open air, in patches."""
    walls = {"factory_brick", "cracked_factory_brick", "stained_concrete", "mossy_concrete", "cracked_concrete", "whitewashed_brick"}
    solid = np.isin(w.a, [i for i, s in enumerate(w.states) if s in walls])
    for side, (dx, dz) in DIRS.items():
        near = np.roll(solid, (-dx, -dz), (0, 2)) & (w.a == 0) & (w.patch < .075)
        near[:, :G - w.low] = False
        near[:, G - w.low + high:] = False
        for x, y, z in np.argwhere(near):
            if 0 < x < w.w - 1 and 0 < z < w.l - 1 and w.a[x, y, z] == 0 and not w.a[x, y:y + 24, z].any():
                props = dict.fromkeys(("north", "south", "east", "west", "up"), False)
                props[side] = True
                w.a[x, y, z] = w.id(state("ivy", **props))


def picture(path, cuts):
    from PIL import Image
    from models import ASSETS
    colors = np.zeros((len(w.states), 3), np.float32)
    for i, s in enumerate(w.states[1:], 1):
        name = s.partition("[")[0]
        if name == "water":
            colors[i] = (58, 84, 104)
        for part in (name, name.removesuffix("_slab"), name.removesuffix("_stairs")):
            file = ASSETS / f"textures/block/{part}.png"
            if file.exists():
                a = np.asarray(Image.open(file).convert("RGBA"), np.float32).reshape(-1, 4)
                colors[i] = a[a[:, 3] > 0][:, :3].mean(0)
                break
    views = []
    for top, bottom in cuts:
        part = w.a[:, bottom - w.low:top - w.low]
        full = part > 0
        first = part.shape[1] - 1 - np.argmax(full[:, ::-1], axis=1)
        image = np.take_along_axis(part, first[:, None], 1)[:, 0]
        light = .55 + .45 * (first - first.min()) / max(1, np.ptp(first))
        shade = np.clip(1 + (first - np.roll(first, 1, 0)) * .12, .7, 1.3)
        views.append(np.clip(colors[image] * (light * shade)[..., None] * full.any(1)[..., None], 0, 255).transpose(1, 0, 2))
    rows = [np.hstack(views[i:i + 2]) for i in range(0, len(views), 2)] if w.w <= w.l * 1.5 else views
    sheet = np.vstack(rows).astype(np.uint8)
    k = 1280 / max(sheet.shape[:2])
    Image.fromarray(sheet).resize((round(sheet.shape[1] * k), round(sheet.shape[0] * k)), Image.NEAREST).save(path)


ROCK = [("cliff_rock", 0), ("mossy_cliff_rock", .16)]
GRASS = [("dead_turf", 0), ("packed_dirt", .22)]
SHORE = [("shingle", 0), ("mud", .2)]
STREET = [("cobbled_street", 0), ("packed_dirt", .06)]
STONE = [("town_stone", 0), ("mossy_concrete", .05)]
ROAD = [("asphalt", 0), ("cracked_asphalt", .22)]
PLANK = [("weathered_planks", 0), ("wood_floor", .2)]
HOME = ["single_bed", "single_bed", "sofa", "armchair", "dining_table", "wooden_chair", "wooden_chair", "coffee_table", "television", "dresser", "wardrobe", "bookcase", "radiator", "floor_lamp", "broken_floor_lamp", "broken_floor_lamp", "cardboard_boxes", "mattress"]
KITCHEN = ["kitchen_counter", "kitchen_counter", "kitchen_sink", "stove", "fridge", "washing_machine", "toilet", "washbasin", "bathtub", "dining_table", "wooden_chair"]
LOOSE = set(JUNK + OFFICE + STORE + HOME + KITCHEN) | {"control_panel", "electrical_cabinet", "workbench", "lathe", "press", "tire_stack", "cable_reel", "sandbags", "concrete_barrier", "brick_rubble", "bush", "hedge", "tree_stump", "wooden_barrel", "camo_net", *GEAR, *CLUTTER}
LOWER = "[type=bottom,waterlogged=false]"
WILD = ["dead_grass"] * 7 + ["tall_dead_grass"] * 5 + ["dry_fern", "ferns", "ferns", "nettles", "nettles", "thistles", "bare_shrub", "weeds", "weeds", "fallen_leaves[facing=north]"]


def grids():
    return np.meshgrid(np.arange(w.w), np.arange(w.l), indexing="ij")


def ladder(x, z, low, high, facing):
    """Rungs from {@code low} to and with {@code high}, on the wall behind them."""
    for y in range(low, high + 1):
        w.set(x, y, z, state("steel_ladder", facing=facing, waterlogged=False))


def rail(x0, z0, x1, z1, y, side):
    """A railing along a line, on the named edge of its blocks."""
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            if w.free(x, y, z):
                w.set(x, y, z, state("railing", **{s: s == side for s in DIRS}))


def pine(x, z, y):
    tall = int(r.integers(9, 15))
    for k in range(tall):
        w.set(x, y + k, z, state("dead_log", axis="y"))
    for k in range(3, tall + 2):
        wide = 3.2 * (tall + 1 - k) / (tall - 2) + (.7 if k % 2 else -.1)
        for a in range(-3, 4):
            for b in range(-3, 4):
                if (a or b or k >= tall) and abs(a) + abs(b) <= wide + .4 and chance(.93):
                    w.set(x + a, y + k, z + b, "pine_needles", over=False)


def broadleaf(x, z, y):
    """A tree that has kept its leaves, most of them brown."""
    tall = int(r.integers(5, 9))
    for k in range(tall):
        w.set(x, y + k, z, state("dead_log", axis="y"))
    leaf = "autumn_leaves" if chance(.65) else "green_leaves"
    wide = 2.2 + tall / 6 + r.random() * .6
    for a in range(-4, 5):
        for b in range(-4, 5):
            for c in range(-2, 4):
                if (a * a + b * b) ** .5 + abs(c) * .55 < wide + r.random() * .5 - .3:
                    w.set(x + a, y + tall + c, z + b, leaf, over=False)
            if abs(a) + abs(b) < 6 and chance(.3) and w.free(x + a, y, z + b) and w.name(x + a, y - 1, z + b) in ("dead_turf", "packed_dirt"):
                w.set(x + a, y, z + b, state("fallen_leaves", facing=pick(SIDES)))


def thickets(where, count):
    """Bushes in clumps, with stumps and fallen trunks between them. A clump is never wider than one can walk around."""
    spots = np.argwhere(where)
    for x, z in spots[r.integers(0, len(spots), count)] if len(spots) else ():
        x, z = int(x), int(z)
        if not (5 < x < w.w - 6 and 5 < z < w.l - 6):
            continue
        y = top(x, z)
        if w.name(x, y, z) in PLANTS or w.name(x, y - 1, z) in PLANTS:
            y -= w.name(x, y - 1, z) in PLANTS
        level = [(a, b) for a in range(-3, 4) for b in range(-3, 4) if w.name(x + a, y - 1, z + b) in ("dead_turf", "packed_dirt") and all(w.free(x + a, y + h, z + b) or w.name(x + a, y + h, z + b) in PLANTS for h in (0, 1))]
        if len(level) < 42:
            continue
        kind = int(r.integers(7))
        if kind == 0:
            w.set(x, y, z, state("tree_stump", facing=pick(SIDES)))
        elif kind == 1:
            axis = pick(["x", "z"])
            for k in range(-2, 2):
                w.set(x + k * (axis == "x"), y, z + k * (axis == "z"), state("dead_log", axis=axis))
        else:
            for a, b in level:
                d = (a * a + b * b) ** .5
                if d < 1.2 + r.random() * 1.3:
                    w.set(x + a, y, z + b, "bush")
                    if d < 1.1 and chance(.6):
                        w.set(x + a, y + 1, z + b, "bush")


FENCES = {"chain": 2, "razor": 2, "concrete": 2, "sheet": 2, "board": 2, "brick": 2, "hedge": 1}


def fence(x0, z0, x1, z1, kind, openings=()):
    """
    One straight run of fencing where the ground is free: chain link on steel posts with barbed or razor wire, precast concrete, sheet metal, boards, a
    brick wall or a hedge. Numbers in {@code openings} are left out.
    """
    along_x = x1 - x0 >= z1 - z0
    long = (x1 - x0) if along_x else (z1 - z0)
    for k in range(long + 1):
        x, z = (x0 + k, z0) if along_x else (x0, z0 + k)
        if k in openings or w.free(x, G - 1, z) or not all(w.free(x, G + h, z) or w.name(x, G + h, z) in PLANTS for h in range(3)):
            continue
        end = k in (0, long) or k + 1 in openings or k - 1 in openings
        if kind in ("chain", "razor"):
            for h in range(2):
                w.set(x, G + h, z, "chain_link_post" if end or k % 5 == 0 else "torn_chain_link_fence" if h == 0 and (x * 7 + z * 11) % 19 == 0 else "chain_link_fence")
            if (x + z) % 31 > 4:
                w.set(x, G + 2, z, "razor_wire" if kind == "razor" else "barbed_wire")
        elif kind == "concrete":
            for h in range(2):
                w.set(x, G + h, z, "stained_concrete" if end or k % 6 == 0 else "concrete_fence")
        elif kind == "sheet":
            for h in range(2):
                if h == 0 or (x * 5 + z * 3) % 13:
                    w.set(x, G + h, z, state("steel_beam", axis="y") if end else "sheet_metal_fence")
        elif kind == "board":
            for h in range(2):
                if h == 0 or (x * 5 + z * 3) % 11:
                    w.set(x, G + h, z, state("timber_beam", axis="y") if end or k % 6 == 0 else "board_fence")
        elif kind == "brick":
            for h in range(2 if (x * 3 + z * 7) % 17 else 1):
                w.set(x, G + h, z, "factory_brick" if (x + z + h) % 5 else "cracked_factory_brick")
            if (x * 3 + z * 7) % 17:
                w.set(x, G + 2, z, "town_stone_slab" + LOWER)
        else:
            w.set(x, G, z, "hedge")
            if (x + z) % 7:
                w.set(x, G + 1, z, "hedge")


def yards(x0, z0, x1, z1, count, kinds=("chain", "razor", "concrete", "sheet", "board", "brick")):
    """Fenced plots on open ground, each with ways in on two or three sides and something to find or to hide behind inside."""
    for _ in range(count * 60):
        if count <= 0:
            return
        a, b = int(r.integers(11, 25)), int(r.integers(10, 21))
        if x1 - x0 < a or z1 - z0 < b:
            continue
        x, z = int(r.integers(x0, x1 - a + 1)), int(r.integers(z0, z1 - b + 1))
        rim = [(i, k) for i in range(x - 2, x + a + 3) for k in range(z - 2, z + b + 3) if not (x + 2 <= i <= x + a - 2 and z + 2 <= k <= z + b - 2)]
        if not all(not w.free(i, G - 1, k) and w.name(i, G - 1, k) not in ("water", "ballast") and all(w.free(i, G + h, k) or w.name(i, G + h, k) in PLANTS for h in range(3)) for i, k in rim):
            continue
        if any(x - 5 < s_["pos"][0] < x + a + 5 and z - 5 < s_["pos"][2] < z + b + 5 for s_ in SPAWNS):
            continue
        kind = pick(list(kinds))
        ways = [k for k in range(4) if chance(.6)]
        ways = ways if len(ways) > 1 else [0, 2]
        for side, run in enumerate(((x, z, x + a, z), (x + a, z, x + a, z + b), (x, z + b, x + a, z + b), (x, z, x, z + b))):
            long = max(run[2] - run[0], run[3] - run[1])
            gap = int(r.integers(2, long - 4))
            fence(*run, kind, tuple(range(gap, gap + 3)) if side in ways else ())
        if a > 14 and chance(.5):
            park(x + 2, z + 2, x + a - 2, z + b - 2, 1)
        for _ in range(4):
            px, pz = int(r.integers(x + 3, x + a - 3)), int(r.integers(z + 3, z + b - 3))
            if all(w.free(px + i, G + h, pz + k) or w.name(px + i, G + h, pz + k) in PLANTS for i in range(-1, 3) for k in range(-1, 3) for h in (0, 1)):
                things = THEMES[pick(["barrels", "wood", "tires", "works", "fluid"])]
                for i, k in ((0, 0), (1, 0), (0, 1)):
                    prop(px + i, G, pz + k, pick(things))
        count -= 1


class Plot:
    """A piece of open ground that is built on as if its front pointed north, and turned as a whole."""

    def __init__(self, x, z, a, b, turn):
        self.x, self.z, self.a, self.b, self.turn = x, z, a, b, turn

    def at(self, u, v):
        x, z, a, b = self.x, self.z, self.a, self.b
        return ((x + u, z + v), (x + b - 1 - v, z + u), (x + a - 1 - u, z + b - 1 - v), (x + v, z + a - 1 - u))[self.turn]

    def way(self, facing):
        order = ["north", "east", "south", "west"]
        return order[(order.index(facing) + self.turn) % 4]

    def put(self, name, u, v, facing="north", h=0, over=False, **props):
        x, z = self.at(u, v)
        if over or w.free(x, G + h, z) or w.name(x, G + h, z) in PLANTS:
            w.set(x, G + h, z, state(name, facing=self.way(facing), **props))

    def block(self, name, u, v, h=0):
        x, z = self.at(u, v)
        w.set(x, G + h, z, name)

    def soil(self, name, u, v):
        x, z = self.at(u, v)
        if w.name(x, G - 1, z) in EARTH | set(PAVED_SLAB):
            w.set(x, G - 1, z, name)

    def vehicle(self, name, u, v, facing="north"):
        """(u, v) is its corner with the smallest numbers."""
        wide, long = VEHICLES[name][:2]
        a, b = (wide, long) if facing in ("north", "south") else (long, wide)
        corners = [self.at(u, v), self.at(u + a - 1, v + b - 1)]
        return w.vehicle(name, min(c[0] for c in corners), G, min(c[1] for c in corners), self.way(facing))

    def zone(self, place):
        corners = [self.at(0, 0), self.at(self.a - 1, self.b - 1)]
        ZONES.append((place, min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners)))


def burnt(p, u, v, far):
    """Scorched ground around a place, thinner toward its rim."""
    for a in range(-far, far + 1):
        for b in range(-far, far + 1):
            if 0 <= u + a < p.a and 0 <= v + b < p.b and r.random() < 1.7 - 1.6 * (a * a + b * b) ** .5 / far:
                p.soil("scorched_earth", u + a, v + b)
                x, z = p.at(u + a, v + b)
                if w.name(x, G, z) in PLANTS:
                    w.set(x, G, z, AIR)


def tent(p, u, v, long=7):
    """Seven wide, open in front, with beds and boxes in it."""
    stair = lambda facing: dict(facing=facing, half="bottom", shape="straight", waterlogged=False)
    for k in range(long):
        for side, facing in ((0, "east"), (6, "west")):
            step = 1 if side == 0 else -1
            p.block("tent_canvas", u + side, v + k)
            for h in range(3):
                p.block(state("tent_canvas_stairs", **{**stair(p.way(facing))}), u + side + step * h, v + k, h + 1)
        p.block("tent_canvas", u + 3, v + k, 3)
    for a in range(1, 6):
        for h in range(3 if 1 < a < 5 else 2):
            p.block("tent_canvas", u + a, v + long - 1, h)
    p.vehicle("camp_bed", u + 1, v + long - 4, "south")
    p.vehicle("camp_bed", u + 5, v + long - 4, "south")
    p.put(pick(["ammo_crates", "field_radio", "wooden_crate"]), u + 3, v + long - 2)
    x, z = p.at(u + 3, v + 2)
    w.set(x, G + 2, z, state("hanging_lamp" if chance(.4) else "broken_hanging_lamp", facing="north"))


def net(p, u, v, a, b):
    """A camouflage net on four posts."""
    for i in (u, u + a - 1):
        for k in (v, v + b - 1):
            for h in range(3):
                p.block(state("timber_beam", axis="y"), i, k, h)
    for i in range(u, u + a):
        for k in range(v, v + b):
            if (i, k) not in ((u, v), (u + a - 1, v), (u, v + b - 1), (u + a - 1, v + b - 1)):
                p.put("camo_net", i, k, h=2)


def checkpoint(p):
    """A road block: traps, barriers in turn, a post under a net and the car of whoever stood there."""
    for u, v in ((1, 1), (1, 3), (1, 9), (1, 11), (3, 2), (3, 10)):
        p.put("tank_trap", u, v)
    for v in (1, 2, 3, 4):
        p.put("concrete_barrier", 5, v, "east")
    for v in (7, 8, 9):
        p.put("concrete_barrier", 11, v, "east")
    p.vehicle("scout_car_wreck", 5, 10, "west")
    for u in (12, 13, 14):
        p.put("sandbags", u, 4)
        p.put("sandbags", u, 4, h=1) if u == 12 else None
    for v in (1, 2):
        p.put("sandbags", 11, v, "east")
    net(p, 11, 0, 5, 4)
    p.put("ammo_crates", 13, 1, "south")
    p.put("field_radio", 14, 1, "south")
    p.put("shell_casings", 13, 5)
    for v in (0, 1, 2):
        x, z = p.at(8, v)
        w.set(x, G, z, "razor_wire")
    for h in range(4):
        p.put("lamp_post", 14, 10, h=h)
    p.put("flood_light" if chance(.5) else "broken_flood_light", 14, 10, "west", 4)
    p.zone("checkpoint")


def camp(p):
    tent(p, 1, 1)
    tent(p, 10, 1)
    p.vehicle("truck_wreck", 9, 11, "west")
    p.put("burn_barrel", 6, 10)
    for u, v, name in ((4, 10, "ammo_crates"), (3, 11, "ammo_crates"), (3, 13, "wooden_crate"), (2, 13, "jerry_cans"), (6, 13, "jerry_cans"), (8, 9, "wooden_chair"), (5, 12, "mattress")):
        p.put(name, u, v, pick(SIDES))
    p.zone("barracks")


def battery(p):
    """A gun behind sandbags."""
    p.vehicle("field_gun", 6, 2)
    for u in (3, 4, 5, 9, 10, 11):
        p.put("sandbags", u, 1)
        p.put("sandbags", u, 1, h=1) if u in (3, 11) else None
    for v in (2, 3, 4):
        p.put("sandbags", 3, v, "west")
        p.put("sandbags", 11, v, "east")
    for u, v, name in ((3, 7, "artillery_shells"), (3, 8, "artillery_shells"), (4, 9, "ammo_crates"), (11, 7, "ammo_crates"), (10, 8, "shell_casings"), (10, 9, "shell_casings"), (5, 8, "shell_casings"), (12, 9, "field_radio")):
        p.put(name, u, v, pick(SIDES))
    burnt(p, 7, 0, 3)


def armor(p):
    """A tank where it was stopped."""
    p.vehicle("battle_tank_wreck", 6, 3)
    burnt(p, 7, 8, 7)
    for v in range(12, 15):
        for u in (6, 8):
            p.soil("mud", u, v)
    for u, v, name in ((3, 5, "shell_casings"), (11, 9, "shell_casings"), (11, 6, "metal_scrap"), (4, 11, "ammo_crates"), (10, 2, "metal_scrap"), (12, 12, "tank_trap")):
        p.put(name, u, v, pick(SIDES))


def carrier(p):
    p.vehicle("troop_carrier_wreck", 5, 2)
    burnt(p, 9, 9, 4)
    for u, v, name in ((3, 11, "ammo_crates"), (9, 11, "mattress"), (10, 10, "jerry_cans"), (2, 5, "sandbags"), (2, 6, "sandbags"), (2, 7, "sandbags"), (10, 4, "shell_casings")):
        p.put(name, u, v, "west" if name == "sandbags" else pick(SIDES))


def crash(p):
    """A helicopter that came down from the south: its tail lies behind it, blades and scrap all around."""
    burnt(p, 9, 8, 9)
    for k in range(13, 24):
        for u in (9, 10, 11):
            if chance(.8):
                p.soil("mud" if u == 10 else "packed_dirt", u + (k - 13) // 4, k)
    p.vehicle("helicopter_wreck", 8, 4)
    p.vehicle("helicopter_tail", 11, 17, pick(["east", "south"]))
    p.vehicle("rotor_blade", 3, 6, "south")
    p.vehicle("rotor_blade", 14, 3, "east")
    p.vehicle("rotor_blade", 4, 16, "west")
    for _ in range(16):
        p.put(pick(["metal_scrap", "metal_scrap", "metal_scrap", "ammo_crates", "jerry_cans", "old_tire"]), int(r.integers(2, 20)), int(r.integers(2, 23)), pick(SIDES))
    p.zone("crash_site")


def small_crash(p):
    """The same between houses and quays: the tail lies right beside the cabin."""
    burnt(p, 6, 7, 7)
    p.vehicle("helicopter_wreck", 5, 3)
    p.vehicle("helicopter_tail", 9, 6, "south")
    p.vehicle("rotor_blade", 2, 2, "south")
    p.vehicle("rotor_blade", 3, 12, "west")
    for _ in range(9):
        p.put(pick(["metal_scrap", "metal_scrap", "ammo_crates", "jerry_cans"]), int(r.integers(1, 12)), int(r.integers(1, 13)), pick(SIDES))
    p.zone("crash_site")


def roadblock(at, lo, hi, y, along="x", flip=False, deep=6, car=None, traps=True):
    """
    Two lines across a tunnel, hall or street from {@code lo} to {@code hi}, open at opposite ends, so that whoever passes has to turn twice. Between them the post of the
    soldiers who stood there. {@code at} is the first line, {@code along} the way one walks, {@code flip} changes the sides.
    """
    wide = hi - lo + 1
    gap = 2 if wide < 9 else 3
    spare = {"railway_track", "metal_scrap", "wooden_crate", *CLUTTER, *PLANTS}

    def put(u, v, name, facing=None, h=0):
        q = hi - (v - lo) if flip else v
        x, z = (u, q) if along == "x" else (q, u)
        if w.free(x, y + h, z) or h == 0 and w.name(x, y, z) in spare:
            turn = {"x": {"front": "west", "back": "east"}, "z": {"front": "north", "back": "south"}}[along]
            w.set(x, y + h, z, name if name == "razor_wire" else state(name, facing=turn.get(facing) or pick(SIDES)))

    for line, (a, b), way in ((at, (lo, hi - gap), "front"), (at + deep, (lo + gap, hi), "back")):
        middle = (a + b) // 2
        for v in range(a, b + 1):
            sand = abs(v - middle) <= 1
            put(line, v, "sandbags" if sand else "concrete_barrier", way)
            if sand and v != middle:
                put(line, v, "sandbags", way, 1)
    if traps:
        for v in range(lo + 1, hi - gap, 3):
            put(at - 3, v, "tank_trap")
        for v in range(lo + gap + 1, hi, 3):
            put(at + deep + 3, v, "tank_trap")
    for v in (lo, lo + 1):
        put(at - 1, v, "razor_wire")
    for v in (hi - 1, hi):
        put(at + deep + 1, v, "razor_wire")
    # what is left at the post, along the side one does not walk on
    for u, v, name in ((at + 1, lo, "ammo_crates"), (at + 2, lo, "field_radio"), (at + 1, lo + 1, "shell_casings"), (at + deep - 1, hi, "ammo_crates"), (at + deep - 2, hi, "jerry_cans"), (at + deep - 1, hi - 1, "shell_casings")):
        put(u, v, name)
    put(at + 1, hi - gap, "work_light", "front")
    if car:
        # it blocks part of the way in front of the first line
        x, z = (at - 9, lo) if along == "x" else (lo, at - 9)
        if flip:
            x, z = (x, hi - 1) if along == "x" else (hi - 1, z)
        if not w.vehicle(car, x, y, z, "west" if along == "x" else "north"):
            print(f"  roadblock: no room for {car} at {x} {y} {z}")
    a, b = (at - 3, at + deep + 3), (lo, hi)
    ZONES.append(("checkpoint", *((a[0], b[0], a[1], b[1]) if along == "x" else (b[0], a[0], b[1], a[1])), y - 1, y + 5))


SCENES = {"small_crash": (13, 14, small_crash), "checkpoint": (16, 13, checkpoint), "camp": (18, 15, camp), "battery": (15, 11, battery), "armor": (15, 16, armor), "carrier": (13, 13, carrier), "crash": (21, 25, crash)}
ARMY = ["scout_car_wreck", "truck_wreck", "troop_carrier_wreck"]

# the locked rooms: what stands where
STRONG = []
# where bosses stand, which no locked room may cover
BOSS_GROUND = {"factory": [(72, 131)], "harbor": [(144, 56)], "dam": [(128, 208)], "old_town": [(105, 86), (133, 160)], "quarry": [(150, 188)], "metro": [(180, 43)], "downtown": [(226, 128), (176, 174)]}
KEEP = []


def strongroom(p, kind):
    """A small concrete room with a steel roof and one locked door. A vault holds safes, a store gear."""
    wide, deep = 7, 6
    inside = {}
    for u in range(wide):
        for v in range(deep):
            x, z = p.at(u, v + 2)
            w.set(x, G - 1, z, "floor_tiles")
            w.set(x, G + 3, z, "steel_plate")
            for h in range(3):
                wall = u in (0, wide - 1) or v in (0, deep - 1)
                w.set(x, G + h, z, ("cracked_concrete" if chance(.2) else "stained_concrete") if wall else AIR)
                if not wall:
                    inside[(x, G + h, z)] = AIR
    x, z = p.at(3, 2)
    w.door(x, G, z, p.way("south"), "locked_door")
    x, z = p.at(3, 5)
    inside[(x, G + 2, z)] = state("hanging_lamp", facing="north")
    x, z = p.at(1, 6)
    inside[(x, G, z)] = state("metal_shelf", facing=p.way("north"))
    loose = [(*p.at(1, 6), G + 1.0), (*p.at(4, 5), float(G))]
    boxes = [("safe", 2, 6), ("safe", 4, 6), ("briefcase", 5, 4)] if kind == "vault" else [("weapon_crate", 2, 6), ("medical_case", 4, 6), ("safe", 5, 4)]
    spots = []
    for what, u, v in boxes:
        x, z = p.at(u, v)
        # facing into the room, toward whoever opens it
        spots.append((what, (x, G, z), p.way("west" if u == 5 else "north")))
    for cell, block in inside.items():
        w.set(*cell, block)
    front = [p.at(u, v) for u in (2, 3, 4) for v in (0, 1)]
    x, z = p.at(3, 4)
    ROOMS.append((f"the {kind}", x, G, z))
    door = p.at(3, 2)
    STRONG.append({"kind": kind, "door": (door[0], G, door[1]), "inside": inside, "front": [(x, G + h, z) for x, z in front for h in (0, 1)], "spots": spots, "loose": loose})


SCENES["vault"] = (7, 8, lambda p: strongroom(p, "vault"))
SCENES["store"] = (7, 8, lambda p: strongroom(p, "store"))


def locked(name, x0, z0, x1, z1, kind, open_sky=True):
    """One locked room on open ground in the rectangle."""
    KEEP[:] = BOSS_GROUND[name]
    army(x0, z0, x1, z1, [kind], open_sky)
    KEEP.clear()


def army(x0, z0, x1, z1, scenes, open_sky=True):
    """What is left of the soldiers: each scene on open level ground somewhere in the rectangle, all of it with free ground around."""
    bare = np.isin(w.a, [i for i, s in enumerate(w.states) if s.partition("[")[0] in ("air", "litter", *PLANTS)])
    firm = ~np.isin(w.a[:, G - 1 - w.low], [i for i, s in enumerate(w.states) if s.partition("[")[0] in ("air", "water", "ballast", "railway_track", *PLANTS)])
    good = firm & (bare[:, G - w.low:] if open_sky else bare[:, G - w.low:G - w.low + 5]).all(1)
    keep = [(s_["pos"][0], s_["pos"][2], s_["pos"][0], s_["pos"][2], 7) for s_ in SPAWNS] + [(min(e["from"][0], e["to"][0]), min(e["from"][2], e["to"][2]), max(e["from"][0], e["to"][0]), max(e["from"][2], e["to"][2]), 5) for e in EXTRACTS] \
        + [(e["lever"][0], e["lever"][2], e["lever"][0], e["lever"][2], 5) for e in EXTRACTS if "lever" in e] + [(x, z, x, z, 10) for x, z in KEEP]
    for a, b, c, d, far in keep:
        good[max(0, int(a) - far):int(c) + far + 1, max(0, int(b) - far):int(d) + far + 1] = False
    total = np.pad(np.cumsum(np.cumsum(good, 0), 1), ((1, 0), (1, 0)))
    for scene in scenes:
        for scene in (scene, "small_crash") if scene == "crash" else (scene,):
            a, b, build = SCENES[scene]
            found = []
            for turn in range(4):
                wide, long = (a, b) if turn % 2 == 0 else (b, a)
                n, m = wide + 2, long + 2
                free = total[n:, m:] - total[:-n, m:] - total[n:, :-m] + total[:-n, :-m] == n * m
                xs, zs = np.nonzero(free[x0:x1 - n + 2, z0:z1 - m + 2])
                found += [(int(x) + x0 + 1, int(z) + z0 + 1, turn, wide, long) for x, z in zip(xs, zs)]
            if found:
                break
        if not found:
            print(f"  army: no room for {scene} in {x0} {z0} {x1} {z1}")
            continue
        x, z, turn, wide, long = found[int(r.integers(len(found)))]
        build(Plot(x, z, a, b, turn))
        print(f"  army: {scene} at {x} {G} {z} turned {turn}")
        good[max(0, x - 1):x + wide + 1, max(0, z - 1):z + long + 1] = False
        total = np.pad(np.cumsum(np.cumsum(good, 0), 1), ((1, 0), (1, 0)))


def power_run(x0, z0, x1, z1, gap=24):
    """Wooden poles along a line and three wires between them. Goes on last, over the finished hills."""
    along_x = abs(x1 - x0) >= abs(z1 - z0)
    long = abs(x1 - x0) if along_x else abs(z1 - z0)
    way = "east" if along_x else "north"
    poles = []
    for k in range(0, long + 1, gap):
        for nudge in (0, 1, -1, 2, -2, 3, -3):
            x, z = (x0 + k + nudge, z0) if along_x else (x0, z0 + k + nudge)
            if not (0 <= x < w.w and 0 <= z < w.l):
                continue
            y = top(x, z)
            while y > w.low and w.name(x, y - 1, z) in PLANTS:
                y -= 1
            if w.name(x, y - 1, z) in EARTH | set(PAVED_SLAB) and w.name(x, y - 1, z) not in ("water",) and abs(y - G) < 16:
                poles.append((x, y, z))
                break
    tops = []
    for i, (x, y, z) in enumerate(poles):
        for h in range(8):
            w.set(x, y + h, z, state("power_pole", facing=way))
        if (x + z) % 4 == 0:
            w.set(x, y + 6, z, state("power_pole_transformer", facing=pick(SIDES)))
        w.set(x, y + 8, z, state("power_pole_top", facing=way))
        tops.append(y + 8.7)
    for i in range(len(poles) - 1):
        (xa, _, za), (xb, _, zb) = poles[i], poles[i + 1]
        n = (xb - xa) if along_x else (zb - za)
        if n > gap * 1.6 or (xa * 3 + za) % 11 == 0:
            # these came down
            continue
        for k in range(1, n):
            t = k / n
            y = tops[i] * (1 - t) + tops[i + 1] * t - 5.2 * t * (1 - t)
            x, z = (xa + k, za) if along_x else (xa, za + k)
            w.set(x, int(y // 1), z, state("power_line" if y % 1 >= .5 else "low_power_line", facing=way), over=False)


def woods(where, count, pines=.5, apart=3):
    """Trees on the marked columns that have earth on top."""
    spots = np.argwhere(where)
    for x, z in spots[r.integers(0, len(spots), count)] if len(spots) else ():
        x, z = int(x), int(z)
        y = top(x, z)
        # a trunk stands in the ground, not on a half step
        y -= w.name(x, y - 1, z) in ("dead_turf_slab", "packed_dirt_slab")
        if not (3 < x < w.w - 4 and 3 < z < w.l - 4) or w.name(x, y - 1, z) not in ("dead_turf", "packed_dirt", "mossy_cliff_rock"):
            continue
        if all(w.name(x + a, y + 1, z + b) == "air" for a in range(-apart, apart + 1) for b in range(-apart, apart + 1)):
            pine(x, z, y) if chance(pines) else broadleaf(x, z, y) if chance(.55) else tree(x, z, y)


def top(x, z):
    """The height to stand at in this column, under the open sky."""
    column = w.a[x, :, z]
    return int(np.flatnonzero(column)[-1]) + 1 + w.low


def flora(where, count, plants=WILD, on=("dead_turf", "packed_dirt")):
    spots = np.argwhere(where)
    for x, z in spots[r.integers(0, len(spots), count)] if len(spots) else ():
        x, z = int(x), int(z)
        y = top(x, z)
        ground_block = w.name(x, y - 1, z)
        if ground_block in on and w.free(x, y, z):
            w.set(x, y, z, pick(plants))
        elif ground_block in ("cracked_asphalt", "cracked_concrete", "cobbled_street", "ballast", "mossy_concrete") and chance(.2):
            w.set(x, y, z, pick(["weeds", "weeds", "dead_grass"]))


def cover(x0, z0, x1, z1, count):
    """Things to hide behind on open ground."""
    for _ in range(count):
        x, z = int(r.integers(x0, x1 - 3)), int(r.integers(z0, z1 - 2))
        if not all(w.free(x + a, G + k, z + b) and (k or not w.free(x + a, G - 1, z + b)) for a in range(-2, 6) for b in range(-2, 5) for k in (0, 1)):
            continue
        kind = int(r.integers(7))
        if kind == 0:
            for a in range(int(r.integers(2, 5))):
                w.set(x + a, G, z, state("concrete_barrier", facing="north"))
        elif kind == 1:
            for a, b in ((0, 0), (1, 0), (0, 1)):
                prop(x + a, G, z + b, pick(["rusted_drum", "blue_drum"]))
        elif kind == 2:
            wreck(x, z)
        elif kind == 3:
            for a, b, c in ((0, 0, 0), (1, 0, 0), (1, 0, 1), (1, 1, 0)):
                prop(x + a, G + c, z + b, "wooden_crate")
        elif kind == 4:
            nest(x, z, pick(SIDES))
        else:
            for a, b in ((0, 0), (1, 1), (2, 0)):
                prop(x + a, G, z + b, pick(["tire_stack", "cable_reel", "pallet_stack"]))


def nest(x, z, way, y=None):
    """A short wall of sandbags, two high at one end."""
    y = G if y is None else y
    dx, dz = (1, 0) if way in ("north", "south") else (0, 1)
    for k in range(4):
        w.set(x + dx * k, y, z + dz * k, state("sandbags", facing=way), over=False)
    w.set(x, y + 1, z, state("sandbags", facing=way), over=False)


def chicane(x0, z0, x1, z1, along, y=None):
    """Barriers that reach in from both sides in turn, so that a bridge or road cannot be run or seen through in a straight line."""
    y = G if y is None else y
    lo, hi = (x0, x1) if along == "x" else (z0, z1)
    a, b = (z0, z1) if along == "x" else (x0, x1)
    keep = max(2, (b - a + 1) // 3)
    for k, at in enumerate(range(lo, hi + 1, 8)):
        for q in range(a, b + 1 - keep) if k % 2 else range(a + keep, b + 1):
            x, z = (at, q) if along == "x" else (q, at)
            w.set(x, y, z, state("sandbags" if k % 3 == 2 else "concrete_barrier", facing="east" if along == "x" else "north"))
            if k % 3 == 2 or q in (a, b):
                w.set(x, y + 1, z, state("sandbags" if k % 3 == 2 else "concrete_barrier", facing="east" if along == "x" else "north"))


def pitched(x0, z0, x1, z1, y, gable, kind="roof_tiles", over=1):
    """A roof with its ridge along the longer side; the gable ends are filled."""
    along_x = x1 - x0 >= z1 - z0
    a, b = (z0, z1) if along_x else (x0, x1)
    lo, hi = (x0, x1) if along_x else (z0, z1)
    for k in range((b - a) // 2 + 1 + over):
        p, q, h = a - over + k, b + over - k, y - over + k
        for n in range(lo - 1, hi + 2):
            for at, way in ((p, "south" if along_x else "east"), (q, "north" if along_x else "west")):
                pos = (n, h, at) if along_x else (at, h, n)
                if p == q:
                    w.set(*pos, state(kind + "_slab", type="bottom", waterlogged=False))
                elif p < q:
                    w.set(*pos, state(kind + "_stairs", facing=way, half="bottom", shape="straight", waterlogged=False), over=k >= over or w.free(*pos))
        if p > a and p <= q:
            for n in (lo, hi):
                for at in range(p + 1, q):
                    w.set(*((n, h, at) if along_x else (at, h, n)), gable)
    return y + (b - a) // 2


def house(x0, z0, x1, z1, floors, wall, front, back=True, roofing="roof_tiles", ruined=0.0):
    """A town house: one room deep, a stair along one side and then the other, windows all around, a door to the front and one behind."""
    ZONES.append(("shop" if len(ZONES) % 5 == 4 and floors > 1 else "house", x0, z0, x1, z1))
    tall = 5
    last = G + floors * tall
    w.fill(x0, G - 1, z0, x1, G - 1, z1, PLANK)
    w.clear(x0, G, z0, x1, last + 8, z1)
    w.walls(x0, G, z0, x1, last - 1, z1, wall)
    w.walls(x0, G, z0, x1, G, z1, "town_stone")
    along_x = x1 - x0 >= z1 - z0
    for k in range(floors):
        y = G + k * tall
        w.fill(x0 + 1, y + tall - 1, z0 + 1, x1 - 1, y + tall - 1, z1 - 1, PLANK)
        for x in range(x0 + 3, x1 - 1, 4):
            for z in (z0, z1):
                w.fill(x, y + 1, z, x + (1 if x + 2 < x1 else 0), y + 2, z, WINDOW)
        for z in range(z0 + 3, z1 - 1, 4):
            for x in (x0, x1):
                w.fill(x, y + 1, z, x, y + 2, z + (1 if z + 2 < z1 else 0), WINDOW)
    # stairs
    for k in range(floors - 1):
        y = G + k * tall
        if along_x:
            z = z0 + 1 if k % 2 == 0 else z1 - 1
            w.flight(x0 + 2, y, z, "east", tall, 1, "weathered_planks_stairs", None)
        else:
            x = x0 + 1 if k % 2 == 0 else x1 - 1
            w.flight(x, y, z0 + 2, "south", tall, 1, "weathered_planks_stairs", None)
    mx, mz = (x0 + x1) // 2 + 1, (z0 + z1) // 2 + 1
    for side in (front, OPPOSITE[front]) if back else (front,):
        x, z = {"north": (mx, z0), "south": (mx, z1), "west": (x0, mz), "east": (x1, mz)}[side]
        dx, dz = DIRS[side]
        w.clear(x - dx, G, z - dz, x, G + 1, z)
        w.set(x, G + 2, z, "town_stone")
        w.door(x, G, z, side, "office_door", is_open=chance(.4))
    if ruined and chance(ruined):
        # one corner shot away, with the roof above it
        pitched(x0, z0, x1, z1, last, wall if isinstance(wall, str) else wall[0][0], roofing)
        cx, cz = pick([x0, x1]), pick([z0, z1])
        for x in range(cx - 5, cx + 6):
            for z in range(cz - 5, cz + 6):
                for y in range(G + 1, last + 9):
                    if (x - cx) ** 2 + (z - cz) ** 2 < 7 + (y - G) * 1.6 + r.random() * 6 and "stairs" not in w.name(x, y, z).replace("roof_tiles_stairs", "") and x0 - 1 <= x <= x1 + 1 and z0 - 1 <= z <= z1 + 1:
                        w.set(x, y, z, AIR)
                if w.free(x, G, z) and not w.free(x, G - 1, z) and chance(.3):
                    prop(x, G, z, "brick_rubble")
    else:
        pitched(x0, z0, x1, z1, last, wall if isinstance(wall, str) else wall[0][0], roofing)
    for k in range(floors):
        against(x0 + 1, z0 + 1, x1 - 1, z1 - 1, G + k * tall, KITCHEN if k == 0 else HOME, 16)
        against(x0 + 1, z0 + 1, x1 - 1, z1 - 1, G + k * tall, HOME, 16)
        if chance(.5):
            w.set(mx, G + k * tall + tall - 2, mz, state("tube_light" if chance(.4) else "broken_tube_light", facing="north"), over=False)


def quarters(x0, z0, x1, z1, floors, wall, things, sides=("west", "east"), rooms=None):
    """A long building of several floors with a corridor, rooms on both sides and a stairwell in its north-east corner."""
    ZONES.append(("house" if things is HOME else "barracks" if "bunk_bed" in things else "office", x0, z0, x1, z1))
    mid = storeys(x0, z0, x1, z1, floors, 6, wall, "x", rooms or max(3, (x1 - x0) // 8))
    sx = x1 - 7
    stairwell(sx, z0 + 2, floors, 6, PLASTER)
    for k in range(floors):
        y = G + 6 * k
        w.door(sx + 3, y, z0 + 11, "north")
        w.door(sx + 4, y, z0 + 11, "north", hinge="right")
        w.clear(sx - 1, y, z0 + 12, sx + 5, y + 2, mid - 2)
    furnish(x0, z0, x1, z1, floors, 6, things, (x1 - x0) * 4)
    for side in sides:
        if side in ("west", "east"):
            x = x0 if side == "west" else x1
            a = min(x, x + (1 if side == "west" else -1))
            opening(a, mid, a + 1, mid + 1, 2)
            w.door(x, G, mid, side)
            w.door(x, G, mid + 1, side, hinge="right")
        else:
            # through the room in the middle
            z = z0 if side == "north" else z1
            inner = mid - 2 if side == "north" else mid + 2
            x = x0 + (x1 - x0) // 2
            w.clear(x, G, min(z, inner), x + 1, G + 1, max(z, inner))
            w.door(x, G, z, side)
            w.door(x + 1, G, z, side, hinge="right")
    return mid


def hall(x0, z0, x1, z1, tall, wall, gates, things=STORE, junk=JUNK, clutter=60, inside=None, windows=((5, 3),), holes=2):
    """One big room. Gates are (side, from, to, open) along that wall."""
    shell(x0, z0, x1, z1, G + tall, wall, inside, 8, windows)
    roof(x0, z0, x1, z1, G + tall + 1, SHEET, holes)
    for side, a, b, is_open in gates:
        if side in ("north", "south"):
            z = z0 if side == "north" else z1
            if inside:
                w.clear(a, G, z + (1 if side == "north" else -1), b, G + 3, z + (1 if side == "north" else -1))
            w.gate(a, G, z, b, G + 3, z, side, is_open)
        else:
            x = x0 if side == "west" else x1
            if inside:
                w.clear(x + (1 if side == "west" else -1), G, a, x + (1 if side == "west" else -1), G + 3, b)
            w.gate(x, G, a, x, G + 3, b, side, is_open)
    if tall >= 8:
        rafters(x0, z0, x1, z1, G + tall - 1, G + tall, gates)
        stock(x0 + 5, z0 + 5, x1 - 5, z1 - 5, gates, things)
    against(x0 + 1, z0 + 1, x1 - 1, z1 - 1, G, things, (x1 - x0 + z1 - z0) * 2)
    scatter(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, junk, clutter)
    lamps(x0 + 4, z0 + 4, x1 - 3, z1 - 3, G + tall, 8, .4)


STOCKS = {
    "goods": [["metal_shelf", "metal_shelf"], ["pallet_stack", "wooden_crate"], ["wooden_crate", "cardboard_boxes"], ["metal_shelf", "metal_shelf"], ["wooden_crate"]],
    "fluids": [["ibc_tote", "dirty_ibc_tote"], ["drum_pallet"], ["ibc_tote"], ["blue_drum"], ["drum_pallet", "drum_pallet"]],
    "machines": [["lathe"], ["workbench"], ["press"], ["workbench"], ["electrical_cabinet"]],
    "stalls": [["dining_table"], ["dining_table"], ["wooden_crate"], ["cardboard_boxes"], ["shopping_cart"]],
}


def stock(x0, z0, x1, z1, gates, things):
    """Double rows down the middle of a big hall with aisles between them: goods, fluids, machines or market stalls. In front of gates the floor stays free."""
    along_x = x1 - x0 >= z1 - z0
    lo, hi, a, b = (x0, x1, z0, z1) if along_x else (z0, z1, x0, x1)
    kinds = ["goods", "fluids", "machines"] if "workbench" in things and "lathe" in things else ["stalls", "stalls", "goods"] if "workbench" in things and "wooden_crate" in things else ["goods", "goods", "fluids"]
    busy = [(p - 1, q + 1, side) for side, p, q, _ in gates]
    for row, q in enumerate(range(a, b, 6)):
        n = lo + int(r.integers(0, 4))
        while n < hi - 3:
            long, columns = int(r.integers(5, 10)), STOCKS[pick(kinds)]
            for k in range(n, min(hi, n + long)):
                for side in (0, 1):
                    x, z = (k, q + side) if along_x else (q + side, k)
                    lane = any(p <= (x if way in ("north", "south") else z) <= e for p, e, way in busy)
                    if lane or not all(w.free(x + i, G + h, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1) for h in (0, 1) if (i, j) == (0, 0)) or w.free(x, G - 1, z) or chance(.12):
                        continue
                    way = (("north", "south") if along_x else ("west", "east"))[side]
                    for h, thing in enumerate(pick(columns)):
                        prop(x, G + h, z, thing, way)
            n += long + int(r.integers(3, 6))


def rafters(x0, z0, x1, z1, y, top, gates=(), racks=True):
    """
    Trusses across a hall with their lower beams at {@code y} and the roof above {@code top}, a walkway along them, and a scaffold up to it on every wall
    that has room for one. The beams can be walked on.
    """
    along_x = x1 - x0 >= z1 - z0
    lo, hi, a, b = (x0, x1, z0, z1) if along_x else (z0, z1, x0, x1)
    at = (lambda n, q: (n, q)) if along_x else (lambda n, q: (q, n))
    across, axis = ("z", "x") if along_x else ("x", "z")
    mid = (a + b) // 2
    def put(n, h, q, what):
        x, z = at(n, q)
        if w.free(x, h, z):
            w.set(x, h, z, what)
    beams = list(range(lo + 6, hi - 4, 8))
    for n in beams:
        for q in range(a + 1, b):
            put(n, y, q, state("steel_beam", axis=across))
        for q in range(a + 4, b - 2, 6):
            for h in range(y + 1, top + 1):
                put(n, h, q, state("steel_beam", axis="y"))
        for q in range(a + 6, b - 4, 10):
            if abs(q - mid) > 2:
                put(n, y - 1, q, state(("" if (n + q) % 3 else "broken_") + "hanging_lamp", facing="north"))
    for n in range(beams[0], beams[-1] + 1):
        # a piece of it fell long ago
        if (n - lo) % 23 not in (9, 10):
            put(n, y, mid + 1, "catwalk")
        put(n, y, mid, "catwalk")
        for q, side in ((mid, ("north", "west")), (mid + 1, ("south", "east"))):
            x, z = at(n, q)
            if n not in beams and w.free(x, y + 1, z) and not w.free(x, y, z) and n % 9 > 1:
                w.set(x, y + 1, z, state("railing", **{s: s == side[0 if along_x else 1] for s in DIRS}))
    if not racks:
        return
    for q0, wall, step in ((a + 2, ("north", "west"), 1), (b - 2, ("south", "east"), -1)):
        wall = wall[0 if along_x else 1]
        busy = [(p, q) for side, p, q, _ in gates if side == wall]
        for n in (beams[len(beams) // 3:] + beams[:len(beams) // 3]):
            if n + 7 < hi - 1 and all(n + 8 < p or n - 2 > q for p, q in busy):
                scaffold(at, n, q0, step, y, axis)
                break


def scaffold(at, n, q0, step, top, axis):
    """Planks on steel poles, eight long and three deep, a floor every four blocks and a ladder through all of them; its last floor meets the truss at n."""
    floors = list(range(top, G + 2, -4))
    for k in range(8):
        for q in range(3):
            x, z = at(n + k, q0 + step * q)
            w.clear(x, G, z, x, top - 1, z)
    for k in (0, 7):
        for q in (0, 2):
            x, z = at(n + k, q0 + step * q)
            w.fill(x, G, z, x, top - 1, z, state("steel_beam", axis="y"))
    for y in floors:
        for k in range(8):
            for q in range(3):
                x, z = at(n + k, q0 + step * q)
                if (y == top or k not in (0, 7) or q == 1) and (k * 5 + q * 3 + y) % 17:
                    w.set(x, y, z, "weathered_planks" if k or y != top else state("steel_beam", axis="z" if axis == "x" else "x"))
        x, z = at(n + 4, q0 + step * 2)
        if y != top:
            prop(x, y + 1, z, ["paint_buckets", "wooden_crate", "plank_stack"][(x + y) % 3], "north")
    x, z = at(n + 1, q0 + step)
    px, pz = at(n, q0 + step)
    w.fill(px, G, pz, px, top - 1, pz, state("steel_beam", axis="y"))
    dx, dz = x - px, z - pz
    ladder(x, z, G, top, next(s for s, d in DIRS.items() if d == (dx, dz)))
    # room for the head above every floor, and a way off the ladder
    for y in floors:
        a, c = at(n + 2, q0 + step)
        w.set(a, y, c, "weathered_planks")
        w.clear(a, y + 1, c, a, y + 2, c)
    w.clear(*[v for v in (x, top + 1, z)], x, top + 2, z)


def ring(x, z, y0, y1, kind, inner=None):
    """A round wall, n blocks from the middle to its side: kind is the name without the size, or names with their shares. What is inside becomes {@code inner}, if given."""
    pick_ = kind if callable(kind) else lambda y: kind
    for y in range(y0, y1 + 1):
        name = pick_(y)
        n, thick = rounds.RINGS[name][:2]
        there = set(rounds.ring_cells(n, thick))
        for i, j in there:
            part, facing = rounds.turned(i, j)
            w.set(x + i, y, z + j, state(name, facing=facing, part=part))
        if inner:
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    if (i, j) not in there and rounds.inside(i * 16, j * 16, rounds.reach(n)):
                        w.set(x + i, y, z + j, inner)


def tank(x, z, n, tall):
    """A round tank with a ladder up its south side."""
    for a in range(-n, n + 1):
        for b in range(-n, n + 1):
            d = (a * a + b * b) ** .5
            if d <= n + .4:
                w.set(x + a, G - 1, z + b, "stained_concrete")
    ring(x, z, G, G + tall, lambda y: f"round_{'rusted' if chance(.3) else 'steel'}_{n}", "steel_plate")
    ladder(x, z + n + 1, G, G + tall, "south")
    prop(x + n + 1, G, z, "valve", "east")


def shaft(x, z, low, high, facing="south"):
    """A walled ladder from one floor to another; (x, z) is the ladder, the free block in front of it is on the {@code facing} side."""
    dx, dz = DIRS[facing]
    w.fill(x - 1 + min(0, dx), low - 1, z - 1 + min(0, dz), x + 1 + max(0, dx), high - 1, z + 1 + max(0, dz), CONCRETE)
    w.clear(x + min(0, dx), low, z + min(0, dz), x + max(0, dx), high + 1, z + max(0, dz))
    ladder(x, z, low, high - 1, facing)


def descent(x, z, way, high, low, wide=3, room=4, lining=CONCRETE):
    """Stairs in a sloping tunnel. (x, z) is the first step down from {@code high}; gives back the first place at the bottom."""
    dx, dz = DIRS[way]
    rx, rz = -dz, dx
    steps = high - low
    for i in range(-1, steps + 1):
        y = high - 1 - max(0, min(i, steps - 1))
        for k in range(-1, wide + 1):
            px, pz = x + dx * i + rx * k, z + dz * i + rz * k
            for h in range(y - 1, y + room + 2):
                if h < high - 1:
                    w.fill(px, h, pz, px, h, pz, lining)
    for i in range(steps):
        y = high - 1 - i
        for k in range(wide):
            px, pz = x + dx * i + rx * k, z + dz * i + rz * k
            w.clear(px, y + 1, pz, px, max(y + room, high + 2 if i <= room else 0), pz)
            w.set(px, y, pz, state("stained_concrete_stairs", facing=OPPOSITE[way], half="bottom", shape="straight", waterlogged=False))
        if i % 6 == 5 and i > room:
            w.set(x + dx * i + rx, y + room, z + dz * i + rz, state("tube_light" if chance(.6) else "broken_tube_light", facing="north"))
    return x + dx * steps, z + dz * steps


def passage(x0, z0, x1, z1, y, tall=4, lit=.5, lining=CONCRETE):
    """A tunnel between two corners, both inside it."""
    w.fill(x0 - 1, y - 1, z0 - 1, x1 + 1, y + tall, z1 + 1, lining)
    bore(x0, z0, x1, z1, y, tall, lit)


def bore(x0, z0, x1, z1, y, tall=4, lit=.5):
    """Only the free space of a tunnel and its lights, to join it to others."""
    w.clear(x0, y, z0, x1, y + tall - 1, z1)
    long_x = x1 - x0 >= z1 - z0
    for n in range((x0 if long_x else z0) + 4, (x1 if long_x else z1), 9):
        px, pz = (n, (z0 + z1) // 2) if long_x else ((x0 + x1) // 2, n)
        w.set(px, y + tall - 1, pz, state("tube_light" if chance(lit) else "broken_tube_light", facing="east" if long_x else "north"))


def boat(x, z, y, long, along="x"):
    """An open boat; y is the height of its floor, one under the water."""
    for n in range(long):
        half = 2 if 1 < n < long - 2 else 1 if 0 < n < long - 1 else 0
        for q in range(-half, half + 1):
            px, pz = (x + n, z + q) if along == "x" else (x + q, z + n)
            w.set(px, y, pz, "weathered_planks")
            for h in (1, 2):
                w.set(px, y + h, pz, "weathered_planks" if h == 1 and (abs(q) == half or n in (0, long - 1)) else AIR)
    for n in (long // 3, 2 * long // 3):
        px, pz = (x + n, z) if along == "x" else (x, z + n)
        w.set(px, y + 1, pz, state("park_bench", facing="west" if along == "x" else "north"))


def spawn(x, z, yaw, y=None):
    """A place to start, with free room around it. Yaw 0 looks south, 90 west."""
    y = top(x, z) if y is None else y
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for h in range(y, y + 3):
                w.set(x + a, h, z + b, AIR)
            if w.free(x + a, y - 1, z + b):
                w.set(x + a, y - 1, z + b, w.get(x, y - 1, z))
    SPAWNS.append({"pos": [x + .5, y, z + .5], "yaw": yaw})


def exit_to(name, a, b, seconds=7, **needs):
    EXTRACTS.append({"id": name, "from": list(a), "to": list(b), "seconds": seconds, **needs})


def switch(x, y, z, facing):
    """The power lever on a steel panel, between two cabinets; gives back where it is."""
    dx, dz = DIRS[facing]
    rx, rz = -dz, dx
    for k in (-2, -1, 0, 1, 2):
        w.fill(x - dx + rx * k, y, z - dz + rz * k, x - dx + rx * k, y + 2, z - dz + rz * k, "steel_plate")
        w.clear(x + rx * k, y, z + rz * k, x + dx + rx * k, y + 2, z + dz + rz * k)
    for k in (-1, 1):
        for h in (0, 1):
            w.set(x + rx * k, y + h, z + rz * k, state("electrical_cabinet", facing=facing))
    w.set(x, y + 1, z, state("lever", face="wall", facing=facing, powered=False))
    w.set(x, y + 2, z, state("warning_sign", facing=facing))
    return [x, y + 1, z]


def ring_wall(x0, z0, x1, z1, high, what, post=8, gaps=(), wire=True):
    """A wall around the map that follows the ground. Gaps are (x0, z0, x1, z1)."""
    for x, z in {(x, z) for x in range(x0, x1 + 1) for z in (z0, z1)} | {(x, z) for x in (x0, x1) for z in range(z0, z1 + 1)}:
        if any(a <= x <= c and b <= z <= d for a, b, c, d in gaps):
            continue
        y = top(x, z)
        if w.name(x, y - 1, z) == "water":
            continue
        w.fill(x, y, z, x, y + high - 1, z, what)
        if wire:
            w.set(x, y + high, z, "barbed_wire")


def settings(minutes, squads, squad_size, players):
    return {"minutes": minutes, "squads": squads, "squad_size": squad_size, "players": players, "countdown": 20, "pvp": True, "friendly_fire": True}


EARTH = {"scorched_earth", "dead_turf", "packed_dirt", "cliff_rock", "mossy_cliff_rock", "shingle", "mud", "cut_stone", "stone", "ballast"}
PAVED_SLAB = {"asphalt": "asphalt_slab", "cracked_asphalt": "cracked_asphalt_slab", "stained_concrete": "stained_concrete_slab", "cobbled_street": "cobbled_street_slab", "town_stone": "town_stone_slab"}
EARTH_SLAB = {"dead_turf": "dead_turf_slab", "packed_dirt": "packed_dirt_slab"}
RISE = []


def lowest(field, slope, rounds=200):
    """The field with everything taken off that is steeper than {@code slope} between neighbors."""
    f = np.pad(field.astype(np.float32), 1, constant_values=1e6)
    for _ in range(rounds):
        near = np.minimum.reduce([np.roll(f, 1, 0), np.roll(f, -1, 0), np.roll(f, 1, 1), np.roll(f, -1, 1)]) + slope
        if (f <= near).all():
            break
        f = np.minimum(f, near)
        f[0] = f[-1] = f[:, 0] = f[:, -1] = 1e6
    return f[1:-1, 1:-1]


def relief(amount, where=None, size=70, slope=.5):
    """
    Lifts the flat ground at G into hills. Whatever stands on it goes up with it: every building as a whole, streets and yards in steps. Water, railways
    and open pits stay where they are, and the ground comes down to them. What lies below the ground is not moved.
    """
    name = np.array([v.partition("[")[0] for v in w.states])
    kind = lambda names: np.isin(w.a, np.flatnonzero(np.isin(name, list(names))))
    s = G - 1 - w.low
    earth, soft = kind(EARTH), kind({"air", "ivy", "litter", *PLANTS, *GREEN})
    water = kind({"water"})[:, s - 8:s + 3].any(1)
    rails = kind({"railway_track"})[:, s:s + 3].any(1)
    stairs = np.isin(w.a[:, s - 1:s + 1], [i for i, n in enumerate(name) if n.endswith("_stairs")]).any(1)
    above = ~soft[:, s + 1:] & ~earth[:, s + 1:]
    pit = (soft[:, s] | soft[:, s - 1]) & ~above.any(1)
    ring = np.ones((3, 3), bool)
    still = ndimage.binary_dilation(water | rails, ring, 3) | stairs | pit
    if where is not None:
        still |= ~where
    # the building over a hole that goes on below it moves too, and its ladder gets longer
    whole, count = ndimage.label(ndimage.binary_dilation(above.any(1), ring), ring)
    # quays, yards and squares of concrete stay level; only a building on them may go up
    still |= kind({"stained_concrete", "cracked_concrete", "mossy_concrete", "oily_concrete"})[:, s - 1] & (whole == 0)
    wide, fine = w.noise(size), w.noise(max(12, size // 3))
    field = np.clip((wide * .7 + fine * .3 - .12) * 1.8, 0, 1) * amount
    field[still] = 0
    ids = np.arange(1, count + 1)
    # a road is level from side to side and climbs only on its way
    road = kind(PAVED_SLAB)[:, s] & (whole == 0)
    for _ in range(60):
        field = lowest(field, slope)
        field = np.where(road, ndimage.minimum_filter(np.where(road, field, 99), 21, mode="constant", cval=99), field)
        least = np.concatenate([[0], ndimage.minimum(field, whole, ids)]) if count else np.zeros(1)
        flat = np.where(whole > 0, least[whole], field)
        if np.allclose(flat, field, atol=1e-3):
            break
        field = flat
    up = np.floor(np.where(whole > 0, least[whole], field) + 1e-3).astype(int)
    # rounding of a whole building and of the ground beside it may differ by one more step
    up = lowest(up, 1).astype(int)
    old = w.a.copy()
    for d in range(1, int(up.max()) + 1):
        x, z = np.nonzero(up == d)
        column = old[x, :, z]
        out = column.copy()
        out[:, s:s + d] = column[:, s - 1:s]
        out[:, s + d:] = column[:, s:column.shape[1] - d]
        w.a[x, :, z] = out
    RISE.append((G - 1, up))
    # half steps where the ground climbs
    for x, z in np.argwhere(whole == 0):
        y = G - 1 + int(up[x, z])
        slab = {**PAVED_SLAB, **EARTH_SLAB}.get(w.name(x, y, z))
        if slab and (w.free(x, y + 1, z) or w.name(x, y + 1, z) in PLANTS) and any(0 <= x + a < w.w and 0 <= z + b < w.l and up[x + a, z + b] == up[x, z] + 1 for a, b in DIRS.values()):
            w.set(x, y + 1, z, slab + LOWER)
    print(f"  relief at {G}: up to {int(up.max())}, {float((up > 0).mean()):.0%} of the ground raised, {float(up[up > 0].mean()) if up.any() else 0:.1f} on average")


def risen(p):
    """Where a point given on the flat map is now."""
    x, y, z = p
    for base, up in RISE:
        if y > base:
            y = y + int(up[min(max(int(x // 1), 0), w.w - 1), min(max(int(z // 1), 0), w.l - 1)])
    return x, y, z


def risen_box(p, q):
    lo, hi = [min(a, b) for a, b in zip(p, q)], [max(a, b) for a, b in zip(p, q)]
    out = []
    for y, pickup in ((lo[1], np.min), (hi[1], np.max)):
        for base, up in RISE:
            if y > base:
                y = y + int(pickup(up[max(lo[0], 0):hi[0] + 1, max(lo[2], 0):hi[2] + 1]))
        out.append(y)
    return (lo[0], out[0], lo[2]), (hi[0], out[1], hi[2])


THEMES = {
    "trash": ["trash_bags", "trash_bags", "wheelie_bin", "cardboard_boxes", "trash_bags", "washing_machine", "mattress"],
    "wood": ["firewood_pile", "firewood_pile", "firewood_pile", "plank_stack", "firewood_pile"],
    "tires": ["tire_stack", "tire_pile", "old_tire", "old_tire", "tire_stack", "jerry_cans"],
    "camp": ["burn_barrel", "mattress", "wooden_crate", "jerry_cans", "trash_bags", "cardboard_boxes"],
    "works": ["brick_pallet", "paint_buckets", "traffic_cone", "plank_stack", "cinder_blocks", "brick_pallet"],
    "barrels": ["red_drum", "blue_drum", "rusted_drum", "yellow_drum", "green_drum", "drum_pallet", "wooden_barrel", "fallen_drum"],
    "fluid": ["ibc_tote", "dirty_ibc_tote", "ibc_tote", "blue_drum", "jerry_cans"],
    "rooms": ["armchair", "dresser", "mattress", "television", "washing_machine", "wooden_chair"],
    "store": ["cardboard_boxes", "cardboard_boxes", "jerry_cans", "plank_stack", "wooden_crate", "paint_buckets"],
}


def mess(density=1.0, outside=("trash", "trash", "wood", "wood", "tires", "camp", "works", "fluid", "rooms", "barrels", "barrels"), inside=("store", "store", "trash", "camp", "tires", "fluid", "barrels", "barrels")):
    """What people left behind: groups of things along walls, single ones in the open, litter everywhere. Never in a doorway or a narrow lane."""
    seen = w.reach(tuple(int(v // 1) for v in SPAWNS[0]["pos"]))
    spots = np.array(sorted(seen))
    solid = w.solid()[0] == 2
    keep = [(sx - 4, sx + 4, sz - 4, sz + 4) for sx, _, sz in (sp["pos"] for sp in SPAWNS)] + [(e["lever"][0] - 3, e["lever"][0] + 3, e["lever"][2] - 3, e["lever"][2] + 3) for e in EXTRACTS if "lever" in e]
    hard = lambda x, y, z: w.inside(x, y, z) and solid[x, y - w.low, z] and w.name(x, y, z) not in LOOSE and w.name(x, y, z) not in ("water", "catwalk", "steel_beam", "lamp_post", *PANES, *GREEN)
    open_at = lambda x, y, z: (w.free(x, y, z) or w.name(x, y, z) in PLANTS) and w.free(x, y + 1, z) and hard(x, y - 1, z)
    groups = singles = 0
    for x, y, z in spots[r.integers(0, len(spots), int(len(spots) * .05 * density))]:
        x, y, z = int(x), int(y), int(z)
        if not open_at(x, y, z) or any(a <= x <= b and c <= z <= d for a, b, c, d in keep):
            continue
        ground_block = w.name(x, y - 1, z)
        roofed = bool((w.a[x, y + 2 - w.low:, z] > 0).any())
        built = ground_block not in ("dead_turf", "packed_dirt", "cliff_rock", "mossy_cliff_rock", "shingle", "mud", "ballast")
        if built and w.free(x, y, z) and chance(.3):
            w.set(x, y, z, state("litter", facing=pick(SIDES)))
            continue
        backs = [side for side, (dx, dz) in DIRS.items() if hard(x + dx, y, z + dz) and hard(x + dx, y + 1, z + dz)]
        if any(k in w.name(x + a, y + h, z + b) for a in range(-3, 4) for b in range(-3, 4) for h in (-1, 0) for k in ("door", "stairs", "ladder", "railway")):
            continue
        if not backs:
            # in the open: one thing with free ground all around
            if chance(.25 if built else .06) and all(open_at(x + a, y, z + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                prop(x, y, z, pick(["old_tire", "tire_pile", "trash_bags", "cardboard_boxes", "traffic_cone"] if built and not roofed else ["cardboard_boxes", "trash_bags", "paint_buckets"] if roofed else ["old_tire", "firewood_pile", "burn_barrel"]))
                singles += 1
            continue
        if ground_block in ("cliff_rock", "mossy_cliff_rock") and not roofed or not chance(.4):
            continue
        back = backs[0]
        dx, dz = DIRS[back]
        if chance(.3) and w.free(x, y + 2, z) and hard(x + dx, y + 2, z + dz):
            # a lamp on the wall instead
            lamp = "emergency_light" if roofed and chance(.4) else "wall_lamp"
            w.set(x, y + 2, z, state(("" if chance(.45) else "broken_") + lamp, facing=OPPOSITE[back]))
            continue
        rx, rz = -dz, dx
        def room(k):
            px, pz = x + rx * k, z + rz * k
            return open_at(px, y, pz) and hard(px + dx, y, pz + dz) and all(open_at(px - dx * q, y, pz - dz * q) for q in (1, 2, 3))
        if not room(0):
            continue
        theme = pick(inside if roofed else outside)
        if theme == "trash" and not roofed and chance(.45) and all(room(k) for k in range(-1, 5)) and all(w.free(x + rx * k - dx * q, y + 1, z + rz * k - dz * q) for k in range(3) for q in (0, 1)):
            for k in range(3):
                for q in (0, 1):
                    w.set(x + rx * k - dx * q, y, z + rz * k - dz * q, AIR)
            wide = [(x + rx * k - dx * q, z + rz * k - dz * q) for k in range(3) for q in (0, 1)]
            if w.vehicle("dumpster", min(a for a, _ in wide), y, min(b for _, b in wide), OPPOSITE[back]):
                prop(x + rx * 3, y, z + rz * 3, "trash_bags")
                groups += 1
                continue
        things = THEMES[theme]
        for k in range(int(r.integers(2, 6))):
            if not room(k):
                break
            thing = things[0] if theme == "wood" and k < 2 else pick(things)
            px, pz = x + rx * k, z + rz * k
            w.set(px, y, pz, state(thing, facing=OPPOSITE[back]))
            if thing in ("firewood_pile", "cardboard_boxes", "blue_drum", "red_drum", "ibc_tote") and chance(.35):
                w.set(px, y + 1, pz, state(thing, facing=OPPOSITE[back]))
        groups += 1
    if hasattr(w, "_solid"):
        w.changed()
    print(f"  mess: {groups} groups, {singles} single things")


def sweep(x0, y0, z0, far):
    """Takes away what lies and grows around a place."""
    gone = LOOSE | set(GREEN) | set(CLUTTER) | set(PLANTS) | set(VEHICLES) | {"dead_log", "dead_branch", "tree_stump", "wooden_barrel", "power_pole", *PANES}
    for x in range(x0 - far, x0 + far + 1):
        for z in range(z0 - far, z0 + far + 1):
            for y in range(y0, y0 + 3):
                if w.name(x, y, z) in gone:
                    w.remove(x, y, z)


def finish(name, settings, cuts, chokes=()):
    """Joins what connects, checks the map, and writes it with its settings if nothing is wrong. With --picture also draws it to build/."""
    for spawn_ in SPAWNS:
        spawn_["pos"] = [round(v, 1) if i != 1 else v for i, v in enumerate(risen(spawn_["pos"]))]
    for e in EXTRACTS:
        low, high = risen_box(e["from"], e["to"])
        e["from"], e["to"] = list(low), list(high)
        if "lever" in e:
            e["lever"] = list(risen(e["lever"]))
    ROOMS[:] = [(room, *risen(at)) for room, *at in ROOMS]
    chokes = [(c, risen(p), risen(q), [(way, *(risen_box(*box) for box in found)) for way, *found in over]) for c, p, q, over in chokes]
    import prop_dress
    prop_dress.dress(name, w, r)
    mess()
    put_out()
    # what was strewn about since does not get into a locked room, or before its door
    for room in STRONG:
        for cell, block in room["inside"].items():
            w.set(*risen(cell), block)
        for cell in room["front"]:
            w.set(*risen(cell), AIR)
    # nobody starts a raid in a bush or behind a crate
    for spawn_ in SPAWNS:
        sx, sy, sz = (int(v // 1) for v in spawn_["pos"])
        # nor on the half step of a road
        if w.name(sx, sy, sz).endswith("_slab"):
            w.set(sx, sy, sz, AIR)
        sweep(sx, sy, sz, 2)
    if RISE:
        (ROOT / "build").mkdir(exist_ok=True)
        np.savez_compressed(ROOT / f"build/{name}_rise.npz", **{str(base): up for base, up in RISE})
    problems = w.leaks()
    start = tuple(int(v // 1) for v in SPAWNS[0]["pos"])
    for _ in range(4):
        seen = w.reach(start)
        cut = [p for p in (tuple(int(v // 1) for v in s_["pos"]) for s_ in SPAWNS) if p not in seen]
        if cut:
            # shut in by what stands around it
            for p in cut:
                sweep(*p, 6)
            w.changed()
            seen = w.reach(start)
        # out of a place may take a drop that hurts, never more than that
        lost = w.reach(start, bold=True, back=True)[1] & seen
        if not lost or len(lost) > 200:
            break
        # corners shut in by furniture: some of it goes
        for x, y, z in lost:
            for dx, dz in DIRS.values():
                for h in (y, y + 1):
                    if w.name(x + dx, h, z + dz) in LOOSE:
                        w.remove(x + dx, h, z + dz)
        w.changed()
    if lost:
        problems.append(f"{len(lost)} places nobody gets out of again, such as {sorted(lost)[::max(1, len(lost) // 6)][:7]}")
    for i, spawn in enumerate(SPAWNS):
        at = tuple(int(v // 1) for v in spawn["pos"])
        if at not in seen:
            problems.append(f"spawn {i} at {at} is cut off")
    for e in EXTRACTS:
        if not any((x, y, z) in seen for x in range(e["from"][0], e["to"][0] + 1) for y in range(e["from"][1], e["to"][1] + 1) for z in range(e["from"][2], e["to"][2] + 1)):
            problems.append(f"extract {e['id']} cannot be reached")
        if "lever" in e:
            lx, ly, lz = e["lever"]
            if w.name(lx, ly, lz) != "lever" or not any((lx + a, ly + c, lz + b) in seen for a in range(-2, 3) for b in range(-2, 3) for c in (-1, 0)):
                problems.append(f"the lever of {e['id']} cannot be reached")
    for room, x, y, z in ROOMS:
        if not any((x + a, y + c, z + b) in seen for a in range(-3, 4) for b in range(-3, 4) for c in (0, 1)):
            problems.append(f"{room} at {x} {y} {z} cannot be reached")
    for choke in chokes:
        problems += choked(seen, *choke)
    print(f"{name}: {int((w.a > 0).sum())} blocks, {len(w.states)} states, {len(seen)} places to stand, {len(SPAWNS)} spawns, {len(EXTRACTS)} extracts, {len(chokes)} divides")
    for p in problems:
        print("  ", p)
    if "--picture" in sys.argv:
        (ROOT / "build").mkdir(exist_ok=True)
        picture(ROOT / f"build/{name}_map.png", cuts)
    if problems:
        return 1
    import loot
    found = loot.spots(w, name, seen, ZONES, risen)
    inside = {risen(cell) for room in STRONG for cell in room["inside"]}
    for part in ("containers", "loose"):
        found[part] = [s for s in found[part] if tuple(int(v // 1) for v in s["pos"]) not in inside]
    locks = []
    for room in STRONG:
        # an area with no limits: every raid fills all of it
        area = f"locked_{room['kind']}"
        found["containers"] += [{"kind": kind, "place": "bunker", "area": area, "pos": list(risen(at)), "facing": facing} for kind, at, facing in room["spots"]]
        for x, z, y in room["loose"]:
            at = risen((x, int(y), z))
            found["loose"].append({"place": "bunker", "area": area, "pos": [at[0] + .5, at[1] + y % 1, at[2] + .5]})
        locks.append({"at": list(risen(room["door"])), "key": f"ot:key_{name}_{room['kind']}", "chance": 0.5})
    (DATA / "raid_loot").mkdir(parents=True, exist_ok=True)
    areas = found.pop("areas")
    (DATA / f"raid_loot/{name}.json").write_text('{\n  "areas": {\n    ' + ",\n    ".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in areas.items()) + "\n  }," + ",".join(f'\n  "{k}": [\n    ' + ",\n    ".join(json.dumps(v) for v in part) + "\n  ]" for k, part in found.items()) + "\n}\n", encoding="utf-8", newline="\n")
    (DATA / "raid_map").mkdir(parents=True, exist_ok=True)
    w.save(DATA / f"raid_map/{name}.zip")
    (DATA / "raid_settings").mkdir(exist_ok=True)
    (DATA / f"raid_settings/{name}.json").write_text(json.dumps({**settings, "spawns": SPAWNS, "extracts": EXTRACTS, "locks": locks}, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{name}.zip", (DATA / f"raid_map/{name}.zip").stat().st_size, "bytes")
    return 0


def choked(seen, name, a, b, crossings):
    """
    Two sides of a map that only meet at the crossings, each a (name, box, box ...) with a box as (corner, corner). With all of them shut nobody gets from one side to the
    other, not by swimming, climbing over railings or falling far either; with any one of them open everybody does.
    """
    out = []
    # the nearest free place, should a tree or a crate stand there
    a, b = (min(((x, y, z) for x in range(p[0] - 6, p[0] + 7) for z in range(p[2] - 6, p[2] + 7) for y in (p[1], p[1] + 1) if (x, y, z) in seen), key=lambda q: abs(q[0] - p[0]) + abs(q[2] - p[2]), default=p) for p in (a, b))
    for p in (a, b):
        if p not in seen:
            out.append(f"{name}: nobody can stand at {p}")
    if out:
        return out
    boxes = [box for c in crossings for box in c[1:]]
    for p, q in ((a, b), (b, a)):
        side = w.reach(p, boxes, bold=True)
        if q in side:
            out.append(f"{name}: there is another way from {p} to {q}: {w.way(p, q, boxes)}")
    for i, c in enumerate(crossings):
        if b not in w.reach(a, [box for j, other in enumerate(crossings) if j != i for box in other[1:]]):
            out.append(f"{name}: {c[0]} does not lead across")
    return out
