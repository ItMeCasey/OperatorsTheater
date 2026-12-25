"""Round things. Plain model JSON that every loader and every version from 1.20.1 on reads: 16 sides made of parts turned by 0, 22.5 and 45 degrees, and a painted disc on each end.

rod() is for props and wrecks. The rings are the walls of tanks, towers and chimneys that are several blocks wide; what stands in the way there is in RoundBlock.java.
"""
import math

TURNS = (-22.5, 0, 22.5, 45)
HALF = math.tan(math.radians(11.25))
SIDES = {0: ("west", "east"), 1: ("down", "up"), 2: ("north", "south")}
# which axes a face's picture runs along: (across, down)
SPAN = {0: (2, 1), 1: (0, 2), 2: (0, 1)}


def part(low, high, material, only, turn=None, glows=False):
    e = {"from": [round(v, 4) for v in low], "to": [round(v, 4) for v in high], "material": material, "glows": glows, "only": only}
    if turn and turn[1]:
        e["turn"] = turn
    return e


def rod(middle, r, lo, hi, paint, axis=1, cap=None, hole=0, look="band", ends=(True, True), glows=False, whole=None):
    """
    A round thing along an axis (0 x, 1 y, 2 z) from lo to hi. {@code middle} are its other two coordinates in the order x, y, z. {@code cap} is (paint, look) of the
    ends; with a hole one looks through. {@code whole} is a point of the block that draws all of it when it belongs to a wreck.
    """
    u, v = (a for a in range(3) if a != axis)
    at = [0, 0, 0]
    at[u], at[v], at[axis] = middle[0], middle[1], (lo + hi) / 2
    out = []

    def put(a, a0, a1, half, only, coat):
        b = v if a == u else u
        for angle in TURNS:
            low, high = [0, 0, 0], [0, 0, 0]
            low[axis], high[axis] = lo, hi
            low[a], high[a] = at[a] + a0, at[a] + a1
            low[b], high[b] = at[b] - half, at[b] + half
            out.append(part(low, high, ("side", coat[0], coat[1], SPAN[a][0] == axis), only, ("xyz"[axis], angle, list(at)), glows))

    for a in (u, v):
        put(a, -r, r, r * HALF, SIDES[a], (paint, look))
        if hole:
            put(a, hole, r, hole * HALF, SIDES[a][:1], (paint, "hole"))
            put(a, -r, -hole, hole * HALF, SIDES[a][1:], (paint, "hole"))
    coat, pattern = cap or (paint, "plain")
    for there, y, side in ((ends[0], lo, 0), (ends[1], hi, 1)):
        if there:
            low, high = [0, 0, 0], [0, 0, 0]
            low[axis] = high[axis] = y
            for a in (u, v):
                low[a], high[a] = at[a] - r, at[a] + r
            out.append(part(low, high, ("disc", coat, pattern, round(hole / r, 3)), (SIDES[axis][side],), None, glows))
    if whole:
        for e in out:
            e["whole"] = [int(q // 16) for q in whole]
    return out


def tire(middle, r, lo, wide, axis=1, hole=None, whole=None, flat=0.0):
    """A tire: tread in the middle, shoulders that step back to the sidewalls, and one sees through the hole."""
    hole = hole or r * .56
    s = wide * .2
    b = rod(middle, r, lo + s, lo + wide - s, "rubber", axis, ("rubber", "plain"), r * .85, "tread", whole=whole)
    b += rod(middle, r * .955, lo + s * .4, lo + wide - s * .4, "rubber", axis, ("rubber", "plain"), r * .8, whole=whole)
    return b + rod(middle, r * .9, lo, lo + wide, "rubber", axis, ("rubber", "tire"), hole, whole=whole)


# ------------------------------------------------------------------ rings of many blocks

# name -> (radius in blocks, thickness of the wall in sixteenths or 0 when it is filled, texture of the side, texture of top and bottom); Java has the same list
RINGS = {
    "round_steel_3": (3, 0, "steel_plate", "steel_plate"), "round_steel_5": (5, 0, "steel_plate", "steel_plate"), "round_steel_7": (7, 0, "steel_plate", "steel_plate"), "round_steel_9": (9, 0, "steel_plate", "steel_plate"),
    "round_rusted_5": (5, 0, "rusted_plate", "steel_plate"), "round_rusted_7": (7, 0, "rusted_plate", "steel_plate"), "round_rusted_9": (9, 0, "rusted_plate", "steel_plate"),
    "round_blue_5": (5, 0, "blue_corrugated_metal", "steel_plate"),
    "round_concrete_6": (6, 14, "stained_concrete", "stained_concrete"),
    "round_white_brick_2": (2, 10, "whitewashed_brick", "stained_concrete"), "round_white_brick_4": (4, 12, "whitewashed_brick", "stained_concrete"), "round_white_brick_5": (5, 12, "whitewashed_brick", "stained_concrete"),
    "round_painted_brick_4": (4, 12, "painted_brick", "stained_concrete"), "round_painted_brick_5": (5, 12, "painted_brick", "stained_concrete"),
    "round_brick_2": (2, 10, "factory_brick", "stained_concrete"), "round_brick_3": (3, 10, "factory_brick", "stained_concrete"), "round_brick_4": (4, 12, "factory_brick", "stained_concrete"),
    "round_stone_4": (4, 12, "town_stone", "town_stone"),
}
NORMALS = [(math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(16)]


def reach(n):
    """From the middle to a side, in sixteenths; the middle is the middle of a block."""
    return n * 16 + 8


def inside(px, pz, r):
    return all(px * a + pz * b <= r + 1e-6 for a, b in NORMALS)


def ring_cells(n, thick):
    """The blocks a ring is made of, from its middle. Of a filled one the blocks inside are plain cubes and not among them."""
    r, out = reach(n), []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            corners = [(i * 16 + a, j * 16 + b) for a in (-8, 8) for b in (-8, 8)]
            points = [(i * 16 + a, j * 16 + b) for a in range(-7, 8, 2) for b in range(-7, 8, 2)]
            if all(inside(*c, r - 1) for c in corners) and (not thick or all(inside(*c, r - thick) for c in corners)):
                continue
            wall = [p for p in points if inside(*p, r) and (not thick or not inside(*p, r - thick))]
            if wall:
                out.append((i, j))
    return out


def owners(n):
    """Which block draws which pieces: block -> [(side, middle of the piece, its width)]."""
    r, out = reach(n), {}
    long = 2 * r * HALF
    count = math.ceil(long / 16.5)
    for k, (a, b) in enumerate(NORMALS):
        for q in range(count):
            s = (q + .5) * long / count - long / 2
            px, pz = a * r - b * s, b * r + a * s
            cell = (math.floor((px + 8 - a * .5) / 16), math.floor((pz + 8 - b * .5) / 16))
            out.setdefault(cell, []).append((k, (px, pz), long / count))
    return out


def turned(i, j):
    """A block of a ring as (part, facing): the quarter to the north, turned."""
    for turn, facing in enumerate(("north", "east", "south", "west")):
        # turned back, the block lies in the quarter with x from 0 and z below 0
        if i >= 0 and j < 0:
            return i + (-j - 1) * 10, facing
        i, j = j, -i
    raise ValueError("the middle of a ring has no part")


def ring_model(n, thick, i, j):
    """What one block of the northern quarter draws."""
    r, elements = reach(n), []
    deep = thick or 16
    for k, (px, pz), wide in owners(n).get((i, j), []):
        x, z = px - i * 16 + 8, pz - j * 16 + 8
        # sides 0, 4, 8, 12 look east, south, west and north; the others are up to 45 degrees off one of them
        base = round((k - .01) / 4) % 4
        off = (k - base * 4 + 8) % 16 - 8
        dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[base]
        low = [min(x, x - dx * deep) - abs(dz) * wide / 2, 0, min(z, z - dz * deep) - abs(dx) * wide / 2]
        high = [max(x, x - dx * deep) + abs(dz) * wide / 2, 16, max(z, z - dz * deep) + abs(dx) * wide / 2]
        out, back = (("east", "west"), ("south", "north"), ("west", "east"), ("north", "south"))[base]
        turn = {"origin": [round(x, 3), 8, round(z, 3)], "axis": "y", "angle": -22.5 * off} if off else None
        lift = .02 * (k % 4 + 1)
        walls = {out: {"uv": [0, 0, 16, 16], "texture": "#side"}}
        if thick:
            walls[back] = {"uv": [0, 0, 16, 16], "texture": "#side"}
        flat = [0, 0, min(16, wide), deep] if dz else [0, 0, deep, min(16, wide)]
        for y0, y1, faces in ((0, 16, walls), (lift, 16 - lift, {"up": {"uv": flat, "texture": "#end", "cullface": "up"}, "down": {"uv": flat, "texture": "#end", "cullface": "down"}})):
            elements.append({"from": [round(low[0], 3), y0, round(low[2], 3)], "to": [round(high[0], 3), y1, round(high[2], 3)], **({"rotation": turn} if turn else {}), "faces": faces})
    if not thick:
        # what the turned pieces do not reach of the top
        for a in range(0, 16, 4):
            rows = [b for b in range(16) if all(inside(i * 16 - 8 + a + p, j * 16 - 8 + b + q, r - 8) for p in (0, 4) for q in (0, 1))]
            if rows:
                b0, b1 = min(rows), max(rows) + 1
                face = lambda side: {"uv": [a, b0, a + 4, b1], "texture": "#end", "cullface": side}
                elements.append({"from": [a, .1, b0], "to": [a + 4, 15.9, b1], "faces": {"up": face("up"), "down": face("down")}})
    return elements


def ring_item(n, thick):
    """All of it, small."""
    r, s, elements = reach(n), 7.5 / reach(n), []
    for base in range(2):
        for angle in TURNS:
            half = r * HALF * s
            low, high = ([.5, 2, 8 - half], [15.5, 14, 8 + half]) if base == 0 else ([8 - half, 2, .5], [8 + half, 14, 15.5])
            lift = .01 * (TURNS.index(angle) + 4 * base)
            sides = {f: {"uv": [0, 0, 6, 16], "texture": "#side"} for f in (("west", "east") if base == 0 else ("north", "south"))}
            turn = {"rotation": {"origin": [8, 8, 8], "axis": "y", "angle": angle}} if angle else {}
            elements.append({"from": low, "to": high, **turn, "faces": sides})
            elements.append({"from": [low[0], 2 + lift, low[2]], "to": [high[0], 14 - lift, high[2]], **turn, "faces": {f: {"uv": [0, 0, 16, 6] if base == 0 else [0, 0, 6, 16], "texture": "#end"} for f in ("up", "down")}})
    return elements
