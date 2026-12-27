#!/usr/bin/env python3
"""
Generate, verify, and render BEFORE/AFTER showcase for ALL single-block OBJ props
in OperatorsTheater (MC 26.3 NeoForge).
"""

import importlib.util
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from core import export_prop, UV_MIN, UV_MAX
from textures import MATERIALS, generate_all_textures
from props_street import STREET_PROPS
from props_industrial import INDUSTRIAL_PROPS
from props_interior import INTERIOR_PROPS

OT_ASSETS = r"H:\Minecraft Projects\OperatorsTheater\version-26.3\src\main\resources\assets\ot"
TEX_DIR = os.path.join(OT_ASSETS, "textures", "block", "prop_obj")
OBJ_DIR = os.path.join(OT_ASSETS, "models", "block", "prop_obj")
MODEL_DIR = os.path.join(OT_ASSETS, "models", "block")
BEFORE_SNAP_DIR = r"C:\Users\casey\.gemini\antigravity\brain\f1d739f7-db8e-4ad1-ac03-475e58fc8225\scratch\before_models"
SHOWCASE_PATH = r"C:\Users\casey\.gemini\antigravity\brain\a879349a-595d-4cec-abc7-2be3ac0ae7cf\ot_all_props_before_after.png"
PILOT_SCRIPT = r"C:\Users\casey\.gemini\antigravity\brain\a879349a-595d-4cec-abc7-2be3ac0ae7cf\obj_pilot\generate_and_render_pilot.py"


def load_pilot_renderer():
    spec = importlib.util.spec_from_file_location("pilot_mod", PILOT_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify_all_props(all_names):
    errors = []
    stats = []
    for name in all_names:
        json_path = os.path.join(MODEL_DIR, f"{name}.json")
        obj_path = os.path.join(OBJ_DIR, f"{name}.obj")
        mtl_path = os.path.join(OBJ_DIR, f"{name}.mtl")
        if not os.path.exists(json_path):
            errors.append(f"{name}: missing model JSON")
            continue
        if not os.path.exists(obj_path) or not os.path.exists(mtl_path):
            errors.append(f"{name}: missing OBJ or MTL")
            continue

        mj = json.load(open(json_path, encoding="utf-8"))
        if mj.get("loader") != "neoforge:obj":
            errors.append(f"{name}: loader != neoforge:obj")
        if mj.get("flip_v") is not True:
            errors.append(f"{name}: flip_v != true")
        texs = mj.get("textures", {})
        if "particle" not in texs:
            errors.append(f"{name}: missing particle key")

        # Parse MTL
        mtl_mats = {}
        cur = None
        for line in open(mtl_path, encoding="utf-8"):
            line = line.strip()
            if line.startswith("newmtl "):
                cur = line.split(None, 1)[1]
                mtl_mats[cur] = None
            elif line.startswith("map_Kd ") and cur:
                mtl_mats[cur] = line.split(None, 1)[1]

        for mname, ref in mtl_mats.items():
            if not ref or not ref.startswith("#"):
                errors.append(f"{name}: mtl {mname} map_Kd={ref} not a #key ref")
                continue
            key = ref[1:]
            if key not in texs:
                errors.append(f"{name}: mtl key #{key} missing in JSON textures")

        # Check all referenced PNGs exist
        for tk, tv in texs.items():
            if tv.startswith("ot:block/"):
                rel = tv[len("ot:block/"):].replace("/", os.sep)
                pp = os.path.join(OT_ASSETS, "textures", "block", rel + ".png")
                if not os.path.exists(pp):
                    errors.append(f"{name}: missing texture PNG {pp}")

        # Parse OBJ for UVs, usemtl, and per-submesh signed volume
        verts = []
        uv_lo = [1e9, 1e9]
        uv_hi = [-1e9, -1e9]
        cur_name = None
        cur_faces = []
        sub_count = 0
        tri_count = 0
        neg_parts = []
        used_mtls = set()

        def flush_sub():
            nonlocal cur_name, cur_faces, sub_count, tri_count
            if not cur_faces:
                return
            sub_count += 1
            tri_count += len(cur_faces)
            vol = 0.0
            for i0, i1, i2 in cur_faces:
                p0 = np.asarray(verts[i0], dtype=np.float64)
                p1 = np.asarray(verts[i1], dtype=np.float64)
                p2 = np.asarray(verts[i2], dtype=np.float64)
                vol += float(np.dot(p0, np.cross(p1, p2))) / 6.0
            if vol <= 0.0:
                neg_parts.append((cur_name, vol))
            cur_faces = []

        for line in open(obj_path, encoding="utf-8"):
            if line.startswith("o "):
                flush_sub()
                cur_name = line.strip()[2:]
            elif line.startswith("usemtl "):
                used_mtls.add(line.strip()[7:])
            elif line.startswith("v "):
                parts = line.split()
                verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif line.startswith("vt "):
                parts = line.split()
                u, v = float(parts[1]), float(parts[2])
                uv_lo[0] = min(uv_lo[0], u)
                uv_lo[1] = min(uv_lo[1], v)
                uv_hi[0] = max(uv_hi[0], u)
                uv_hi[1] = max(uv_hi[1], v)
            elif line.startswith("f "):
                toks = line.split()[1:]
                idx = [int(t.split("/")[0]) - 1 for t in toks]
                if len(idx) == 3:
                    cur_faces.append((idx[0], idx[1], idx[2]))
                elif len(idx) == 4:
                    cur_faces.append((idx[0], idx[1], idx[2]))
                    cur_faces.append((idx[0], idx[2], idx[3]))
        flush_sub()

        if uv_lo[0] < UV_MIN - 1e-4 or uv_lo[1] < UV_MIN - 1e-4 or uv_hi[0] > UV_MAX + 1e-4 or uv_hi[1] > UV_MAX + 1e-4:
            errors.append(f"{name}: UV out of bounds min={uv_lo} max={uv_hi}")
        if neg_parts:
            errors.append(f"{name}: negative/zero volume submeshes: {neg_parts[:3]}")
        for um in used_mtls:
            if um not in mtl_mats:
                errors.append(f"{name}: usemtl {um} not defined in MTL")

        stats.append((name, len(verts), tri_count, sub_count, uv_lo, uv_hi))
    return errors, stats


def render_before_after(showcase_props, built_parts, tex_images):
    pilot = load_pilot_renderer()
    cols = 6
    rows = 3  # 18 props total
    cw, ch = 260, 220
    pad = 14
    header_h = 68
    canvas_w = cols * (cw * 2 + 12) + (cols + 1) * pad
    # Actually 3 columns of (BEFORE | AFTER) pairs x 6 rows = 18 props, super crisp!
    pcols = 3
    prows = (len(showcase_props) + pcols - 1) // pcols
    pair_w = cw * 2 + 6
    canvas_w = pcols * pair_w + (pcols + 1) * pad
    canvas_h = header_h + prows * (ch + 30) + pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), (24, 27, 32))
    draw = ImageDraw.Draw(sheet)
    try:
        f_title = ImageFont.truetype("arialbd.ttf", 28)
        f_sub = ImageFont.truetype("arial.ttf", 14)
        f_lbl = ImageFont.truetype("arialbd.ttf", 15)
        f_tag = ImageFont.truetype("arialbd.ttf", 11)
    except Exception:
        f_title = f_sub = f_lbl = f_tag = ImageFont.load_default()

    draw.text((pad, 16), "OperatorsTheater 26.3 — Single-Block Props: BEFORE (Minecraft JSON) vs AFTER (neoforge:obj)",
              fill=(238, 242, 246), font=f_title)
    draw.text((pad, 48), "All 65 single-block props converted  |  Beveled, curved, smooth-normal OBJs  |  UVs in [0.004, 0.996]  |  0 inverted faces",
              fill=(152, 166, 182), font=f_sub)

    for idx, name in enumerate(showcase_props):
        r = idx // pcols
        c = idx % pcols
        x0 = pad + c * (pair_w + pad)
        y0 = header_h + r * (ch + 30)

        # Label bar
        draw.text((x0 + 4, y0), name.replace("_", " ").title(), fill=(224, 232, 240), font=f_lbl)
        y_img = y0 + 22

        # BEFORE
        before_json = os.path.join(BEFORE_SNAP_DIR, f"{name}.json")
        before_tex = os.path.join(OT_ASSETS, "textures", "block", f"{name}.png")
        if os.path.exists(before_json) and os.path.exists(before_tex):
            btris = pilot.load_mc_block_json_tris(before_json, before_tex)
            bimg = pilot.render_scene(btris, width=cw, height=ch, cam_pos=(-1.35, 1.18, -1.55), target=(0.5, 0.44, 0.5))
        else:
            bimg = Image.new("RGB", (cw, ch), (40, 42, 48))
        sheet.paste(bimg, (x0, y_img))
        draw.rectangle([x0 + 6, y_img + 6, x0 + 64, y_img + 22], fill=(168, 52, 48))
        draw.text((x0 + 12, y_img + 8), "BEFORE", fill=(255, 255, 255), font=f_tag)

        # AFTER
        mats_compat = {k: {**v, "tex_key": k} for k, v in MATERIALS.items()}
        atris = pilot.parts_to_render_tris(built_parts[name], tex_images, mats_compat)
        aimg = pilot.render_scene(atris, width=cw, height=ch, cam_pos=(-1.35, 1.18, -1.55), target=(0.5, 0.44, 0.5))
        sheet.paste(aimg, (x0 + cw + 6, y_img))
        draw.rectangle([x0 + cw + 12, y_img + 6, x0 + cw + 62, y_img + 22], fill=(42, 138, 86))
        draw.text((x0 + cw + 18, y_img + 8), "AFTER", fill=(255, 255, 255), font=f_tag)

    sheet.save(SHOWCASE_PATH)
    print(f"Saved showcase sheet: {SHOWCASE_PATH} ({canvas_w}x{canvas_h})")


def main():
    print("Generating shared procedural textures...")
    generate_all_textures(TEX_DIR)

    all_builders = {}
    all_builders.update(STREET_PROPS)
    all_builders.update(INDUSTRIAL_PROPS)
    all_builders.update(INTERIOR_PROPS)

    built_parts = {}
    print(f"Building and exporting {len(all_builders)} single-block OBJ props...")
    for name, fn in all_builders.items():
        parts = fn()
        built_parts[name] = parts
        rep = export_prop(name, parts, MATERIALS, OT_ASSETS)
        if rep["negative_volume_parts"]:
            print(f"  WARN {name}: negative volume parts: {rep['negative_volume_parts']}")

    all_65 = ["park_bench", "trash_bin"] + list(all_builders.keys())
    print(f"\nVerifying ALL {len(all_65)} props (including pilot park_bench & trash_bin)...")
    errors, stats = verify_all_props(all_65)
    total_verts = sum(s[1] for s in stats)
    total_tris = sum(s[2] for s in stats)
    print(f"Verified {len(stats)} props | Total verts={total_verts:,} | Total tris={total_tris:,}")
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("ALL INVARIANTS PASSED: 0 errors, all UVs in [0.004, 0.996], 0 inverted faces, all PNGs present.")

    # Load texture images for software renderer (float32 RGBA [0..1])
    tex_images = {}
    for mname, props in MATERIALS.items():
        tp = os.path.join(TEX_DIR, f"{props['tex']}.png")
        if os.path.exists(tp):
            tex_images[mname] = np.asarray(Image.open(tp).convert("RGBA"), dtype=np.float32) / 255.0

    showcase = [
        "bollard", "traffic_cone", "wheelie_bin",
        "concrete_barrier", "trash_bags", "turnstile",
        "street_lamp", "flood_light", "blue_drum",
        "wooden_barrel", "gas_cylinders", "tire_stack",
        "valve", "armchair", "wooden_chair",
        "toilet", "washing_machine", "television",
    ]
    print("\nRendering BEFORE & AFTER showcase sheet...")
    render_before_after(showcase, built_parts, tex_images)


if __name__ == "__main__":
    main()
