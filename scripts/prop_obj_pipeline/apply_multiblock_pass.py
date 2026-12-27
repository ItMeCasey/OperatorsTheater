#!/usr/bin/env python3
"""
Apply the Real-World Multi-Block Proportion Pass to all 25 upgraded OperatorsTheater props:
  - 14 Tall (1x1x2)
  - 10 Wide (2x1x1)
  -  1 Large (2x2x2): dumpster_compactor

Exports updated .obj/.mtl, writes VehicleBlock-compatible blockstates/items/models,
verifies bounds, UVs in [0.004, 0.996], signed volume, and textures/particle JSON,
prints MapBlocks.java vehicle(...) lines, and renders ot_multiblock_props_scale_check.png.
"""

import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from core import export_prop, UV_MIN, UV_MAX
from textures import MATERIALS
from props_interior import INTERIOR_PROPS
from props_tier2_downtown import TIER2_DOWNTOWN_PROPS
from props_tier3_metro import TIER3_METRO_PROPS
from props_tier5_office_tac import TIER5_OFFICE_TAC_PROPS
from props_tier6_furniture import TIER6_FURNITURE_PROPS
from props_tier7_modern import TIER7_MODERN_PROPS
from multiblock_specs import (
    MULTIBLOCK_SPECS,
    OT_ASSETS,
    OBJ_DIR,
    MODEL_DIR,
    BS_DIR,
    ITEM_DIR,
    apply_multiblock_transform,
    write_multiblock_assets,
    bounds_to_box16,
)

TEX_DIR = os.path.join(OT_ASSETS, "textures", "block", "prop_obj")
SHOWCASE_PATH = r"C:\Users\casey\.gemini\antigravity\brain\a879349a-595d-4cec-abc7-2be3ac0ae7cf\ot_multiblock_props_scale_check.png"


def collect_builders():
    all_b = {}
    for d in (
        INTERIOR_PROPS,
        TIER2_DOWNTOWN_PROPS,
        TIER3_METRO_PROPS,
        TIER5_OFFICE_TAC_PROPS,
        TIER6_FURNITURE_PROPS,
        TIER7_MODERN_PROPS,
    ):
        all_b.update(d)
    return all_b


def verify_obj_file(name, spec):
    errors = []
    obj_path = os.path.join(OBJ_DIR, f"{name}.obj")
    mtl_path = os.path.join(OBJ_DIR, f"{name}.mtl")
    json_path = os.path.join(MODEL_DIR, f"{name}.json")
    none_path = os.path.join(MODEL_DIR, f"{name}_none.json")
    item_model_path = os.path.join(MODEL_DIR, f"{name}_item.json")
    bs_path = os.path.join(BS_DIR, f"{name}.json")
    item_path = os.path.join(ITEM_DIR, f"{name}.json")

    for lbl, p in [
        ("OBJ", obj_path),
        ("MTL", mtl_path),
        ("model JSON", json_path),
        ("none JSON", none_path),
        ("item model JSON", item_model_path),
        ("blockstate", bs_path),
        ("item JSON", item_path),
    ]:
        if not os.path.exists(p):
            errors.append(f"{name}: missing {lbl} at {p}")

    # Check textures + particle
    for lbl, p in [("model", json_path), ("item_model", item_model_path)]:
        if os.path.exists(p):
            jd = json.load(open(p, encoding="utf-8"))
            if jd.get("loader") != "neoforge:obj":
                errors.append(f"{name}: {lbl} loader != neoforge:obj")
            tex = jd.get("textures", {})
            if "particle" not in tex:
                errors.append(f"{name}: {lbl} missing textures.particle")
            if len(tex) < 2:
                errors.append(f"{name}: {lbl} missing explicit material textures")

    # Parse OBJ for bounds, UVs, and signed volume per submesh
    verts, uvs = [], []
    submeshes = {}
    cur = "default"
    uv_bad = 0
    tri_count = 0
    with open(obj_path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("o ") or line.startswith("g "):
                cur = line.split(None, 1)[1].strip()
            elif line.startswith("v "):
                parts = line.split()
                verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif line.startswith("vt "):
                parts = line.split()
                u, v = float(parts[1]), float(parts[2])
                uvs.append((u, v))
                if u < UV_MIN - 1e-6 or u > UV_MAX + 1e-6 or v < UV_MIN - 1e-6 or v > UV_MAX + 1e-6:
                    uv_bad += 1
            elif line.startswith("f "):
                toks = line.split()[1:]
                idx = [int(t.split("/")[0]) - 1 for t in toks]
                sub = submeshes.setdefault(cur, [])
                for i in range(1, len(idx) - 1):
                    sub.append((idx[0], idx[i], idx[i + 1]))
                    tri_count += 1

    vs = np.asarray(verts, dtype=np.float64)
    xmin, ymin, zmin = vs.min(axis=0)
    xmax, ymax, zmax = vs.max(axis=0)

    w, l, h = spec["w"], spec["l"], spec["h"]
    y_align = spec.get("y_align", "bottom")
    if xmin < 0.039 or xmax > w - 0.039:
        errors.append(f"{name}: X bounds [{xmin:.3f}, {xmax:.3f}] outside [0.04..{w-0.04:.2f}]")
    if zmin < 0.039 or zmax > l - 0.039:
        errors.append(f"{name}: Z bounds [{zmin:.3f}, {zmax:.3f}] outside [0.04..{l-0.04:.2f}]")
    if y_align == "top":
        if ymin < 0.0 or ymax > h + 1e-4:
            errors.append(f"{name}: Y bounds [{ymin:.3f}, {ymax:.3f}] outside [0.00..{h:.2f}]")
    else:
        if ymin < -1e-4 or ymin > 0.005 or ymax > h - 0.039:
            errors.append(f"{name}: Y bounds [{ymin:.3f}, {ymax:.3f}] outside [0.00..{h-0.04:.2f}]")

    if uv_bad > 0:
        errors.append(f"{name}: {uv_bad} UVs outside [{UV_MIN}, {UV_MAX}]")

    neg_vols = 0
    for sname, tris in submeshes.items():
        if not tris:
            continue
        arr = np.asarray(tris, dtype=np.int32)
        p0, p1, p2 = vs[arr[:, 0]], vs[arr[:, 1]], vs[arr[:, 2]]
        vol = float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2))) / 6.0)
        if vol < -1e-7:
            neg_vols += 1
            errors.append(f"{name}: submesh '{sname}' negative signed volume {vol:.6f}")

    return errors, (xmin, xmax, ymin, ymax, zmin, zmax), len(verts), tri_count, neg_vols


def load_material_colors():
    colors = {}
    for mname, props in MATERIALS.items():
        tp = os.path.join(TEX_DIR, f"{props['tex']}.png")
        if os.path.exists(tp):
            img = np.asarray(Image.open(tp).convert("RGB"), dtype=np.float32) / 255.0
            colors[mname] = img.mean(axis=(0, 1))
        else:
            colors[mname] = np.array([0.65, 0.68, 0.72], dtype=np.float32)
    return colors


def render_prop_cell(parts, spec, mat_colors, cell_w=300, cell_h=300):
    """Fast orthographic-style 3D painter renderer with 1x1x1 ref cube & 1.8m player outline."""
    w, l, h = spec["w"], spec["l"], spec["h"]
    img = Image.new("RGB", (cell_w, cell_h), (23, 27, 36))
    draw = ImageDraw.Draw(img)

    # Isometric-ish 3/4 camera looking from front-right-above
    yaw = math.radians(-34)
    pitch = math.radians(20)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)

    # Reference objects sit to the LEFT of the prop (negative X)
    # Prop spans [0..w, 0..h, 0..l]
    # Place 1x1x1 cube at x=[-1.15..-0.15], z=[0..1], y=[0..1]
    # Place 1.8m player outline at x=[-1.05..-0.25] centered in front? Better: cube at x=[-1.18..-0.28], player silhouette right beside prop at x=[w+0.12..w+0.62]
    cx = (w * 0.5) - 0.1
    cy_mid = max(h, 1.8) * 0.48
    cz = l * 0.5

    total_span_x = w + 1.9
    total_span_y = max(h, 1.95) + 0.35
    scale = min((cell_w - 40) / (total_span_x * 1.15), (cell_h - 68) / (total_span_y * 1.08))

    def project(pt):
        dx, dy, dz = pt[0] - cx, pt[1] - cy_mid, pt[2] - cz
        rx = dx * cy - dz * sy
        rz = dx * sy + dz * cy
        ry = dy * cp - rz * sp
        depth = dy * sp + rz * cp
        sx = cell_w * 0.5 + rx * scale
        sy_px = cell_h * 0.52 - ry * scale + 10
        return sx, sy_px, depth

    # Draw subtle ground grid covering the prop footprint + reference area
    def line3d(a, b, color, width=1):
        pa, pb = project(a), project(b)
        draw.line([(pa[0], pa[1]), (pb[0], pb[1])], fill=color, width=width)

    gx_min, gx_max = -1, w + 1
    gz_min, gz_max = 0, max(l, 1)
    for gx in range(gx_min, gx_max + 1):
        line3d((gx, 0, gz_min), (gx, 0, gz_max), (42, 49, 64), 1)
    for gz in range(gz_min, gz_max + 1):
        line3d((gx_min, 0, gz), (gx_max, 0, gz), (42, 49, 64), 1)

    # Highlight prop footprint outline on floor
    fp_pts = [(0, 0, 0), (w, 0, 0), (w, 0, l), (0, 0, l)]
    for i in range(4):
        line3d(fp_pts[i], fp_pts[(i + 1) % 4], (64, 196, 255), 2)

    # Collect triangles from prop + 1x1x1 ref cube
    light = np.array([0.48, 0.78, -0.40], dtype=np.float32)
    light /= np.linalg.norm(light)
    tris = []

    for p in parts:
        base_c = mat_colors.get(p.material, np.array([0.65, 0.68, 0.72], dtype=np.float32))
        vs = p.verts
        for f in p.faces:
            i0, i1, i2 = f[0][0], f[1][0], f[2][0]
            p0, p1, p2 = vs[i0], vs[i1], vs[i2]
            pr0, pr1, pr2 = project(p0), project(p1), project(p2)
            depth = (pr0[2] + pr1[2] + pr2[2]) / 3.0
            e1 = np.subtract(p1, p0)
            e2 = np.subtract(p2, p0)
            n = np.cross(e1, e2)
            nl = np.linalg.norm(n)
            if nl > 1e-10:
                n = n / nl
            else:
                n = np.array([0.0, 1.0, 0.0])
            shade = 0.42 + 0.58 * max(0.0, float(np.dot(n, light)))
            rgb = tuple(int(max(0, min(255, c * shade * 255))) for c in base_c)
            tris.append((depth, [(pr0[0], pr0[1]), (pr1[0], pr1[1]), (pr2[0], pr2[1])], rgb, None))

    # Draw 1x1x1 reference cube to the left of the prop (x=[-1.1.. -0.1], y=[0..1], z=[0..1])
    x0, x1 = -1.10, -0.10
    z0, z1 = 0.0, 1.0
    cube_faces = [
        [(x0, 0, z0), (x1, 0, z0), (x1, 1, z0), (x0, 1, z0)],
        [(x0, 0, z1), (x1, 0, z1), (x1, 1, z1), (x0, 1, z1)],
        [(x0, 1, z0), (x1, 1, z0), (x1, 1, z1), (x0, 1, z1)],
        [(x0, 0, z0), (x0, 0, z1), (x0, 1, z1), (x0, 1, z0)],
        [(x1, 0, z0), (x1, 0, z1), (x1, 1, z1), (x1, 1, z0)],
    ]
    for cf in cube_faces:
        prs = [project(q) for q in cf]
        depth = sum(q[2] for q in prs) / 4.0 + 0.05
        tris.append((depth, [(q[0], q[1]) for q in prs], (54, 64, 82), (110, 130, 160)))

    # Painter's algorithm sort (far -> near)
    tris.sort(key=lambda t: t[0], reverse=True)
    for _, poly, fill, outline in tris:
        draw.polygon(poly, fill=fill, outline=outline)

    # Draw 1.8m player silhouette outline to the right of the prop
    player_x = w + 0.42
    player_z = l * 0.5
    p_col = (255, 196, 61)
    def box_wire(bx0, bx1, by0, by1, bz0, bz1):
        corners = [
            (bx0, by0, bz0), (bx1, by0, bz0), (bx1, by1, bz0), (bx0, by1, bz0),
            (bx0, by0, bz1), (bx1, by0, bz1), (bx1, by1, bz1), (bx0, by1, bz1),
        ]
        edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
        for a, b in edges:
            line3d(corners[a], corners[b], p_col, 1)

    # Legs (0..0.72m), torso (0.72..1.40m), head (1.40..1.80m)
    box_wire(player_x - 0.16, player_x + 0.16, 0.0, 0.72, player_z - 0.10, player_z + 0.10)
    box_wire(player_x - 0.20, player_x + 0.20, 0.72, 1.40, player_z - 0.12, player_z + 0.12)
    box_wire(player_x - 0.18, player_x + 0.18, 1.40, 1.80, player_z - 0.18, player_z + 0.18)

    # Labels
    try:
        font_sm = ImageFont.truetype("arial.ttf", 12)
        font_xs = ImageFont.truetype("arial.ttf", 10)
    except Exception:
        font_sm = ImageFont.load_default()
        font_xs = font_sm

    # Cube label
    lbl_c = project((-0.60, 1.12, 0.5))
    draw.text((lbl_c[0] - 12, lbl_c[1] - 8), "1m³", fill=(165, 185, 220), font=font_xs)
    # Player label
    lbl_p = project((player_x, 1.90, player_z))
    draw.text((lbl_p[0] - 14, lbl_p[1] - 8), "1.8m", fill=p_col, font=font_xs)

    return img


def main():
    builders = collect_builders()
    all_names = list(MULTIBLOCK_SPECS.keys())
    print(f"Upgrading {len(all_names)} props to real-world multi-block scale...")

    built = {}
    mapblocks_lines = []
    all_errors = []
    total_verts = 0
    total_tris = 0

    for name in all_names:
        spec = MULTIBLOCK_SPECS[name]
        w, l, h = spec["w"], spec["l"], spec["h"]
        parts = builders[name]()
        parts, bounds = apply_multiblock_transform(name, parts)
        built[name] = parts

        export_prop(name, parts, MATERIALS, OT_ASSETS)
        write_multiblock_assets(name)

        errs, vbounds, nv, nt, nneg = verify_obj_file(name, spec)
        all_errors.extend(errs)
        total_verts += nv
        total_tris += nt
        box16 = bounds_to_box16(vbounds, w, l, h)
        mapblocks_lines.append((name, w, l, h, box16))
        xmin, xmax, ymin, ymax, zmin, zmax = vbounds
        status = "OK" if not errs else f"ERR({len(errs)})"
        print(
            f"  [{status}] {name:24s} {w}x{l}x{h}  "
            f"X=[{xmin:.3f},{xmax:.3f}] Y=[{ymin:.3f},{ymax:.3f}] Z=[{zmin:.3f},{zmax:.3f}]  "
            f"box16={box16}  v={nv} t={nt}"
        )

    if all_errors:
        print("\nVERIFICATION ERRORS:")
        for e in all_errors:
            print("  ERROR:", e)
        sys.exit(1)

    print(f"\nALL {len(all_names)} props verified! 0 UV errors, 0 inverted faces, total verts={total_verts:,}, tris={total_tris:,}")
    print("\n--- MapBlocks.java vehicle(...) lines ---")
    for name, w, l, h, b in mapblocks_lines:
        print(f'        vehicle("{name}", {w}, {l}, {h}, new double[][] {{{{{b[0]}, {b[1]}, {b[2]}, {b[3]}, {b[4]}, {b[5]}}}}});')

    # Render showcase sheet
    print(f"\nRendering scale check sheet to {SHOWCASE_PATH} ...")
    mat_colors = load_material_colors()
    cols = 5
    rows = math.ceil(len(all_names) / cols)
    cw, ch = 320, 290
    pad = 16
    header_h = 84
    sheet_w = cols * cw + (cols + 1) * pad
    sheet_h = header_h + rows * (ch + 36) + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)

    try:
        font_title = ImageFont.truetype("arialbd.ttf", 26)
        font_sub = ImageFont.truetype("arial.ttf", 14)
        font_lbl = ImageFont.truetype("arialbd.ttf", 13)
        font_dim = ImageFont.truetype("arial.ttf", 11)
    except Exception:
        font_title = font_sub = font_lbl = font_dim = ImageFont.load_default()

    draw.text((pad, 16), "OperatorsTheater 26.3 — Real-World Multi-Block Prop Scale Check (25 Props)", fill=(240, 245, 255), font=font_title)
    draw.text(
        (pad, 52),
        "14 Tall (1×1×2)  |  10 Wide (2×1×1)  |  1 Large (2×2×2)  |  Gray cube = 1×1×1m ref  |  Gold wireframe = 1.8m player",
        fill=(155, 175, 205),
        font=font_sub,
    )

    for idx, name in enumerate(all_names):
        spec = MULTIBLOCK_SPECS[name]
        w, l, h = spec["w"], spec["l"], spec["h"]
        r = idx // cols
        c = idx % cols
        x = pad + c * (cw + pad)
        y = header_h + pad + r * (ch + 36 + pad)
        cell = render_prop_cell(built[name], spec, mat_colors, cw, ch)
        sheet.paste(cell, (x, y))
        draw.rectangle([x, y, x + cw, y + ch], outline=(52, 62, 82), width=1)
        dx, dy, dz = spec["target_size"]
        draw.text((x + 6, y + ch + 4), f"{name}", fill=(235, 242, 252), font=font_lbl)
        tag = f"{w}×{l}×{h}  ({dx:.2f}m W × {dy:.2f}m H × {dz:.2f}m D)"
        tag_col = (94, 210, 255) if h == 2 and w == 1 else ((125, 240, 170) if w == 2 and l == 1 else (255, 190, 95))
        draw.text((x + 6, y + ch + 20), tag, fill=tag_col, font=font_dim)

    os.makedirs(os.path.dirname(SHOWCASE_PATH), exist_ok=True)
    sheet.save(SHOWCASE_PATH)
    print(f"Saved {SHOWCASE_PATH} ({sheet.width}x{sheet.height})")


if __name__ == "__main__":
    main()
