"""Tier 4 — Factory, Harbor, Dam & Quarry Industrial OBJ props (14 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def build_generator_portable():
    parts = [
        # Tubular roll cage frame
        *[make_tube(f"post_{x}_{z}", "iron", (x, 0.03, z), (x, 0.68, z), 0.022, n_seg=10)
          for x in (0.14, 0.86) for z in (0.24, 0.76)],
        *[make_tube(f"top_x_{z}", "iron", (0.14, 0.68, z), (0.86, 0.68, z), 0.022, n_seg=10) for z in (0.24, 0.76)],
        *[make_tube(f"top_z_{x}", "iron", (x, 0.68, 0.24), (x, 0.68, 0.76), 0.022, n_seg=10) for x in (0.14, 0.86)],
        *[make_tube(f"bot_x_{z}", "iron", (0.14, 0.08, z), (0.86, 0.08, z), 0.022, n_seg=10) for z in (0.24, 0.76)],
        *[make_tube(f"bot_z_{x}", "iron", (x, 0.08, 0.24), (x, 0.08, 0.76), 0.022, n_seg=10) for x in (0.14, 0.86)],
        # Rubber feet
        *[make_tube(f"foot_{x}_{z}", "rubber", (x, 0.0, z), (x, 0.08, z), 0.032, n_seg=10)
          for x in (0.16, 0.84) for z in (0.26, 0.74)],
        # Top yellow diesel tank + fuel cap
        make_beveled_box("fuel_tank", "yellow", 0.18, 0.48, 0.27, 0.82, 0.66, 0.73, bevel=0.022, segs=3),
        make_lathe("fuel_cap", "iron", [(0.048, 0.65), (0.048, 0.695), (0.04, 0.705)], n_seg=14, center=(0.34, 0.0, 0.50)),
        # Engine block + cylindrical alternator
        make_beveled_box("engine", "steel_dark", 0.24, 0.14, 0.30, 0.60, 0.46, 0.70, bevel=0.02),
        make_tube("alternator", "steel", (0.58, 0.29, 0.50), (0.80, 0.29, 0.50), 0.125, n_seg=20),
        # Exhaust muffler cylinder on rear
        make_tube("muffler", "rust", (0.26, 0.42, 0.76), (0.58, 0.42, 0.76), 0.068, n_seg=16),
        make_tube("exhaust_tip", "iron", (0.56, 0.42, 0.76), (0.64, 0.52, 0.78), 0.026, n_seg=10),
        # Front control face panel
        make_beveled_box("ctrl_box", "iron", 0.20, 0.18, 0.215, 0.54, 0.46, 0.27, bevel=0.01),
        make_face_plate("ctrl_face", "panel_face", 0.23, 0.21, 0.208, 0.51, 0.43, 0.222),
    ]
    return parts


def build_welder_cart():
    parts = [
        # Lower steel deck plate
        make_beveled_box("deck", "steel_dark", 0.18, 0.12, 0.16, 0.82, 0.17, 0.86, bevel=0.012),
        # Rear axle & two large rubber wheels
        make_tube("axle", "steel", (0.12, 0.14, 0.76), (0.88, 0.14, 0.76), 0.018, n_seg=12),
        make_torus("wheel_l", "tire", (0.14, 0.14, 0.76), 0.11, 0.032, n_major=20, n_minor=10, axis="x"),
        make_torus("wheel_r", "tire", (0.86, 0.14, 0.76), 0.11, 0.032, n_major=20, n_minor=10, axis="x"),
        # Front swivel casters
        make_torus("caster_l", "rubber", (0.24, 0.055, 0.24), 0.04, 0.016, n_major=14, n_minor=8, axis="x"),
        make_torus("caster_r", "rubber", (0.76, 0.055, 0.24), 0.04, 0.016, n_major=14, n_minor=8, axis="x"),
        # Red MIG welder machine box
        make_beveled_box("welder", "red", 0.22, 0.16, 0.18, 0.78, 0.60, 0.56, bevel=0.02, segs=3),
        make_face_plate("welder_face", "panel_face", 0.26, 0.24, 0.172, 0.74, 0.54, 0.19),
        # Shield gas cylinder strapped on rear
        make_lathe("tank", "green", [(0.115, 0.16), (0.115, 0.78), (0.095, 0.86), (0.045, 0.90), (0.032, 0.93)], n_seg=22, center=(0.50, 0.0, 0.71)),
        make_tube("valve", "brass", (0.50, 0.92, 0.71), (0.50, 0.98, 0.71), 0.024, n_seg=10),
        make_torus("strap", "iron", (0.50, 0.52, 0.71), 0.12, 0.012, n_major=20, n_minor=8, axis="y"),
        # Push handle bar
        make_polyline_tube("handle", "steel_dark", [
            (0.22, 0.58, 0.56), (0.22, 0.78, 0.86), (0.78, 0.78, 0.86), (0.78, 0.58, 0.56)
        ], 0.018, n_seg=10),
        # Coiled welding lead hose on side
        make_torus("hose_1", "cable", (0.19, 0.42, 0.36), 0.11, 0.014, n_major=20, n_minor=8, axis="x"),
        make_torus("hose_2", "cable", (0.175, 0.42, 0.36), 0.095, 0.013, n_major=20, n_minor=8, axis="x"),
    ]
    return parts


def build_pallet_jack():
    parts = [
        # Twin yellow hydraulic forks
        make_beveled_box("fork_l", "yellow", 0.18, 0.045, 0.04, 0.36, 0.105, 0.74, bevel=0.012),
        make_beveled_box("fork_r", "yellow", 0.64, 0.045, 0.04, 0.82, 0.105, 0.74, bevel=0.012),
        # Front load rollers under fork tips
        make_tube("roller_l", "rubber", (0.21, 0.036, 0.14), (0.33, 0.036, 0.14), 0.036, n_seg=14),
        make_tube("roller_r", "rubber", (0.67, 0.036, 0.14), (0.79, 0.036, 0.14), 0.036, n_seg=14),
        # Rear bridge & hydraulic pump housing
        make_beveled_box("bridge", "yellow", 0.18, 0.08, 0.66, 0.82, 0.24, 0.82, bevel=0.016),
        make_lathe("pump_cyl", "steel_dark", [(0.08, 0.10), (0.08, 0.34), (0.055, 0.38)], n_seg=18, center=(0.50, 0.0, 0.80)),
        # Rear steer wheels
        make_torus("steer_l", "tire", (0.41, 0.08, 0.82), 0.062, 0.024, n_major=18, n_minor=8, axis="x"),
        make_torus("steer_r", "tire", (0.59, 0.08, 0.82), 0.062, 0.024, n_major=18, n_minor=8, axis="x"),
        # Angled pull tiller handle + loop grip
        make_tube("tiller", "steel_dark", (0.50, 0.32, 0.80), (0.50, 0.82, 0.92), 0.024, n_seg=12),
        make_polyline_tube("grip_loop", "iron", [
            (0.50, 0.82, 0.92), (0.38, 0.86, 0.93), (0.38, 0.94, 0.94),
            (0.62, 0.94, 0.94), (0.62, 0.86, 0.93), (0.50, 0.82, 0.92)
        ], 0.016, n_seg=10),
        make_beveled_box("trigger", "red", 0.45, 0.88, 0.925, 0.55, 0.905, 0.945, bevel=0.004),
    ]
    return parts


def build_forklift_forks_prop():
    parts = [
        # Wooden pallet base
        *[make_beveled_box(f"deck_b_{z}", "pallet_wood", 0.06, 0.095, z, 0.94, 0.13, z + 0.12, bevel=0.006)
          for z in (0.08, 0.25, 0.42, 0.59, 0.76)],
        *[make_beveled_box(f"runner_{x}", "pallet_wood", x, 0.0, 0.08, x + 0.08, 0.098, 0.88, bevel=0.006)
          for x in (0.08, 0.46, 0.84)],
        # Stacked wooden shipping crates with diagonal slats
        make_beveled_box("crate_l", "wood", 0.10, 0.125, 0.14, 0.54, 0.56, 0.58, bevel=0.014),
        make_beveled_box("crate_r", "cardboard", 0.56, 0.125, 0.16, 0.90, 0.48, 0.54, bevel=0.012),
        make_beveled_box("crate_b", "wood_dark", 0.14, 0.125, 0.59, 0.84, 0.62, 0.88, bevel=0.016),
        make_beveled_box("crate_top", "cardboard", 0.22, 0.555, 0.22, 0.68, 0.86, 0.62, bevel=0.014),
        # Banding straps
        make_beveled_box("strap_1", "steel_dark", 0.30, 0.122, 0.135, 0.33, 0.565, 0.585, bevel=0.002),
        make_beveled_box("strap_2", "steel_dark", 0.44, 0.552, 0.215, 0.465, 0.865, 0.625, bevel=0.002),
    ]
    return parts


def build_oil_spill_tray():
    parts = [
        # Ribbed yellow steel containment pan
        make_beveled_box("pan_floor", "yellow", 0.06, 0.0, 0.06, 0.94, 0.045, 0.94, bevel=0.01),
        make_beveled_box("wall_f", "yellow", 0.06, 0.03, 0.06, 0.94, 0.18, 0.11, bevel=0.008),
        make_beveled_box("wall_b", "yellow", 0.06, 0.03, 0.89, 0.94, 0.18, 0.94, bevel=0.008),
        make_beveled_box("wall_l", "yellow", 0.06, 0.03, 0.10, 0.11, 0.18, 0.90, bevel=0.008),
        make_beveled_box("wall_r", "yellow", 0.89, 0.03, 0.10, 0.94, 0.18, 0.90, bevel=0.008),
        # Grate bars inside tray
        *[make_beveled_box(f"grate_{x}", "iron", x, 0.12, 0.11, x + 0.04, 0.15, 0.89, bevel=0.004)
          for x in (0.18, 0.32, 0.46, 0.60, 0.74)],
        # Small blue oil drum sitting on grate with hand pump
        make_lathe("drum", "blue", [
            (0.22, 0.145), (0.22, 0.36), (0.232, 0.375), (0.22, 0.39),
            (0.22, 0.60), (0.232, 0.615), (0.22, 0.63), (0.22, 0.82)
        ], n_seg=24, center=(0.48, 0.0, 0.50)),
        # Hand lever pump on drum top
        make_tube("pump_pipe", "chrome", (0.56, 0.80, 0.46), (0.56, 0.95, 0.46), 0.022, n_seg=12),
        make_tube("pump_spout", "steel", (0.56, 0.92, 0.46), (0.40, 0.88, 0.40), 0.014, n_seg=10),
        make_tube("pump_lever", "red", (0.56, 0.94, 0.46), (0.72, 0.97, 0.46), 0.012, n_seg=8),
    ]
    return parts


def build_pressure_gauge_stand():
    parts = [
        # Base plate + vertical manifold pipe
        make_lathe("base", "iron", [(0.22, 0.0), (0.22, 0.04), (0.16, 0.065), (0.08, 0.065)], n_seg=20),
        make_tube("riser", "steel_dark", (0.5, 0.05, 0.5), (0.5, 0.74, 0.5), 0.044, n_seg=18),
        # Horizontal manifold crossbar
        make_tube("manifold", "brass", (0.24, 0.68, 0.50), (0.76, 0.68, 0.50), 0.038, n_seg=16),
        # Valve handwheel on center
        make_torus("wheel", "red", (0.50, 0.50, 0.36), 0.10, 0.016, n_major=20, n_minor=8, axis="z"),
        make_tube("stem", "brass", (0.50, 0.50, 0.36), (0.50, 0.50, 0.48), 0.016, n_seg=10),
    ]
    # Twin circular analog pressure gauges
    for idx, gx in enumerate((0.32, 0.68)):
        parts.append(make_tube(f"g_stem_{idx}", "brass", (gx, 0.69, 0.50), (gx, 0.80, 0.50), 0.018, n_seg=10))
        parts.append(make_tube(f"g_case_{idx}", "steel", (gx, 0.84, 0.46), (gx, 0.84, 0.54), 0.105, n_seg=24))
        parts.append(make_tube(f"g_dial_{idx}", "cream", (gx, 0.84, 0.452), (gx, 0.84, 0.468), 0.088, n_seg=24))
        parts.append(make_beveled_box(f"g_ndl_{idx}", "red", gx - 0.008, 0.835, 0.446, gx + 0.008, 0.905, 0.458, bevel=0.002).rotate_z(-0.5 + idx * 1.1, pivot=(gx, 0.84, 0.452)))
    return parts


def build_toolbox_rolling():
    parts = [
        # 4 heavy caster wheels
        *[make_torus(f"wheel_{x}_{z}", "tire", (x, 0.06, z), 0.048, 0.018, n_major=16, n_minor=8, axis="x")
          for x in (0.18, 0.82) for z in (0.28, 0.72)],
        # Red rolling mechanic chest body
        make_beveled_box("body", "red", 0.12, 0.10, 0.22, 0.88, 0.84, 0.78, bevel=0.02, segs=3),
        # Black ribbed rubber top mat
        make_beveled_box("top_mat", "rubber", 0.13, 0.835, 0.23, 0.87, 0.87, 0.77, bevel=0.008),
        # Side chrome push handle
        make_tube("hdl_f", "chrome", (0.87, 0.74, 0.30), (0.95, 0.74, 0.30), 0.014, n_seg=8),
        make_tube("hdl_b", "chrome", (0.87, 0.74, 0.70), (0.95, 0.74, 0.70), 0.014, n_seg=8),
        make_tube("hdl_bar", "chrome", (0.95, 0.74, 0.28), (0.95, 0.74, 0.72), 0.017, n_seg=10),
    ]
    # 5 graduated drawers with chrome pulls
    for idx, (y0, y1) in enumerate([(0.68, 0.79), (0.56, 0.665), (0.43, 0.545), (0.29, 0.415), (0.14, 0.275)]):
        parts.append(make_beveled_box(f"drw_{idx}", "red", 0.16, y0, 0.20, 0.84, y1, 0.23, bevel=0.008))
        parts.append(make_beveled_box(f"pull_{idx}", "chrome", 0.22, (y0 + y1) * 0.5 + 0.01, 0.184, 0.78, (y0 + y1) * 0.5 + 0.032, 0.206, bevel=0.004))
    return parts


def build_workbench_vise():
    parts = [
        # Heavy oak/steel shop bench base
        make_beveled_box("top", "oak_warm", 0.06, 0.44, 0.14, 0.94, 0.54, 0.86, bevel=0.014),
        *[make_beveled_box(f"leg_{x}_{z}", "steel_dark", x - 0.04, 0.0, z - 0.04, x + 0.04, 0.45, z + 0.04, bevel=0.006)
          for x in (0.14, 0.86) for z in (0.22, 0.78)],
        make_beveled_box("shelf", "steel", 0.12, 0.14, 0.20, 0.88, 0.18, 0.80, bevel=0.008),
        # Cast-iron machinist vise bolted on top
        make_lathe("vise_base", "blue", [(0.16, 0.535), (0.16, 0.575), (0.12, 0.59)], n_seg=20, center=(0.50, 0.0, 0.48)),
        make_beveled_box("jaw_fixed", "blue", 0.34, 0.58, 0.44, 0.66, 0.74, 0.66, bevel=0.014),
        make_beveled_box("jaw_slide", "blue", 0.36, 0.59, 0.26, 0.64, 0.73, 0.38, bevel=0.014),
        make_beveled_box("pad_1", "steel", 0.36, 0.69, 0.425, 0.64, 0.735, 0.45, bevel=0.004),
        make_beveled_box("pad_2", "steel", 0.36, 0.69, 0.37, 0.64, 0.735, 0.395, bevel=0.004),
        # Anvil horn rear extension
        make_beveled_box("anvil_horn", "steel", 0.42, 0.60, 0.64, 0.58, 0.68, 0.78, bevel=0.018),
        # Lead screw & T-handle bar
        make_tube("screw", "chrome", (0.50, 0.63, 0.16), (0.50, 0.63, 0.28), 0.024, n_seg=12),
        make_tube("t_bar", "chrome", (0.34, 0.63, 0.175), (0.66, 0.63, 0.175), 0.012, n_seg=10),
        make_sphere("t_cap_l", "chrome", (0.34, 0.63, 0.175), 0.02, 0.02, 0.02, n_lat=6, n_lon=8),
        make_sphere("t_cap_r", "chrome", (0.66, 0.63, 0.175), 0.02, 0.02, 0.02, n_lat=6, n_lon=8),
    ]
    return parts


def build_life_ring_post():
    parts = [
        # Bolted pier post
        make_beveled_box("base", "steel_dark", 0.34, 0.0, 0.36, 0.66, 0.05, 0.66, bevel=0.01),
        make_tube("post", "white", (0.50, 0.04, 0.54), (0.50, 0.94, 0.54), 0.038, n_seg=16),
        make_beveled_box("cap", "navy", 0.44, 0.93, 0.48, 0.56, 0.98, 0.60, bevel=0.012),
        # Mounting cradle hooks
        make_beveled_box("hook_top", "steel_dark", 0.42, 0.78, 0.40, 0.58, 0.86, 0.54, bevel=0.008),
        # High-vis orange lifebuoy ring torus
        make_torus("ring", "orange", (0.50, 0.58, 0.42), 0.25, 0.068, n_major=28, n_minor=14, axis="z"),
        # 4 white reflective safety bands around ring
        *[make_beveled_box(f"band_{i}", "white",
                           0.50 + 0.25 * math.cos(a) - 0.06,
                           0.58 + 0.25 * math.sin(a) - 0.06,
                           0.345,
                           0.50 + 0.25 * math.cos(a) + 0.06,
                           0.58 + 0.25 * math.sin(a) + 0.06,
                           0.495, bevel=0.018).rotate_z(a, pivot=(0.50 + 0.25 * math.cos(a), 0.58 + 0.25 * math.sin(a), 0.42))
          for i, a in enumerate((0.4, math.pi * 0.5 + 0.4, math.pi + 0.4, math.pi * 1.5 + 0.4))],
    ]
    return parts


def build_mooring_bollard_heavy():
    parts = [
        # Heavy bolted dock base plate
        make_beveled_box("base_plate", "iron", 0.14, 0.0, 0.18, 0.86, 0.09, 0.82, bevel=0.022, segs=3),
        # 4 massive anchor bolts
        *[make_tube(f"bolt_{x}_{z}", "rust", (x, 0.07, z), (x, 0.14, z), 0.032, n_seg=6, smooth=False)
          for x in (0.24, 0.76) for z in (0.28, 0.72)],
        # Thick tapered cast-iron column
        make_lathe("column", "iron", [
            (0.22, 0.08), (0.19, 0.20), (0.175, 0.54), (0.22, 0.62), (0.24, 0.66)
        ], n_seg=24),
        # Heavy T-head dock cleat horns
        make_tube("horn", "iron", (0.12, 0.62, 0.50), (0.88, 0.62, 0.50), 0.105, n_seg=20),
        make_sphere("horn_l", "rust", (0.12, 0.62, 0.50), 0.095, 0.105, 0.105, n_lat=8, n_lon=14),
        make_sphere("horn_r", "rust", (0.88, 0.62, 0.50), 0.095, 0.105, 0.105, n_lat=8, n_lon=14),
        # Safety yellow top band
        make_lathe("cap_yellow", "yellow", [(0.23, 0.64), (0.23, 0.70), (0.18, 0.74), (0.08, 0.75)], n_seg=24),
    ]
    return parts


def build_buoy_chain_coil():
    parts = [
        # Layered organic heap of heavy anchor chain torus links
    ]
    for ring_idx, (y, r_ring, n_links, mat) in enumerate([
        (0.055, 0.32, 12, "rust"),
        (0.055, 0.18, 8, "iron"),
        (0.145, 0.26, 10, "iron"),
        (0.145, 0.12, 6, "rust"),
        (0.235, 0.18, 8, "rust"),
        (0.315, 0.11, 5, "iron"),
    ]):
        for i in range(n_links):
            th = math.tau * i / n_links + ring_idx * 0.35
            lx = 0.5 + r_ring * math.cos(th)
            lz = 0.5 + r_ring * math.sin(th)
            t = make_torus(f"lnk_{ring_idx}_{i}", mat, (lx, y, lz), 0.064, 0.024, n_major=14, n_minor=8,
                           axis="y" if (i % 2 == 0) else "x")
            t.rotate_y(th, pivot=(lx, y, lz))
            parts.append(t)
    return parts


def build_cargo_straps_rack():
    parts = [
        # Heavy steel A-frame storage rack
        make_beveled_box("foot_l", "steel_dark", 0.08, 0.0, 0.20, 0.18, 0.05, 0.80, bevel=0.008),
        make_beveled_box("foot_r", "steel_dark", 0.82, 0.0, 0.20, 0.92, 0.05, 0.80, bevel=0.008),
        make_tube("post_l", "steel_dark", (0.13, 0.04, 0.50), (0.13, 0.88, 0.50), 0.028, n_seg=12),
        make_tube("post_r", "steel_dark", (0.87, 0.04, 0.50), (0.87, 0.88, 0.50), 0.028, n_seg=12),
        make_tube("bar_hi", "steel", (0.11, 0.72, 0.50), (0.89, 0.72, 0.50), 0.022, n_seg=12),
        make_tube("bar_lo", "steel", (0.11, 0.36, 0.50), (0.89, 0.36, 0.50), 0.022, n_seg=12),
        # Lower timber dunnage planks
        make_beveled_box("dun_1", "pallet_wood", 0.14, 0.05, 0.24, 0.86, 0.13, 0.42, bevel=0.008),
        make_beveled_box("dun_2", "pallet_wood", 0.14, 0.05, 0.54, 0.86, 0.13, 0.74, bevel=0.008),
    ]
    # Rolled yellow & orange cargo ratchet straps
    for idx, (cx, mat) in enumerate([(0.26, "yellow"), (0.42, "orange"), (0.58, "yellow"), (0.74, "orange")]):
        parts.append(make_torus(f"coil_{idx}", mat, (cx, 0.72, 0.50), 0.11, 0.042, n_major=18, n_minor=8, axis="x"))
        parts.append(make_beveled_box(f"ratchet_{idx}", "steel", cx - 0.03, 0.33, 0.46, cx + 0.03, 0.41, 0.54, bevel=0.006))
    return parts


def build_concrete_pipe_small():
    parts = [
        # Two concrete saddle chocks so pipe rests naturally
        make_beveled_box("chock_l", "wood_dark", 0.12, 0.0, 0.14, 0.88, 0.10, 0.28, bevel=0.014),
        make_beveled_box("chock_r", "wood_dark", 0.12, 0.0, 0.72, 0.88, 0.10, 0.86, bevel=0.014),
        # Hollow beveled concrete drainage pipe section
        make_hollow_ring("pipe_body", "concrete", (0.50, 0.41, 0.10), 0.25, 0.35, 0.78, n_seg=28).rotate_x(math.pi * 0.5, pivot=(0.50, 0.41, 0.10)),
        # Bell socket flange collar at one end
        make_hollow_ring("pipe_bell", "concrete", (0.50, 0.41, 0.72), 0.34, 0.40, 0.18, n_seg=28).rotate_x(math.pi * 0.5, pivot=(0.50, 0.41, 0.72)),
        # Inner dark stain band
        make_hollow_ring("pipe_inner_rim", "concrete_dark", (0.50, 0.41, 0.095), 0.25, 0.28, 0.04, n_seg=28).rotate_x(math.pi * 0.5, pivot=(0.50, 0.41, 0.095)),
    ]
    return parts


def build_flood_barrier_sandbag():
    parts = []
    # Staggered organic sculpted burlap sandbags in 3 interlocking courses
    rows = [
        (0.085, [(0.26, 0.36), (0.74, 0.36), (0.26, 0.64), (0.74, 0.64)]),
        (0.24, [(0.50, 0.38), (0.19, 0.50), (0.81, 0.50), (0.50, 0.62)]),
        (0.39, [(0.31, 0.50), (0.69, 0.50)]),
    ]
    k = 0
    for cy, pts in rows:
        for cx, cz in pts:
            def _bag_deform(dx, dy, dz, seed=k):
                return 1.0 + 0.09 * math.sin(dx * 4.0 + seed) * math.cos(dz * 3.5 - seed) - 0.12 * (dy ** 2)
            parts.append(make_sphere(f"bag_{k}", "sandbag", (cx, cy, cz), 0.23, 0.095, 0.15, n_lat=8, n_lon=14, deform_fn=_bag_deform))
            k += 1
    return parts


TIER4_INDUSTRIAL_PROPS = {
    "generator_portable": build_generator_portable,
    "welder_cart": build_welder_cart,
    "pallet_jack": build_pallet_jack,
    "forklift_forks_prop": build_forklift_forks_prop,
    "oil_spill_tray": build_oil_spill_tray,
    "pressure_gauge_stand": build_pressure_gauge_stand,
    "toolbox_rolling": build_toolbox_rolling,
    "workbench_vise": build_workbench_vise,
    "life_ring_post": build_life_ring_post,
    "mooring_bollard_heavy": build_mooring_bollard_heavy,
    "buoy_chain_coil": build_buoy_chain_coil,
    "cargo_straps_rack": build_cargo_straps_rack,
    "concrete_pipe_small": build_concrete_pipe_small,
    "flood_barrier_sandbag": build_flood_barrier_sandbag,
}
