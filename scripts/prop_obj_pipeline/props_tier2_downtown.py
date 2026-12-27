"""Tier 2 — Modern Downtown & Streetscape OBJ props (18 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def _u_loop(name, mat, cx, z, r_arch=0.19, y_top=0.72, tube_r=0.024):
    pts = [(cx - r_arch, 0.025, z), (cx - r_arch, y_top - r_arch, z)]
    for i in range(1, 10):
        a = math.pi - (math.pi * i / 10)
        pts.append((cx + r_arch * math.cos(a), (y_top - r_arch) + r_arch * math.sin(a), z))
    pts.extend([(cx + r_arch, y_top - r_arch, z), (cx + r_arch, 0.025, z)])
    return make_polyline_tube(name, mat, pts, tube_r, n_seg=12)


def build_bike_rack():
    parts = [
        # Bolted steel base rails
        make_beveled_box("rail_l", "steel_dark", 0.08, 0.0, 0.24, 0.92, 0.032, 0.36, bevel=0.008),
        make_beveled_box("rail_r", "steel_dark", 0.08, 0.0, 0.64, 0.92, 0.032, 0.76, bevel=0.008),
        _u_loop("loop_a", "chrome", 0.26, 0.50, r_arch=0.18, y_top=0.70, tube_r=0.024),
        _u_loop("loop_b", "chrome", 0.50, 0.50, r_arch=0.18, y_top=0.74, tube_r=0.024),
        _u_loop("loop_c", "chrome", 0.74, 0.50, r_arch=0.18, y_top=0.70, tube_r=0.024),
        # Cross tie bar
        make_tube("tie_bar", "steel", (0.20, 0.28, 0.50), (0.80, 0.28, 0.50), 0.014, n_seg=10),
    ]
    for lx in (0.14, 0.50, 0.86):
        for lz in (0.30, 0.70):
            parts.append(make_tube(f"bolt_{lx}_{lz}", "steel", (lx, 0.02, lz), (lx, 0.044, lz), 0.016, n_seg=6, smooth=False))
    # Flanges under each U leg
    for lx in (0.08, 0.44, 0.32, 0.68, 0.56, 0.92):
        parts.append(make_lathe(f"flg_{lx}", "steel_dark", [(0.045, 0.025), (0.045, 0.048), (0.032, 0.056)], n_seg=12, center=(lx, 0.0, 0.50)))
    return parts


def build_parking_meter():
    parts = [
        # Heavy base flange & bolts
        make_lathe("base_flange", "iron", [(0.18, 0.0), (0.18, 0.032), (0.13, 0.048), (0.09, 0.048)], n_seg=20),
        make_beveled_box("post_low", "steel_dark", 0.43, 0.04, 0.43, 0.57, 0.42, 0.57, bevel=0.015),
        # Slim kiosk body
        make_beveled_box("body", "steel_dark", 0.36, 0.38, 0.40, 0.64, 0.86, 0.62, bevel=0.022, segs=3),
        # Teal accent band
        make_beveled_box("accent", "teal", 0.355, 0.78, 0.395, 0.645, 0.85, 0.625, bevel=0.014),
        # Front display screen
        make_face_plate("screen", "screen_metro", 0.40, 0.58, 0.392, 0.60, 0.74, 0.408),
        # Card reader & coin slot + keypad
        make_beveled_box("keypad", "steel", 0.41, 0.46, 0.388, 0.54, 0.55, 0.406, bevel=0.006),
        make_beveled_box("card_slot", "amber", 0.555, 0.48, 0.386, 0.61, 0.54, 0.406, bevel=0.005),
        make_beveled_box("receipt_slot", "iron", 0.42, 0.40, 0.388, 0.58, 0.43, 0.404, bevel=0.004),
        # Angled solar cap on top
        make_beveled_box("solar_hood", "steel_dark", 0.33, 0.85, 0.36, 0.67, 0.90, 0.66, bevel=0.014).rotate_x(-0.26, pivot=(0.5, 0.88, 0.5)),
        make_beveled_box("solar_panel", "solar_cell", 0.36, 0.892, 0.39, 0.64, 0.914, 0.63, bevel=0.005).rotate_x(-0.26, pivot=(0.5, 0.88, 0.5)),
    ]
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        parts.append(make_tube(f"bolt_{i}", "chrome", (0.5 + 0.145 * math.cos(a), 0.025, 0.5 + 0.145 * math.sin(a)),
                               (0.5 + 0.145 * math.cos(a), 0.052, 0.5 + 0.145 * math.sin(a)), 0.015, n_seg=6, smooth=False))
    return parts


def build_newspaper_box():
    parts = [
        # Heavy pedestal base
        make_beveled_box("base_plate", "iron", 0.22, 0.0, 0.24, 0.78, 0.04, 0.76, bevel=0.01),
        make_beveled_box("pedestal", "steel_dark", 0.28, 0.03, 0.30, 0.72, 0.36, 0.70, bevel=0.016),
        # Teal main cabinet
        make_beveled_box("cabinet", "teal", 0.22, 0.34, 0.24, 0.78, 0.86, 0.76, bevel=0.024, segs=3),
        # Top curved hood / coin box
        make_beveled_box("coin_hood", "teal", 0.24, 0.84, 0.26, 0.76, 0.94, 0.74, bevel=0.032, segs=3),
        make_beveled_box("coin_face", "steel", 0.30, 0.84, 0.225, 0.56, 0.91, 0.25, bevel=0.008),
        make_beveled_box("coin_slot", "iron", 0.34, 0.86, 0.218, 0.38, 0.895, 0.23, bevel=0.002),
        # Front glass window & newspaper stack inside
        make_beveled_box("door_frame", "steel_dark", 0.26, 0.42, 0.224, 0.74, 0.78, 0.252, bevel=0.01),
        make_beveled_box("paper_stack", "cream", 0.30, 0.46, 0.228, 0.70, 0.68, 0.245, bevel=0.006),
        make_beveled_box("glass_pane", "glass_clear", 0.285, 0.445, 0.220, 0.715, 0.755, 0.234, bevel=0.003),
        # Pull handle bar
        make_tube("handle_l", "chrome", (0.34, 0.79, 0.23), (0.34, 0.79, 0.175), 0.012, n_seg=8),
        make_tube("handle_r", "chrome", (0.66, 0.79, 0.23), (0.66, 0.79, 0.175), 0.012, n_seg=8),
        make_tube("handle_bar", "chrome", (0.33, 0.79, 0.175), (0.67, 0.79, 0.175), 0.014, n_seg=10),
    ]
    return parts


def build_bus_stop_sign():
    parts = [
        # Concrete plinth & steel collar
        make_lathe("plinth", "concrete_dark", [(0.20, 0.0), (0.20, 0.06), (0.16, 0.09), (0.09, 0.09)], n_seg=20),
        make_lathe("collar", "steel_dark", [(0.08, 0.08), (0.08, 0.16), (0.055, 0.18)], n_seg=18),
        # Tall tubular pole
        make_tube("pole", "steel", (0.5, 0.15, 0.5), (0.5, 0.96, 0.5), 0.036, n_seg=16),
        # Timetable glass box mid-height
        make_beveled_box("map_frame", "navy", 0.26, 0.42, 0.42, 0.74, 0.68, 0.54, bevel=0.012),
        make_face_plate("map_face", "metro_map", 0.29, 0.45, 0.412, 0.71, 0.65, 0.426),
        # Top route sign blade
        make_beveled_box("sign_frame", "navy", 0.24, 0.72, 0.44, 0.76, 0.95, 0.56, bevel=0.016),
        make_face_plate("sign_front", "bus_sign", 0.27, 0.75, 0.432, 0.73, 0.92, 0.446),
        make_face_plate("sign_back", "bus_sign", 0.27, 0.75, 0.554, 0.73, 0.92, 0.568),
        # Top finial cap
        make_lathe("finial", "steel_dark", [(0.045, 0.94), (0.048, 0.965), (0.028, 0.985), (0.0, 0.992)], n_seg=16, cap_top=False),
    ]
    return parts


def build_planter_box_modern():
    parts = [
        # Recessed limestone plinth
        make_beveled_box("plinth", "concrete_dark", 0.08, 0.0, 0.16, 0.92, 0.08, 0.84, bevel=0.01),
        # Inner limestone liner rim
        make_beveled_box("core_box", "concrete", 0.06, 0.07, 0.14, 0.94, 0.52, 0.86, bevel=0.016),
        make_beveled_box("rim_top", "concrete", 0.04, 0.50, 0.12, 0.96, 0.56, 0.88, bevel=0.018),
        # Soil bed
        make_beveled_box("soil_bed", "soil", 0.10, 0.52, 0.18, 0.90, 0.565, 0.82, bevel=0.012),
    ]
    # Vertical warm timber slats on front & back
    for i in range(9):
        x0 = 0.09 + i * 0.092
        parts.append(make_beveled_box(f"slat_f_{i}", "oak_warm", x0, 0.10, 0.115, x0 + 0.068, 0.49, 0.148, bevel=0.006))
        parts.append(make_beveled_box(f"slat_b_{i}", "oak_warm", x0, 0.10, 0.852, x0 + 0.068, 0.49, 0.885, bevel=0.006))
    # Shrubbery clusters
    for idx, (cx, cy, cz, rx, ry, rz, mat) in enumerate([
        (0.32, 0.68, 0.48, 0.21, 0.16, 0.19, "foliage_dark"),
        (0.62, 0.72, 0.50, 0.22, 0.19, 0.20, "foliage_mid"),
        (0.46, 0.78, 0.42, 0.17, 0.15, 0.16, "foliage_bright"),
        (0.70, 0.66, 0.60, 0.14, 0.12, 0.14, "foliage_mid"),
        (0.24, 0.64, 0.62, 0.13, 0.11, 0.13, "foliage_mid"),
    ]):
        parts.append(make_sphere(f"shrub_{idx}", mat, (cx, cy, cz), rx, ry, rz, n_lat=8, n_lon=14,
                                 deform_fn=lambda dx, dy, dz, k=idx: 1.0 + 0.14 * math.sin(dx * 5 + k) * math.cos(dz * 4 - k)))
    return parts


def build_bench_backless():
    parts = [
        # Two sculpted architectural concrete legs
        make_beveled_box("leg_l", "concrete", 0.08, 0.0, 0.22, 0.24, 0.41, 0.78, bevel=0.022, segs=3),
        make_beveled_box("leg_r", "concrete", 0.76, 0.0, 0.22, 0.92, 0.41, 0.78, bevel=0.022, segs=3),
        # Steel recessed seat frame
        make_beveled_box("frame", "steel_dark", 0.06, 0.39, 0.23, 0.94, 0.43, 0.77, bevel=0.008),
    ]
    # 5 warm timber slats with crisp bevels and gaps
    for i in range(5):
        z0 = 0.20 + i * 0.124
        parts.append(make_beveled_box(f"slat_{i}", "oak_warm", 0.03, 0.425, z0, 0.97, 0.48, z0 + 0.10, bevel=0.014, segs=2))
    # Subtle steel divider armrests on ends
    for x in (0.14, 0.86):
        pts = [(x, 0.46, 0.26), (x, 0.56, 0.29), (x, 0.58, 0.50), (x, 0.56, 0.71), (x, 0.46, 0.74)]
        parts.append(make_polyline_tube(f"arm_{x}", "steel_dark", pts, 0.014, n_seg=10))
    return parts


def build_cafe_table():
    parts = [
        # Cast iron weighted tripod/pedestal base
        make_lathe("base_foot", "iron", [
            (0.28, 0.0), (0.28, 0.025), (0.24, 0.05), (0.12, 0.07), (0.065, 0.09)
        ], n_seg=24),
        # Fluted column shaft
        make_lathe("column", "iron", [
            (0.052, 0.08), (0.052, 0.16), (0.038, 0.20), (0.038, 0.68), (0.058, 0.71), (0.11, 0.73)
        ], n_seg=20),
        # Round marble tabletop with brass rim
        make_lathe("top_rim", "brass", [(0.42, 0.72), (0.44, 0.725), (0.445, 0.75), (0.44, 0.768), (0.42, 0.77)], n_seg=32),
        make_lathe("top_marble", "marble", [(0.428, 0.728), (0.428, 0.772)], n_seg=32),
        # Center umbrella grommet ring
        make_lathe("grommet", "brass", [(0.042, 0.768), (0.042, 0.78), (0.022, 0.78), (0.022, 0.768)], n_seg=16),
    ]
    return parts


def build_cafe_chair():
    parts = [
        # 4 gently splayed tubular steel legs
        make_tube("leg_fl", "steel_dark", (0.26, 0.0, 0.24), (0.31, 0.44, 0.30), 0.017, n_seg=12),
        make_tube("leg_fr", "steel_dark", (0.74, 0.0, 0.24), (0.69, 0.44, 0.30), 0.017, n_seg=12),
        make_tube("leg_bl", "steel_dark", (0.24, 0.0, 0.76), (0.30, 0.44, 0.70), 0.017, n_seg=12),
        make_tube("leg_br", "steel_dark", (0.76, 0.0, 0.76), (0.70, 0.44, 0.70), 0.017, n_seg=12),
        # Rubber foot caps
        make_tube("cap_fl", "rubber", (0.26, 0.0, 0.24), (0.265, 0.03, 0.245), 0.021, n_seg=10),
        make_tube("cap_fr", "rubber", (0.74, 0.0, 0.24), (0.735, 0.03, 0.245), 0.021, n_seg=10),
        make_tube("cap_bl", "rubber", (0.24, 0.0, 0.76), (0.245, 0.03, 0.755), 0.021, n_seg=10),
        make_tube("cap_br", "rubber", (0.76, 0.0, 0.76), (0.755, 0.03, 0.755), 0.021, n_seg=10),
        # Seat perimeter ring & rounded oak seat
        make_lathe("seat_ring", "steel_dark", [(0.23, 0.425), (0.25, 0.425), (0.25, 0.452), (0.23, 0.452)], n_seg=24, center=(0.5, 0.0, 0.50)),
        make_lathe("seat_pad", "oak_warm", [(0.235, 0.445), (0.24, 0.462), (0.228, 0.478)], n_seg=24, center=(0.5, 0.0, 0.50)),
        # Curved backrest hoop
        make_polyline_tube("back_hoop", "steel_dark", [
            (0.30, 0.44, 0.70), (0.28, 0.68, 0.74), (0.31, 0.85, 0.75), (0.50, 0.88, 0.77),
            (0.69, 0.85, 0.75), (0.72, 0.68, 0.74), (0.70, 0.44, 0.70)
        ], 0.017, n_seg=12),
        # Curved wooden backrest slat
        make_beveled_box("back_slat", "oak_warm", 0.30, 0.68, 0.715, 0.70, 0.83, 0.755, bevel=0.016, segs=2),
        # Cross brace under seat
        make_tube("brace_x", "steel_dark", (0.29, 0.24, 0.28), (0.71, 0.24, 0.72), 0.011, n_seg=8),
        make_tube("brace_z", "steel_dark", (0.71, 0.24, 0.28), (0.29, 0.24, 0.72), 0.011, n_seg=8),
    ]
    return parts


def build_street_kiosk_atm():
    parts = [
        # Heavy steel base & housing
        make_beveled_box("base", "steel_dark", 0.12, 0.0, 0.16, 0.88, 0.08, 0.88, bevel=0.014),
        make_beveled_box("cabinet", "steel", 0.14, 0.07, 0.22, 0.86, 0.94, 0.86, bevel=0.022, segs=3),
        # Top backlit header band
        make_beveled_box("header", "navy", 0.12, 0.80, 0.18, 0.88, 0.96, 0.88, bevel=0.016),
        make_beveled_box("header_glow", "glow_cool", 0.18, 0.84, 0.172, 0.82, 0.92, 0.19, bevel=0.006),
        # Recessed screen surround & ATM display
        make_beveled_box("bezel", "steel_dark", 0.20, 0.48, 0.19, 0.80, 0.78, 0.25, bevel=0.014),
        make_face_plate("screen", "screen_atm", 0.25, 0.52, 0.185, 0.75, 0.74, 0.205),
        # Angled keypad tray + PIN shield
        make_beveled_box("tray", "steel_dark", 0.18, 0.36, 0.13, 0.82, 0.45, 0.26, bevel=0.014),
        make_beveled_box("keypad", "iron", 0.26, 0.435, 0.15, 0.52, 0.46, 0.23, bevel=0.006),
        make_beveled_box("card_reader", "teal", 0.58, 0.41, 0.145, 0.74, 0.47, 0.23, bevel=0.006),
        # Cash dispenser slot
        make_beveled_box("cash_slot", "iron", 0.28, 0.25, 0.205, 0.72, 0.32, 0.235, bevel=0.006),
        make_beveled_box("cash_glow", "glow_green", 0.30, 0.305, 0.202, 0.70, 0.318, 0.214, bevel=0.002),
    ]
    return parts


def build_vending_machine():
    parts = [
        # Leveling feet
        *[make_tube(f"foot_{x}_{z}", "iron", (x, 0.0, z), (x, 0.05, z), 0.032, n_seg=10)
          for x in (0.18, 0.82) for z in (0.24, 0.80)],
        # Main cabinet body
        make_beveled_box("body", "coral", 0.10, 0.04, 0.18, 0.90, 0.96, 0.86, bevel=0.022, segs=3),
        # Side dark trim
        make_beveled_box("front_frame", "steel_dark", 0.12, 0.08, 0.155, 0.88, 0.93, 0.20, bevel=0.014),
        # Lit product display window
        make_face_plate("display", "screen_vending", 0.16, 0.32, 0.148, 0.68, 0.89, 0.168),
        # Right payment column
        make_beveled_box("pay_panel", "iron", 0.70, 0.32, 0.148, 0.85, 0.89, 0.175, bevel=0.008),
        make_beveled_box("bill_slot", "steel", 0.73, 0.68, 0.140, 0.82, 0.73, 0.155, bevel=0.003),
        make_beveled_box("keypad", "steel", 0.73, 0.46, 0.140, 0.82, 0.62, 0.155, bevel=0.004),
        make_beveled_box("led", "glow_green", 0.75, 0.79, 0.140, 0.80, 0.82, 0.152, bevel=0.002),
        # Bottom dispenser bin & flap
        make_beveled_box("bin_recess", "iron", 0.17, 0.11, 0.146, 0.67, 0.27, 0.18, bevel=0.008),
        make_beveled_box("bin_flap", "steel", 0.19, 0.13, 0.140, 0.65, 0.245, 0.156, bevel=0.006),
    ]
    return parts


def build_mailbox_drop():
    parts = [
        # 4 short angled legs
        *[make_beveled_box(f"leg_{x}_{z}", "navy", x - 0.035, 0.0, z - 0.035, x + 0.035, 0.16, z + 0.035, bevel=0.008)
          for x in (0.28, 0.72) for z in (0.30, 0.70)],
        # Lower box body
        make_beveled_box("body", "navy", 0.22, 0.14, 0.24, 0.78, 0.66, 0.76, bevel=0.02, segs=3),
        # Smooth arched postal dome top
        make_prism_x("dome", "navy", [
            (0.64, 0.24),
            *[(0.64 + 0.26 * math.sin(math.pi * i / 12), 0.50 - 0.26 * math.cos(math.pi * i / 12)) for i in range(13)],
            (0.64, 0.76),
        ], 0.22, 0.78),
        # Mail chute flap door on front
        make_beveled_box("chute_frame", "steel_dark", 0.27, 0.56, 0.20, 0.73, 0.72, 0.25, bevel=0.012),
        make_beveled_box("chute_flap", "navy", 0.29, 0.58, 0.185, 0.71, 0.695, 0.215, bevel=0.008),
        # Chrome pull handle
        make_tube("handle", "chrome", (0.40, 0.68, 0.168), (0.60, 0.68, 0.168), 0.014, n_seg=10),
        make_tube("hdl_l", "chrome", (0.41, 0.68, 0.168), (0.41, 0.68, 0.20), 0.011, n_seg=8),
        make_tube("hdl_r", "chrome", (0.59, 0.68, 0.168), (0.59, 0.68, 0.20), 0.011, n_seg=8),
        # Decorative red/white postal stripe band
        make_beveled_box("stripe_r", "red", 0.214, 0.44, 0.234, 0.786, 0.49, 0.766, bevel=0.006),
        make_beveled_box("stripe_w", "white", 0.216, 0.49, 0.236, 0.784, 0.525, 0.764, bevel=0.005),
    ]
    return parts


def build_fire_hydrant():
    parts = [
        # Wide bolted base flange
        make_lathe("base_flange", "red", [(0.24, 0.0), (0.24, 0.04), (0.21, 0.065), (0.16, 0.075)], n_seg=24),
        # Main fluted barrel
        make_lathe("barrel", "red", [
            (0.155, 0.07), (0.155, 0.13), (0.145, 0.15), (0.145, 0.54),
            (0.175, 0.56), (0.175, 0.60), (0.15, 0.62)
        ], n_seg=24),
        # Domed bonnet cap
        make_lathe("bonnet", "red", [
            (0.158, 0.61), (0.15, 0.66), (0.12, 0.715), (0.075, 0.75), (0.04, 0.76)
        ], n_seg=24),
        # Top brass pentagon operating nut
        make_tube("top_nut", "brass", (0.5, 0.75, 0.5), (0.5, 0.815, 0.5), 0.042, 0.036, n_seg=5, smooth=False),
        # Front steamer nozzle + brass cap
        make_tube("nozzle_f", "red", (0.5, 0.37, 0.38), (0.5, 0.37, 0.24), 0.078, n_seg=18),
        make_tube("cap_f", "brass", (0.5, 0.37, 0.24), (0.5, 0.37, 0.205), 0.086, n_seg=10, smooth=False),
        make_tube("nut_f", "brass", (0.5, 0.37, 0.205), (0.5, 0.37, 0.175), 0.028, n_seg=5, smooth=False),
        # Left & right hose nozzles + brass caps
        make_tube("nozzle_l", "red", (0.38, 0.42, 0.5), (0.26, 0.42, 0.5), 0.056, n_seg=16),
        make_tube("cap_l", "brass", (0.26, 0.42, 0.5), (0.23, 0.42, 0.5), 0.064, n_seg=8, smooth=False),
        make_tube("nozzle_r", "red", (0.62, 0.42, 0.5), (0.74, 0.42, 0.5), 0.056, n_seg=16),
        make_tube("cap_r", "brass", (0.74, 0.42, 0.5), (0.77, 0.42, 0.5), 0.064, n_seg=8, smooth=False),
    ]
    # Base flange bolts
    for i in range(6):
        a = math.tau * i / 6
        bx, bz = 0.5 + 0.198 * math.cos(a), 0.5 + 0.198 * math.sin(a)
        parts.append(make_tube(f"bolt_{i}", "brass", (bx, 0.035, bz), (bx, 0.068, bz), 0.017, n_seg=6, smooth=False))
    return parts


def build_utility_box_street():
    parts = [
        # Concrete curb pad
        make_beveled_box("pad", "concrete", 0.10, 0.0, 0.18, 0.90, 0.08, 0.82, bevel=0.016),
        # Galvanized steel cabinet
        make_beveled_box("cabinet", "galvanized", 0.16, 0.07, 0.24, 0.84, 0.84, 0.76, bevel=0.02, segs=3),
        # Sloped rain overhang roof
        make_beveled_box("roof", "steel_dark", 0.13, 0.82, 0.20, 0.87, 0.88, 0.80, bevel=0.016),
        # Recessed double doors seam & louver vents
        make_beveled_box("door_l", "galvanized", 0.18, 0.12, 0.225, 0.495, 0.79, 0.245, bevel=0.008),
        make_beveled_box("door_r", "galvanized", 0.505, 0.12, 0.225, 0.82, 0.79, 0.245, bevel=0.008),
        # Warning sticker
        make_face_plate("warn", "warning_sign", 0.56, 0.58, 0.218, 0.74, 0.74, 0.23),
        # Chrome latch handle
        make_beveled_box("latch", "chrome", 0.45, 0.40, 0.212, 0.48, 0.52, 0.23, bevel=0.005),
        # Side conduit pipe entering box
        make_tube("conduit", "steel_dark", (0.86, 0.06, 0.50), (0.86, 0.45, 0.50), 0.026, n_seg=12),
        make_tube("elbow", "steel_dark", (0.80, 0.45, 0.50), (0.86, 0.45, 0.50), 0.028, n_seg=12),
    ]
    for i in range(4):
        y = 0.18 + i * 0.055
        parts.append(make_beveled_box(f"vent_{i}", "steel_dark", 0.22, y, 0.218, 0.42, y + 0.022, 0.232, bevel=0.004))
    return parts


def build_ac_condenser():
    parts = [
        # Rubber anti-vibration feet
        *[make_beveled_box(f"foot_{x}_{z}", "rubber", x - 0.06, 0.0, z - 0.06, x + 0.06, 0.06, z + 0.06, bevel=0.01)
          for x in (0.18, 0.82) for z in (0.24, 0.76)],
        # Main powder-coated unit housing
        make_beveled_box("housing", "white", 0.10, 0.05, 0.18, 0.90, 0.78, 0.82, bevel=0.024, segs=3),
        # Side recessed service panel
        make_beveled_box("service_panel", "steel", 0.68, 0.12, 0.168, 0.86, 0.70, 0.19, bevel=0.008),
        # Dark recessed circular fan shroud on front
        make_lathe("shroud_back", "iron", [(0.23, 0.0), (0.23, 0.03)], n_seg=28, center=(0.40, 0.42, 0.185)).rotate_x(math.pi * 0.5, pivot=(0.40, 0.42, 0.185)),
        # Fan outer protective bezel ring
        make_torus("fan_ring", "steel_dark", (0.40, 0.42, 0.165), 0.235, 0.022, n_major=28, n_minor=10, axis="z"),
        make_torus("fan_ring_mid", "steel_dark", (0.40, 0.42, 0.158), 0.14, 0.010, n_major=24, n_minor=8, axis="z"),
        # Fan center hub
        make_tube("fan_hub", "steel_dark", (0.40, 0.42, 0.15), (0.40, 0.42, 0.20), 0.05, n_seg=16),
        # Copper refrigerant lines on right side
        make_polyline_tube("pipe_1", "copper", [(0.90, 0.26, 0.64), (0.96, 0.26, 0.64), (0.96, 0.10, 0.64)], 0.018, n_seg=10),
        make_polyline_tube("pipe_2", "copper", [(0.90, 0.34, 0.68), (0.96, 0.34, 0.68), (0.96, 0.10, 0.68)], 0.014, n_seg=10),
    ]
    # 5 angled fan blades
    for i in range(5):
        a = math.tau * i / 5
        bx = 0.40 + 0.125 * math.cos(a)
        by = 0.42 + 0.125 * math.sin(a)
        b = make_beveled_box(f"blade_{i}", "steel", bx - 0.085, by - 0.028, 0.172, bx + 0.085, by + 0.028, 0.188, bevel=0.005)
        b.rotate_z(a + 0.25, pivot=(bx, by, 0.18))
        parts.append(b)
    return parts


def build_scaffolding_pole():
    parts = [
        # 4 base plates
        *[make_beveled_box(f"plate_{x}_{z}", "steel_dark", x - 0.065, 0.0, z - 0.065, x + 0.065, 0.028, z + 0.065, bevel=0.005)
          for x in (0.10, 0.90) for z in (0.16, 0.84)],
        # 4 vertical galvanized pipes
        *[make_tube(f"vert_{x}_{z}", "galvanized", (x, 0.02, z), (x, 0.98, z), 0.026, n_seg=14)
          for x in (0.10, 0.90) for z in (0.16, 0.84)],
        # Horizontal ledgers & transoms
        make_tube("led_f_lo", "galvanized", (0.10, 0.26, 0.16), (0.90, 0.26, 0.16), 0.021, n_seg=12),
        make_tube("led_b_lo", "galvanized", (0.10, 0.26, 0.84), (0.90, 0.26, 0.84), 0.021, n_seg=12),
        make_tube("led_f_hi", "galvanized", (0.10, 0.78, 0.16), (0.90, 0.78, 0.16), 0.021, n_seg=12),
        make_tube("led_b_hi", "galvanized", (0.10, 0.78, 0.84), (0.90, 0.78, 0.84), 0.021, n_seg=12),
        make_tube("tr_l", "galvanized", (0.10, 0.26, 0.16), (0.10, 0.26, 0.84), 0.021, n_seg=12),
        make_tube("tr_r", "galvanized", (0.90, 0.26, 0.16), (0.90, 0.26, 0.84), 0.021, n_seg=12),
        # Diagonal cross brace
        make_tube("diag_1", "yellow", (0.10, 0.26, 0.16), (0.90, 0.78, 0.16), 0.017, n_seg=10),
        make_tube("diag_2", "yellow", (0.90, 0.26, 0.16), (0.10, 0.78, 0.16), 0.017, n_seg=10),
        # Timber walk planks
        make_beveled_box("plank_1", "pallet_wood", 0.06, 0.278, 0.20, 0.94, 0.325, 0.48, bevel=0.008),
        make_beveled_box("plank_2", "pallet_wood", 0.06, 0.278, 0.52, 0.94, 0.325, 0.80, bevel=0.008),
    ]
    # Clamps / couplers
    for x in (0.10, 0.90):
        for y in (0.26, 0.78):
            for z in (0.16, 0.84):
                parts.append(make_beveled_box(f"clmp_{x}_{y}_{z}", "iron", x - 0.04, y - 0.036, z - 0.04, x + 0.04, y + 0.036, z + 0.04, bevel=0.008))
    return parts


def build_dumpster_lid_prop():
    # Un-squished 2-yard commercial wheeled dumpster: 2x1x2 footprint (X=0..2.0, Y=0..1.20, Z=0..1.0)
    parts = [
        # 4 heavy industrial swivel caster wheels with fork brackets grounded at Y=0
        *[make_torus(f"wheel_{tag}", "tire", (x, 0.085, z), 0.065, 0.025, n_major=18, n_minor=10, axis="x")
          for tag, x, z in (("fl", 0.24, 0.20), ("fr", 1.76, 0.20), ("bl", 0.24, 0.80), ("br", 1.76, 0.80))],
        *[make_beveled_box(f"caster_{tag}", "steel_dark", x - 0.04, 0.08, z - 0.04, x + 0.04, 0.17, z + 0.04, bevel=0.008)
          for tag, x, z in (("fl", 0.24, 0.20), ("fr", 1.76, 0.20), ("bl", 0.24, 0.80), ("br", 1.76, 0.80))],
        # Tapered ribbed steel bin body
        make_beveled_box("body_lo", "bin_green", 0.14, 0.15, 0.14, 1.86, 0.62, 0.86, bevel=0.022),
        make_beveled_box("body_hi", "bin_green", 0.10, 0.58, 0.10, 1.90, 1.04, 0.90, bevel=0.024),
        # Upper rolled steel rim collar
        make_beveled_box("rim_top", "bin_green", 0.08, 1.01, 0.08, 1.92, 1.08, 0.92, bevel=0.014),
        # Side forklift sleeve pockets
        make_beveled_box("pocket_l", "steel_dark", 0.05, 0.56, 0.26, 0.13, 0.70, 0.74, bevel=0.010),
        make_beveled_box("pocket_r", "steel_dark", 1.87, 0.56, 0.26, 1.95, 0.70, 0.74, bevel=0.010),
        # Front & rear vertical reinforcement ribs
        *[make_beveled_box(f"rib_f_{i}", "bin_green", x - 0.03, 0.20, 0.086, x + 0.03, 1.00, 0.135, bevel=0.008)
          for i, x in enumerate((0.40, 0.80, 1.20, 1.60))],
        *[make_beveled_box(f"rib_b_{i}", "bin_green", x - 0.03, 0.20, 0.865, x + 0.03, 1.00, 0.914, bevel=0.008)
          for i, x in enumerate((0.40, 0.80, 1.20, 1.60))],
        # Horizontal lower belly band
        make_beveled_box("band_mid", "bin_green", 0.095, 0.56, 0.095, 1.905, 0.62, 0.905, bevel=0.010),
        # Twin sleek hinged molded plastic lids (realistic slim profile, not thick pillows!)
        make_beveled_box("lid_l", "bin_lid", 0.09, 1.07, 0.09, 0.985, 1.135, 0.92, bevel=0.016, segs=3),
        make_beveled_box("lid_r", "bin_lid", 1.015, 1.07, 0.09, 1.91, 1.135, 0.92, bevel=0.016, segs=3),
        # Subtle molded lid stiffening ridges & front grip handles
        *[make_beveled_box(f"lrib_l_{i}", "bin_lid", x - 0.025, 1.125, 0.18, x + 0.025, 1.16, 0.84, bevel=0.008)
          for i, x in enumerate((0.28, 0.54, 0.80))],
        *[make_beveled_box(f"lrib_r_{i}", "bin_lid", x - 0.025, 1.125, 0.18, x + 0.025, 1.16, 0.84, bevel=0.008)
          for i, x in enumerate((1.20, 1.46, 1.72))],
        make_beveled_box("grip_l", "bin_lid", 0.42, 1.09, 0.065, 0.66, 1.12, 0.10, bevel=0.006),
        make_beveled_box("grip_r", "bin_lid", 1.34, 1.09, 0.065, 1.58, 1.12, 0.10, bevel=0.006),
        # Rear continuous steel hinge bar & end brackets
        make_tube("hinge", "steel", (0.08, 1.10, 0.92), (1.92, 1.10, 0.92), 0.018, n_seg=12),
        make_beveled_box("hinge_bl", "steel_dark", 0.11, 1.02, 0.89, 0.17, 1.13, 0.94, bevel=0.006),
        make_beveled_box("hinge_bm", "steel_dark", 0.97, 1.02, 0.89, 1.03, 1.13, 0.94, bevel=0.006),
        make_beveled_box("hinge_br", "steel_dark", 1.83, 1.02, 0.89, 1.89, 1.13, 0.94, bevel=0.006),
    ]
    return parts


def build_security_camera_pole():
    parts = [
        # Heavy base flange & bolts
        make_lathe("flange", "iron", [(0.16, 0.0), (0.16, 0.03), (0.12, 0.045), (0.07, 0.045)], n_seg=20),
        # Slim steel pole
        make_tube("pole", "steel_dark", (0.5, 0.03, 0.5), (0.5, 0.82, 0.5), 0.036, 0.030, n_seg=16),
        # Articulated bracket arm pointing forward (-Z)
        make_beveled_box("collar", "iron", 0.45, 0.74, 0.45, 0.55, 0.84, 0.55, bevel=0.012),
        make_tube("arm", "steel", (0.5, 0.79, 0.46), (0.5, 0.79, 0.28), 0.02, n_seg=12),
        make_sphere("joint", "iron", (0.5, 0.79, 0.28), 0.034, 0.034, 0.034, n_lat=8, n_lon=12),
        # Bullet CCTV camera body tilted slightly down
        make_beveled_box("cam_body", "white", 0.42, 0.71, 0.12, 0.58, 0.83, 0.34, bevel=0.022, segs=3).rotate_x(0.24, pivot=(0.5, 0.77, 0.28)),
        # Sun hood visor
        make_beveled_box("visor", "steel_dark", 0.41, 0.81, 0.08, 0.59, 0.85, 0.26, bevel=0.01).rotate_x(0.24, pivot=(0.5, 0.77, 0.28)),
        # Dark optical lens housing & red status LED
        make_tube("lens", "glass_dark", (0.5, 0.75, 0.115), (0.5, 0.75, 0.135), 0.046, n_seg=18).rotate_x(0.24, pivot=(0.5, 0.77, 0.28)),
        make_sphere("status_led", "glow_red", (0.545, 0.795, 0.118), 0.012, 0.012, 0.012, n_lat=6, n_lon=8).rotate_x(0.24, pivot=(0.5, 0.77, 0.28)),
    ]
    return parts


def build_crosswalk_signal():
    parts = [
        # Base & pole
        make_lathe("flange", "iron", [(0.17, 0.0), (0.17, 0.035), (0.12, 0.05), (0.06, 0.05)], n_seg=20),
        make_tube("pole", "steel_dark", (0.5, 0.04, 0.5), (0.5, 0.86, 0.5), 0.038, n_seg=16),
        # Push-button call box mid-height
        make_beveled_box("btn_box", "yellow", 0.44, 0.34, 0.41, 0.56, 0.50, 0.48, bevel=0.01),
        make_tube("push_btn", "chrome", (0.5, 0.42, 0.395), (0.5, 0.42, 0.42), 0.026, n_seg=14),
        # Signal head housing
        make_beveled_box("head", "yellow", 0.30, 0.60, 0.32, 0.70, 0.94, 0.60, bevel=0.022, segs=3),
        # Walk/Don't-Walk beacon face
        make_face_plate("face", "crosswalk_face", 0.34, 0.64, 0.312, 0.66, 0.90, 0.328),
        # Hooded weather visor
        make_beveled_box("visor_top", "iron", 0.31, 0.895, 0.20, 0.69, 0.925, 0.33, bevel=0.008),
        make_beveled_box("visor_l", "iron", 0.31, 0.66, 0.22, 0.335, 0.91, 0.33, bevel=0.006),
        make_beveled_box("visor_r", "iron", 0.665, 0.66, 0.22, 0.69, 0.91, 0.33, bevel=0.006),
    ]
    return parts


TIER2_DOWNTOWN_PROPS = {
    "bike_rack": build_bike_rack,
    "parking_meter": build_parking_meter,
    "newspaper_box": build_newspaper_box,
    "bus_stop_sign": build_bus_stop_sign,
    "planter_box_modern": build_planter_box_modern,
    "bench_backless": build_bench_backless,
    "cafe_table": build_cafe_table,
    "cafe_chair": build_cafe_chair,
    "street_kiosk_atm": build_street_kiosk_atm,
    "vending_machine": build_vending_machine,
    "mailbox_drop": build_mailbox_drop,
    "fire_hydrant": build_fire_hydrant,
    "utility_box_street": build_utility_box_street,
    "ac_condenser": build_ac_condenser,
    "scaffolding_pole": build_scaffolding_pole,
    "dumpster_lid_prop": build_dumpster_lid_prop,
    "security_camera_pole": build_security_camera_pole,
    "crosswalk_signal": build_crosswalk_signal,
}
