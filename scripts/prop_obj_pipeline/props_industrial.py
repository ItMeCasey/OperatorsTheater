"""Industrial / Military / Storage single-block OBJ props (25 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def _drum_profile(h=0.96, r=0.335):
    return [
        (r - 0.015, 0.0), (r + 0.014, 0.012), (r + 0.014, 0.042), (r, 0.058),
        (r, h * 0.30), (r + 0.020, h * 0.32), (r + 0.020, h * 0.35), (r, h * 0.37),
        (r, h * 0.63), (r + 0.020, h * 0.65), (r + 0.020, h * 0.68), (r, h * 0.70),
        (r, h - 0.055), (r + 0.016, h - 0.038), (r + 0.016, h), (r - 0.012, h),
        (r - 0.018, h - 0.032), (0.0, h - 0.032),
    ]


def build_drum(mat, name_prefix="drum"):
    parts = [
        make_lathe(f"{name_prefix}_body", mat, _drum_profile(0.96, 0.335), n_seg=28, cap_top=False),
        make_tube("bung_large", "steel", (0.39, 0.925, 0.44), (0.39, 0.965, 0.44), 0.038, n_seg=14),
        make_tube("bung_small", "chrome", (0.61, 0.925, 0.56), (0.61, 0.960, 0.56), 0.022, n_seg=12),
    ]
    return parts


def build_burn_barrel():
    prof = _drum_profile(0.90, 0.335)[:-1] + [(0.31, 0.87), (0.31, 0.55), (0.0, 0.55)]
    parts = [
        make_lathe("barrel", "rust", prof, n_seg=28, cap_top=False),
        make_lathe("soot_rim", "soot", [(0.336, 0.78), (0.352, 0.86), (0.348, 0.905), (0.320, 0.905)], n_seg=28, cap_top=False),
        make_sphere("ember_bed", "ember", (0.50, 0.58, 0.50), 0.27, 0.09, 0.27, n_lat=8, n_lon=14),
    ]
    # Vent holes modeled as dark recessed spots near bottom
    for i in range(6):
        a = i * math.tau / 6.0
        px, pz = 0.5 + 0.338 * math.cos(a), 0.5 + 0.338 * math.sin(a)
        parts.append(make_sphere(f"vent_{i}", "soot", (px, 0.16, pz), 0.032, 0.032, 0.032, n_lat=6, n_lon=10))
    return parts


def build_fallen_drum():
    parts = build_drum("rust", "fallen")
    for p in parts:
        p.rotate_z(math.pi * 0.5, pivot=(0.5, 0.48, 0.5))
        p.translate(0.0, -0.14, 0.0)
    return parts


def build_wooden_barrel():
    prof = [
        (0.30, 0.0), (0.335, 0.14), (0.372, 0.34), (0.382, 0.50),
        (0.372, 0.66), (0.335, 0.86), (0.30, 1.0), (0.27, 1.0), (0.27, 0.96), (0.0, 0.96)
    ]
    parts = [make_lathe("staves", "wood_dark", prof, n_seg=28, cap_top=False)]
    # 4 iron barrel hoops
    for i, (y, r) in enumerate([(0.08, 0.328), (0.29, 0.372), (0.71, 0.372), (0.92, 0.328)]):
        parts.append(make_lathe(f"hoop_{i}", "iron", [(r - 0.008, y - 0.028), (r + 0.008, y - 0.028), (r + 0.008, y + 0.028), (r - 0.008, y + 0.028)], n_seg=28, cap_bottom=False, cap_top=False))
    parts.append(make_tube("bung", "wood", (0.50, 0.95, 0.36), (0.50, 0.985, 0.36), 0.026, n_seg=10))
    return parts


def build_gas_cylinders():
    parts = [
        make_beveled_box("rack_base", "iron", 0.10, 0.0, 0.32, 0.90, 0.04, 0.86, bevel=0.01),
        make_beveled_box("rack_back", "iron", 0.12, 0.03, 0.82, 0.88, 0.62, 0.86, bevel=0.01),
        make_beveled_box("strap", "steel_dark", 0.10, 0.44, 0.36, 0.90, 0.50, 0.85, bevel=0.008),
    ]
    specs = [
        ("blue", 0.25, 0.59, 0.125, 0.84),
        ("green", 0.51, 0.62, 0.125, 0.89),
        ("red", 0.76, 0.57, 0.115, 0.76),
    ]
    for i, (mat, cx, cz, r, h) in enumerate(specs):
        prof = [
            (r * 0.92, 0.03), (r, 0.06), (r, h - 0.16),
            (r * 0.94, h - 0.09), (r * 0.72, h - 0.04), (r * 0.36, h), (r * 0.24, h + 0.02),
        ]
        parts.append(make_lathe(f"tank_{i}", mat, prof, n_seg=22, center=(cx, 0.0, cz)))
        # Protective steel collar + brass valve + gauge
        parts.append(make_hollow_ring(f"collar_{i}", "steel_dark", (cx, h - 0.01, cz), r * 0.40, r * 0.52, 0.085, n_seg=18))
        parts.append(make_tube(f"valve_{i}", "brass", (cx, h + 0.01, cz), (cx, h + 0.095, cz), 0.022, n_seg=10))
        parts.append(make_torus(f"wheel_{i}", "steel_dark", (cx, h + 0.098, cz), 0.042, 0.009, n_major=14, n_minor=6, axis="y"))
    return parts


def build_cable_reel():
    parts = [
        # Two wooden flanges
        make_lathe("flange_bot", "pallet_wood", [(0.45, 0.0), (0.45, 0.075), (0.43, 0.085), (0.09, 0.085)], n_seg=28),
        make_lathe("flange_top", "pallet_wood", [(0.45, 0.915), (0.45, 0.99), (0.43, 1.0), (0.09, 1.0)], n_seg=28),
        # Center spindle hole ring
        make_hollow_ring("bore_top", "iron", (0.50, 0.96, 0.50), 0.06, 0.11, 0.045, n_seg=18),
        # Coiled black cable rings
        *[make_torus(f"coil_{i}", "cable", (0.50, 0.13 + i * 0.082, 0.50), 0.30, 0.048, n_major=24, n_minor=10, axis="y") for i in range(10)],
    ]
    return parts


def build_tire_stack():
    parts = []
    for i, (cx, cz, y) in enumerate([(0.50, 0.50, 0.125), (0.52, 0.48, 0.37), (0.48, 0.52, 0.615)]):
        parts.append(make_torus(f"tire_{i}", "tire", (cx, y, cz), 0.29, 0.135, n_major=28, n_minor=14, axis="y", flatten_y=0.92, tread_amp=0.009))
        parts.append(make_hollow_ring(f"rim_{i}", "steel_dark", (cx, y - 0.06, cz), 0.14, 0.18, 0.12, n_seg=20))
    return parts


def build_tire_pile():
    parts = [
        make_torus("tire_1", "tire", (0.34, 0.125, 0.36), 0.27, 0.125, n_major=26, n_minor=12, axis="y", flatten_y=0.92, tread_amp=0.008),
        make_torus("tire_2", "tire", (0.66, 0.125, 0.64), 0.27, 0.125, n_major=26, n_minor=12, axis="y", flatten_y=0.92, tread_amp=0.008),
    ]
    t3 = make_torus("tire_3", "tire", (0.50, 0.31, 0.48), 0.27, 0.125, n_major=26, n_minor=12, axis="y", flatten_y=0.92, tread_amp=0.008)
    t3.rotate_x(0.35, pivot=(0.50, 0.31, 0.48))
    parts.append(t3)
    return parts


def build_dirty_ibc_tote():
    parts = [
        # Pallet base
        make_beveled_box("pallet", "steel_dark", 0.04, 0.0, 0.04, 0.96, 0.10, 0.96, bevel=0.014),
        # Translucent inner poly tank
        make_beveled_box("tank", "ibc_tank", 0.08, 0.09, 0.08, 0.92, 0.91, 0.92, bevel=0.075, segs=3),
        # Top cap
        make_tube("cap", "red", (0.50, 0.90, 0.50), (0.50, 0.97, 0.50), 0.095, n_seg=18),
        # Front spigot valve
        make_tube("valve_body", "steel_dark", (0.50, 0.19, 0.02), (0.50, 0.19, 0.12), 0.045, n_seg=14),
        make_beveled_box("valve_hdl", "red", 0.44, 0.23, 0.03, 0.56, 0.26, 0.07, bevel=0.006),
    ]
    # Horizontal galvanized cage rings
    for i, y in enumerate([0.16, 0.42, 0.68, 0.90]):
        for s_name, p0, p1 in [
            ("n", (0.06, y, 0.06), (0.94, y, 0.06)),
            ("s", (0.06, y, 0.94), (0.94, y, 0.94)),
            ("w", (0.06, y, 0.06), (0.06, y, 0.94)),
            ("e", (0.94, y, 0.06), (0.94, y, 0.94)),
        ]:
            parts.append(make_tube(f"cage_h_{i}_{s_name}", "galvanized", p0, p1, 0.014, n_seg=8))
    # Vertical cage bars
    for k in (0.06, 0.35, 0.65, 0.94):
        for s_name, p0, p1 in [
            ("n", (k, 0.09, 0.06), (k, 0.92, 0.06)),
            ("s", (k, 0.09, 0.94), (k, 0.92, 0.94)),
            ("w", (0.06, 0.09, k), (0.06, 0.92, k)),
            ("e", (0.94, 0.09, k), (0.94, 0.92, k)),
        ]:
            parts.append(make_tube(f"cage_v_{k}_{s_name}", "galvanized", p0, p1, 0.014, n_seg=8))
    return parts


def build_electrical_cabinet():
    return [
        make_beveled_box("body", "steel_dark", 0.05, 0.0, 0.25, 0.95, 0.98, 0.98, bevel=0.024, segs=2),
        make_beveled_box("door", "steel", 0.09, 0.05, 0.225, 0.91, 0.93, 0.265, bevel=0.015, segs=2),
        make_beveled_box("handle", "iron", 0.78, 0.42, 0.195, 0.84, 0.58, 0.235, bevel=0.008),
        make_face_plate("hazard", "warning_sign", 0.38, 0.60, 0.215, 0.62, 0.82, 0.228),
        # Louver vents
        *[make_beveled_box(f"vent_{i}", "iron", 0.20, 0.12 + i * 0.06, 0.218, 0.80, 0.15 + i * 0.06, 0.232, bevel=0.004) for i in range(4)],
        # Conduit pipes on top
        make_tube("cond_1", "galvanized", (0.28, 0.96, 0.60), (0.28, 1.0, 0.60), 0.032, n_seg=12),
        make_tube("cond_2", "galvanized", (0.72, 0.96, 0.60), (0.72, 1.0, 0.60), 0.032, n_seg=12),
    ]


def build_control_panel():
    poly = [
        (0.0, 0.20), (0.0, 0.94),
        (0.96, 0.94), (0.96, 0.56),
        (0.56, 0.18), (0.46, 0.18),
    ]
    return [
        make_beveled_box("plinth", "iron", 0.06, 0.0, 0.18, 0.94, 0.07, 0.94, bevel=0.012),
        make_prism_x("console", "steel_dark", poly, 0.06, 0.94),
        make_face_plate("face", "panel_face", 0.12, 0.56, 0.175, 0.88, 0.92, 0.22),
        make_beveled_box("desk_lip", "steel", 0.08, 0.48, 0.16, 0.92, 0.54, 0.52, bevel=0.012),
        make_sphere("estop", "red", (0.80, 0.56, 0.28), 0.042, 0.028, 0.042, n_lat=8, n_lon=12),
    ]


def build_valve():
    parts = [
        make_tube("wall_flange", "iron", (0.50, 0.50, 0.90), (0.50, 0.50, 0.995), 0.16, 0.16, n_seg=20),
        make_tube("pipe", "steel_dark", (0.50, 0.50, 0.48), (0.50, 0.50, 0.92), 0.075, n_seg=18),
        make_tube("stem", "brass", (0.50, 0.50, 0.28), (0.50, 0.50, 0.52), 0.038, n_seg=14),
        make_torus("wheel", "red", (0.50, 0.50, 0.30), 0.26, 0.034, n_major=28, n_minor=12, axis="z"),
        make_tube("nut", "chrome", (0.50, 0.50, 0.24), (0.50, 0.50, 0.33), 0.055, n_seg=6, smooth=False),
    ]
    for i in range(4):
        a = i * math.pi * 0.5
        parts.append(make_tube(f"spoke_{i}", "red", (0.50, 0.50, 0.30),
                               (0.50 + 0.25 * math.cos(a), 0.50 + 0.25 * math.sin(a), 0.30), 0.018, n_seg=10))
    return parts


def build_ammo_crates():
    return [
        make_beveled_box("crate1", "ammo_stencil", 0.05, 0.0, 0.10, 0.54, 0.34, 0.90, bevel=0.016),
        make_beveled_box("lid1", "olive", 0.04, 0.32, 0.09, 0.55, 0.38, 0.91, bevel=0.012),
        make_beveled_box("latch1", "steel_dark", 0.24, 0.24, 0.08, 0.35, 0.34, 0.12, bevel=0.005),
        make_beveled_box("crate2", "ammo_stencil", 0.56, 0.0, 0.24, 0.96, 0.32, 0.86, bevel=0.016),
        make_beveled_box("lid2", "olive", 0.55, 0.30, 0.23, 0.97, 0.36, 0.87, bevel=0.012),
        make_beveled_box("crate3", "ammo_stencil", 0.22, 0.37, 0.26, 0.78, 0.62, 0.78, bevel=0.016),
        make_beveled_box("lid3", "olive", 0.21, 0.60, 0.25, 0.79, 0.66, 0.79, bevel=0.012),
    ]


def build_wooden_crate():
    parts = [make_beveled_box("core", "wood", 0.06, 0.06, 0.06, 0.94, 0.94, 0.94, bevel=0.016)]
    # 12 outer frame beams
    t = 0.085
    for x in (0.02, 0.98 - t):
        for z in (0.02, 0.98 - t):
            parts.append(make_beveled_box(f"post_{x:.2f}_{z:.2f}", "wood_dark", x, 0.0, z, x + t, 0.99, z + t, bevel=0.008))
    for y in (0.0, 0.99 - t):
        for z in (0.02, 0.98 - t):
            parts.append(make_beveled_box(f"rail_x_{y:.2f}_{z:.2f}", "wood_dark", 0.02, y, z, 0.98, y + t, z + t, bevel=0.008))
        for x in (0.02, 0.98 - t):
            parts.append(make_beveled_box(f"rail_z_{y:.2f}_{x:.2f}", "wood_dark", x, y, 0.02, x + t, y + t, 0.98, bevel=0.008))
    return parts


def build_cardboard_boxes():
    return [
        make_beveled_box("box_lg", "cardboard", 0.08, 0.0, 0.14, 0.64, 0.44, 0.88, bevel=0.014),
        make_beveled_box("box_sm", "cardboard", 0.62, 0.0, 0.34, 0.94, 0.30, 0.78, bevel=0.012),
        make_beveled_box("box_top", "cardboard", 0.18, 0.435, 0.24, 0.58, 0.78, 0.74, bevel=0.014).rotate_y(0.18, (0.38, 0.6, 0.49)),
    ]


def build_artillery_shells():
    parts = [
        make_beveled_box("rack_low", "pallet_wood", 0.04, 0.0, 0.04, 0.96, 0.09, 0.96, bevel=0.012),
    ]
    prof = [
        (0.105, 0.09), (0.11, 0.12), (0.10, 0.14), (0.10, 0.52),
        (0.096, 0.64), (0.080, 0.74), (0.048, 0.83), (0.018, 0.88), (0.0, 0.89)
    ]
    for i, (cx, cz) in enumerate([(0.26, 0.26), (0.74, 0.26), (0.26, 0.74), (0.74, 0.74), (0.50, 0.50)]):
        parts.append(make_lathe(f"casing_{i}", "brass", [(0.105, 0.09), (0.10, 0.42)], n_seg=20, center=(cx, 0.0, cz)))
        parts.append(make_lathe(f"warhead_{i}", "olive", [(0.10, 0.415), (0.096, 0.62), (0.075, 0.74), (0.036, 0.84), (0.0, 0.88)], n_seg=20, center=(cx, 0.0, cz), cap_top=False))
        parts.append(make_lathe(f"fuze_{i}", "steel", [(0.025, 0.84), (0.018, 0.89), (0.0, 0.90)], n_seg=12, center=(cx, 0.0, cz), cap_top=False))
    return parts


def build_drum_pallet():
    parts = [
        make_beveled_box("deck", "pallet_wood", 0.03, 0.09, 0.03, 0.97, 0.14, 0.97, bevel=0.01),
        make_beveled_box("skid_l", "pallet_wood", 0.05, 0.0, 0.05, 0.18, 0.095, 0.95, bevel=0.008),
        make_beveled_box("skid_m", "pallet_wood", 0.435, 0.0, 0.05, 0.565, 0.095, 0.95, bevel=0.008),
        make_beveled_box("skid_r", "pallet_wood", 0.82, 0.0, 0.05, 0.95, 0.095, 0.95, bevel=0.008),
    ]
    for i, (cx, cz, mat) in enumerate([(0.29, 0.29, "blue"), (0.71, 0.29, "blue"), (0.29, 0.71, "green"), (0.71, 0.71, "yellow")]):
        parts.append(make_lathe(f"mini_drum_{i}", mat, [(0.19, 0.135), (0.195, 0.15), (0.19, 0.42), (0.20, 0.44), (0.19, 0.46), (0.19, 0.72), (0.20, 0.74), (0.19, 0.76), (0.19, 0.94)], n_seg=22, center=(cx, 0.0, cz)))
    return parts


def build_brick_pallet():
    return [
        make_beveled_box("deck", "pallet_wood", 0.03, 0.08, 0.03, 0.97, 0.13, 0.97, bevel=0.01),
        make_beveled_box("skid_l", "pallet_wood", 0.05, 0.0, 0.05, 0.17, 0.085, 0.95, bevel=0.008),
        make_beveled_box("skid_m", "pallet_wood", 0.44, 0.0, 0.05, 0.56, 0.085, 0.95, bevel=0.008),
        make_beveled_box("skid_r", "pallet_wood", 0.83, 0.0, 0.05, 0.95, 0.085, 0.95, bevel=0.008),
        make_beveled_box("bricks_main", "brick", 0.07, 0.125, 0.07, 0.93, 0.79, 0.93, bevel=0.018),
        make_beveled_box("strap_1", "steel_dark", 0.30, 0.12, 0.06, 0.33, 0.80, 0.94, bevel=0.004),
        make_beveled_box("strap_2", "steel_dark", 0.67, 0.12, 0.06, 0.70, 0.80, 0.94, bevel=0.004),
    ]


def build_cinder_blocks():
    parts = []
    specs = [
        (0.06, 0.0, 0.14, 0.48, 0.24, 0.42),
        (0.52, 0.0, 0.16, 0.94, 0.24, 0.44),
        (0.08, 0.0, 0.50, 0.50, 0.24, 0.78),
        (0.52, 0.0, 0.52, 0.94, 0.24, 0.80),
        (0.28, 0.235, 0.26, 0.70, 0.475, 0.54),
    ]
    for i, (x0, y0, z0, x1, y1, z1) in enumerate(specs):
        parts.append(make_beveled_box(f"block_{i}", "concrete_dark", x0, y0, z0, x1, y1, z1, bevel=0.012))
    return parts


def build_firewood_pile():
    parts = []
    rows = [(0.11, 4, 0.11), (0.28, 3, 0.105), (0.45, 2, 0.10)]
    idx = 0
    for y, count, r in rows:
        start_x = 0.5 - (count - 1) * 0.115
        for k in range(count):
            cx = start_x + k * 0.23
            parts.append(make_tube(f"log_{idx}", "bark", (cx, y, 0.12), (cx, y, 0.88), r, r * 0.96, n_seg=12))
            parts.append(make_tube(f"end_n_{idx}", "heartwood", (cx, y, 0.11), (cx, y, 0.13), r * 0.88, n_seg=12))
            parts.append(make_tube(f"end_s_{idx}", "heartwood", (cx, y, 0.87), (cx, y, 0.89), r * 0.85, n_seg=12))
            idx += 1
    return parts


def build_buffer_stop():
    return [
        make_beveled_box("rail_l", "rust", 0.14, 0.0, 0.04, 0.24, 0.08, 0.96, bevel=0.008),
        make_beveled_box("rail_r", "rust", 0.76, 0.0, 0.04, 0.86, 0.08, 0.96, bevel=0.008),
        make_tube("strut_fl", "red", (0.19, 0.06, 0.14), (0.19, 0.72, 0.56), 0.045, n_seg=10),
        make_tube("strut_fr", "red", (0.81, 0.06, 0.14), (0.81, 0.72, 0.56), 0.045, n_seg=10),
        make_tube("strut_bl", "red", (0.19, 0.06, 0.88), (0.19, 0.72, 0.56), 0.045, n_seg=10),
        make_tube("strut_br", "red", (0.81, 0.06, 0.88), (0.81, 0.72, 0.56), 0.045, n_seg=10),
        make_beveled_box("beam", "hazard", 0.04, 0.54, 0.44, 0.96, 0.78, 0.62, bevel=0.018),
        make_tube("buf_l", "iron", (0.20, 0.66, 0.34), (0.20, 0.66, 0.46), 0.09, n_seg=16),
        make_tube("buf_r", "iron", (0.80, 0.66, 0.34), (0.80, 0.66, 0.46), 0.09, n_seg=16),
    ]


def build_workbench():
    return [
        # Heavy wooden top
        make_beveled_box("top", "wood", 0.02, 0.84, 0.06, 0.98, 0.95, 0.94, bevel=0.018, segs=2),
        # Lower shelf
        make_beveled_box("shelf", "pallet_wood", 0.08, 0.22, 0.12, 0.92, 0.27, 0.88, bevel=0.01),
        # 4 steel legs
        make_beveled_box("leg_fl", "steel_dark", 0.06, 0.0, 0.10, 0.14, 0.86, 0.18, bevel=0.01),
        make_beveled_box("leg_fr", "steel_dark", 0.86, 0.0, 0.10, 0.94, 0.86, 0.18, bevel=0.01),
        make_beveled_box("leg_bl", "steel_dark", 0.06, 0.0, 0.82, 0.14, 0.86, 0.90, bevel=0.01),
        make_beveled_box("leg_br", "steel_dark", 0.86, 0.0, 0.82, 0.94, 0.86, 0.90, bevel=0.01),
        # Small bench vise on front right
        make_beveled_box("vise", "blue", 0.72, 0.94, 0.14, 0.88, 1.0, 0.30, bevel=0.01),
        make_tube("vise_bar", "chrome", (0.70, 0.97, 0.10), (0.90, 0.97, 0.10), 0.01, n_seg=8),
    ]


def build_conveyor():
    parts = [
        # Side frame rails
        make_beveled_box("rail_l", "steel_dark", 0.02, 0.56, 0.0, 0.12, 0.76, 1.0, bevel=0.012),
        make_beveled_box("rail_r", "steel_dark", 0.88, 0.56, 0.0, 0.98, 0.76, 1.0, bevel=0.012),
        # Belt deck
        make_beveled_box("belt", "belt", 0.11, 0.64, 0.02, 0.89, 0.75, 0.98, bevel=0.016),
        # 4 support legs
        make_beveled_box("leg_fl", "iron", 0.04, 0.0, 0.08, 0.12, 0.58, 0.16, bevel=0.008),
        make_beveled_box("leg_fr", "iron", 0.88, 0.0, 0.08, 0.96, 0.58, 0.16, bevel=0.008),
        make_beveled_box("leg_bl", "iron", 0.04, 0.0, 0.84, 0.12, 0.58, 0.92, bevel=0.008),
        make_beveled_box("leg_br", "iron", 0.88, 0.0, 0.84, 0.96, 0.58, 0.92, bevel=0.008),
    ]
    # Steel rollers
    for i in range(5):
        z = 0.10 + i * 0.20
        parts.append(make_tube(f"roller_{i}", "galvanized", (0.10, 0.70, z), (0.90, 0.70, z), 0.048, n_seg=14))
    return parts


INDUSTRIAL_PROPS = {
    "blue_drum": lambda: build_drum("blue", "blue_drum"),
    "green_drum": lambda: build_drum("green", "green_drum"),
    "yellow_drum": lambda: build_drum("yellow", "yellow_drum"),
    "burn_barrel": build_burn_barrel,
    "fallen_drum": build_fallen_drum,
    "wooden_barrel": build_wooden_barrel,
    "gas_cylinders": build_gas_cylinders,
    "cable_reel": build_cable_reel,
    "tire_pile": build_tire_pile,
    "tire_stack": build_tire_stack,
    "dirty_ibc_tote": build_dirty_ibc_tote,
    "electrical_cabinet": build_electrical_cabinet,
    "control_panel": build_control_panel,
    "valve": build_valve,
    "ammo_crates": build_ammo_crates,
    "wooden_crate": build_wooden_crate,
    "cardboard_boxes": build_cardboard_boxes,
    "artillery_shells": build_artillery_shells,
    "drum_pallet": build_drum_pallet,
    "brick_pallet": build_brick_pallet,
    "cinder_blocks": build_cinder_blocks,
    "firewood_pile": build_firewood_pile,
    "buffer_stop": build_buffer_stop,
    "workbench": build_workbench,
    "conveyor": build_conveyor,
}
