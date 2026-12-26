"""
Where loot can be on a finished map: spots for containers and for loose items, written to data/ot/raid_loot/<map>.json.

A spot only says what may be there and in what kind of place. What is in it comes from loot tables. The names of the places are those of Operator's
Exchange (house, shop, office, barracks, bank, bunker, server_room, manor, checkpoint, crash_site) with industrial and outdoors added.
Every spot can be reached, and a container on the floor never shuts a way. Spots belong to areas: a house, one floor of a larger building, or a square of open
ground. Each area has a least and a most of how many of its spots a raid fills.
"""
import math
import random
from collections import Counter, defaultdict

import numpy as np

from mapkit import DIRS, GREEN, HUNG, OPPOSITE, PLANTS, VEHICLES, WIRES, split

# furniture and wrecks of the map that can be searched: the kind of container they are, and how far apart
SEARCHED = {"filing_cabinet": ("filing_cabinet", 7), "lockers": ("locker", 5), "dresser": ("drawers", 7), "wardrobe": ("wardrobe", 7), "fridge": ("fridge", 7), "electrical_cabinet": ("electrical_cabinet", 24),
            "trash_bin": ("trash", 18), "wheelie_bin": ("trash", 18), "dumpster": ("trash", 18),
            "ammo_crates": ("ammo_box", 9),
            **{car: ("trunk", 6) for car in ("scout_car_wreck", "abandoned_car", "pickup_wreck", "van_wreck", "truck_wreck")}}
# containers that stand on the floor or hang on the wall, and how often beside each other
KINDS = {
    "house": {"duffel_bag": 3, "suitcase": 4, "jacket": 4, "toolbox": 2, "medical_case": 1, "safe": 1},
    "shop": {"cash_register": 5, "supply_crate": 3, "duffel_bag": 2, "jacket": 2, "safe": 1},
    "office": {"briefcase": 5, "jacket": 4, "duffel_bag": 2, "medical_case": 1, "safe": 2},
    "server_room": {"briefcase": 4, "toolbox": 3, "safe": 2, "medical_case": 1},
    "bank": {"safe": 6, "briefcase": 2, "cash_register": 2},
    "manor": {"safe": 3, "suitcase": 4, "jacket": 2, "briefcase": 2},
    "barracks": {"duffel_bag": 5, "ammo_box": 4, "weapon_crate": 3, "jacket": 3, "medical_case": 2},
    "bunker": {"ammo_box": 4, "weapon_crate": 3, "medical_case": 3, "supply_crate": 3, "duffel_bag": 2, "safe": 1},
    "checkpoint": {"ammo_box": 4, "weapon_crate": 3, "duffel_bag": 3, "medical_case": 2},
    "crash_site": {"duffel_bag": 4, "weapon_crate": 3, "medical_case": 3, "briefcase": 2, "ammo_box": 2},
    "industrial": {"toolbox": 6, "supply_crate": 5, "duffel_bag": 3, "ammo_box": 1, "weapon_crate": 1, "medical_case": 1, "jacket": 2},
}
ON_THE_WALL = {"jacket"}
# what loose things lie on, and how high it is in sixteenths
TOPS = {"metal_shelf": 16, "workbench": 13, "office_desk": 12, "wooden_crate": 16, "ammo_crates": 10, "dining_table": 12.8, "coffee_table": 7.5, "kitchen_counter": 15, "dresser": 13.8, "cardboard_boxes": 13, "drum_pallet": 15.5, "pallet_stack": 16}
SOFT = {"air", "litter", *PLANTS, *HUNG, *WIRES}

# (place, box), the height only where it matters; the last one that fits counts. Heights are those before the ground was lifted.
ZONES = {
    "factory": [("office", 222, 104, 263, 137), ("server_room", 222, 104, 263, 137, 76, 82), ("barracks", 38, 206, 77, 239), ("bunker", 0, 0, 319, 319, 32, 60)],
    "harbor": [("server_room", 184, 36, 226, 70, 76, 82), ("manor", 374, 34, 418, 70, 82, 88), ("house", 380, 207, 404, 231), ("bunker", 230, 90, 282, 112, 32, 56), ("shop", 300, 36, 360, 76, 64, 76)],
    "dam": [("bunker", 60, 195, 226, 218, 50, 101), ("manor", 146, 12, 192, 42, 116, 122)],
    "old_town": [("shop", 100, 206, 172, 241, 60, 76), ("bank", 104, 212, 126, 236, 32, 60), ("office", 190, 206, 236, 240), ("server_room", 190, 206, 236, 240, 76, 82), ("manor", 96, 70, 150, 98), ("bunker", 126, 98, 140, 206, 32, 60)],
    "quarry": [("server_room", 150, 362, 194, 396, 76, 82), ("bunker", 250, 176, 271, 300, 0, 60)],
    "downtown": [
        ("office", 96, 98, 156, 158, 60, 120),
        ("office", 196, 98, 256, 158, 60, 145),
        ("bank", 280, 30, 324, 76, 60, 82),
        ("server_room", 196, 192, 256, 250, 74, 82),
        ("shop", 96, 192, 156, 250, 60, 70),
        ("bunker", 104, 110, 248, 240, 48, 62),
        ("house", 30, 30, 72, 76),
        ("house", 30, 192, 72, 250),
        ("house", 280, 192, 324, 250),
    ],
    "metro": [("industrial", 0, 0, 511, 111, 32, 62), ("shop", 26, 36, 130, 74, 52, 60), ("shop", 210, 36, 330, 74, 52, 60), ("bunker", 107, 74, 227, 85, 52, 60), ("bunker", 258, 24, 404, 38, 52, 60),
              ("checkpoint", 326, 64, 390, 72, 38, 48), ("server_room", 478, 20, 489, 30)],
}


def spots(w, name, seen, zones, risen):
    rng = random.Random(f"loot {name}")
    boxes = []
    for place, x0, z0, x1, z1, *high in [*(q for q in zones if len(q) == 5), *ZONES[name], *(q for q in zones if len(q) > 5)]:
        low, up = high or (-60, 400)
        mid = (x0 + x1) // 2, (z0 + z1) // 2
        boxes.append((place, x0, risen((mid[0], low, mid[1]))[1], z0, x1, risen((mid[0], up, mid[1]))[1], z1))

    names = [split(s)[0] for s in w.states]
    solid = np.array([n not in SOFT and n not in GREEN for n in names])[w.a]
    # the highest solid block over a place, if any within twenty
    def roofed(x, y, z):
        return solid[x, y + 2 - w.low:y + 22 - w.low, z].any()

    def place(x, y, z):
        found = "industrial" if roofed(x, y, z) else "outdoors"
        for p, x0, y0, z0, x1, y1, z1 in boxes:
            if x0 <= x <= x1 and y0 <= y < y1 and z0 <= z <= z1 and (found != "outdoors" or p in ("checkpoint", "crash_site")):
                found = p
        return found

    def near(x, y, z):
        return any((x + a, y + c, z + b) in seen for a in range(-2, 3) for b in range(-2, 3) for c in (-1, 0) if abs(a) + abs(b) < 4)
    taken = defaultdict(list)

    def room(kind, x, y, z, far):
        if any(abs(x - a) + abs(z - c) < far and abs(y - b) < 3 for a, b, c in taken[kind]):
            return False
        taken[kind].append((x, y, z))
        return True

    containers, loose = [], []
    searched = []
    for i, s in enumerate(w.states):
        n, props = split(s)
        if n in SEARCHED and props.get("part", "0") == "0":
            searched += [(n, props, int(x), int(y) + w.low, int(z)) for x, y, z in np.argwhere(w.a == i)]
    rng.shuffle(searched)
    for n, props, x, y, z in searched:
        kind, far = SEARCHED[n]
        reached = near(x, y, z) or n in VEHICLES and near(x, y + 1, z)
        if reached and room(kind, x, y, z, far):
            containers.append({"kind": kind, "place": place(x, y, z), "pos": [x, y, z], "facing": props.get("facing", "north"), "block": True})
    floor = sorted(seen)
    rng.shuffle(floor)
    used = set()

    def clear(x, y, z):
        """Something solid may stand here: whoever walks around it still gets everywhere."""
        around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (x + a, y, z + b) in seen and (x + a, y, z + b) not in used]
        if not around:
            return False
        group, todo = {around[0]}, [around[0]]
        while todo:
            a, b = todo.pop()
            for n in around:
                if n not in group and abs(n[0] - a) + abs(n[1] - b) == 1:
                    group.add(n)
                    todo.append(n)
        return len(group) == len(around)
    for x, y, z in floor:
        if not (2 < x < w.w - 3 and 2 < z < w.l - 3) or names[w.a[x, y - w.low, z]] not in ("air", "litter", *PLANTS) or not solid[x, y - 1 - w.low, z] or w.name(x, y - 1, z).endswith(("_slab", "_stairs", "railing")) \
                or names[w.a[x, y + 1 - w.low, z]] != "air" or w.name(x, y - 1, z) in ("water", "steel_ladder", "ladder", "catwalk"):
            continue
        where = place(x, y, z)
        if where == "outdoors":
            # a stash under leaves, beside a bush or a tree
            if w.name(x, y - 1, z) == "dead_turf" and any(w.name(x + a, y, z + b) in ("bush", "dead_log", "tree_stump") for a in (-1, 0, 1) for b in (-1, 0, 1)) and room("stash", x, y, z, 44):
                containers.append({"kind": "stash", "place": where, "pos": [x, y, z], "facing": rng.choice(list(DIRS))})
                used.add((x, y, z))
            continue
        backs = [d for d, (dx, dz) in DIRS.items() if solid[x + dx, y - w.low, z + dz] and solid[x + dx, y + 1 - w.low, z + dz] and (x - dx, y, z - dz) in seen
                 and w.name(x + dx, y + 1, z + dz) not in ("steel_door", "office_door", "roller_gate", "iron_door")]
        if not backs or not clear(x, y, z):
            continue
        if any(w.name(x + a, y, z + b).endswith(("_door", "_gate", "_ladder", "_stairs", "lever")) for a in range(-1, 2) for b in range(-1, 2)):
            continue
        # every third place on a floor is for loose things
        if rng.random() < .3 and room("loose", x, y, z, 9):
            loose.append({"place": where, "pos": [x + .5, y, z + .5]})
        elif room("floor", x, y, z, 11 if where == "industrial" else 7):
            kinds = KINDS[where]
            kind = rng.choices(list(kinds), kinds.values())[0]
            if kind not in ON_THE_WALL:
                used.add((x, y, z))
            containers.append({"kind": kind, "place": where, "pos": [x, y + (kind in ON_THE_WALL), z], "facing": OPPOSITE[backs[0]]})
    tops = []
    for i, n in enumerate(names):
        if n in TOPS:
            tops += [(n, int(x), int(y) + w.low, int(z)) for x, y, z in np.argwhere(w.a == i)]
    rng.shuffle(tops)
    for n, x, y, z in tops:
        if w.free(x, y + 1, z) and near(x, y, z) and room("loose", x, y, z, 5):
            loose.append({"place": place(x, y, z), "pos": [x + .5, round(y + TOPS[n] / 16, 3), z + .5]})
    def area(pos):
        x, y, z = int(pos[0]), math.floor(pos[1]), int(pos[2])
        name_, big = place(x, y, z), True
        for i, (p, x0, y0, z0, x1, y1, z1) in enumerate(boxes):
            if p == name_ and x0 <= x <= x1 and y0 <= y < y1 and z0 <= z <= z1:
                name_, big = f"{p}_{i}", (x1 - x0) * (z1 - z0) > 400
        # one house is one area; of anything larger each floor and each square of 48 blocks is
        return f"{name_}_{x // 48}_{z // 48}_{y // 6}" if big else name_
    areas = {}
    for what, found, most in (("containers", containers, 8), ("loose", loose, 10)):
        for spot in found:
            spot["area"] = area(spot["pos"])
        for a, n in Counter(s["area"] for s in found).items():
            # a small building, whose name has no square, holds less
            top = min(most if a.count("_") > 2 else most // 2 - 1, math.ceil(n * .5))
            areas.setdefault(a, {})[what] = [top // 3, top]
    full = {what: [sum(a.get(what, (0, 0))[i] for a in areas.values()) for i in (0, 1)] for what in ("containers", "loose")}
    print(f"  loot: {len(areas)} areas; a raid fills {full['containers']} containers and {full['loose']} loose")
    print(f"  loot: {len(containers)} containers {dict(Counter(c['kind'] for c in containers).most_common())}")
    print(f"  loot: {len(loose)} loose; places {dict(Counter(c['place'] for c in containers + loose).most_common())}")
    order = lambda c: (c["pos"][0], c["pos"][2], c["pos"][1])
    return {"areas": dict(sorted(areas.items())), "containers": sorted(containers, key=order), "loose": sorted(loose, key=order)}
