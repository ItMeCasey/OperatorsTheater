"""Street & Lighting single-block OBJ props (24 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def build_bollard():
    parts = [
        # Bolted base flange
        make_lathe("flange", "iron", [(0.23, 0.0), (0.23, 0.025), (0.20, 0.04), (0.14, 0.04)], n_seg=24),
        # Lower dark collar
        make_lathe("body_low", "steel_dark", [(0.115, 0.035), (0.115, 0.14), (0.118, 0.145), (0.118, 0.165), (0.115, 0.17)], n_seg=24),
        # Main shaft
        make_lathe("body_main", "steel_dark", [(0.115, 0.165), (0.112, 0.56)], n_seg=24),
        # Reflective yellow band 1
        make_lathe("band1", "yellow", [(0.114, 0.56), (0.116, 0.565), (0.115, 0.64), (0.113, 0.645)], n_seg=24),
        # Mid dark gap
        make_lathe("body_mid", "steel_dark", [(0.111, 0.64), (0.110, 0.68)], n_seg=24),
        # Reflective yellow band 2
        make_lathe("band2", "yellow", [(0.112, 0.68), (0.114, 0.685), (0.113, 0.725), (0.111, 0.73)], n_seg=24),
        # Domed cap
        make_lathe("cap_dome", "steel_dark", [
            (0.113, 0.725), (0.115, 0.74), (0.108, 0.768), (0.088, 0.790), (0.056, 0.805), (0.018, 0.812), (0.0, 0.814)
        ], n_seg=24, cap_top=False),
    ]
    # 4 anchor bolts
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        bx, bz = 0.5 + 0.185 * math.cos(a), 0.5 + 0.185 * math.sin(a)
        parts.append(make_tube(f"bolt_{i}", "chrome", (bx, 0.02, bz), (bx, 0.052, bz), 0.018, 0.018, n_seg=6, smooth=False))
    return parts


def build_traffic_cone():
    parts = [
        # Heavy weighted square rubber base with chamfered corners
        make_beveled_box("base_plate", "rubber", 0.20, 0.0, 0.20, 0.80, 0.055, 0.80, bevel=0.022, segs=3),
        make_beveled_box("base_step", "rubber", 0.26, 0.04, 0.26, 0.74, 0.075, 0.74, bevel=0.02, segs=2),
        # Smooth tapered orange cone lower
        make_lathe("cone_low", "orange", [(0.23, 0.065), (0.20, 0.10), (0.165, 0.30)], n_seg=28),
        # White reflective collar 1
        make_lathe("band_low", "white", [(0.166, 0.295), (0.168, 0.305), (0.144, 0.415), (0.141, 0.425)], n_seg=28),
        # Orange mid
        make_lathe("cone_mid", "orange", [(0.141, 0.42), (0.123, 0.51)], n_seg=28),
        # White reflective collar 2
        make_lathe("band_hi", "white", [(0.124, 0.505), (0.126, 0.515), (0.104, 0.615), (0.101, 0.625)], n_seg=28),
        # Orange top neck + rounded rim
        make_lathe("cone_top", "orange", [(0.101, 0.62), (0.078, 0.745), (0.068, 0.765), (0.046, 0.765), (0.042, 0.72)], n_seg=28, cap_top=False),
    ]
    return parts


def build_wheelie_bin():
    parts = [
        # Tapered molded green body (rear at +Z, front at -Z)
        make_beveled_box("body_base", "bin_green", 0.20, 0.06, 0.22, 0.80, 0.32, 0.78, bevel=0.028, segs=3),
        make_beveled_box("body_mid", "bin_green", 0.175, 0.28, 0.195, 0.825, 0.76, 0.805, bevel=0.032, segs=3),
        # Molded upper rim collar
        make_beveled_box("rim", "bin_green", 0.155, 0.74, 0.175, 0.845, 0.81, 0.825, bevel=0.022, segs=2),
        # Front vertical reinforcement ribs
        make_beveled_box("rib_f1", "bin_green", 0.32, 0.22, 0.175, 0.365, 0.74, 0.205, bevel=0.008),
        make_beveled_box("rib_f2", "bin_green", 0.635, 0.22, 0.175, 0.68, 0.74, 0.205, bevel=0.008),
        # Curved hinged lid
        make_beveled_box("lid_main", "bin_lid", 0.15, 0.80, 0.17, 0.85, 0.885, 0.835, bevel=0.036, segs=3),
        make_beveled_box("lid_crown", "bin_lid", 0.20, 0.86, 0.22, 0.80, 0.945, 0.79, bevel=0.042, segs=3),
        # Front lid lip handle
        make_beveled_box("lid_lip", "bin_lid", 0.36, 0.81, 0.135, 0.64, 0.855, 0.185, bevel=0.012),
        # Rear axle & two rubber wheels
        make_tube("axle", "steel", (0.12, 0.12, 0.76), (0.88, 0.12, 0.76), 0.02, n_seg=12),
        make_torus("wheel_l", "tire", (0.155, 0.12, 0.76), 0.095, 0.032, n_major=20, n_minor=10, axis="x"),
        make_torus("wheel_r", "tire", (0.845, 0.12, 0.76), 0.095, 0.032, n_major=20, n_minor=10, axis="x"),
        make_tube("hub_l", "steel", (0.135, 0.12, 0.76), (0.175, 0.12, 0.76), 0.072, n_seg=16),
        make_tube("hub_r", "steel", (0.825, 0.12, 0.76), (0.865, 0.12, 0.76), 0.072, n_seg=16),
        # Rear push handle bar & brackets
        make_tube("hdl_l", "bin_lid", (0.24, 0.84, 0.80), (0.24, 0.89, 0.90), 0.022, n_seg=10),
        make_tube("hdl_r", "bin_lid", (0.76, 0.84, 0.80), (0.76, 0.89, 0.90), 0.022, n_seg=10),
        make_tube("hdl_bar", "steel_dark", (0.22, 0.89, 0.90), (0.78, 0.89, 0.90), 0.022, n_seg=12),
        # Front resting feet
        make_beveled_box("foot_l", "rubber", 0.22, 0.0, 0.23, 0.34, 0.07, 0.36, bevel=0.01),
        make_beveled_box("foot_r", "rubber", 0.66, 0.0, 0.23, 0.78, 0.07, 0.36, bevel=0.01),
    ]
    return parts


def build_concrete_barrier():
    # Classic Jersey barrier profile in (y, z) extruded along X [0.005..0.995]
    poly = [
        (0.0, 0.14), (0.0, 0.86),
        (0.11, 0.86), (0.15, 0.83),
        (0.32, 0.68), (0.42, 0.62),
        (0.88, 0.60), (0.93, 0.56),
        (0.93, 0.44), (0.88, 0.40),
        (0.42, 0.38), (0.32, 0.32),
        (0.15, 0.17), (0.11, 0.14),
    ]
    parts = [
        make_prism_x("jersey_body", "concrete", poly, 0.005, 0.995),
        # Forklift slot dark recesses at base
        make_beveled_box("slot_l", "concrete_dark", 0.14, 0.005, 0.135, 0.34, 0.09, 0.865, bevel=0.008),
        make_beveled_box("slot_r", "concrete_dark", 0.66, 0.005, 0.135, 0.86, 0.09, 0.865, bevel=0.008),
        # Hazard warning stripe bands along upper front & back
        make_beveled_box("hazard_f", "hazard", 0.04, 0.68, 0.388, 0.96, 0.82, 0.415, bevel=0.005),
        make_beveled_box("hazard_b", "hazard", 0.04, 0.68, 0.585, 0.96, 0.82, 0.612, bevel=0.005),
        # Lifting pin eyes on top
        make_torus("pin_l", "steel_dark", (0.24, 0.93, 0.50), 0.032, 0.011, n_major=14, n_minor=8, axis="z"),
        make_torus("pin_r", "steel_dark", (0.76, 0.93, 0.50), 0.032, 0.011, n_major=14, n_minor=8, axis="z"),
    ]
    return parts


def _bag_deform(seed):
    def fn(dx, dy, dz):
        bulge = 1.0 + 0.10 * math.sin(dx * 5.0 + seed) * math.cos(dz * 4.5 - seed)
        sag = 1.15 - 0.25 * max(0.0, dy)
        flat_bot = 0.72 if dy < -0.5 else 1.0
        return bulge * sag * (1.0 if dy > -0.5 else (0.86 + 0.14 * (1.0 + dy)))
    return fn


def build_trash_bags():
    parts = [
        # Main large bag
        make_sphere("bag1", "trash_bag", (0.36, 0.17, 0.46), 0.26, 0.21, 0.24, n_lat=12, n_lon=18, deform_fn=_bag_deform(0.5)),
        make_tube("bag1_tie", "trash_bag", (0.36, 0.34, 0.46), (0.36, 0.39, 0.46), 0.055, 0.042, n_seg=12),
        make_sphere("bag1_knot", "trash_bag", (0.36, 0.40, 0.46), 0.075, 0.048, 0.065, n_lat=8, n_lon=12),
        # Second medium bag leaning right
        make_sphere("bag2", "trash_bag", (0.68, 0.15, 0.58), 0.22, 0.18, 0.21, n_lat=12, n_lon=18, deform_fn=_bag_deform(2.1)),
        make_tube("bag2_tie", "trash_bag", (0.66, 0.29, 0.57), (0.64, 0.34, 0.56), 0.048, 0.036, n_seg=12),
        make_sphere("bag2_knot", "trash_bag", (0.63, 0.35, 0.56), 0.065, 0.042, 0.058, n_lat=8, n_lon=12),
        # Third smaller bag tucked in front
        make_sphere("bag3", "trash_bag", (0.58, 0.12, 0.30), 0.18, 0.145, 0.17, n_lat=10, n_lon=16, deform_fn=_bag_deform(4.2)),
        make_tube("bag3_tie", "trash_bag", (0.58, 0.23, 0.31), (0.59, 0.27, 0.32), 0.040, 0.030, n_seg=10),
        make_sphere("bag3_knot", "trash_bag", (0.59, 0.28, 0.32), 0.052, 0.035, 0.048, n_lat=8, n_lon=10),
    ]
    return parts


def build_turnstile():
    parts = [
        # Base mounting plate
        make_beveled_box("base", "iron", 0.32, 0.0, 0.18, 0.68, 0.04, 0.82, bevel=0.012),
        # Sleek brushed stainless cabinet
        make_beveled_box("cabinet", "steel", 0.35, 0.03, 0.22, 0.65, 0.84, 0.78, bevel=0.045, segs=3),
        # Top cap bevel
        make_beveled_box("top_cap", "steel_dark", 0.36, 0.82, 0.23, 0.64, 0.90, 0.77, bevel=0.035, segs=3),
        # Glowing card reader indicator pad on front top
        make_beveled_box("reader_bezel", "iron", 0.41, 0.885, 0.27, 0.59, 0.915, 0.41, bevel=0.01),
        make_beveled_box("reader_led", "glow_cool", 0.44, 0.908, 0.30, 0.56, 0.922, 0.38, bevel=0.004),
        # Tripod hub mounted on east side
        make_tube("hub_base", "iron", (0.64, 0.66, 0.50), (0.71, 0.66, 0.50), 0.095, 0.088, n_seg=20),
        make_tube("hub_cap", "chrome", (0.70, 0.66, 0.50), (0.75, 0.66, 0.50), 0.078, 0.062, n_seg=20),
        # 3 angled chrome tripod arms
        make_tube("arm_1", "chrome", (0.71, 0.66, 0.50), (0.98, 0.66, 0.50), 0.022, 0.020, n_seg=14),
        make_tube("arm_2", "chrome", (0.71, 0.66, 0.50), (0.88, 0.36, 0.28), 0.022, 0.020, n_seg=14),
        make_tube("arm_3", "chrome", (0.71, 0.66, 0.50), (0.88, 0.36, 0.72), 0.022, 0.020, n_seg=14),
    ]
    return parts


def build_warning_sign():
    tri = [(0.16, 0.17), (0.84, 0.17), (0.50, 0.85)]
    return [
        make_beveled_box("mount", "steel_dark", 0.46, 0.40, 0.96, 0.54, 0.52, 0.995, bevel=0.008),
        make_prism_z("backing", "steel_dark", tri, 0.945, 0.975),
        make_face_plate("sign_face", "warning_sign", 0.22, 0.20, 0.935, 0.78, 0.78, 0.955),
    ]


def build_exit_sign():
    return [
        make_beveled_box("bracket", "steel_dark", 0.42, 0.46, 0.95, 0.58, 0.54, 0.995, bevel=0.008),
        make_beveled_box("housing", "steel_dark", 0.08, 0.29, 0.915, 0.92, 0.71, 0.975, bevel=0.016, segs=2),
        make_face_plate("face", "exit_sign", 0.11, 0.32, 0.905, 0.89, 0.68, 0.920),
    ]


def build_headstone():
    poly = [
        (0.14, 0.10), (0.86, 0.10),
        (0.86, 0.68), (0.82, 0.80), (0.72, 0.89), (0.58, 0.94),
        (0.50, 0.95),
        (0.42, 0.94), (0.28, 0.89), (0.18, 0.80), (0.14, 0.68),
    ]
    return [
        make_beveled_box("plinth_low", "granite", 0.09, 0.0, 0.28, 0.91, 0.075, 0.76, bevel=0.014, segs=2),
        make_beveled_box("plinth_hi", "granite", 0.12, 0.065, 0.33, 0.88, 0.125, 0.71, bevel=0.012, segs=2),
        make_prism_z("stone", "granite", poly, 0.39, 0.65),
        make_face_plate("carving", "headstone_face", 0.20, 0.20, 0.382, 0.80, 0.78, 0.395),
    ]


def build_street_lamp(broken=False):
    lens_mat = "glass_dark" if broken else "glow_warm"
    tilt = 0.22 if broken else 0.0
    parts = [
        make_lathe("base_flange", "iron", [(0.15, 0.0), (0.15, 0.04), (0.115, 0.07), (0.105, 0.56)], n_seg=20),
        make_lathe("collar", "steel_dark", [(0.118, 0.52), (0.118, 0.58), (0.10, 0.60)], n_seg=20),
    ]
    arm = make_polyline_tube("arm", "steel_dark", [(0.50, 0.55, 0.50), (0.50, 0.66, 0.42), (0.50, 0.68, 0.26)], 0.036, n_seg=14)
    head = make_beveled_box("head", "steel_dark", 0.28, 0.58, 0.02, 0.72, 0.71, 0.52, bevel=0.03, segs=3)
    hood = make_beveled_box("hood", "iron", 0.32, 0.68, 0.06, 0.68, 0.74, 0.46, bevel=0.02, segs=2)
    lens = make_beveled_box("lens", lens_mat, 0.33, 0.54, 0.06, 0.67, 0.60, 0.44, bevel=0.015, segs=2)
    if broken:
        for p in (head, hood, lens):
            p.rotate_z(tilt, pivot=(0.5, 0.64, 0.26))
        parts.append(make_tube("dangle_wire", "cable", (0.48, 0.55, 0.22), (0.44, 0.42, 0.20), 0.008, n_seg=8))
    parts.extend([arm, head, hood, lens])
    return parts


def build_wall_lamp(broken=False):
    lens_mat = "glass_dark" if broken else "glow_warm"
    parts = [
        make_beveled_box("backplate", "iron", 0.34, 0.30, 0.93, 0.66, 0.72, 0.995, bevel=0.02, segs=2),
        make_polyline_tube("swan_neck", "steel_dark", [(0.50, 0.62, 0.94), (0.50, 0.70, 0.82), (0.50, 0.66, 0.72)], 0.024, n_seg=12),
        make_lathe("shade", "steel_dark", [(0.04, 0.66), (0.14, 0.62), (0.18, 0.53), (0.19, 0.52)], n_seg=20, center=(0.5, 0.0, 0.72)),
        make_sphere("bulb", lens_mat, (0.50, 0.49, 0.72), 0.075, 0.095, 0.075, n_lat=10, n_lon=14),
    ]
    if not broken:
        parts.append(make_torus("guard", "iron", (0.50, 0.48, 0.72), 0.11, 0.009, n_major=18, n_minor=6, axis="y"))
    else:
        parts.append(make_tube("wire", "cable", (0.50, 0.54, 0.72), (0.53, 0.40, 0.71), 0.007, n_seg=6))
    return parts


def build_flood_light(broken=False):
    lens_mat = "glass_dark" if broken else "glow_cool"
    parts = [
        make_beveled_box("base_plate", "iron", 0.24, 0.0, 0.34, 0.76, 0.045, 0.68, bevel=0.014),
        make_tube("post_l", "steel_dark", (0.30, 0.04, 0.51), (0.16, 0.46, 0.51), 0.024, n_seg=10),
        make_tube("post_r", "steel_dark", (0.70, 0.04, 0.51), (0.84, 0.46, 0.51), 0.024, n_seg=10),
        make_tube("yoke_bar", "steel_dark", (0.16, 0.46, 0.51), (0.84, 0.46, 0.51), 0.024, n_seg=10),
    ]
    housing = make_beveled_box("housing", "steel_dark", 0.08, 0.30, 0.36, 0.92, 0.80, 0.64, bevel=0.03, segs=3)
    lens = make_beveled_box("lens", lens_mat, 0.13, 0.35, 0.33, 0.87, 0.75, 0.39, bevel=0.012, segs=2)
    fins = [make_beveled_box(f"fin_{i}", "iron", 0.14 + i * 0.12, 0.36, 0.62, 0.18 + i * 0.12, 0.74, 0.67, bevel=0.006) for i in range(6)]
    if broken:
        for p in [housing, lens] + fins:
            p.rotate_x(0.28, pivot=(0.5, 0.48, 0.51))
    parts.extend([housing, lens] + fins)
    return parts


def build_floor_lamp(broken=False):
    lens_mat = "glass_dark" if broken else "glow_warm"
    parts = [
        make_lathe("base", "iron", [(0.24, 0.0), (0.24, 0.035), (0.20, 0.065), (0.045, 0.075)], n_seg=24),
        make_tube("stem", "brass", (0.50, 0.06, 0.50), (0.50, 0.72, 0.50), 0.022, 0.019, n_seg=16),
        make_lathe("collar", "brass", [(0.04, 0.68), (0.04, 0.73), (0.028, 0.75)], n_seg=16),
    ]
    shade = make_lathe("shade", "white", [(0.23, 0.68), (0.21, 0.78), (0.17, 0.92), (0.155, 0.94)], n_seg=24)
    bulb = make_sphere("bulb", lens_mat, (0.50, 0.79, 0.50), 0.065, 0.08, 0.065, n_lat=10, n_lon=14)
    if broken:
        shade.rotate_z(0.32, pivot=(0.5, 0.78, 0.5))
    parts.extend([shade, bulb])
    return parts


def build_hanging_lamp(broken=False):
    lens_mat = "glass_dark" if broken else "glow_warm"
    parts = [
        make_lathe("canopy", "iron", [(0.03, 0.86), (0.04, 0.94), (0.14, 0.97), (0.15, 1.0)], n_seg=20),
        make_tube("cord", "cable", (0.50, 0.66, 0.50), (0.50, 0.94, 0.50), 0.012, n_seg=10),
    ]
    shade = make_lathe("shade", "steel_dark", [(0.06, 0.68), (0.16, 0.62), (0.31, 0.45), (0.34, 0.40), (0.32, 0.39), (0.06, 0.65)], n_seg=28)
    bulb = make_sphere("bulb", lens_mat, (0.50, 0.44, 0.50), 0.085, 0.105, 0.085, n_lat=10, n_lon=16)
    if broken:
        shade.rotate_x(0.24, pivot=(0.5, 0.66, 0.5))
    parts.extend([shade, bulb])
    return parts


def build_tube_light(broken=False):
    lens_mat = "glass_dark" if broken else "glow_cool"
    parts = [
        make_beveled_box("housing", "white", 0.34, 0.91, 0.04, 0.66, 0.995, 0.96, bevel=0.018, segs=2),
        make_beveled_box("cap_n", "steel_dark", 0.36, 0.85, 0.05, 0.64, 0.92, 0.095, bevel=0.01),
        make_beveled_box("cap_s", "steel_dark", 0.36, 0.85, 0.905, 0.64, 0.92, 0.95, bevel=0.01),
    ]
    t1 = make_tube("tube_l", lens_mat, (0.43, 0.88, 0.09), (0.43, 0.88, 0.91), 0.028, n_seg=14)
    t2 = make_tube("tube_r", lens_mat, (0.57, 0.88, 0.09), (0.57, 0.88, 0.91), 0.028, n_seg=14)
    if broken:
        t1.rotate_x(0.18, pivot=(0.43, 0.88, 0.90))
    parts.extend([t1, t2])
    return parts


def build_emergency_light(broken=False):
    lens_mat = "glass_dark" if broken else "glow_red"
    return [
        make_beveled_box("plate", "iron", 0.30, 0.34, 0.92, 0.70, 0.66, 0.995, bevel=0.016, segs=2),
        make_beveled_box("body", "steel_dark", 0.33, 0.37, 0.80, 0.67, 0.63, 0.94, bevel=0.025, segs=2),
        make_lathe("lamp_l", lens_mat, [(0.055, 0.0), (0.075, 0.02), (0.065, 0.08), (0.0, 0.095)], n_seg=18, center=(0.40, 0.50, 0.80)),
        make_lathe("lamp_r", lens_mat, [(0.055, 0.0), (0.075, 0.02), (0.065, 0.08), (0.0, 0.095)], n_seg=18, center=(0.60, 0.50, 0.80)),
    ]


def build_work_light():
    parts = [
        # Yellow tripod legs
        make_tube("leg_1", "yellow", (0.50, 0.42, 0.50), (0.14, 0.0, 0.22), 0.022, n_seg=12),
        make_tube("leg_2", "yellow", (0.50, 0.42, 0.50), (0.86, 0.0, 0.22), 0.022, n_seg=12),
        make_tube("leg_3", "yellow", (0.50, 0.42, 0.50), (0.50, 0.0, 0.86), 0.022, n_seg=12),
        make_sphere("foot_1", "rubber", (0.14, 0.02, 0.22), 0.032),
        make_sphere("foot_2", "rubber", (0.86, 0.02, 0.22), 0.032),
        make_sphere("foot_3", "rubber", (0.50, 0.02, 0.86), 0.032),
        # Telescoping center mast
        make_tube("mast", "steel_dark", (0.50, 0.24, 0.50), (0.50, 0.72, 0.50), 0.028, 0.024, n_seg=14),
        make_beveled_box("crossbar", "yellow", 0.16, 0.69, 0.46, 0.84, 0.75, 0.54, bevel=0.014),
        # Dual floodlight heads
        make_beveled_box("head_l", "yellow", 0.14, 0.74, 0.36, 0.46, 0.94, 0.60, bevel=0.022, segs=2),
        make_beveled_box("lens_l", "glow_warm", 0.18, 0.78, 0.34, 0.42, 0.90, 0.38, bevel=0.008),
        make_beveled_box("head_r", "yellow", 0.54, 0.74, 0.36, 0.86, 0.94, 0.60, bevel=0.022, segs=2),
        make_beveled_box("lens_r", "glow_warm", 0.58, 0.78, 0.34, 0.82, 0.90, 0.38, bevel=0.008),
    ]
    return parts


STREET_PROPS = {
    "bollard": build_bollard,
    "traffic_cone": build_traffic_cone,
    "wheelie_bin": build_wheelie_bin,
    "concrete_barrier": build_concrete_barrier,
    "trash_bags": build_trash_bags,
    "turnstile": build_turnstile,
    "warning_sign": build_warning_sign,
    "exit_sign": build_exit_sign,
    "headstone": build_headstone,
    "street_lamp": lambda: build_street_lamp(False),
    "broken_street_lamp": lambda: build_street_lamp(True),
    "wall_lamp": lambda: build_wall_lamp(False),
    "broken_wall_lamp": lambda: build_wall_lamp(True),
    "flood_light": lambda: build_flood_light(False),
    "broken_flood_light": lambda: build_flood_light(True),
    "floor_lamp": lambda: build_floor_lamp(False),
    "broken_floor_lamp": lambda: build_floor_lamp(True),
    "hanging_lamp": lambda: build_hanging_lamp(False),
    "broken_hanging_lamp": lambda: build_hanging_lamp(True),
    "tube_light": lambda: build_tube_light(False),
    "broken_tube_light": lambda: build_tube_light(True),
    "emergency_light": lambda: build_emergency_light(False),
    "broken_emergency_light": lambda: build_emergency_light(True),
    "work_light": build_work_light,
}
