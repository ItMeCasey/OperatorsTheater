"""
What lies around each map: hills, water and roads that go on where the map ends, woods, houses, plants, chimneys, pylons and ships. Nobody gets there.
Reads the finished map from its zip, so build the maps first. Usage: outskirts.py [--picture] <map> ...
"""
import gzip
import io
import math
import struct
import sys
import zipfile

import numpy as np
from scipy import ndimage

import parts
from mapkit import AIR, World, state
from parts import BLUE, BRICK, CONCRETE, DATA, EARTH, PAINT, ROOT, SHEET, WHITE, WINDOW

RIM = 11
M = RIM * 16
LOW, HIGH = 48, 176
ROAD = {"asphalt", "cracked_asphalt", "cobbled_street"}
GROUND = EARTH | set(parts.PAVED_SLAB) | {"water", "cracked_concrete", "mossy_concrete", "oily_concrete"}
OCHRE, ROSE = [("ochre_plaster", 0), ("factory_brick", .06)], [("rose_plaster", 0), ("factory_brick", .06)]

# trees, houses, halls, blocks of flats, chimneys, water towers, ships; how high the hills get, whether they rise from the map on
SCENES = {
    "factory": dict(trees=2600, houses=4, halls=9, flats=5, chimneys=4, towers=2, ships=0, hills=16, rise=4),
    "harbor": dict(trees=2600, houses=8, halls=8, flats=4, chimneys=3, towers=2, ships=7, hills=22, rise=6),
    "dam": dict(trees=4600, houses=9, halls=2, flats=0, chimneys=0, towers=1, ships=0, hills=34, rise=14),
    "old_town": dict(trees=2600, houses=34, halls=2, flats=2, chimneys=1, towers=1, ships=0, hills=20, rise=4),
    "quarry": dict(trees=4000, houses=5, halls=4, flats=0, chimneys=2, towers=1, ships=0, hills=30, rise=10),
    "metro": dict(trees=900, houses=8, halls=3, flats=20, chimneys=3, towers=2, ships=0, hills=9, rise=0),
}


def read_nbt(data):
    at = io.BytesIO(gzip.decompress(data))

    def take(form):
        return struct.unpack(">" + form, at.read(struct.calcsize(form)))[0]

    def value(kind):
        if kind == 3:
            return take("i")
        if kind == 8:
            return at.read(take("H")).decode()
        if kind == 9:
            inner, n = take("b"), take("i")
            return [value(inner) for _ in range(n)]
        if kind == 10:
            out = {}
            while inner := take("b"):
                name = at.read(take("H")).decode()
                out[name] = value(inner)
            return out
        if kind == 12:
            return np.frombuffer(at.read(8 * take("i")), ">u8").astype(np.uint64)
        raise ValueError(kind)
    take("b"), take("H")
    return value(10)


def surface(path):
    """The height of the ground of the map's outermost chunks and its block, without trees, walls and roofs."""
    with zipfile.ZipFile(path) as z:
        _, cw, cl = struct.unpack(">iii", z.read("map"))
        high, names = np.full((cw * 16, cl * 16), -1), np.full((cw * 16, cl * 16), "dead_turf", dtype=object)
        for cz in range(cl):
            for cx in range(cw):
                if 0 < cx < cw - 1 and 0 < cz < cl - 1:
                    continue
                at = np.s_[cx * 16:cx * 16 + 16, cz * 16:cz * 16 + 16]
                for section in sorted(read_nbt(z.read(str(cz * cw + cx)))["sections"], key=lambda s: s["y"]):
                    blocks = section["blocks"]
                    kinds = np.array([p["id"].partition(":")[2] for p in blocks["palette"]], dtype=object)
                    if "data" in blocks:
                        bits = np.uint64(max(4, math.ceil(math.log2(len(kinds)))))
                        shifts = np.arange(64 // int(bits), dtype=np.uint64) * bits
                        index = ((blocks["data"][:, None] >> shifts) & ((np.uint64(1) << bits) - np.uint64(1))).reshape(-1)[:4096].astype(int)
                    else:
                        index = np.zeros(4096, int)
                    cube = index.reshape(16, 16, 16).transpose(2, 0, 1)
                    good = np.isin(cube, [i for i, n in enumerate(kinds) if n in GROUND])
                    any_ = good.any(1)
                    first = 15 - np.argmax(good[:, ::-1], axis=1)
                    top = np.take_along_axis(cube, first[:, None], 1)[:, 0]
                    high[at] = np.where(any_, section["y"] * 16 + first, high[at])
                    names[at] = np.where(any_, kinds[top], names[at])
    return high, names


def flatten(h, spot, pad):
    """Level ground for a building, and a slope around it."""
    x0, z0, x1, z1 = spot
    y = int(np.median(h[x0:x1 + 1, z0:z1 + 1]))
    x, z = np.indices(h.shape)
    d = np.maximum.reduce([x0 - pad - x, x - x1 - pad, z0 - pad - z, z - z1 - pad, np.zeros_like(x)])
    h[:] = np.clip(h, y - d * .8, y + d * .8)
    return y


def windows(x0, z0, x1, z1, y, tall=2, step=4, wide=2, lit=.05):
    """A band of windows around a building; a few are lit."""
    w = parts.w
    for x in range(x0 + 2, x1 - wide, step):
        for z, inner in ((z0, z0 + 1), (z1, z1 - 1)):
            w.fill(x, y, z, x + wide - 1, y + tall - 1, z, WINDOW)
            if parts.chance(lit):
                w.set(x, y, inner, state("hanging_lamp", facing="north"))
    for z in range(z0 + 2, z1 - wide, step):
        for x, inner in ((x0, x0 + 1), (x1, x1 - 1)):
            w.fill(x, y, z, x, y + tall - 1, z + wide - 1, WINDOW)
            if parts.chance(lit):
                w.set(inner, y, z, state("hanging_lamp", facing="north"))


def box(x0, z0, x1, z1, y, tall, wall):
    w = parts.w
    w.fill(x0, y - 1, z0, x1, y - 1, z1, "stained_concrete")
    w.clear(x0 - 1, y, z0 - 1, x1 + 1, y + tall + 8, z1 + 1)
    w.walls(x0, y, z0, x1, y + tall, z1, wall)


def flats(x0, z0, x1, z1, y):
    """A slab of flats: a window for every room, floor lines, balconies on one side and huts on the roof."""
    w, r = parts.w, parts.r
    floors = int(r.integers(6, 11))
    tall = floors * 4
    box(x0, z0, x1, z1, y, tall, parts.pick([CONCRETE, WHITE, OCHRE]))
    for k in range(floors):
        windows(x0, z0, x1, z1, y + k * 4 + 1)
        w.fill(x0, y + k * 4 + 3, z0, x1, y + k * 4 + 3, z1, "stained_concrete")
        if k and x1 - x0 > z1 - z0:
            for x in range(x0 + 4, x1 - 4, 8):
                w.fill(x, y + k * 4 - 1, z1 + 1, x + 3, y + k * 4 - 1, z1 + 1, "stained_concrete")
                w.fill(x, y + k * 4, z1 + 1, x + 3, y + k * 4, z1 + 1, "corrugated_metal")
    w.fill(x0, y + tall, z0, x1, y + tall, z1, "roof_felt")
    w.walls(x0, y + tall + 1, z0, x1, y + tall + 1, z1, "stained_concrete")
    mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
    w.fill(mx - 2, y + tall + 1, mz - 1, mx + 2, y + tall + 3, mz + 1, "factory_brick")
    w.fill(mx + 4, y + tall + 1, mz, mx + 4, y + tall + 7, mz, "lamp_post[facing=north]")


def works(x0, z0, x1, z1, y):
    """A factory hall with a saw-tooth roof or a flat one."""
    w, r = parts.w, parts.r
    tall = int(r.integers(8, 14))
    wall = parts.pick([BRICK, SHEET, BLUE, PAINT, CONCRETE])
    box(x0, z0, x1, z1, y, tall, wall)
    windows(x0, z0, x1, z1, y + tall - 5, 3, 6, 4, .03)
    w.fill(x0, y + tall, z0, x1, y + tall, z1, "roof_felt")
    if parts.chance(.6):
        for x in range(x0, x1 - 5, 6):
            for k in range(6):
                w.fill(x + k, y + tall + 1, z0, x + k, y + tall + max(1, 4 - k * 3 // 4), z1, SHEET if k else WINDOW)
    gate = (x0 + x1) // 2
    for z in (z0, z1):
        w.fill(gate - 2, y, z, gate + 2, y + 4, z, "rusted_corrugated_metal")


def home(x0, z0, x1, z1, y):
    parts.ground(y)
    parts.house(x0, z0, x1, z1, int(parts.r.integers(1, 4)), parts.pick([OCHRE, ROSE, WHITE, BRICK]), parts.pick(["south", "north"]))


def chimney(x, z, y):
    w = parts.w
    tall = int(parts.r.integers(36, 54))
    for k in range(tall):
        n = 3 if k < tall // 3 else 2
        band = k > tall - 12 and (k // 3) % 2
        for a in range(-n, n + 1):
            for b in range(-n, n + 1):
                if n - .9 < (a * a + b * b) ** .5 <= n + .4:
                    w.set(x + a, y + k, z + b, "whitewashed_brick" if band else "factory_brick" if parts.chance(.85) else "cracked_factory_brick")
    w.set(x, y + tall, z - 3, state("emergency_light", facing="north"))


def water_tower(x, z, y):
    w = parts.w
    for a in (-3, 3):
        for b in (-3, 3):
            w.fill(x + a, y, z + b, x + a, y + 18, z + b, state("steel_beam", axis="y"))
    for h in (6, 12):
        w.walls(x - 3, y + h, z - 3, x + 3, y + h, z + 3, "steel_plate")
    for a in range(-5, 6):
        for b in range(-5, 6):
            d = (a * a + b * b) ** .5
            if d <= 5.3:
                w.fill(x + a, y + 18, z + b, x + a, y + 26 + int((5.3 - d) / 1.7), z + b, [("steel_plate", 0), ("rusted_plate", .4)])


def pylons(line, along_x, h, wet):
    """Steel masts over the hills with wires between them."""
    w = parts.w
    long, tops = w.w if along_x else w.l, []
    way = "east" if along_x else "north"
    for k in range(20, long - 10, 52):
        x, z = (k, line) if along_x else (line, k)
        if wet[x, z] or not outside(x, z, 6):
            tops.append(None)
            continue
        y = int(h[x, z]) + 1
        for t in range(30):
            n = 3 - t * 3 // 24 if t < 24 else 0
            for a, b in {(-n, -n), (-n, n), (n, -n), (n, n)}:
                w.set(x + a, y + t, z + b, state("steel_beam", axis="y"))
            if n and t % 6 == 5:
                w.walls(x - n, y + t, z - n, x + n, y + t, z + n, "steel_plate_slab[type=bottom,waterlogged=false]")
        for t, reach in ((20, 6), (26, 4)):
            for q in range(-reach, reach + 1):
                w.set(x + (0 if along_x else q), y + t, z + (q if along_x else 0), "steel_plate")
        tops.append((x, y, z))
    for a, b in zip(tops, tops[1:]):
        if a is None or b is None:
            continue
        n = (b[0] - a[0]) if along_x else (b[2] - a[2])
        for t, reach in ((20, 6), (26, 4)):
            for q in (-reach, reach):
                for k in range(1, n):
                    f = k / n
                    y = a[1] * (1 - f) + b[1] * f + t - .4 - 22 * f * (1 - f)
                    x, z = (a[0] + k, a[2] + q) if along_x else (a[0] + q, a[2] + k)
                    if outside(x, z, 1):
                        w.set(x, int(y // 1), z, state("power_line" if y % 1 >= .5 else "low_power_line", facing=way), over=False)


def ship(x, z, y, long):
    """A freighter at anchor: hull, hatches with boxes on them, a bridge at the stern."""
    w = parts.w
    for n in range(long):
        half = min(6, 1 + n * 2 // 3) if n < 10 else 6
        for h in range(-3, 7):
            q = max(0, half - (2 if h < -1 else 0))
            w.fill(x + n, y + h, z - q, x + n, y + h, z + q, "rusted_plate" if h < 1 else [("hull_plate", 0), ("rusted_plate", .2)])
    for k in range(14, long - 18, 13):
        for q in (-5, 0):
            for up in range(int(parts.r.integers(0, 3))):
                color = parts.pick(["red", "blue", "green", "gray"])
                w.fill(x + k, y + 7 + up * 4, z + q, x + k + 11, y + 10 + up * 4, z + q + 4, f"{color}_conex")
    s = x + long - 12
    w.fill(s, y + 7, z - 5, s + 8, y + 18, z + 5, "whitewashed_brick")
    for h in (9, 13, 17):
        w.fill(s, y + h, z - 4, s, y + h, z + 4, "industrial_window")
    w.fill(s + 4, y + 19, z - 1, s + 6, y + 24, z + 1, "blue_corrugated_metal")
    w.set(s + 5, y + 25, z, state("flood_light", facing="west"))


def outside(x, z, far=0):
    w = parts.w
    return not (M - far <= x < w.w - M + far and M - far <= z < w.l - M + far)


def build(name):
    scene = SCENES[name]
    high, names = surface(DATA / f"raid_map/{name}.zip")
    W, L = high.shape
    w = World(W + 2 * M, L + 2 * M, LOW, HIGH, sum(map(ord, name)), tile=96)
    parts.use(w)
    r = w.r
    x, z = np.indices((w.w, w.l))
    cx, cz = np.clip(x - M, 0, W - 1), np.clip(z - M, 0, L - 1)
    d = np.hypot(x - M - cx, z - M - cz)
    # what goes on out of the map wanders a little on its way
    bend = (w.noise(60) - .5) * 2 * np.minimum(d, 90) * .35
    sx, sz = np.clip(cx + (bend * ((z < M) | (z >= M + L))).astype(int), 0, W - 1), np.clip(cz + (bend * ((x < M) | (x >= M + W))).astype(int), 0, L - 1)
    kind = names[sx, sz]
    wet = kind == "water"
    level = int(np.median(high[names == "water"][high[names == "water"] > 0])) if (names == "water").any() else 0
    # an island or a far shore where there is a sea
    wet &= ~((d > 70) & (w.noise(80) > .74) & (ndimage.distance_transform_edt(wet) > 24))
    wet = ndimage.binary_opening(wet, iterations=1) & (d > 0)
    base = high[cx, cz].astype(float)
    land = np.where(base > 0, base, np.median(high[high > 0]))
    soft = land
    for far, sigma in ((6, 4), (24, 10), (60, 24)):
        t = np.clip(d / far, 0, 1)
        soft = soft * (1 - t) + ndimage.gaussian_filter(land, sigma) * t
    t = np.clip((d - 4) / 80, 0, 1)
    h = soft + t * ((w.noise(90) * .65 + w.noise(34) * .35 - .35) * scene["hills"] * 1.5 + scene["rise"]) + np.clip(d / 12, 0, 1) * (w.noise(9) - .5) * 1.6
    h = np.clip(h, LOW + 6, HIGH - 62)
    if wet.any():
        shore = ndimage.distance_transform_edt(~wet)
        h = np.where(wet, h, np.clip(h, level + .2 + np.minimum(shore, 6) * .2, level + 1 + shore * 1.1))
    road = np.isin(kind, list(ROAD)) & ~wet & (d > 0)
    # sites, largest first, on ground that is not water and not road
    line = np.abs((z if w.w >= w.l else x) - (M - 62)) < 9
    kept = ndimage.binary_dilation(wet | road, iterations=3) | line
    taken = kept | (d < 12) | (d > 150)
    taken[:20] = taken[-20:] = taken[:, :20] = taken[:, -20:] = True
    sites = []
    for thing, (a0, a1), (b0, b1) in (("flats", (26, 46), (11, 14)), ("halls", (28, 52), (18, 30)), ("houses", (10, 15), (9, 12)), ("chimneys", (8, 9), (8, 9)), ("towers", (11, 12), (11, 12))):
        for _ in range(scene[thing]):
            for _ in range(80):
                a, b = int(r.integers(a0, a1)), int(r.integers(b0, b1))
                if thing != "houses" and r.random() < .5:
                    a, b = b, a
                x0, z0 = int(r.integers(20, w.w - a - 20)), int(r.integers(20, w.l - b - 20))
                spot = np.s_[x0 - 3:x0 + a + 4, z0 - 3:z0 + b + 4]
                if not taken[spot].any() and np.ptp(h[spot]) < 12:
                    taken[spot] = kept[spot] = True
                    sites.append((thing, (x0, z0, x0 + a, z0 + b)))
                    break
    keep = h.copy()
    levels = [flatten(h, spot, 2) for _, spot in sites]
    near = np.clip(d / 6, 0, 1)
    h = keep * (1 - near) + h * near
    h = np.where(wet, level - 4, np.floor(h)).astype(int)
    # columns of ground
    steep = np.maximum.reduce([np.abs(h - np.roll(h, s, a)) for s in (1, -1) for a in (0, 1)])
    patch = w.noise(14)
    skin = np.full(h.shape, w.id("dead_turf"))
    skin[patch > .66] = w.id("packed_dirt")
    skin[(steep > 1) & ~wet] = w.id("cliff_rock")
    skin[(steep > 1) & (patch > .6) & ~wet] = w.id("mossy_cliff_rock")
    if wet.any():
        skin[~wet & (h <= level + 1)] = w.id("shingle")
        skin[wet] = w.id("mud")
    skin[road] = np.where(patch > .55, w.id("cracked_asphalt"), w.id("asphalt"))[road]
    y = w.heights()
    top = h[:, None, :]
    w.a[np.broadcast_to(y < top, w.a.shape)] = w.id("cliff_rock")
    np.put_along_axis(w.a, top - LOW, skin[:, None, :].astype(w.a.dtype), 1)
    if wet.any():
        w.flood(wet, level)
    # half steps on the slopes
    climbs = np.zeros(h.shape, bool)
    for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        climbs |= np.roll(h, s, a) == h + 1
    for ground_, slab in {**parts.PAVED_SLAB, **parts.EARTH_SLAB}.items():
        if ground_ in w.ids:
            sx_, sz_ = np.nonzero(climbs & ~wet & (skin == w.ids[ground_]))
            w.a[sx_, h[sx_, sz_] + 1 - LOW, sz_] = w.id(slab + parts.LOWER)
    for (thing, spot), at in zip(sites, levels):
        x0, z0, x1, z1 = spot
        middle = (x0 + x1) // 2, (z0 + z1) // 2
        at += 1
        {"flats": lambda: flats(*spot, at), "halls": lambda: works(*spot, at), "houses": lambda: home(*spot, at), "chimneys": lambda: chimney(*middle, at), "towers": lambda: water_tower(*middle, at)}[thing]()
    placed = 0
    for _ in range(scene["ships"] * 60):
        if placed == scene["ships"]:
            break
        long = int(r.integers(46, 78))
        x0, z0 = int(r.integers(18, w.w - long - 18)), int(r.integers(26, w.l - 26))
        spot = np.s_[x0 - 4:x0 + long + 4, z0 - 9:z0 + 10]
        if wet[spot].all() and d[spot].min() > 24 and not taken_by_ship(x0, z0, long):
            ship(x0, z0, level, long)
            SHIPS.append((x0, z0, long))
            placed += 1
    if w.w >= w.l:
        pylons(M - 62, True, h, wet)
    else:
        pylons(M - 62, False, h, wet)
    parts.ground(64)
    dense = ~kept & (d > 1) & (w.noise(46) > .36)
    parts.woods(dense, scene["trees"], .55 if name in ("dam", "quarry", "harbor") else .25, 3)
    parts.flora((d > 0) & (d < 70) & ~wet & ~road, 7000)
    # only what can be seen needs its windows and wires joined
    inner = np.s_[M:M + W, :, M:M + L]
    w.a[inner] = 0
    w.connect()
    folder = DATA / "raid_scenery"
    folder.mkdir(exist_ok=True)
    w.save(folder / f"{name}.zip", hole=RIM)
    if "--picture" in sys.argv:
        parts.picture(ROOT / f"build/{name}_outside.png", ((HIGH, LOW),))
    print(f"{name}: scenery {w.w} x {w.l}, {len(sites)} buildings, {placed} ships, ground {h.min()} to {h.max()}, {(folder / f'{name}.zip').stat().st_size} bytes")


SHIPS = []


def taken_by_ship(x, z, long):
    return any(abs(z - b) < 22 and x < a + n + 10 and a < x + long + 10 for a, b, n in SHIPS)


if __name__ == "__main__":
    for map_ in [a for a in sys.argv[1:] if not a.startswith("-")] or SCENES:
        build(map_)
