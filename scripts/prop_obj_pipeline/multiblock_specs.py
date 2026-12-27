"""Real-world multi-block scale specifications and asset writers for OperatorsTheater props."""

import json
import math
import os
import numpy as np

RES_ROOT = r"H:\Minecraft Projects\OperatorsTheater\version-26.3\src\main\resources"
OT_ASSETS = os.path.join(RES_ROOT, "assets", "ot")
OBJ_DIR = os.path.join(OT_ASSETS, "models", "block", "prop_obj")
MODEL_DIR = os.path.join(OT_ASSETS, "models", "block")
BS_DIR = os.path.join(OT_ASSETS, "blockstates")
ITEM_DIR = os.path.join(OT_ASSETS, "items")

# Each spec:
#   w, l, h: block footprint passed to MapBlocks.vehicle(name, w, l, h, boxes)
#   target_size: (dx, dy, dz) in meters (1 block = 1.0m)
#   x_align: "center" (default)
#   y_align: "bottom" (y_min=0.0, default) or "top" (y_max=1.0 for ceiling-hung)
#   z_align: "center" (default) or "back" (z_max=0.96 for flush wall furniture)
#   particle: texture path for <name>_none.json (auto-filled from model JSON if omitted)
MULTIBLOCK_SPECS = {
    # ---- TALL 1x1x2 (14 props) ----
    "vending_machine": {"w": 1, "l": 1, "h": 2, "target_size": (0.88, 1.88, 0.78)},
    "server_rack_half": {"w": 1, "l": 1, "h": 2, "target_size": (0.80, 1.94, 0.86)},
    "bookshelf_tall_oak": {"w": 1, "l": 1, "h": 2, "target_size": (0.92, 1.92, 0.46), "z_align": "back"},
    "industrial_rack_tall": {"w": 1, "l": 1, "h": 2, "target_size": (0.92, 1.94, 0.64)},
    "display_shelf_glass": {"w": 1, "l": 1, "h": 2, "target_size": (0.84, 1.90, 0.48)},
    "street_kiosk_atm": {"w": 1, "l": 1, "h": 2, "target_size": (0.82, 1.84, 0.78)},
    "metro_ticket_kiosk": {"w": 1, "l": 1, "h": 2, "target_size": (0.78, 1.86, 0.70)},
    "ev_charger_station": {"w": 1, "l": 1, "h": 2, "target_size": (0.68, 1.84, 0.56)},
    "portable_light_tower": {"w": 1, "l": 1, "h": 2, "target_size": (0.86, 1.94, 0.76)},
    "coat_rack_modern": {"w": 1, "l": 1, "h": 2, "target_size": (0.68, 1.82, 0.68)},
    "flagpole_banner": {"w": 1, "l": 1, "h": 2, "target_size": (0.88, 1.94, 0.36)},
    "outdoor_heater": {"w": 1, "l": 1, "h": 2, "target_size": (0.86, 1.94, 0.86)},
    "fare_validator_post": {"w": 1, "l": 1, "h": 2, "target_size": (0.44, 1.32, 0.50)},
    "hand_sanitizer_stand": {"w": 1, "l": 1, "h": 2, "target_size": (0.48, 1.36, 0.48)},

    # ---- WIDE 2x1x1 (10 props) ----
    "office_desk_modern": {"w": 2, "l": 1, "h": 1, "target_size": (1.82, 0.78, 0.80)},
    "executive_desk": {"w": 2, "l": 1, "h": 1, "target_size": (1.90, 0.80, 0.86)},
    "writing_desk_wood": {"w": 2, "l": 1, "h": 1, "target_size": (1.72, 0.76, 0.74)},
    "reception_counter": {"w": 2, "l": 1, "h": 1, "target_size": (1.90, 0.96, 0.88)},
    "tactical_map_table": {"w": 2, "l": 1, "h": 1, "target_size": (1.86, 0.84, 0.86)},
    "loveseat_leather": {"w": 2, "l": 1, "h": 1, "target_size": (1.78, 0.84, 0.82)},
    "metro_bench_double": {"w": 2, "l": 1, "h": 1, "target_size": (1.88, 0.82, 0.78)},
    "escooter_dock": {"w": 2, "l": 1, "h": 1, "target_size": (1.86, 0.74, 0.56)},
    "digital_arrival_sign": {"w": 2, "l": 1, "h": 1, "target_size": (1.88, 0.58, 0.28), "y_align": "top"},
    "rooftop_skylight_unit": {"w": 2, "l": 1, "h": 1, "target_size": (1.88, 0.52, 0.90)},

    # ---- LARGE 2x1x2 (2 props) ----
    "bunk_bed": {"w": 2, "l": 1, "h": 2, "target_size": (1.88, 1.88, 0.88)},
    "dumpster_lid_prop": {"w": 2, "l": 1, "h": 2, "target_size": (1.86, 1.18, 0.88)},

    # ---- LARGE 2x2x2 (1 prop) ----
    "dumpster_compactor": {"w": 2, "l": 2, "h": 2, "target_size": (1.84, 1.68, 1.84)},
}


def parts_bounds(parts):
    xs, ys, zs = [], [], []
    for p in parts:
        for v in p.verts:
            xs.append(v[0])
            ys.append(v[1])
            zs.append(v[2])
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def apply_multiblock_transform(name, parts):
    """Scale and align MeshPart list cleanly to real-world multi-block bounds."""
    spec = MULTIBLOCK_SPECS.get(name)
    if spec is None:
        return parts, None

    w, l, h = spec["w"], spec["l"], spec["h"]
    tdx, tdy, tdz = spec["target_size"]
    xmin, xmax, ymin, ymax, zmin, zmax = parts_bounds(parts)
    dx = max(xmax - xmin, 1e-6)
    dy = max(ymax - ymin, 1e-6)
    dz = max(zmax - zmin, 1e-6)

    sx = tdx / dx
    sy = tdy / dy
    sz = tdz / dz

    # Source anchor
    scx = 0.5 * (xmin + xmax)
    scz = 0.5 * (zmin + zmax)

    # Target anchor
    tcx = w * 0.5
    tcz = l * 0.5
    y_align = spec.get("y_align", "bottom")
    z_align = spec.get("z_align", "center")

    for p in parts:
        new_verts = []
        for x, y, z in p.verts:
            nx = tcx + (x - scx) * sx
            if y_align == "top":
                ny = float(h) - (ymax - y) * sy
            else:
                ny = (y - ymin) * sy
            if z_align == "back":
                nz = (l - 0.04) - (zmax - z) * sz
            else:
                nz = tcz + (z - scz) * sz
            new_verts.append([nx, ny, nz])
        p.verts = new_verts

        # Inverse-transpose normal transform preserves both smooth and crisp flat normals
        new_norms = []
        for nnx, nny, nnz in p.norms:
            vx, vy, vz = nnx / sx, nny / sy, nnz / sz
            ln = math.sqrt(vx * vx + vy * vy + vz * vz)
            if ln > 1e-12:
                new_norms.append([vx / ln, vy / ln, vz / ln])
            else:
                new_norms.append([0.0, 1.0, 0.0])
        p.norms = new_norms
        p.ensure_positive_volume()

    return parts, parts_bounds(parts)


def compute_display_transforms(w, l, h):
    """Centered inventory/hand/ground display transforms matching multi-block scale."""
    max_dim = max(w, l, h)
    # Center offset from (0.5, 0.5, 0.5) in block-space pixels (16 px = 1 block)
    tx_gui = -(w - 1) * 0.5 * 16.0
    ty_gui = -(h - 1) * 0.5 * 16.0
    gui_scale = 0.625 / (max_dim * 0.85)
    hand_scale = 0.375 / (max_dim * 0.72)
    fp_scale = 0.40 / (max_dim * 0.72)
    ground_scale = 0.25 / (max_dim * 0.65)
    fixed_scale = 0.50 / (max_dim * 0.80)

    def r4(v):
        return round(float(v), 4)

    return {
        "gui": {
            "rotation": [30, 225, 0],
            "translation": [r4(tx_gui * 0.35), r4(ty_gui * 0.35), 0],
            "scale": [r4(gui_scale), r4(gui_scale), r4(gui_scale)],
        },
        "thirdperson_righthand": {
            "rotation": [75, 45, 0],
            "translation": [0, 2.0, 0],
            "scale": [r4(hand_scale), r4(hand_scale), r4(hand_scale)],
        },
        "thirdperson_lefthand": {
            "rotation": [75, 45, 0],
            "translation": [0, 2.0, 0],
            "scale": [r4(hand_scale), r4(hand_scale), r4(hand_scale)],
        },
        "firstperson_righthand": {
            "rotation": [0, 45, 0],
            "translation": [0, 0, 0],
            "scale": [r4(fp_scale), r4(fp_scale), r4(fp_scale)],
        },
        "firstperson_lefthand": {
            "rotation": [0, 225, 0],
            "translation": [0, 0, 0],
            "scale": [r4(fp_scale), r4(fp_scale), r4(fp_scale)],
        },
        "ground": {
            "rotation": [0, 0, 0],
            "translation": [0, 2.5, 0],
            "scale": [r4(ground_scale), r4(ground_scale), r4(ground_scale)],
        },
        "fixed": {
            "rotation": [0, 0, 0],
            "translation": [r4(tx_gui * 0.35), r4(ty_gui * 0.35), 0],
            "scale": [r4(fixed_scale), r4(fixed_scale), r4(fixed_scale)],
        },
    }


def write_multiblock_assets(name):
    """Write blockstate (part=0..80), <name>_none.json, <name>_item.json, and items/<name>.json."""
    spec = MULTIBLOCK_SPECS[name]
    w, l, h = spec["w"], spec["l"], spec["h"]

    model_path = os.path.join(MODEL_DIR, f"{name}.json")
    with open(model_path, encoding="utf-8") as f:
        model_data = json.load(f)

    # Ensure explicit textures + particle on anchor neoforge:obj JSON
    particle = model_data.get("textures", {}).get("particle")
    if not particle:
        raise ValueError(f"{name}.json missing textures.particle")

    # 1. Spacer model (<name>_none.json)
    none_data = {"textures": {"particle": particle}, "elements": []}
    with open(os.path.join(MODEL_DIR, f"{name}_none.json"), "w", encoding="utf-8") as f:
        json.dump(none_data, f, separators=(",", ":"))

    # 2. Item model (<name>_item.json) with display transforms
    item_model_data = dict(model_data)
    item_model_data["display"] = compute_display_transforms(w, l, h)
    with open(os.path.join(MODEL_DIR, f"{name}_item.json"), "w", encoding="utf-8") as f:
        json.dump(item_model_data, f, indent=2)
        f.write("\n")

    # 3. Item definition (items/<name>.json)
    item_def = {"model": {"type": "minecraft:model", "model": f"ot:block/{name}_item"}}
    with open(os.path.join(ITEM_DIR, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(item_def, f, separators=(",", ":"))

    # 4. Blockstate matching fridge/sofa/wardrobe (part=0..80 across 4 horizontal facings)
    variants = {}
    for part in range(81):
        target = f"ot:block/{name}" if part == 0 else f"ot:block/{name}_none"
        variants[f"facing=north,part={part}"] = {"model": target}
        variants[f"facing=east,part={part}"] = {"model": target, "y": 90}
        variants[f"facing=south,part={part}"] = {"model": target, "y": 180}
        variants[f"facing=west,part={part}"] = {"model": target, "y": 270}
    with open(os.path.join(BS_DIR, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump({"variants": variants}, f, separators=(",", ":"))


def bounds_to_box16(bounds, w, l, h):
    """Convert meter bounds to clamped integer sixteenths box for MapBlocks.vehicle."""
    xmin, xmax, ymin, ymax, zmin, zmax = bounds
    x0 = max(0, min(w * 16 - 1, round(xmin * 16)))
    y0 = max(0, min(h * 16 - 1, round(ymin * 16)))
    z0 = max(0, min(l * 16 - 1, round(zmin * 16)))
    x1 = max(x0 + 1, min(w * 16, round(xmax * 16)))
    y1 = max(y0 + 1, min(h * 16, round(ymax * 16)))
    z1 = max(z0 + 1, min(l * 16, round(zmax * 16)))
    return [x0, y0, z0, x1, y1, z1]
