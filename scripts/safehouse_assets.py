"""python scripts/safehouse_assets.py : the Safehouse's station models, items, station data and floor layout.

The design and the boxes are those of Hideout-Assets (HIDEOUT_ASSETS names another place for it); nothing is painted twice. Writes the generated part of
version-26.3/src/main/resources: assets/ot/{textures,models,blockstates,items} for the stations and items, data/ot/safehouse_* and ot_safehouse/blocks.json and floor.json."""
import io
import json
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
HIDEOUT = Path(os.environ.get("HIDEOUT_ASSETS", "H:/Minecraft Projects/Hideout-Assets"))
sys.path.insert(0, str(HIDEOUT / "scripts"))

import art  # noqa: E402
import floors  # noqa: E402
import items as old_items  # noqa: E402
import item_models  # noqa: E402
import safehouse  # noqa: E402
import station_models  # noqa: E402
from models_d import EXTRA  # noqa: E402
from realistic import seen  # noqa: E402

# parts whose names a map block already has
RENAME = {"cable_reel": "found_cable_reel", "valve": "found_valve"}


def own(name):
    return RENAME.get(name, name)

RES = ROOT / "version-26.3/src/main/resources"
ASSETS, DATA, OWN = RES / "assets/ot", RES / "data/ot", RES / "ot_safehouse"
FACES = list(art.FACES)
# floor cells of the room states' blocks, stations and their blocks are all counted from the plan's x and z
IDS = safehouse.PLACE  # the design's name -> ours
STATION_OF = {v: k for k, v in IDS.items()}
FACING = {"south": 0, "west": 90, "north": 180, "east": 270}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, np.ndarray):
        out = io.BytesIO()
        Image.fromarray(value).save(out, "PNG", optimize=True)
        path.write_bytes(out.getvalue())
    else:
        path.write_text(json.dumps(value, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def n3(values):
    return [round(float(v), 3) for v in values]


# ---- atlases ----

def pack(sizes, width):
    """Shelves in a sheet of a fixed width, as high as it gets, in steps of 16 so that the game keeps its mipmaps."""
    spots, x, y, row = {}, 0, 0, 0
    for key in sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0], str(k))):
        w, h = sizes[key]
        if x + w > width:
            x, y, row = 0, y + row, 0
        spots[key] = (x, y)
        x += w
        row = max(row, h)
    return spots, (y + row + 15) // 16 * 16


def sheet_of(faces):
    """faces: (material, w, h) of everything that is shown. Returns the picture and where each lies."""
    sizes = {k: (k[1], k[2]) for k in faces}
    area = sum(w * h for w, h in sizes.values())
    width = max(64, 1 << math.ceil(math.log2(max(math.sqrt(area), max(w for w, _ in sizes.values())))))
    spots, height = pack(sizes, width)
    sheet = np.zeros((height, width, 4), np.uint8)
    for (m, w, h), (x, y) in spots.items():
        sheet[y:y + h, x:x + w, :3] = art.paint(m, w, h)
        sheet[y:y + h, x:x + w, 3] = 255
    return sheet, spots


def elements(boxes, shown, spots, size, shift):
    """shown: box index -> its faces. size: (width, height) of the sheet."""
    grown = art.grown(boxes)
    out = []
    for i, faces in sorted(shown.items()):
        x = grown[i]
        e = {"from": n3(np.add(x["a"], shift)), "to": n3(np.add(x["b"], shift))}
        # the hair that keeps faces apart may reach over the edge
        assert min(e["from"]) >= -16.1 and max(e["to"]) <= 32.1, ("outside what a model file can hold", e)
        e = {"from": [max(v, -16) for v in e["from"]], "to": [min(v, 32) for v in e["to"]]}
        if x["rot"]:
            e["rotation"] = {"origin": n3(np.add(x["rot"][2], shift)), "axis": x["rot"][0], "angle": x["rot"][1]}
        if x["m"].split("@")[0] in art.GLOW:
            e["light_emission"] = 15
        e["faces"] = {}
        for f in faces:
            w, h = art.size(boxes[i], f)
            u, v = spots[boxes[i]["m"], w, h]
            e["faces"][f] = {"uv": [round(u * 16 / size[0], 5), round(v * 16 / size[1], 5), round((u + w) * 16 / size[0], 5), round((v + h) * 16 / size[1], 5)], "texture": "#all"}
        out.append(e)
    return out


# ---- stations ----

def station_models_all():
    out = {f"{IDS[s]}_{k}": m for (s, k), m in station_models.MODELS.items()}
    out["range_bench"] = EXTRA["range_bench"]()
    return out


def extent(boxes):
    p = art.corners(boxes)
    return p.min(0), p.max(0)


def footprint(boxes):
    """Blocks wide, deep and high. A model may stick out a little over half a sixteenth at its sides and up to 7 to the front, where one still walks past."""
    lo, hi = extent(boxes)
    return max(1, math.ceil((hi[0] - lo[0] - .5) / 16)), max(1, math.ceil((hi[2] - lo[2] - 7) / 16)), max(1, math.ceil((hi[1] - .5) / 16))


def export_station(name, boxes):
    """A model that stands with its back to the north of its footprint and looks south, drawn by one of its blocks: the anchor."""
    lo, hi = extent(boxes)
    wide, deep, high = footprint(boxes)
    anchor = ((wide - 1) // 2, 0, 1 if hi[1] > 32 else 0)
    # within the footprint: centered from side to side, its back at the wall
    place = np.array((wide * 8 - (lo[0] + hi[0]) / 2, 0, -lo[2] + .1))
    shift = place - np.array((anchor[0] * 16, anchor[2] * 16, anchor[1] * 16))
    shown = {}
    for i, f in seen(boxes):
        shown.setdefault(i, []).append(f)
    sheet, spots = sheet_of({(boxes[i]["m"], *art.size(boxes[i], f)) for i, faces in shown.items() for f in faces})
    size = (sheet.shape[1], sheet.shape[0])
    write(ASSETS / f"textures/block/safehouse/{name}.png", sheet)
    write(ASSETS / f"models/block/safehouse/{name}.json", {"ambientocclusion": False, "textures": {"all": f"ot:block/safehouse/{name}", "particle": f"ot:block/safehouse/{name}"},
                                                           "elements": elements(boxes, shown, spots, size, shift)})

    # what stands in each block of the footprint: one box around it
    cells = {}
    ends = [(art.corners([x]).min(0) + place, art.corners([x]).max(0) + place) for x in boxes]
    for dx in range(wide):
        for dz in range(deep):
            for dy in range(high):
                low, top = np.array((dx, dy, dz)) * 16.0, np.array((dx + 1, dy + 1, dz + 1)) * 16.0
                inside = [(np.maximum(a, low), np.minimum(b, top)) for a, b in ends]
                inside = [(a, b) for a, b in inside if (b - a > .05).all()]
                if inside:
                    a = np.floor(np.min([a for a, _ in inside], 0) - low)
                    b = np.ceil(np.max([b for _, b in inside], 0) - low)
                    cells[dx, dy, dz] = [int(v) for v in (*a, *b)]
    cells.setdefault((anchor[0], anchor[2], anchor[1]), None)
    order = sorted(cells, key=lambda c: (c != (anchor[0], anchor[2], anchor[1]), c[1], c[2], c[0]))  # the anchor is part 0
    block = f"safehouse_{name}"
    write(ASSETS / f"blockstates/{block}.json", {"variants": {f"facing={facing},part={part}": {"model": f"ot:block/safehouse/{name}" if part == 0 else "ot:block/safehouse/nothing", **({"y": y} if y else {})}
                                                             for facing, y in FACING.items() for part in range(16)}})
    # parts: right, up, out from the wall, as seen with the back to the wall
    return {"name": block, "wide": wide, "deep": deep, "high": high, "anchor": [anchor[0], anchor[2]], "parts": [{"at": [c[0] - anchor[0], c[1] - anchor[2], c[2] - anchor[1]], "shape": cells[c]} for c in order]}


# ---- items ----

def vegetables():
    """What the Grow Room gives: a potato, two carrots and an onion."""
    b, rod = art.box, item_models.rod
    e = []
    e += rod("x", 2, -5.6, -.6, "r_brass", 2, -1.6) + rod("x", 1.3, -6.4, .2, "r_brass", 2, -1.6)
    for z in (1.2, 3.4):
        e += rod("x", 1, -3, 1.5, "r_orange", 1, z) + rod("x", .7, 1.5, 3.6, "r_orange", 1, z) + rod("x", .4, 3.6, 5, "r_orange", 1, z) + [b(-4.6, -3, 1, 1.5, z - .5, z + .5, "leaf"), b(-5.6, -4.4, 1.2, 1.7, z - .9, z - .2, "leaf2")]
    return e + rod("y", 1.8, 0, 2.6, "linen", 2.8, -2.2) + rod("y", 1.1, 2.6, 3.4, "linen", 2.8, -2.2) + rod("y", .3, 3.4, 4.4, "straw@3", 2.8, -2.2)


def export_items():
    """Every part and rare find, and the vegetables."""
    models = {name: (item_models.MODELS[name], item_models.TURNS.get(name, item_models.UPRIGHT)) if name in item_models.MODELS
              else (old_items.MODELS[name], old_items.TURNS.get(name, old_items.UPRIGHT)) for name in safehouse.ITEMS}
    models["vegetables"] = (vegetables(), item_models.UPRIGHT)
    grown = {n: art.grown(e) for n, (e, _) in models.items()}
    sheet, spots = sheet_of({(x["m"], *art.size(x, f)) for n, (e, _) in models.items() for x in e for f in FACES})
    size = (sheet.shape[1], sheet.shape[0])
    write(ASSETS / "textures/item/safehouse/parts.png", sheet)
    for name, (boxes, turn) in models.items():
        lo, hi = extent(grown[name])
        mid = (lo + hi) / 2
        shift = np.round(8 - mid, 2)
        tall = (hi - lo).max()
        hand = min(.5, 6.2 / tall)

        def at(rot, scale, move=(0, 0, 0)):
            return {"rotation": list(rot), "translation": n3(-(art.rotation(*rot) @ ((mid + shift - 8) * scale)) + np.array(move)), "scale": [round(scale, 3)] * 3}

        turned = (art.corners(grown[name]) + shift - 8) @ art.rotation(*turn).T
        a, b = turned.min(0), turned.max(0)
        k = min(4., 15 / (b - a)[:2].max())
        display = {"gui": {"rotation": list(turn), "translation": n3([*(-(a + b)[:2] / 2 * k), 0]), "scale": [round(k, 3)] * 3},
                   "ground": at((0, 0, 0), hand * .85, (0, 2.5, 0)), "fixed": at((0, 180, 0), min(1.1, 13 / tall)),
                   "thirdperson_righthand": at((0, 0, 0), hand, (0, 2.5, 0)), "firstperson_righthand": at((0, 45, 0), hand, (0, 2, 0)), "head": at((0, 180, 0), min(1, 13 / tall), (0, 13, 0))}
        write(ASSETS / f"models/item/safehouse/{own(name)}.json", {"textures": {"all": "ot:item/safehouse/parts", "particle": "ot:item/safehouse/parts"}, "gui_light": "side", "display": display,
                                                             "elements": elements(boxes, {i: FACES for i in range(len(boxes))}, spots, size, shift)})
        write(ASSETS / f"items/{own(name)}.json", {"model": {"type": "minecraft:model", "model": f"ot:item/safehouse/{own(name)}"}})


# ---- the floor ----

SIDES = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
INTO = {"north": "south", "south": "north", "west": "east", "east": "west"}  # a wall on this side: whatever stands there looks this way


def right_of(facing):
    """Which way the model's +x points when it looks this way."""
    return {"south": (1, 0), "west": (0, 1), "north": (-1, 0), "east": (0, -1)}[facing]


def footprints(at, room, wide, deep, shut, loose=False):
    """Every way to stand a thing wide x deep with its back to a wall of the room (loose: to anything): (cells, origin, facing). origin is the cell at the model's left, at the wall."""
    own = sorted(q for q, r in at.items() if r == room)
    for side, (i, j) in SIDES.items():
        facing = INTO[side]
        rx, rz = right_of(facing)
        fx, fz = SIDES[facing]
        for x, z in own:
            back = [(x + rx * k, z + rz * k) for k in range(wide)]
            if any((bx + i, bz + j) in shut or not loose and (bx + i, bz + j) in at for bx, bz in back):
                continue
            cells = [(bx + fx * d, bz + fz * d) for bx, bz in back for d in range(deep)]
            if all(at.get(c) == room for c in cells):
                yield cells, (x, z), facing


def walkable(at, taken, doors):
    """Whether every free cell can still be walked to, all rooms together."""
    free = set(at) - taken
    for _, _, x, z in doors:
        free.add((x, z))
    start = next(iter(free))
    seen_, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for i, j in SIDES.values():
            q = x + i, z + j
            if q in free and q not in seen_:
                seen_.add(q)
                todo.append(q)
    return seen_ == free


def furnish(at, things, doors):
    """things: (name, room, wide, deep). A place for each, so that all can stand there at once, be used and be walked past."""
    shut = {(x, z) for _, _, x, z in doors}
    ramp = {(x + i, z + j) for x, z in shut for i, j in SIDES.values()}  # nothing stands in front of a door
    order = sorted(things, key=lambda t: (-t[2] * t[3], t[1], t[0]))
    # what has a wall free takes it; only the things of the first flat that need no wall may stand in the room
    options = [list(footprints(at, room, wide, deep, shut)) for _, room, wide, deep in order]
    for o, (name, room, _, _) in zip(options, order):
        random.Random(f"{name} {room}").shuffle(o)
        if room == "living" and name in ("storage", "bed", "sick"):
            o += [p for p in footprints(at, room, 2, 1, shut, True) if p not in o]
    out, tries = {}, [0]

    def place(n, taken):
        if n == len(order):
            return walkable(at, taken, doors)
        tries[0] += 1
        if tries[0] > 2_000_000:
            raise SystemExit(f"gave up furnishing {order[n][:2]}")
        for cells, origin, facing in options[n]:
            cells_set = set(cells)
            if taken & cells_set or ramp & cells_set:
                continue
            now = taken | cells_set
            fx, fz = SIDES[facing]
            out[order[n][0], order[n][1]] = {"x": origin[0], "z": origin[1], "facing": facing, "front": [(x + fx, z + fz) for x, z in cells if (x + fx, z + fz) not in cells_set]}
            # every thing keeps a free block before it
            if all(any(c in at and c not in now for c in p["front"]) for p in out.values()) and walkable(at, now, doors) and place(n + 1, now):
                return True
            del out[order[n][0], order[n][1]]
        return False

    if not place(0, set()):
        raise SystemExit(f"no way to furnish {things}")
    for p in out.values():
        del p["front"]
    return out


def floor_file(stations):
    rooms, doors, opened = safehouse.ROOMS, safehouse.DOORS, safehouse.OPEN
    at, _ = floors.cells(rooms)
    corridor = floors.straight(rooms)  # (blocks, x0, x1, z0, z1)
    sizes = {}
    for s, x in safehouse.S.items():
        for k, t in enumerate(x["tiers"], 1):
            if IDS[s] == "range":
                continue
            m = stations[f"{IDS[s]}_{k}"]
            key = IDS[s], t["room"]
            w, d = sizes.get(key, (0, 0))
            sizes[key] = max(w, m["wide"]), max(d, m["deep"])
    things = [(n, r, w, d) for (n, r), (w, d) in sizes.items()] + [("terminal", "living", 1, 1), ("telephone", "living", 1, 1), ("workbench", "kitchen", 2, 1)]
    # the Range: its target at the far end of the long stretch, its bench at the near one
    n, x0, x1, z0, z1 = corridor
    assert x1 > x0 + 1, "the Range is expected to run east"
    target = stations["range_1"]
    range_places = {"range": {"x": x1, "z": z0, "facing": "west"}, "range_bench": {"x": x0, "z": z1, "facing": "east"}}
    assert target["wide"] <= 2
    blocked = {(x, z) for x in (x1, x1 - 1, x0) for z in (z0, z1)}
    free_at = {q: ("_" if q in blocked and r == "corridor" else r) for q, r in at.items()}
    groups = [set(q) for q in opened] + [{r} for r in rooms if not any(r in q for q in opened)]  # rooms open to each other are filled together
    placed = {}
    for group in groups:
        here = [t for t in things if t[1] in group]
        if here:
            placed |= furnish(free_at, here, doors)
    windows = []
    for x, z, along_x in floors.windows(rooms, doors):
        room = next(at[x + i, z + j] for i, j in SIDES.values() if (x + i, z + j) in at)
        windows.append({"x": x, "z": z, "room": room})
    shaded = {"rooms": {r: [list(p) for p in parts] for r, parts in rooms.items()},
              "doors": [{"a": a, "b": b, "x": x, "z": z} for a, b, x, z in doors],
              "windows": windows,
              "stations": [{"station": n, "room": r, **p} for (n, r), p in sorted(placed.items())] + [{"station": n, "room": "corridor", **p} for n, p in range_places.items()]}
    taken = {(e["x"], e["z"]) for e in shaded["stations"] if e["room"] == "living"}
    for e in shaded["stations"]:
        if e["room"] == "living" and e["station"] not in ("terminal", "telephone"):
            r = right_of(e["facing"])
            taken.add((e["x"] + r[0], e["z"] + r[1]))
    living = sorted((q for q, r in at.items() if r == "living" and q not in taken), key=lambda q: (abs(q[0] - 2) + abs(q[1] - 2), q))
    shaded["start"] = list(living[0])
    write(OWN / "floor.json", shaded)


# ---- the numbers ----

def key(item):
    if item == "water":
        return "water"
    if item.startswith("medical:"):
        return "oi:" + item.split(":")[1]
    return item if ":" in item else "ot:" + own(item)


def amounts(d):
    return {key(i): n for i, n in d.items()}


def needs(d):
    return {IDS[s]: k for s, k in d.items()}


# what training gives, by station and tier: gym experience for legs and arms a day, range experience a hit and at most a day
TRAINING = {"gym": [{"xp": 30}, {"xp": 50}, {"xp": 75}], "range": [{"xp_per_hit": 3, "daily": 30}, {"xp_per_hit": 3, "daily": 50}, {"xp_per_hit": 3, "daily": 75}]}


def data_files():
    for s, x in safehouse.S.items():
        tiers = [{"name": t["name"], "room": t["room"], "minutes": t["minutes"], "power": t["power"], "cost": amounts(t["cost"]), "needs": needs(t["needs"]), "effect": t.get("effect", {}) | (TRAINING[IDS[s]][k] if IDS[s] in TRAINING else {})} for k, t in enumerate(x["tiers"])]
        jobs = [{"id": f"{IDS[s]}/{out.split(':')[-1]}" + ("" if sum(1 for r in safehouse.JOBS[s] if r[1] == out) == 1 else f"_{k}"), "tier": k, "makes": key(out), "count": n, "minutes": m,
                 "parts": amounts(safehouse.cost(parts))} for k, out, n, m, parts in safehouse.JOBS.get(s, [])]
        write(DATA / f"safehouse_station/{IDS[s]}.json", {"tiers": tiers, "jobs": jobs})
    for i, p in enumerate(safehouse.PARTS, 1):
        write(DATA / f"safehouse_flat/flat_{i}.json", {"order": i, "tiers": p["levels"], "minutes": p["minutes"], "cost": amounts(p["cost"]), "rooms": p["rooms"]})
    write(DATA / "safehouse_parts.json", {f"ot:{own(n)}": {"weight": x["weight"], "stack": x["stack"], "rarity": x["rarity"], "group": x["group"], "found": x["found"]} for n, x in safehouse.ITEMS.items()})


def cube(name, picture):
    write(ASSETS / f"textures/block/{name}.png", picture)
    write(ASSETS / f"models/block/{name}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"ot:block/{name}"}})
    write(ASSETS / f"blockstates/{name}.json", {"variants": {"": {"model": f"ot:block/{name}"}}})


def rooms():
    """The wallpapers, whole and peeling, the covered windows and the boarded door."""
    def flat(color, seed, grain=5):
        rng = np.random.default_rng(seed)
        a = np.full((64, 64, 4), 255, np.uint8)
        a[..., :3] = np.clip(np.array(color) + rng.integers(-grain, grain + 1, (64, 64, 1)), 0, 255)
        return a

    for i, (name, color, stripe) in enumerate((("green", (104, 122, 92), (84, 102, 76)), ("blue", (92, 108, 130), (112, 128, 148)), ("ochre", (158, 124, 66), (138, 106, 54)), ("pink", (172, 128, 128), (188, 148, 146)))):
        paper = flat(color, i)
        for x in range(0, 64, 16):
            paper[:, x:x + 6, :3] = flat(stripe, i + 10)[:, x:x + 6, :3]
            paper[:, x + 10:x + 11, :3] = flat(stripe, i + 11)[:, x + 10:x + 11, :3]
        cube(f"sh_wallpaper_{name}", paper)
        torn = paper.copy()
        rng = np.random.default_rng(40 + i)
        plaster = flat((150, 144, 132), 50 + i, 9)
        for _ in range(5):
            x, y = int(rng.integers(0, 52)), int(rng.integers(0, 40))
            for row in range(int(rng.integers(8, 24))):
                a, w = max(0, x + int(rng.integers(-2, 3))), int(rng.integers(3, 13)) - row // 4
                if w > 0 and y + row < 64:
                    torn[y + row, a:a + w, :3] = plaster[y + row, a:a + w, :3]
        torn[..., :3] = (torn[..., :3] * .82).astype(np.uint8)
        cube(f"sh_wallpaper_{name}_peeling", torn)

    def planks(seed, gap, light):
        a = flat((20, 18, 16) if not light else (188, 196, 204), seed)
        for k, y in enumerate(range(2, 62, 13)):
            board = art.paint("pine@2" if (k + seed) % 2 else "walnut", 64, 13 - gap)
            h = min(13 - gap, 64 - y)
            a[y:y + h, :, :3] = board[:h]
            for x in (5, 57):
                a[y + 3:y + 5, x:x + 2, :3] = (60, 56, 52)
        return a

    cube("sh_window_boards", planks(1, 4, True))
    cube("sh_window_tight", planks(2, 1, False))
    cube("sh_boarded_door", planks(3, 1, False))
    cloth = flat((86, 92, 58), 7)
    for x in range(64):
        cloth[:, x, :3] = (cloth[:, x, :3] * (1.14, 1, .86, .68)[(x // 3) % 4]).clip(0, 255).astype(np.uint8)
    cloth[:6, :, :3] = (54, 38, 24)
    cube("sh_window_curtain", cloth)


def world():
    """The dimension the floors stand in, and the parts that lie in raids."""
    write(DATA / "dimension/safehouse.json", {"type": "ot:safehouse", "generator": {"type": "minecraft:flat", "settings": {"biome": "minecraft:the_void", "layers": [], "features": False, "lakes": False, "structure_overrides": []}}})
    kind = json.loads((DATA / "dimension_type/factory.json").read_text(encoding="utf-8"))
    # the floors keep no raid's time of day
    kind.pop("default_clock", None)
    kind.pop("timelines", None)
    kind.update({"has_skylight": False, "height": 64, "logical_height": 64})
    kind["attributes"].update({"minecraft:visual/ambient_light_color": "#1c1b1a", "minecraft:visual/fog_color": "#000000", "minecraft:visual/sky_color": "#000000"})
    write(DATA / "dimension_type/safehouse.json", kind)

    weight = {"common": 20, "uncommon": 6, "rare": 1}
    places = sorted({p for x in safehouse.ITEMS.values() if x["rarity"] in weight for p in x["found"]})
    for place in places:
        entries = [{"type": "minecraft:item", "name": f"ot:{own(n)}", "weight": weight[x["rarity"]]} for n, x in safehouse.ITEMS.items() if x["rarity"] in weight and place in x["found"]]
        write(DATA / f"loot_table/safehouse/{place}.json", {"type": "minecraft:chest", "pools": [{"rolls": {"type": "minecraft:uniform", "min": 0, "max": 3}, "entries": entries}]})
    rare = [{"type": "minecraft:item", "name": f"ot:{own(n)}"} for n, x in safehouse.ITEMS.items() if x["rarity"] == "relic"]
    write(DATA / "loot_table/safehouse/rare.json", {"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": rare, "conditions": [{"condition": "minecraft:random_chance", "chance": .12}]}]})


WORDS = {"gui.ot.desk.send": "Send", "gui.ot.desk.trip": "Trip", "gui.ot.terminal.safehouse": "Safehouse", "gui.ot.desk.water": "Water", "gui.ot.desk.hours": "%s:%s h", "gui.ot.desk.minutes": "%s min", "gui.ot.desk.flat": "Flat %s", "gui.ot.desk.building": "Opening", "gui.ot.desk.tiers": "Tiers",
         "gui.ot.desk.open": "Open", "gui.ot.desk.power": "Power", "gui.ot.desk.fuel": "Fuel", "gui.ot.desk.on": "On", "gui.ot.desk.off": "Off", "gui.ot.desk.coal": "Coal", "gui.ot.desk.page": "Storage %s",
         "gui.ot.desk.take": "Take", "gui.ot.desk.count": "%s x %s", "gui.ot.desk.room": "Room", "gui.ot.desk.rest": "Rest", "gui.ot.desk.workout": "Work Out", "gui.ot.desk.trained": "Today", "ot.safehouse.invited": "%s invited you to their Safehouse.", "ot.safehouse.not_invited": "You are not invited."}


def lang():
    path = ASSETS / "lang/en_us.json"
    words = json.loads(path.read_text(encoding="utf-8"))
    for name, x in safehouse.ITEMS.items():
        words[f"item.ot.{own(name)}"] = x["title"]
    words["item.ot.vegetables"] = "Vegetables"
    for s, x in safehouse.S.items():
        words[f"safehouse.ot.station.{IDS[s]}"] = x["title"]
        for k, t in enumerate(x["tiers"], 1):
            words[f"safehouse.ot.station.{IDS[s]}.{k}"] = t["name"]
            words[f"block.ot.safehouse_{IDS[s]}_{k}"] = t["name"]
    words["block.ot.safehouse_range_bench"] = "Range Bench"
    for r, t in floors.TITLES.items():
        words[f"safehouse.ot.room.{r}"] = t
    words.update(WORDS)
    for name in ("green", "blue", "ochre", "pink"):
        words[f"block.ot.sh_wallpaper_{name}"] = f"{name.title()} Wallpaper"
        words[f"block.ot.sh_wallpaper_{name}_peeling"] = f"Peeling {name.title()} Wallpaper"
    words.update({"block.ot.sh_window_boards": "Boarded Window", "block.ot.sh_window_tight": "Covered Window", "block.ot.sh_window_curtain": "Curtain", "block.ot.sh_boarded_door": "Boarded Door"})
    path.write_text(json.dumps(dict(sorted(words.items())), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    assert not safehouse.check(), safehouse.check()
    write(ASSETS / "models/block/safehouse/nothing.json", {"textures": {"particle": "ot:block/safehouse/generator_1"}, "elements": []})
    stations = {}
    for name, boxes in station_models_all().items():
        stations[name] = export_station(name, boxes)
    write(OWN / "blocks.json", list(stations.values()))
    floor_file(stations)
    export_items()
    data_files()
    rooms()
    world()
    lang()
    print(len(stations), "station models,", len(safehouse.ITEMS) + 1, "items")


if __name__ == "__main__":
    main()
