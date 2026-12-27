"""Tier 3 — Metro & Transit OBJ props (9 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def build_metro_ticket_kiosk():
    parts = [
        # Anchored dark plinth
        make_beveled_box("plinth", "steel_dark", 0.16, 0.0, 0.24, 0.84, 0.08, 0.82, bevel=0.014),
        # Main stainless kiosk cabinet
        make_beveled_box("cabinet", "steel", 0.18, 0.07, 0.28, 0.82, 0.90, 0.80, bevel=0.022, segs=3),
        # Accent amber header band
        make_beveled_box("header", "amber", 0.16, 0.82, 0.25, 0.84, 0.94, 0.82, bevel=0.014),
        # Glowing fare touchscreen
        make_beveled_box("bezel", "steel_dark", 0.23, 0.48, 0.255, 0.77, 0.78, 0.295, bevel=0.012),
        make_face_plate("screen", "screen_metro", 0.27, 0.52, 0.250, 0.73, 0.74, 0.268),
        # NFC tap pad + card/bill slots
        make_beveled_box("shelf", "steel_dark", 0.20, 0.37, 0.18, 0.80, 0.44, 0.29, bevel=0.012),
        make_beveled_box("tap_pad", "glow_green", 0.26, 0.435, 0.20, 0.44, 0.455, 0.27, bevel=0.005),
        make_beveled_box("card_slot", "iron", 0.50, 0.435, 0.20, 0.62, 0.455, 0.27, bevel=0.004),
        make_beveled_box("bill_slot", "iron", 0.66, 0.435, 0.20, 0.75, 0.455, 0.27, bevel=0.004),
        # Ticket pickup tray
        make_beveled_box("tray", "iron", 0.28, 0.20, 0.26, 0.72, 0.30, 0.295, bevel=0.008),
    ]
    return parts


def build_metro_map_board():
    parts = [
        # Heavy brushed aluminum twin feet
        make_beveled_box("foot_l", "steel_dark", 0.14, 0.0, 0.32, 0.26, 0.06, 0.68, bevel=0.014),
        make_beveled_box("foot_r", "steel_dark", 0.74, 0.0, 0.32, 0.86, 0.06, 0.68, bevel=0.014),
        # Vertical support stanchions
        make_tube("post_l", "steel_dark", (0.20, 0.04, 0.50), (0.20, 0.88, 0.50), 0.032, n_seg=14),
        make_tube("post_r", "steel_dark", (0.80, 0.04, 0.50), (0.80, 0.88, 0.50), 0.032, n_seg=14),
        # Illuminated light-box frame
        make_beveled_box("frame", "navy", 0.08, 0.22, 0.43, 0.92, 0.92, 0.57, bevel=0.018, segs=3),
        # Front & back backlit transit map panels
        make_face_plate("map_f", "metro_map", 0.12, 0.26, 0.422, 0.88, 0.88, 0.438),
        make_face_plate("map_b", "metro_map", 0.12, 0.26, 0.562, 0.88, 0.88, 0.578),
        # Top header cap bar
        make_beveled_box("cap", "steel_dark", 0.07, 0.91, 0.42, 0.93, 0.95, 0.58, bevel=0.012),
    ]
    return parts


def build_metro_bench_double():
    parts = [
        # Heavy arched cast-aluminum end frames
        make_beveled_box("leg_l", "steel_dark", 0.08, 0.0, 0.14, 0.16, 0.42, 0.86, bevel=0.02, segs=3),
        make_beveled_box("leg_r", "steel_dark", 0.84, 0.0, 0.14, 0.92, 0.42, 0.86, bevel=0.02, segs=3),
        # Center spine support
        make_beveled_box("spine", "steel_dark", 0.08, 0.36, 0.46, 0.92, 0.78, 0.54, bevel=0.014),
    ]
    # Dual front & rear seat slats (oak/warm timber)
    for z0 in (0.14, 0.25, 0.36):
        parts.append(make_beveled_box(f"seat_f_{z0}", "oak_warm", 0.04, 0.415, z0, 0.96, 0.465, z0 + 0.09, bevel=0.012))
    for z0 in (0.55, 0.66, 0.77):
        parts.append(make_beveled_box(f"seat_b_{z0}", "oak_warm", 0.04, 0.415, z0, 0.96, 0.465, z0 + 0.09, bevel=0.012))
    # Dual angled backrest slats
    parts.append(make_beveled_box("back_f", "oak_warm", 0.04, 0.60, 0.42, 0.96, 0.78, 0.47, bevel=0.014))
    parts.append(make_beveled_box("back_b", "oak_warm", 0.04, 0.60, 0.53, 0.96, 0.78, 0.58, bevel=0.014))
    # Chrome center armrests
    for x in (0.12, 0.50, 0.88):
        parts.append(make_polyline_tube(f"arm_f_{x}", "chrome", [(x, 0.46, 0.18), (x, 0.58, 0.21), (x, 0.58, 0.42)], 0.014, n_seg=10))
        parts.append(make_polyline_tube(f"arm_b_{x}", "chrome", [(x, 0.46, 0.82), (x, 0.58, 0.79), (x, 0.58, 0.58)], 0.014, n_seg=10))
    return parts


def build_metro_trash_pair():
    parts = [
        # Shared plinth base
        make_beveled_box("base", "steel_dark", 0.08, 0.0, 0.28, 0.92, 0.06, 0.72, bevel=0.014),
        # Waste cylinder (left, charcoal top)
        make_lathe("bin_l", "steel", [(0.175, 0.05), (0.175, 0.76), (0.182, 0.78)], n_seg=24, center=(0.28, 0.0, 0.50)),
        make_lathe("lid_l", "steel_dark", [(0.186, 0.76), (0.186, 0.82), (0.12, 0.835), (0.10, 0.78)], n_seg=24, center=(0.28, 0.0, 0.50), cap_top=False),
        make_beveled_box("tag_l", "amber", 0.20, 0.62, 0.318, 0.36, 0.70, 0.335, bevel=0.005),
        # Recycling cylinder (right, teal/blue top)
        make_lathe("bin_r", "steel", [(0.175, 0.05), (0.175, 0.76), (0.182, 0.78)], n_seg=24, center=(0.72, 0.0, 0.50)),
        make_lathe("lid_r", "teal", [(0.186, 0.76), (0.186, 0.82), (0.12, 0.835), (0.10, 0.78)], n_seg=24, center=(0.72, 0.0, 0.50), cap_top=False),
        make_beveled_box("tag_r", "blue", 0.64, 0.62, 0.318, 0.80, 0.70, 0.335, bevel=0.005),
        # Center bridge bar
        make_beveled_box("bridge", "steel_dark", 0.44, 0.48, 0.46, 0.56, 0.56, 0.54, bevel=0.01),
    ]
    return parts


def build_payphone_booth():
    parts = [
        # Wall-mounted rear backplate
        make_beveled_box("backplate", "steel_dark", 0.20, 0.14, 0.68, 0.80, 0.90, 0.76, bevel=0.014),
        # Curved stainless acoustic side wings & top hood
        make_beveled_box("wing_l", "steel", 0.18, 0.26, 0.26, 0.22, 0.90, 0.74, bevel=0.012),
        make_beveled_box("wing_r", "steel", 0.78, 0.26, 0.26, 0.82, 0.90, 0.74, bevel=0.012),
        make_beveled_box("hood_top", "steel", 0.18, 0.86, 0.26, 0.82, 0.92, 0.74, bevel=0.016),
        # Internal phone intercom unit
        make_beveled_box("phone_box", "steel_dark", 0.34, 0.36, 0.56, 0.66, 0.78, 0.70, bevel=0.016),
        make_beveled_box("keypad", "chrome", 0.46, 0.48, 0.545, 0.61, 0.64, 0.57, bevel=0.005),
        make_beveled_box("coin_plate", "amber", 0.37, 0.68, 0.545, 0.63, 0.75, 0.568, bevel=0.004),
        # Handset on cradle + coiled cord
        make_beveled_box("earpiece", "iron", 0.36, 0.62, 0.51, 0.43, 0.69, 0.56, bevel=0.012),
        make_beveled_box("mouthpiece", "iron", 0.36, 0.42, 0.51, 0.43, 0.49, 0.56, bevel=0.012),
        make_tube("handset_bar", "iron", (0.395, 0.48, 0.535), (0.395, 0.63, 0.535), 0.022, n_seg=10),
        make_polyline_tube("cord", "cable", [(0.395, 0.42, 0.53), (0.36, 0.30, 0.48), (0.44, 0.28, 0.56), (0.44, 0.37, 0.60)], 0.01, n_seg=8),
        # Emergency beacon light on top
        make_beveled_box("beacon_base", "iron", 0.44, 0.91, 0.42, 0.56, 0.94, 0.54, bevel=0.006),
        make_sphere("beacon", "glow_amber", (0.50, 0.96, 0.48), 0.045, 0.038, 0.045, n_lat=8, n_lon=12),
    ]
    return parts


def build_cable_tray_wall():
    parts = [
        # Side ladder rails along X
        make_beveled_box("rail_f", "galvanized", 0.0, 0.46, 0.30, 1.0, 0.56, 0.34, bevel=0.006),
        make_beveled_box("rail_b", "galvanized", 0.0, 0.46, 0.66, 1.0, 0.56, 0.70, bevel=0.006),
        # Wall mounting brackets on rear (+Z)
        make_beveled_box("brk_l", "steel_dark", 0.14, 0.36, 0.68, 0.22, 0.62, 0.96, bevel=0.006),
        make_beveled_box("brk_r", "steel_dark", 0.78, 0.36, 0.68, 0.86, 0.62, 0.96, bevel=0.006),
        make_beveled_box("wall_l", "steel_dark", 0.11, 0.30, 0.92, 0.25, 0.66, 1.0, bevel=0.006),
        make_beveled_box("wall_r", "steel_dark", 0.75, 0.30, 0.92, 0.89, 0.66, 1.0, bevel=0.006),
    ]
    # Cross rungs
    for i in range(6):
        x = 0.08 + i * 0.168
        parts.append(make_beveled_box(f"rung_{i}", "galvanized", x - 0.018, 0.47, 0.33, x + 0.018, 0.495, 0.67, bevel=0.004))
    # Bundled heavy power/data cables running inside tray
    for idx, (cz, cy, r, mat) in enumerate([
        (0.40, 0.525, 0.028, "cable"),
        (0.47, 0.52, 0.022, "orange"),
        (0.54, 0.525, 0.026, "cable"),
        (0.60, 0.518, 0.018, "yellow"),
    ]):
        parts.append(make_tube(f"cable_{idx}", mat, (0.0, cy, cz), (1.0, cy, cz), r, n_seg=10))
    return parts


def build_tunnel_fan_unit():
    parts = [
        # Heavy ceiling/wall mounting brackets
        make_beveled_box("brk_l", "steel_dark", 0.20, 0.84, 0.28, 0.30, 1.0, 0.38, bevel=0.008),
        make_beveled_box("brk_r", "steel_dark", 0.70, 0.84, 0.28, 0.80, 1.0, 0.38, bevel=0.008),
        make_beveled_box("brk_bl", "steel_dark", 0.20, 0.84, 0.62, 0.30, 1.0, 0.72, bevel=0.008),
        make_beveled_box("brk_br", "steel_dark", 0.70, 0.84, 0.62, 0.80, 1.0, 0.72, bevel=0.008),
        # Thick circular steel axial shroud (along Z)
        make_hollow_ring("shroud", "steel_dark", (0.5, 0.5, 0.14), 0.30, 0.36, 0.72, n_seg=28).rotate_x(math.pi * 0.5, pivot=(0.5, 0.5, 0.14)),
        # Front & rear flared intake rings
        make_torus("ring_f", "yellow", (0.5, 0.5, 0.14), 0.34, 0.03, n_major=28, n_minor=10, axis="z"),
        make_torus("ring_b", "steel", (0.5, 0.5, 0.86), 0.34, 0.03, n_major=28, n_minor=10, axis="z"),
        # Center motor pod
        make_tube("motor_pod", "iron", (0.5, 0.5, 0.26), (0.5, 0.5, 0.74), 0.105, n_seg=18),
        make_sphere("nose_cone", "steel", (0.5, 0.5, 0.26), 0.105, 0.105, 0.07, n_lat=8, n_lon=16),
    ]
    # 6 curved axial turbine blades
    for i in range(6):
        a = math.tau * i / 6
        bx = 0.5 + 0.19 * math.cos(a)
        by = 0.5 + 0.19 * math.sin(a)
        b = make_beveled_box(f"blade_{i}", "steel", bx - 0.10, by - 0.032, 0.38, bx + 0.10, by + 0.032, 0.43, bevel=0.006)
        b.rotate_z(a + 0.35, pivot=(bx, by, 0.405))
        parts.append(b)
    return parts


def build_third_rail_cover():
    parts = [
        # Insulator ceramic support pots
        make_lathe("ins_l", "ceramic_white", [(0.09, 0.0), (0.08, 0.08), (0.09, 0.12), (0.07, 0.18)], n_seg=16, center=(0.20, 0.0, 0.50)),
        make_lathe("ins_r", "ceramic_white", [(0.09, 0.0), (0.08, 0.08), (0.09, 0.12), (0.07, 0.18)], n_seg=16, center=(0.80, 0.0, 0.50)),
        # Steel third rail I-beam inside
        make_beveled_box("rail_bot", "rust", 0.0, 0.16, 0.41, 1.0, 0.20, 0.59, bevel=0.005),
        make_beveled_box("rail_web", "rust", 0.0, 0.19, 0.47, 1.0, 0.31, 0.53, bevel=0.004),
        make_beveled_box("rail_top", "steel", 0.0, 0.30, 0.42, 1.0, 0.35, 0.58, bevel=0.006),
        # Fiberglass protective yellow shroud hood
        make_beveled_box("hood_top", "yellow", 0.0, 0.39, 0.30, 1.0, 0.46, 0.70, bevel=0.014),
        make_beveled_box("hood_f", "yellow", 0.0, 0.28, 0.28, 1.0, 0.44, 0.34, bevel=0.01),
        make_beveled_box("hood_b", "yellow", 0.0, 0.28, 0.66, 1.0, 0.44, 0.72, bevel=0.01),
        # Bracket clamps connecting rail to shroud
        make_beveled_box("brk_l", "iron", 0.17, 0.18, 0.34, 0.23, 0.44, 0.66, bevel=0.008),
        make_beveled_box("brk_r", "iron", 0.77, 0.18, 0.34, 0.83, 0.44, 0.66, bevel=0.008),
    ]
    return parts


def build_track_signal_light():
    parts = [
        # Bolted trackside concrete footing
        make_beveled_box("footing", "concrete", 0.26, 0.0, 0.26, 0.74, 0.10, 0.74, bevel=0.016),
        make_lathe("flange", "iron", [(0.14, 0.09), (0.14, 0.13), (0.08, 0.15)], n_seg=16),
        # Signal mast pole
        make_tube("mast", "steel_dark", (0.5, 0.12, 0.5), (0.5, 0.88, 0.5), 0.042, n_seg=16),
        # Rounded oval signal head housing
        make_beveled_box("head", "iron", 0.34, 0.38, 0.36, 0.66, 0.94, 0.60, bevel=0.045, segs=3),
    ]
    # 3 hooded lenses: red (top), amber (mid), green (bottom)
    for idx, (ly, mat) in enumerate([(0.82, "glow_red"), (0.66, "glow_amber"), (0.50, "glow_green")]):
        parts.append(make_tube(f"lens_{idx}", mat, (0.5, ly, 0.345), (0.5, ly, 0.37), 0.056, n_seg=18))
        parts.append(make_hollow_ring(f"hood_{idx}", "steel_dark", (0.5, ly, 0.25), 0.058, 0.072, 0.12, n_seg=18).rotate_x(math.pi * 0.5, pivot=(0.5, ly, 0.25)))
    return parts


TIER3_METRO_PROPS = {
    "metro_ticket_kiosk": build_metro_ticket_kiosk,
    "metro_map_board": build_metro_map_board,
    "metro_bench_double": build_metro_bench_double,
    "metro_trash_pair": build_metro_trash_pair,
    "payphone_booth": build_payphone_booth,
    "cable_tray_wall": build_cable_tray_wall,
    "tunnel_fan_unit": build_tunnel_fan_unit,
    "third_rail_cover": build_third_rail_cover,
    "track_signal_light": build_track_signal_light,
}
