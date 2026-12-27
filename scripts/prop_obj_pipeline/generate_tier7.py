#!/usr/bin/env python3
"""
Generate, register (assets/data/lang), verify, and render a full 24-prop showcase sheet
for Tier 7 — 24 brand-new sleek MODERN OperatorsTheater MC 26.3 NeoForge OBJ props.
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
from props_tier7_modern import TIER7_MODERN_PROPS

RES_ROOT = r"H:\Minecraft Projects\OperatorsTheater\version-26.3\src\main\resources"
OT_ASSETS = os.path.join(RES_ROOT, "assets", "ot")
OT_DATA = os.path.join(RES_ROOT, "data", "ot")
TEX_DIR = os.path.join(OT_ASSETS, "textures", "block", "prop_obj")
OBJ_DIR = os.path.join(OT_ASSETS, "models", "block", "prop_obj")
MODEL_DIR = os.path.join(OT_ASSETS, "models", "block")
BS_DIR = os.path.join(OT_ASSETS, "blockstates")
ITEM_DIR = os.path.join(OT_ASSETS, "items")
LOOT_DIR = os.path.join(OT_DATA, "loot_table", "blocks")
LANG_PATH = os.path.join(OT_ASSETS, "lang", "en_us.json")

SHOWCASE_PATH = r"C:\Users\casey\.gemini\antigravity\brain\a879349a-595d-4cec-abc7-2be3ac0ae7cf\ot_tier7_modern_props_showcase.png"
PILOT_SCRIPT = r"C:\Users\casey\.gemini\antigravity\brain\a879349a-595d-4cec-abc7-2be3ac0ae7cf\obj_pilot\generate_and_render_pilot.py"

ACRONYMS = {"ev": "EV", "lcd": "LCD", "wifi": "Wi-Fi", "aframe": "A-Frame", "escooter": "E-Scooter"}


def human_name(pid):
    return " ".join(ACRONYMS.get(w, w.capitalize()) for w in pid.split("_"))


def write_registration_files(all_names):
    os.makedirs(BS_DIR, exist_ok=True)
    os.makedirs(ITEM_DIR, exist_ok=True)
    os.makedirs(LOOT_DIR, exist_ok=True)

    for name in all_names:
        bs = {
            "variants": {
                "facing=north": {"model": f"ot:block/{name}"},
                "facing=east": {"model": f"ot:block/{name}", "y": 90},
                "facing=south": {"model": f"ot:block/{name}", "y": 180},
                "facing=west": {"model": f"ot:block/{name}", "y": 270},
            }
        }
        with open(os.path.join(BS_DIR, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(bs, f, separators=(",", ":"))

        item = {"model": {"type": "minecraft:model", "model": f"ot:block/{name}"}}
        with open(os.path.join(ITEM_DIR, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(item, f, separators=(",", ":"))

        loot = {
            "type": "minecraft:block",
            "pools": [
                {
                    "rolls": 1,
                    "entries": [{"type": "minecraft:item", "name": f"ot:{name}"}],
                    "conditions": [{"condition": "minecraft:survives_explosion"}],
                }
            ],
        }
        with open(os.path.join(LOOT_DIR, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(loot, f, separators=(",", ":"))

    lang = json.load(open(LANG_PATH, encoding="utf-8"))
    for name in all_names:
        lang[f"block.ot.{name}"] = human_name(name)
    lang_sorted = dict(sorted(lang.items()))
    with open(LANG_PATH, "w", encoding="utf-8") as f:
        json.dump(lang_sorted, f, indent=2, ensure_ascii=False)
        f.write("\n")


def verify_all(all_names):
    errors = []
    stats = []
    lang = json.load(open(LANG_PATH, encoding="utf-8"))

    for name in all_names:
        json_path = os.path.join(MODEL_DIR, f"{name}.json")
        obj_path = os.path.join(OBJ_DIR, f"{name}.obj")
        mtl_path = os.path.join(OBJ_DIR, f"{name}.mtl")
        bs_path = os.path.join(BS_DIR, f"{name}.json")
        item_path = os.path.join(ITEM_DIR, f"{name}.json")
        loot_path = os.path.join(LOOT_DIR, f"{name}.json")

        for label, path in [
            ("model JSON", json_path), ("OBJ", obj_path), ("MTL", mtl_path),
            ("blockstate", bs_path), ("item JSON", item_path), ("loot table", loot_path),
        ]:
            if not os.path.exists(path):
                errors.append(f"{name}: missing {label}")
        if f"block.ot.{name}" not in lang:
            errors.append(f"{name}: missing lang entry block.ot.{name}")
        if not os.path.exists(json_path) or not os.path.exists(obj_path) or not os.path.exists(mtl_path):
            continue

        mj = json.load(open(json_path, encoding="utf-8"))
        if mj.get("loader") != "neoforge:obj":
            errors.append(f"{name}: loader != neoforge:obj")
        if mj.get("flip_v") is not True:
            errors.append(f"{name}: flip_v != true")
        texs = mj.get("textures", {})
        if "particle" not in texs:
            errors.append(f"{name}: missing particle key")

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
                errors.append(f"{name}: mtl {mname} map_Kd={ref} not #key")
                continue
            key = ref[1:]
            if key not in texs:
                errors.append(f"{name}: mtl key #{key} missing in JSON textures")

        for tk, tv in texs.items():
            if tv.startswith("ot:block/"):
                rel = tv[len("ot:block/"):].replace("/", os.sep)
                pp = os.path.join(OT_ASSETS, "textures", "block", rel + ".png")
                if not os.path.exists(pp):
                    errors.append(f"{name}: missing texture PNG {pp}")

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
                ps = line.split()
                verts.append((float(ps[1]), float(ps[2]), float(ps[3])))
            elif line.startswith("vt "):
                ps = line.split()
                u, v = float(ps[1]), float(ps[2])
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


def load_pilot_renderer():
    spec = importlib.util.spec_from_file_location("pilot_mod", PILOT_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render_showcase(built_parts, all_names):
    pilot = load_pilot_renderer()
    tex_images = {}
    for k, m in MATERIALS.items():
        tp = os.path.join(TEX_DIR, f"{m['tex']}.png")
        if os.path.exists(tp):
            arr = np.asarray(Image.open(tp).convert("RGBA"), dtype=np.float32) / 255.0
            tex_images[k] = arr

    cols = 6
    rows = 4
    cw, ch = 220, 200
    pad = 12
    header_h = 74
    label_h = 22
    canvas_w = cols * cw + (cols + 1) * pad
    canvas_h = header_h + rows * (ch + label_h + pad) + pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), (18, 22, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        f_title = ImageFont.truetype("arialbd.ttf", 28)
        f_sub = ImageFont.truetype("arial.ttf", 14)
        f_lbl = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        f_title = f_sub = f_lbl = ImageFont.load_default()

    draw.text((pad, 14), "OperatorsTheater 26.3 — Tier 7 Sleek Modern OBJ Props (All 24 Props)",
              fill=(238, 242, 248), font=f_title)
    draw.text((pad, 48), "Anodized aluminum, matte charcoal, smoked glass & crisp UI LEDs  |  UVs strictly in [0.004, 0.996]  |  Positive signed volume on every submesh",
              fill=(136, 186, 214), font=f_sub)

    mats_compat = {k: {**v, "tex_key": k} for k, v in MATERIALS.items()}
    for idx, name in enumerate(all_names):
        r, c = divmod(idx, cols)
        x = pad + c * (cw + pad)
        y = header_h + r * (ch + label_h + pad)
        tris = pilot.parts_to_render_tris(built_parts[name], tex_images, mats_compat)
        cam = (-1.38, 1.20, -1.56)
        tgt = (0.50, 0.44, 0.50)
        if name in ("digital_arrival_sign", "router_wifi_wall"):
            cam = (-1.18, 0.88, -1.35)
            tgt = (0.50, 0.62, 0.55)
        img = pilot.render_scene(tris, width=cw, height=ch, cam_pos=cam, target=tgt)
        sheet.paste(img, (x, y))
        draw.text((x + 4, y + ch + 3), human_name(name), fill=(214, 224, 236), font=f_lbl)

    os.makedirs(os.path.dirname(SHOWCASE_PATH), exist_ok=True)
    sheet.save(SHOWCASE_PATH)
    print(f"Saved showcase sheet: {SHOWCASE_PATH} ({canvas_w}x{canvas_h})")


def main():
    print("Generating Tier 7 modern procedural textures...")
    generate_all_textures(TEX_DIR)

    built_parts = {}
    all_names = list(TIER7_MODERN_PROPS.keys())
    print(f"Building and exporting {len(all_names)} brand-new Tier 7 modern OBJ props...")
    for name, fn in TIER7_MODERN_PROPS.items():
        parts = fn()
        built_parts[name] = parts
        rep = export_prop(name, parts, MATERIALS, OT_ASSETS)
        if rep["negative_volume_parts"]:
            print(f"  WARN {name}: negative volume parts: {rep['negative_volume_parts']}")

    print("Writing blockstates, items, loot tables, and en_us.json entries...")
    write_registration_files(all_names)

    print(f"\nVerifying ALL {len(all_names)} Tier 7 props...")
    errors, stats = verify_all(all_names)
    total_verts = sum(s[1] for s in stats)
    total_tris = sum(s[2] for s in stats)
    print(f"Verified {len(stats)} props | Total verts={total_verts:,} | Total tris={total_tris:,}")
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors[:50]:
            print("  -", e)
        sys.exit(1)
    print("ALL INVARIANTS PASSED: 0 errors, all UVs in [0.004, 0.996], 0 inverted faces, all PNGs & registration JSONs present.")

    print("\nRendering 24-prop showcase sheet...")
    render_showcase(built_parts, all_names)


if __name__ == "__main__":
    main()
