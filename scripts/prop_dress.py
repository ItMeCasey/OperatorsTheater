"""Smart prop dressing pass for all 7 OperatorsTheater raid maps.

Places our 178-prop OBJ library (including 27 multi-block MapBlocks.vehicle props)
directly onto real indoor, plaza, alley, industrial, metro, and forest surfaces
right before parts.finish() runs locked-room restore, spawn sweep, and reach checks.
"""

from collections import Counter
import numpy as np

from mapkit import DIRS, OPPOSITE, VEHICLES, cells, state

# Solid structural floor blocks per semantic surface type
INDOOR_OFFICE_FLOORS = {"floor_tiles", "cracked_floor_tiles", "terrazzo"}
INDOOR_HOME_FLOORS = {"wood_floor", "weathered_planks"}
SIDEWALK_FLOORS = {"granite_paver", "limestone_curb", "cut_stone", "town_stone"}
METRO_FLOORS = {"metro_tiles", "green_metro_tiles", "floor_tiles", "cracked_floor_tiles"}
YARD_FLOORS = {"stained_concrete", "cracked_concrete", "oily_concrete", "mossy_concrete"}
ALLEY_FLOORS = {"dark_asphalt", "asphalt", "cracked_asphalt"}
NATURE_FLOORS = {"dead_turf", "packed_dirt"}

# Avoid blocking these functional blocks
BLOCK_NEAR = ("door", "stairs", "turnstile", "gate", "ladder", "lever", "extract")
WALL_AVOID = ("steel_door", "office_door", "glass", "curtain_glass", "industrial_window", "broken_industrial_window", "railing")

# Theme prop pools (100% real registered OT prop / vehicle IDs)
THEME_POOLS = {
    "downtown": {
        # Modern offices, glass lobbies & lounges
        "indoor_wall": [
            "office_desk_modern", "executive_desk", "bookshelf_tall_oak", "display_shelf_glass",
            "reception_counter", "loveseat_leather", "lounge_chair_midcentury", "server_rack_half",
            "vending_machine", "water_cooler", "coffee_machine", "coat_rack_modern",
            "hand_sanitizer_stand", "filing_cabinet", "planter_corner_wood", "planter_tall_ceramic",
        ],
        "indoor_desk_accents": [
            "computer_monitor", "laptop_open", "lcd_monitor", "coffee_machine",
            "lounge_chair_midcentury", "planter_round_concrete", "planter_tall_ceramic",
            "hand_sanitizer_stand", "coat_rack_modern", "office_chair",
        ],
        # Modern sidewalks, plazas, cafes & sky-gardens
        "sidewalk_wall": [
            "street_kiosk_atm", "vending_machine", "ev_charger_station", "escooter_dock",
            "newspaper_box", "mailbox_drop", "bus_stop_sign", "bike_rack", "parking_meter",
            "planter_box_modern", "planter_round_concrete", "bench_backless", "park_bench",
            "trash_bin", "flagpole_banner", "outdoor_heater",
        ],
        "sidewalk_open": [
            "cafe_table", "cafe_chair", "planter_round_concrete", "planter_box_modern",
            "outdoor_heater", "bench_backless", "park_bench", "trash_bin",
            "security_camera_pole", "crosswalk_signal", "hand_sanitizer_stand",
        ],
        # Service alleys & loading yards
        "alley_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "industrial_rack_tall",
            "pallet_stack", "cardboard_boxes", "trash_bags", "trash_bin",
            "portable_light_tower", "electrical_cabinet",
        ],
        "nature": ["tree_stump", "dead_log", "planter_round_concrete"],
        "counts": {
            "indoor_wall": 220, "indoor_open": 95,
            "sidewalk_wall": 240, "sidewalk_open": 120,
            "alley_wall": 100, "nature": 35,
        },
        "max_placed": 260,
    },
    "metro": {
        "indoor_wall": [
            "metro_ticket_kiosk", "vending_machine", "fare_validator_post",
            "hand_sanitizer_stand", "server_rack_half", "office_desk_modern",
            "industrial_rack_tall", "bunk_bed", "water_cooler", "coffee_machine",
            "coat_rack_modern", "filing_cabinet", "electrical_cabinet", "trash_bin",
        ],
        "indoor_desk_accents": [
            "computer_monitor", "laptop_open", "lcd_monitor", "fare_validator_post",
            "hand_sanitizer_stand", "trash_bin", "park_bench", "lounge_chair_midcentury",
        ],
        "sidewalk_wall": [
            "metro_bench_double", "metro_ticket_kiosk", "fare_validator_post",
            "vending_machine", "hand_sanitizer_stand", "trash_bin", "bench_backless",
            "security_camera_pole", "newspaper_box", "street_kiosk_atm",
        ],
        "sidewalk_open": [
            "metro_bench_double", "fare_validator_post", "hand_sanitizer_stand",
            "trash_bin", "bench_backless",
        ],
        "alley_wall": [
            "dumpster_lid_prop", "industrial_rack_tall", "electrical_cabinet",
            "portable_light_tower", "pallet_stack", "trash_bags",
        ],
        "nature": ["tree_stump", "dead_log"],
        "counts": {
            "indoor_wall": 180, "indoor_open": 60,
            "sidewalk_wall": 160, "sidewalk_open": 60,
            "alley_wall": 80, "nature": 20,
        },
        "max_placed": 160,
    },
    "factory": {
        "indoor_wall": [
            "industrial_rack_tall", "server_rack_half", "office_desk_modern",
            "bunk_bed", "tactical_map_table", "vending_machine", "water_cooler",
            "coffee_machine", "metal_shelf", "electrical_cabinet", "filing_cabinet",
            "lockers", "workbench",
        ],
        "indoor_desk_accents": [
            "computer_monitor", "laptop_open", "lcd_monitor", "water_cooler",
            "coffee_machine", "wooden_crate", "pallet_stack", "trash_bin",
        ],
        "sidewalk_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "industrial_rack_tall",
            "portable_light_tower", "vending_machine", "trash_bin", "bench_backless",
        ],
        "sidewalk_open": [
            "portable_light_tower", "pallet_stack", "wooden_crate", "trash_bin",
        ],
        "alley_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "industrial_rack_tall",
            "portable_light_tower", "pallet_stack", "blue_drum", "yellow_drum",
            "green_drum", "trash_bags",
        ],
        "nature": ["tree_stump", "dead_log"],
        "counts": {
            "indoor_wall": 180, "indoor_open": 80,
            "sidewalk_wall": 80, "sidewalk_open": 50,
            "alley_wall": 150, "nature": 55,
        },
        "max_placed": 210,
    },
    "dam": {
        "indoor_wall": [
            "bunk_bed", "server_rack_half", "tactical_map_table", "office_desk_modern",
            "industrial_rack_tall", "water_cooler", "coffee_machine", "vending_machine",
            "control_panel", "electrical_cabinet", "filing_cabinet", "lockers",
        ],
        "indoor_desk_accents": [
            "computer_monitor", "laptop_open", "lcd_monitor", "water_cooler",
            "coffee_machine", "tactical_map_table", "lounge_chair_midcentury",
        ],
        "sidewalk_wall": [
            "portable_light_tower", "dumpster_lid_prop", "bench_backless", "trash_bin",
            "security_camera_pole", "industrial_rack_tall",
        ],
        "sidewalk_open": [
            "portable_light_tower", "trash_bin", "wooden_crate", "park_bench",
        ],
        "alley_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "portable_light_tower",
            "industrial_rack_tall", "pallet_stack", "blue_drum", "yellow_drum",
        ],
        "nature": ["tree_stump", "dead_log"],
        "counts": {
            "indoor_wall": 140, "indoor_open": 60,
            "sidewalk_wall": 90, "sidewalk_open": 45,
            "alley_wall": 100, "nature": 95,
        },
        "max_placed": 185,
    },
    "harbor": {
        "indoor_wall": [
            "industrial_rack_tall", "bunk_bed", "office_desk_modern", "reception_counter",
            "server_rack_half", "tactical_map_table", "vending_machine", "water_cooler",
            "coffee_machine", "filing_cabinet", "lockers",
        ],
        "indoor_desk_accents": [
            "computer_monitor", "laptop_open", "lcd_monitor", "water_cooler",
            "coffee_machine", "wooden_crate", "trash_bin",
        ],
        "sidewalk_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "portable_light_tower",
            "industrial_rack_tall", "vending_machine", "trash_bin", "bench_backless",
        ],
        "sidewalk_open": [
            "portable_light_tower", "pallet_stack", "wooden_crate", "trash_bin",
        ],
        "alley_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "industrial_rack_tall",
            "portable_light_tower", "pallet_stack", "blue_drum", "red_drum", "green_drum",
        ],
        "nature": ["tree_stump", "dead_log"],
        "counts": {
            "indoor_wall": 140, "indoor_open": 65,
            "sidewalk_wall": 100, "sidewalk_open": 60,
            "alley_wall": 140, "nature": 45,
        },
        "max_placed": 200,
    },
    "quarry": {
        "indoor_wall": [
            "bunk_bed", "office_desk_modern", "tactical_map_table", "industrial_rack_tall",
            "server_rack_half", "water_cooler", "coffee_machine", "metal_shelf", "lockers",
        ],
        "indoor_desk_accents": [
            "computer_monitor", "laptop_open", "lcd_monitor", "water_cooler",
            "coffee_machine", "wooden_crate",
        ],
        "sidewalk_wall": [
            "portable_light_tower", "dumpster_lid_prop", "dumpster_compactor",
            "industrial_rack_tall", "trash_bin", "bench_backless",
        ],
        "sidewalk_open": [
            "portable_light_tower", "wooden_crate", "pallet_stack",
        ],
        "alley_wall": [
            "dumpster_lid_prop", "dumpster_compactor", "portable_light_tower",
            "industrial_rack_tall", "yellow_drum", "red_drum", "pallet_stack",
        ],
        "nature": ["tree_stump", "dead_log"],
        "counts": {
            "indoor_wall": 120, "indoor_open": 50,
            "sidewalk_wall": 90, "sidewalk_open": 50,
            "alley_wall": 120, "nature": 110,
        },
        "max_placed": 185,
    },
    "old_town": {
        "indoor_wall": [
            "writing_desk_wood", "bookshelf_tall_oak", "lounge_chair_midcentury",
            "loveseat_leather", "bunk_bed", "coat_rack_modern", "display_shelf_glass",
            "planter_corner_wood", "coffee_machine", "water_cooler", "vending_machine",
        ],
        "indoor_desk_accents": [
            "lounge_chair_midcentury", "laptop_open", "computer_monitor", "lcd_monitor",
            "planter_round_concrete", "planter_tall_ceramic", "planter_window_box",
        ],
        "sidewalk_wall": [
            "park_bench", "bench_backless", "mailbox_drop", "newspaper_box",
            "planter_box_modern", "planter_round_concrete", "planter_window_box",
            "trash_bin", "bike_rack", "vending_machine", "outdoor_heater",
        ],
        "sidewalk_open": [
            "cafe_table", "cafe_chair", "park_bench", "bench_backless",
            "planter_round_concrete", "trash_bin",
        ],
        "alley_wall": [
            "dumpster_lid_prop", "pallet_stack", "trash_bags", "trash_bin",
            "wooden_crate", "industrial_rack_tall",
        ],
        "nature": ["tree_stump", "dead_log"],
        "counts": {
            "indoor_wall": 170, "indoor_open": 80,
            "sidewalk_wall": 150, "sidewalk_open": 75,
            "alley_wall": 90, "nature": 120,
        },
        "max_placed": 220,
    },
}


def _near_blocked(w, x, y, z, rad=2):
    for dx in range(-rad, rad + 1):
        for dz in range(-rad, rad + 1):
            nm = w.name(x + dx, y, z + dz)
            if any(k in nm for k in BLOCK_NEAR):
                return True
    return False


def _has_roof(w, x, y, z, max_h=8):
    for dy in range(2, max_h + 1):
        if not w.free(x, y + dy, z):
            return True
    return False


def _can_place_single(w, x, y, z, placed_set, min_gap=2):
    if not w.free(x, y, z) or not w.free(x, y + 1, z):
        return False
    if w.free(x, y - 1, z):
        return False
    if any(abs(x - px) <= min_gap and abs(z - pz) <= min_gap and abs(y - py) <= 1 for px, py, pz in placed_set):
        return False
    return not _near_blocked(w, x, y, z, rad=2)


def _place_prop(w, x, y, z, name, facing, placed_set, counts, is_vehicle_ok=True):
    if name in VEHICLES:
        if not is_vehicle_ok:
            return False
        vw, vl, vh, _ = VEHICLES[name]
        # Compute corner so back edge touches (x, z) when facing outward
        back = OPPOSITE[facing]
        deep = vl - 1
        cx = x - deep * (back == "east")
        cz = z - deep * (back == "south")
        # Compute exact rotated cell offsets matching mapkit.World.vehicle()
        fx, fz = DIRS[facing]
        rx, rz, bx, bz = -fz, fx, -fx, -fz
        at = [(part, rx * i + bx * j, k, rz * i + bz * j) for part, i, j, k in cells(name)]
        x0, z0 = cx - min(a[1] for a in at), cz - min(a[3] for a in at)
        for part, a, k, b in at:
            px_, py_, pz_ = x0 + a, y + k, z0 + b
            if not w.free(px_, py_, pz_):
                return False
            if k == 0 and w.free(px_, y - 1, pz_):
                return False
            if k == 0 and _near_blocked(w, px_, y, pz_, rad=2):
                return False
            if k == 0:
                for ppx, ppy, ppz in placed_set:
                    if abs(px_ - ppx) <= 1 and abs(pz_ - ppz) <= 1 and abs(y - ppy) <= 1:
                        return False
        # Require walkable 2-deep front edge so narrow ledges/galleries stay completely open
        if not w.free(x + fx, y, z + fz) or not w.free(x + fx, y + 1, z + fz):
            return False
        if not w.free(x + fx * 2, y, z + fz * 2) or not w.free(x + fx * 2, y + 1, z + fz * 2):
            return False
        ok = w.vehicle(name, cx, y, cz, facing)
        if ok:
            placed_set.add((x, y, z))
            counts[name] += 1
        return ok
    else:
        if name == "dead_log":
            w.set(x, y, z, state("dead_log", axis="y"), over=False)
        else:
            w.set(x, y, z, state(name, facing=facing), over=False)
        placed_set.add((x, y, z))
        counts[name] += 1
        return True


def _sample_floor_cells(w, floor_names, max_samples=4000, r=None):
    """Find (x, y, z) standable air cells whose floor block (y-1) is in floor_names."""
    palette_idx = [i for i, s in enumerate(w.states) if s.partition("[")[0].replace("ot:", "") in floor_names]
    if not palette_idx:
        return []
    air_idx = [i for i, s in enumerate(w.states) if s.partition("[")[0] in ("air", "minecraft:air")]
    if not air_idx:
        return []
    # Vectorized mask: floor is in target set, y is air, y+1 is air
    is_floor = np.isin(w.a[:, :-2, :], palette_idx)
    is_air0 = np.isin(w.a[:, 1:-1, :], air_idx)
    is_air1 = np.isin(w.a[:, 2:, :], air_idx)
    # Keep 8-block margin from map edges so we don't clutter outer rim
    mask = is_floor & is_air0 & is_air1
    mask[:8, :, :] = False
    mask[-8:, :, :] = False
    mask[:, :, :8] = False
    mask[:, :, -8:] = False
    pts = np.argwhere(mask)
    if len(pts) == 0:
        return []
    if len(pts) > max_samples:
        idx = r.choice(len(pts), size=max_samples, replace=False)
        pts = pts[idx]
    else:
        r.shuffle(pts)
    # pts[:, 1] is floor Y, so standable air Y = floor Y + 1 + w.low
    return [(int(x), int(y) + 1 + w.low, int(z)) for x, y, z in pts]


def dress(map_name, w, r):
    """Populate map with themed OBJ props (single-block & multi-block vehicles)."""
    cfg = THEME_POOLS.get(map_name)
    if cfg is None:
        return

    placed_set = set()
    counts = Counter()
    max_total = cfg["max_placed"]
    sides = list(DIRS)

    # Sample surface pools cleanly in one vectorized pass per surface class
    indoor_pts = _sample_floor_cells(w, INDOOR_OFFICE_FLOORS | INDOOR_HOME_FLOORS, max_samples=5000, r=r)
    sidewalk_pts = _sample_floor_cells(w, SIDEWALK_FLOORS | METRO_FLOORS, max_samples=5000, r=r)
    alley_pts = _sample_floor_cells(w, ALLEY_FLOORS | YARD_FLOORS, max_samples=5000, r=r)
    nature_pts = _sample_floor_cells(w, NATURE_FLOORS, max_samples=2500, r=r)

    def try_wall_group(pts, pool, budget):
        if not pts or not pool:
            return
        added = 0
        for x, y, z in pts:
            if len(placed_set) >= max_total or added >= budget:
                break
            if not _can_place_single(w, x, y, z, placed_set, min_gap=2):
                continue
            backs = []
            for s, (dx, dz) in DIRS.items():
                if not w.free(x + dx, y, z + dz) and not w.free(x + dx, y + 1, z + dz):
                    wn = w.name(x + dx, y, z + dz)
                    if not any(a in wn for a in WALL_AVOID):
                        backs.append(s)
            if not backs:
                continue
            back = backs[int(r.integers(len(backs)))]
            facing = OPPOSITE[back]
            name = pool[int(r.integers(len(pool)))]
            if _place_prop(w, x, y, z, name, facing, placed_set, counts, is_vehicle_ok=True):
                added += 1

    def try_open_group(pts, pool, budget, need_roof=None, min_gap=3):
        if not pts or not pool:
            return
        added = 0
        for x, y, z in pts:
            if len(placed_set) >= max_total or added >= budget:
                break
            if need_roof is True and not _has_roof(w, x, y, z):
                continue
            if need_roof is False and _has_roof(w, x, y, z):
                continue
            if not _can_place_single(w, x, y, z, placed_set, min_gap=min_gap):
                continue
            # Require free 3x3 ring around open-space props so players never get stuck
            ring_ok = all(w.free(x + a, y, z + b) and w.free(x + a, y + 1, z + b)
                          for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0))
            if not ring_ok:
                continue
            name = pool[int(r.integers(len(pool)))]
            facing = sides[int(r.integers(len(sides)))]
            if _place_prop(w, x, y, z, name, facing, placed_set, counts, is_vehicle_ok=False):
                added += 1

    # 1. Indoor wall-mounted & multi-block furniture
    try_wall_group(indoor_pts, cfg["indoor_wall"], cfg["counts"]["indoor_wall"])
    # 2. Alley / service yard dumpsters, racks & light towers
    try_wall_group(alley_pts, cfg["alley_wall"], cfg["counts"]["alley_wall"])
    # 3. Sidewalk / plaza / metro concourse furniture along walls & building fronts
    try_wall_group(sidewalk_pts, cfg["sidewalk_wall"], cfg["counts"]["sidewalk_wall"])
    # 4. Indoor accents & modern tech
    try_open_group(indoor_pts, cfg["indoor_desk_accents"], cfg["counts"]["indoor_open"], need_roof=True, min_gap=2)
    # 5. Open plaza / street furniture
    try_open_group(sidewalk_pts, cfg["sidewalk_open"], cfg["counts"]["sidewalk_open"], need_roof=False if map_name != "metro" else None, min_gap=3)
    # 6. Forest / outskirts stumps & logs
    try_open_group(nature_pts, cfg["nature"], cfg["counts"]["nature"], need_roof=False, min_gap=4)

    n_veh = sum(v for k, v in counts.items() if k in VEHICLES)
    n_single = sum(v for k, v in counts.items() if k not in VEHICLES)
    top8 = ", ".join(f"{k}:{v}" for k, v in counts.most_common(8))
    print(f"prop_dress[{map_name}]: +{n_single + n_veh} props ({n_single} single, {n_veh} multi-block) | top: {top8}")
