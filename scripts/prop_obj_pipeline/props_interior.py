"""Interior / Furniture / Natural single-block OBJ props (14 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def build_armchair():
    return [
        # Tapered wooden legs
        make_tube("leg_fl", "wood_dark", (0.18, 0.0, 0.18), (0.20, 0.14, 0.20), 0.032, 0.042, n_seg=12),
        make_tube("leg_fr", "wood_dark", (0.82, 0.0, 0.18), (0.80, 0.14, 0.20), 0.032, 0.042, n_seg=12),
        make_tube("leg_bl", "wood_dark", (0.18, 0.0, 0.82), (0.20, 0.14, 0.80), 0.032, 0.042, n_seg=12),
        make_tube("leg_br", "wood_dark", (0.82, 0.0, 0.82), (0.80, 0.14, 0.80), 0.032, 0.042, n_seg=12),
        # Lower apron base
        make_beveled_box("base", "fabric_slate", 0.09, 0.12, 0.10, 0.91, 0.34, 0.90, bevel=0.045, segs=3),
        # Plush seat cushion
        make_beveled_box("cushion", "fabric_slate", 0.21, 0.31, 0.10, 0.79, 0.48, 0.74, bevel=0.055, segs=3),
        # Rounded rolled armrests
        make_beveled_box("arm_l", "fabric_slate", 0.07, 0.28, 0.12, 0.24, 0.62, 0.88, bevel=0.055, segs=3),
        make_beveled_box("arm_r", "fabric_slate", 0.76, 0.28, 0.12, 0.93, 0.62, 0.88, bevel=0.055, segs=3),
        # Slightly angled cushioned backrest
        make_beveled_box("back", "fabric_slate", 0.09, 0.32, 0.68, 0.91, 0.96, 0.92, bevel=0.065, segs=3).rotate_x(0.08, pivot=(0.5, 0.40, 0.80)),
    ]


def build_wooden_chair():
    return [
        make_tube("leg_fl", "wood_dark", (0.23, 0.0, 0.23), (0.23, 0.44, 0.23), 0.032, 0.034, n_seg=12),
        make_tube("leg_fr", "wood_dark", (0.77, 0.0, 0.23), (0.77, 0.44, 0.23), 0.032, 0.034, n_seg=12),
        make_tube("leg_bl", "wood_dark", (0.23, 0.0, 0.76), (0.23, 0.98, 0.78), 0.032, 0.030, n_seg=12),
        make_tube("leg_br", "wood_dark", (0.77, 0.0, 0.76), (0.77, 0.98, 0.78), 0.032, 0.030, n_seg=12),
        # Contoured beveled seat
        make_beveled_box("seat", "wood", 0.19, 0.42, 0.19, 0.81, 0.48, 0.79, bevel=0.018, segs=2),
        # Cross stretchers
        make_tube("str_l", "wood_dark", (0.23, 0.16, 0.23), (0.23, 0.16, 0.76), 0.018, n_seg=8),
        make_tube("str_r", "wood_dark", (0.77, 0.16, 0.23), (0.77, 0.16, 0.76), 0.018, n_seg=8),
        # Back slats
        make_beveled_box("slat_hi", "wood", 0.24, 0.82, 0.74, 0.76, 0.96, 0.80, bevel=0.012, segs=2),
        make_beveled_box("slat_lo", "wood", 0.24, 0.62, 0.73, 0.76, 0.74, 0.79, bevel=0.012, segs=2),
    ]


def build_dining_table():
    return [
        make_beveled_box("top", "wood", 0.02, 0.85, 0.02, 0.98, 0.94, 0.98, bevel=0.022, segs=3),
        make_beveled_box("apron", "wood_dark", 0.09, 0.76, 0.09, 0.91, 0.87, 0.91, bevel=0.01),
        make_tube("leg_fl", "wood_dark", (0.12, 0.0, 0.12), (0.12, 0.84, 0.12), 0.036, 0.048, n_seg=14),
        make_tube("leg_fr", "wood_dark", (0.88, 0.0, 0.12), (0.88, 0.84, 0.12), 0.036, 0.048, n_seg=14),
        make_tube("leg_bl", "wood_dark", (0.12, 0.0, 0.88), (0.12, 0.84, 0.88), 0.036, 0.048, n_seg=14),
        make_tube("leg_br", "wood_dark", (0.88, 0.0, 0.88), (0.88, 0.84, 0.88), 0.036, 0.048, n_seg=14),
    ]


def build_coffee_table():
    return [
        make_beveled_box("top", "wood", 0.03, 0.52, 0.15, 0.97, 0.60, 0.85, bevel=0.022, segs=3),
        make_beveled_box("shelf", "wood_dark", 0.09, 0.18, 0.21, 0.91, 0.23, 0.79, bevel=0.01),
        make_tube("leg_fl", "iron", (0.09, 0.0, 0.21), (0.09, 0.54, 0.21), 0.028, n_seg=12),
        make_tube("leg_fr", "iron", (0.91, 0.0, 0.21), (0.91, 0.54, 0.21), 0.028, n_seg=12),
        make_tube("leg_bl", "iron", (0.09, 0.0, 0.79), (0.09, 0.54, 0.79), 0.028, n_seg=12),
        make_tube("leg_br", "iron", (0.91, 0.0, 0.79), (0.91, 0.54, 0.79), 0.028, n_seg=12),
    ]


def build_dresser():
    parts = [
        make_beveled_box("cabinet", "wood_dark", 0.04, 0.08, 0.24, 0.96, 0.94, 0.98, bevel=0.02, segs=2),
        make_beveled_box("top", "wood", 0.02, 0.92, 0.22, 0.98, 0.99, 0.99, bevel=0.016, segs=2),
        make_beveled_box("plinth", "wood_dark", 0.08, 0.0, 0.28, 0.92, 0.09, 0.95, bevel=0.008),
    ]
    for i, y in enumerate([0.14, 0.40, 0.66]):
        parts.append(make_beveled_box(f"drawer_{i}", "wood", 0.08, y, 0.215, 0.92, y + 0.22, 0.255, bevel=0.012, segs=2))
        parts.append(make_sphere(f"knob_l_{i}", "brass", (0.30, y + 0.11, 0.195), 0.024))
        parts.append(make_sphere(f"knob_r_{i}", "brass", (0.70, y + 0.11, 0.195), 0.024))
    return parts


def build_filing_cabinet():
    parts = [
        make_beveled_box("body", "steel_dark", 0.14, 0.0, 0.14, 0.86, 0.99, 0.98, bevel=0.02, segs=2),
    ]
    for i, y in enumerate([0.06, 0.36, 0.66]):
        parts.append(make_beveled_box(f"drawer_{i}", "steel", 0.18, y, 0.11, 0.82, y + 0.26, 0.155, bevel=0.012, segs=2))
        parts.append(make_beveled_box(f"pull_{i}", "chrome", 0.40, y + 0.14, 0.085, 0.60, y + 0.18, 0.125, bevel=0.006))
        parts.append(make_beveled_box(f"label_{i}", "white", 0.42, y + 0.20, 0.102, 0.58, y + 0.24, 0.116, bevel=0.003))
    return parts


def build_bunk_bed():
    return [
        # 4 corner posts
        make_tube("post_fl", "olive", (0.07, 0.0, 0.07), (0.07, 0.98, 0.07), 0.032, n_seg=12),
        make_tube("post_fr", "olive", (0.93, 0.0, 0.07), (0.93, 0.98, 0.07), 0.032, n_seg=12),
        make_tube("post_bl", "olive", (0.07, 0.0, 0.93), (0.07, 0.98, 0.93), 0.032, n_seg=12),
        make_tube("post_br", "olive", (0.93, 0.0, 0.93), (0.93, 0.98, 0.93), 0.032, n_seg=12),
        # Lower & upper frames + mattresses + pillows
        make_beveled_box("frame_lo", "olive", 0.05, 0.18, 0.05, 0.95, 0.25, 0.95, bevel=0.01),
        make_beveled_box("matt_lo", "fabric_olive", 0.08, 0.24, 0.08, 0.92, 0.36, 0.92, bevel=0.035, segs=3),
        make_beveled_box("pil_lo", "pillow", 0.18, 0.34, 0.72, 0.82, 0.43, 0.90, bevel=0.03, segs=3),
        make_beveled_box("frame_hi", "olive", 0.05, 0.68, 0.05, 0.95, 0.75, 0.95, bevel=0.01),
        make_beveled_box("matt_hi", "fabric_olive", 0.08, 0.74, 0.08, 0.92, 0.86, 0.92, bevel=0.035, segs=3),
        make_beveled_box("pil_hi", "pillow", 0.18, 0.84, 0.72, 0.82, 0.93, 0.90, bevel=0.03, segs=3),
        # Ladder on front left
        make_tube("lad_l", "steel_dark", (0.20, 0.0, 0.03), (0.20, 0.88, 0.03), 0.016, n_seg=8),
        make_tube("lad_r", "steel_dark", (0.40, 0.0, 0.03), (0.40, 0.88, 0.03), 0.016, n_seg=8),
        make_tube("rung_1", "steel_dark", (0.20, 0.24, 0.03), (0.40, 0.24, 0.03), 0.014, n_seg=8),
        make_tube("rung_2", "steel_dark", (0.20, 0.48, 0.03), (0.40, 0.48, 0.03), 0.014, n_seg=8),
        make_tube("rung_3", "steel_dark", (0.20, 0.72, 0.03), (0.40, 0.72, 0.03), 0.014, n_seg=8),
    ]


def build_toilet():
    return [
        # Porcelain pedestal base
        make_lathe("pedestal", "porcelain", [(0.19, 0.0), (0.17, 0.04), (0.145, 0.18), (0.185, 0.29), (0.245, 0.36)], n_seg=24, center=(0.50, 0.0, 0.42)),
        # Smooth oval bowl
        make_lathe("bowl", "porcelain", [(0.23, 0.30), (0.255, 0.40), (0.255, 0.44), (0.22, 0.44), (0.17, 0.32), (0.0, 0.32)], n_seg=24, center=(0.50, 0.0, 0.40), cap_top=False),
        # Seat ring
        make_torus("seat_ring", "white", (0.50, 0.445, 0.40), 0.195, 0.034, n_major=24, n_minor=12, axis="y", flatten_y=0.52),
        # Rear cistern tank + lid + chrome flush handle
        make_beveled_box("tank", "porcelain", 0.24, 0.38, 0.68, 0.76, 0.89, 0.98, bevel=0.036, segs=3),
        make_beveled_box("tank_lid", "porcelain", 0.22, 0.87, 0.66, 0.78, 0.94, 0.995, bevel=0.025, segs=3),
        make_beveled_box("flush_lever", "chrome", 0.26, 0.79, 0.64, 0.36, 0.825, 0.69, bevel=0.008),
    ]


def build_washbasin():
    return [
        # Wall-mounted curved porcelain basin
        make_lathe("basin_outer", "porcelain", [
            (0.06, 0.44), (0.12, 0.50), (0.25, 0.58), (0.31, 0.68), (0.31, 0.74), (0.25, 0.74), (0.19, 0.61), (0.05, 0.56)
        ], n_seg=24, center=(0.50, 0.0, 0.68), cap_top=False),
        # Back splash panel
        make_beveled_box("backsplash", "porcelain", 0.20, 0.68, 0.88, 0.80, 0.90, 0.995, bevel=0.024, segs=2),
        # Chrome P-trap drain pipe
        make_polyline_tube("drain", "chrome", [(0.50, 0.52, 0.68), (0.50, 0.30, 0.68), (0.50, 0.26, 0.80), (0.50, 0.30, 0.98)], 0.032, n_seg=12),
        # Chrome curved faucet + handles
        make_polyline_tube("faucet", "chrome", [(0.50, 0.74, 0.84), (0.50, 0.88, 0.83), (0.50, 0.90, 0.72), (0.50, 0.84, 0.69)], 0.018, n_seg=12),
        make_tube("tap_l", "chrome", (0.38, 0.74, 0.84), (0.38, 0.80, 0.84), 0.022, n_seg=10),
        make_tube("tap_r", "chrome", (0.62, 0.74, 0.84), (0.62, 0.80, 0.84), 0.022, n_seg=10),
    ]


def build_washing_machine():
    return [
        make_beveled_box("body", "white", 0.07, 0.04, 0.08, 0.93, 0.94, 0.92, bevel=0.032, segs=3),
        # Rubber leveling feet
        make_tube("foot_fl", "rubber", (0.14, 0.0, 0.16), (0.14, 0.05, 0.16), 0.04, n_seg=10),
        make_tube("foot_fr", "rubber", (0.86, 0.0, 0.16), (0.86, 0.05, 0.16), 0.04, n_seg=10),
        make_tube("foot_bl", "rubber", (0.14, 0.0, 0.84), (0.14, 0.05, 0.84), 0.04, n_seg=10),
        make_tube("foot_br", "rubber", (0.86, 0.0, 0.84), (0.86, 0.05, 0.84), 0.04, n_seg=10),
        # Top control fascia + detergent drawer + dial
        make_beveled_box("fascia", "steel_dark", 0.08, 0.78, 0.055, 0.92, 0.92, 0.11, bevel=0.015, segs=2),
        make_beveled_box("drawer", "white", 0.12, 0.80, 0.048, 0.34, 0.90, 0.068, bevel=0.008),
        make_tube("dial", "chrome", (0.50, 0.85, 0.035), (0.50, 0.85, 0.065), 0.042, n_seg=18),
        make_sphere("led", "glow_cool", (0.76, 0.85, 0.048), 0.016),
        # Iconic circular front-loader chrome door & glass drum window
        make_torus("door_ring", "chrome", (0.50, 0.44, 0.065), 0.25, 0.048, n_major=28, n_minor=14, axis="z"),
        make_tube("door_glass", "drum_glass", (0.50, 0.44, 0.05), (0.50, 0.44, 0.09), 0.215, n_seg=28),
    ]


def build_television():
    """Sleek ultra-thin modern flat-screen smart TV (anodized aluminum bezel, smoked glass, minimalist feet)."""
    return [
        # Minimalist wide-set V-shaped brushed aluminum feet
        make_tube("foot_l_f", "steel", (0.18, 0.014, 0.34), (0.24, 0.14, 0.50), 0.012, 0.010, n_seg=10),
        make_tube("foot_l_b", "steel", (0.18, 0.014, 0.66), (0.24, 0.14, 0.50), 0.012, 0.010, n_seg=10),
        make_tube("foot_r_f", "steel", (0.82, 0.014, 0.34), (0.76, 0.14, 0.50), 0.012, 0.010, n_seg=10),
        make_tube("foot_r_b", "steel", (0.82, 0.014, 0.66), (0.76, 0.14, 0.50), 0.012, 0.010, n_seg=10),
        # Rubber anti-slip foot pads
        make_sphere("pad_lf", "rubber", (0.18, 0.01, 0.34), 0.018, 0.01, 0.018, n_lat=6, n_lon=8),
        make_sphere("pad_lb", "rubber", (0.18, 0.01, 0.66), 0.018, 0.01, 0.018, n_lat=6, n_lon=8),
        make_sphere("pad_rf", "rubber", (0.82, 0.01, 0.34), 0.018, 0.01, 0.018, n_lat=6, n_lon=8),
        make_sphere("pad_rb", "rubber", (0.82, 0.01, 0.66), 0.018, 0.01, 0.018, n_lat=6, n_lon=8),
        # Ultra-thin anodized aluminum outer frame bezel
        make_beveled_box("bezel", "steel_dark", 0.02, 0.14, 0.485, 0.98, 0.72, 0.52, bevel=0.008),
        # Glossy smoked-glass flat display panel
        make_beveled_box("screen_glass", "glass_tint", 0.036, 0.16, 0.478, 0.964, 0.704, 0.494, bevel=0.003),
        # Slim bottom chin bar & tiny standby LED
        make_beveled_box("chin", "iron", 0.02, 0.14, 0.476, 0.98, 0.165, 0.515, bevel=0.004),
        make_sphere("standby_led", "glow_cool", (0.50, 0.152, 0.472), 0.007, 0.007, 0.006, n_lat=6, n_lon=8),
        # Subtle slim rear electronics housing & vents
        make_beveled_box("rear_bump", "iron", 0.18, 0.16, 0.515, 0.82, 0.46, 0.565, bevel=0.012),
        make_beveled_box("rear_ports", "steel_dark", 0.68, 0.22, 0.558, 0.78, 0.40, 0.574, bevel=0.004),
    ]


def build_field_radio():
    return [
        make_beveled_box("case", "olive", 0.10, 0.0, 0.22, 0.90, 0.66, 0.84, bevel=0.028, segs=2),
        make_face_plate("face", "radio_face", 0.15, 0.08, 0.205, 0.85, 0.60, 0.23),
        # Carry handles
        make_polyline_tube("hdl_l", "steel_dark", [(0.16, 0.65, 0.42), (0.16, 0.76, 0.42), (0.16, 0.76, 0.64), (0.16, 0.65, 0.64)], 0.018, n_seg=10),
        make_polyline_tube("hdl_r", "steel_dark", [(0.84, 0.65, 0.42), (0.84, 0.76, 0.42), (0.84, 0.76, 0.64), (0.84, 0.65, 0.64)], 0.018, n_seg=10),
        # Tall whip antenna
        make_tube("ant_base", "rubber", (0.76, 0.65, 0.68), (0.76, 0.74, 0.68), 0.028, 0.020, n_seg=12),
        make_tube("ant_whip", "steel", (0.76, 0.72, 0.68), (0.76, 1.0, 0.68), 0.011, 0.006, n_seg=8),
        # Handset resting on top
        make_beveled_box("handset", "rubber", 0.28, 0.66, 0.34, 0.68, 0.73, 0.48, bevel=0.022, segs=2),
    ]


def build_tree_stump():
    parts = [
        make_lathe("trunk", "bark", [
            (0.42, 0.0), (0.37, 0.14), (0.33, 0.32), (0.32, 0.56), (0.30, 0.56),
        ], n_seg=24, center=(0.50, 0.0, 0.48), cap_top=False),
        make_tube("cut_top", "heartwood", (0.50, 0.535, 0.48), (0.50, 0.565, 0.48), 0.31, n_seg=24),
    ]
    # 5 organic root flares radiating to ground
    for i in range(5):
        a = i * math.tau / 5.0 + 0.3
        p0 = (0.50 + 0.26 * math.cos(a), 0.22, 0.48 + 0.26 * math.sin(a))
        p1 = (0.50 + 0.45 * math.cos(a), 0.04, 0.48 + 0.45 * math.sin(a))
        parts.append(make_tube(f"root_{i}", "bark", p0, p1, 0.10, 0.055, n_seg=12))
    return parts


def build_dead_log():
    # Axis=y default in blockstate so Y=0..1 is along the log length
    return [
        make_lathe("bark_body", "bark", [
            (0.42, 0.0), (0.44, 0.18), (0.41, 0.50), (0.43, 0.82), (0.42, 1.0),
        ], n_seg=24, center=(0.50, 0.0, 0.50), cap_bottom=False, cap_top=False),
        make_tube("cap_bot", "heartwood", (0.50, 0.0, 0.50), (0.50, 0.03, 0.50), 0.415, n_seg=24),
        make_tube("cap_top", "heartwood", (0.50, 0.97, 0.50), (0.50, 1.0, 0.50), 0.415, n_seg=24),
        # Stubby broken branch knot
        make_tube("stub", "bark", (0.76, 0.62, 0.50), (0.96, 0.72, 0.52), 0.11, 0.075, n_seg=12),
    ]


INTERIOR_PROPS = {
    "armchair": build_armchair,
    "wooden_chair": build_wooden_chair,
    "dining_table": build_dining_table,
    "coffee_table": build_coffee_table,
    "dresser": build_dresser,
    "filing_cabinet": build_filing_cabinet,
    "bunk_bed": build_bunk_bed,
    "toilet": build_toilet,
    "washbasin": build_washbasin,
    "washing_machine": build_washing_machine,
    "television": build_television,
    "field_radio": build_field_radio,
    "tree_stump": build_tree_stump,
    "dead_log": build_dead_log,
}
