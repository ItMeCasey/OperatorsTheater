"""Tier 7 — 24 brand-new sleek MODERN / contemporary OBJ props."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


# ---------------------------------------------------------------------------
# Modern Street / Commercial (7)
# ---------------------------------------------------------------------------

def build_ev_charger_station():
    parts = [
        # Bolted concrete plinth & dark anodized base collar
        make_beveled_box("plinth", "concrete_dark", 0.24, 0.0, 0.28, 0.76, 0.05, 0.72, bevel=0.01),
        make_beveled_box("base_trim", "charcoal_matte", 0.29, 0.045, 0.34, 0.71, 0.09, 0.66, bevel=0.01),
        # Slim matte-white front & charcoal rear EV pedestal monolith
        make_beveled_box("pillar_back", "charcoal_matte", 0.32, 0.08, 0.44, 0.68, 0.96, 0.64, bevel=0.028, segs=3),
        make_beveled_box("pillar_front", "white_matte", 0.33, 0.12, 0.36, 0.67, 0.94, 0.46, bevel=0.022, segs=3),
        # Side brushed aluminum accent ribs
        make_beveled_box("trim_l", "aluminum_anodized", 0.31, 0.12, 0.42, 0.34, 0.94, 0.47, bevel=0.006),
        make_beveled_box("trim_r", "aluminum_anodized", 0.66, 0.12, 0.42, 0.69, 0.94, 0.47, bevel=0.006),
        # Glowing cyan LED charge status ring on top crown
        make_beveled_box("led_crown", "glow_cyan", 0.36, 0.90, 0.352, 0.64, 0.928, 0.40, bevel=0.004),
        make_torus("led_ring", "glow_cyan", (0.50, 0.56, 0.352), 0.075, 0.011, n_major=22, n_minor=8, axis="z"),
        # Crisp dark EV UI status display
        make_beveled_box("scr_frame", "charcoal_matte", 0.37, 0.66, 0.345, 0.63, 0.86, 0.375, bevel=0.008),
        make_face_plate("scr_ui", "screen_ev_ui", 0.39, 0.68, 0.338, 0.61, 0.84, 0.356),
        # Right-side holstered charging gun + coiled heavy cable
        make_beveled_box("holster", "charcoal_matte", 0.67, 0.48, 0.44, 0.74, 0.64, 0.58, bevel=0.01),
        make_tube("gun_nozzle", "charcoal_matte", (0.71, 0.56, 0.51), (0.71, 0.66, 0.43), 0.022, 0.018, n_seg=12),
        make_tube("gun_grip", "rubber", (0.71, 0.56, 0.51), (0.71, 0.44, 0.57), 0.02, n_seg=10),
        make_polyline_tube("cable", "cable", [
            (0.71, 0.44, 0.57), (0.75, 0.28, 0.58), (0.76, 0.18, 0.50),
            (0.72, 0.26, 0.43), (0.67, 0.34, 0.49), (0.64, 0.24, 0.56),
        ], 0.013, n_seg=8),
    ]
    return parts


def build_escooter_dock():
    parts = [
        # Low-profile brushed aluminum charging rail baseplate
        make_beveled_box("rail_base", "charcoal_matte", 0.04, 0.0, 0.34, 0.96, 0.055, 0.68, bevel=0.014),
        make_beveled_box("rail_trim", "aluminum_anodized", 0.06, 0.05, 0.40, 0.94, 0.08, 0.62, bevel=0.008),
        # Subtle glowing cyan charging deck strip
        make_beveled_box("led_strip", "glow_cyan", 0.10, 0.078, 0.42, 0.90, 0.092, 0.445, bevel=0.002),
    ]
    # 3 vertical sleek locking posts with angled NFC/status LEDs
    for i, x in enumerate((0.20, 0.50, 0.80)):
        parts.append(make_beveled_box(f"post_{i}", "aluminum_anodized", x - 0.035, 0.07, 0.48, x + 0.035, 0.58, 0.58, bevel=0.01))
        parts.append(make_beveled_box(f"post_cap_{i}", "charcoal_matte", x - 0.04, 0.55, 0.46, x + 0.04, 0.62, 0.59, bevel=0.012))
        parts.append(make_beveled_box(f"lock_led_{i}", "glow_cyan" if i != 1 else "glow_green",
                                      x - 0.022, 0.57, 0.448, x + 0.022, 0.598, 0.468, bevel=0.002))
        # Wheel cradle bumper
        parts.append(make_beveled_box(f"cradle_{i}", "charcoal_matte", x - 0.065, 0.055, 0.35, x + 0.065, 0.14, 0.42, bevel=0.008))
    return parts


def build_outdoor_heater():
    parts = [
        # Heavy brushed stainless round tank base & lower shroud
        make_lathe("base_foot", "charcoal_matte", [(0.24, 0.0), (0.24, 0.025), (0.21, 0.045)], n_seg=24),
        make_lathe("tank_body", "aluminum_anodized", [
            (0.185, 0.04), (0.19, 0.30), (0.175, 0.38), (0.11, 0.44), (0.048, 0.47)
        ], n_seg=24),
        # Slim vertical stainless pole
        make_lathe("pole", "steel", [(0.038, 0.46), (0.034, 0.72)], n_seg=18),
        # Burner core & warm glowing emitter mesh
        make_lathe("burner_core", "ember", [(0.065, 0.72), (0.072, 0.80), (0.065, 0.88)], n_seg=18),
        # Domed parabolic stainless reflector hat
        make_lathe("reflector", "aluminum_anodized", [
            (0.02, 0.96), (0.12, 0.955), (0.26, 0.925), (0.37, 0.885), (0.365, 0.875), (0.10, 0.915)
        ], n_seg=28),
    ]
    # 6 vertical slim burner cage guard rods
    for i in range(6):
        a = math.tau * i / 6
        rx, rz = 0.50 + 0.095 * math.cos(a), 0.50 + 0.095 * math.sin(a)
        parts.append(make_tube(f"cage_{i}", "steel_dark", (rx, 0.71, rz), (rx, 0.895, rz), 0.008, n_seg=6))
    parts.append(make_torus("cage_ring_lo", "steel_dark", (0.5, 0.72, 0.5), 0.095, 0.008, n_major=18, n_minor=6, axis="y"))
    parts.append(make_torus("cage_ring_hi", "steel_dark", (0.5, 0.885, 0.5), 0.095, 0.008, n_major=18, n_minor=6, axis="y"))
    return parts


def build_menu_aframe():
    parts = [
        # Front angled matte-black A-frame leaf with recessed crisp menu board
        make_beveled_box("frame_f", "charcoal_matte", 0.20, 0.0, 0.42, 0.80, 0.84, 0.46, bevel=0.014).rotate_x(0.18, pivot=(0.50, 0.84, 0.48)),
        make_face_plate("menu_f", "screen_cafe_menu", 0.24, 0.14, 0.412, 0.76, 0.79, 0.432).rotate_x(0.18, pivot=(0.50, 0.84, 0.48)),
        # Rear angled matte-black A-frame leaf
        make_beveled_box("frame_b", "charcoal_matte", 0.20, 0.0, 0.54, 0.80, 0.84, 0.58, bevel=0.014).rotate_x(-0.18, pivot=(0.50, 0.84, 0.52)),
        make_face_plate("menu_b", "screen_cafe_menu", 0.24, 0.14, 0.568, 0.76, 0.79, 0.588, front_face="south").rotate_x(-0.18, pivot=(0.50, 0.84, 0.52)),
        # Top anodized hinge bar & lower spreader chains/bars
        make_tube("hinge", "aluminum_anodized", (0.20, 0.84, 0.50), (0.80, 0.84, 0.50), 0.016, n_seg=10),
        make_tube("stay_l", "aluminum_anodized", (0.22, 0.22, 0.34), (0.22, 0.22, 0.66), 0.008, n_seg=6),
        make_tube("stay_r", "aluminum_anodized", (0.78, 0.22, 0.34), (0.78, 0.22, 0.66), 0.008, n_seg=6),
    ]
    return parts


def build_rooftop_skylight_unit():
    parts = [
        # Architectural sloped perimeter curb in dark charcoal aluminum
        make_beveled_box("curb_f", "charcoal_matte", 0.04, 0.0, 0.04, 0.96, 0.18, 0.14, bevel=0.01),
        make_beveled_box("curb_b", "charcoal_matte", 0.04, 0.0, 0.86, 0.96, 0.38, 0.96, bevel=0.01),
        make_prism_x("curb_l", "charcoal_matte", [(0.0, 0.04), (0.0, 0.96), (0.38, 0.96), (0.18, 0.04)], 0.04, 0.14),
        make_prism_x("curb_r", "charcoal_matte", [(0.0, 0.04), (0.0, 0.96), (0.38, 0.96), (0.18, 0.04)], 0.86, 0.96),
        # Sloped smoked glass glazing panel (tilted toward -Z front so low edge sits on curb_f)
        make_beveled_box("glass_pane", "glass_tint", 0.07, 0.25, 0.05, 0.93, 0.30, 0.95, bevel=0.008).rotate_x(-0.21, pivot=(0.50, 0.28, 0.50)),
        # Anodized aluminum perimeter & center mullions
        make_beveled_box("mullion_l", "aluminum_anodized", 0.05, 0.26, 0.04, 0.10, 0.32, 0.96, bevel=0.006).rotate_x(-0.21, pivot=(0.50, 0.28, 0.50)),
        make_beveled_box("mullion_r", "aluminum_anodized", 0.90, 0.26, 0.04, 0.95, 0.32, 0.96, bevel=0.006).rotate_x(-0.21, pivot=(0.50, 0.28, 0.50)),
        make_beveled_box("mullion_c", "aluminum_anodized", 0.48, 0.26, 0.04, 0.52, 0.325, 0.96, bevel=0.006).rotate_x(-0.21, pivot=(0.50, 0.28, 0.50)),
        make_beveled_box("mullion_f", "aluminum_anodized", 0.05, 0.26, 0.04, 0.95, 0.32, 0.09, bevel=0.006).rotate_x(-0.21, pivot=(0.50, 0.28, 0.50)),
        make_beveled_box("mullion_b", "aluminum_anodized", 0.05, 0.26, 0.91, 0.95, 0.32, 0.96, bevel=0.006).rotate_x(-0.21, pivot=(0.50, 0.28, 0.50)),
    ]
    return parts


def build_flagpole_banner():
    parts = [
        # Slim matte-charcoal base plate & tapered street pole
        make_lathe("base_plate", "charcoal_matte", [(0.14, 0.0), (0.14, 0.03), (0.09, 0.055)], n_seg=20, center=(0.24, 0.0, 0.50)),
        make_lathe("pole", "charcoal_matte", [(0.045, 0.05), (0.038, 0.50), (0.030, 0.96), (0.042, 0.98)], n_seg=18, center=(0.24, 0.0, 0.50)),
        # Horizontal aluminum banner outrigger arms
        make_tube("arm_hi", "aluminum_anodized", (0.24, 0.90, 0.50), (0.84, 0.90, 0.50), 0.015, n_seg=10),
        make_tube("arm_lo", "aluminum_anodized", (0.24, 0.34, 0.50), (0.84, 0.34, 0.50), 0.015, n_seg=10),
        make_sphere("finial_hi", "aluminum_anodized", (0.845, 0.90, 0.50), 0.022, 0.022, 0.022, n_lat=6, n_lon=8),
        make_sphere("finial_lo", "aluminum_anodized", (0.845, 0.34, 0.50), 0.022, 0.022, 0.022, n_lat=6, n_lon=8),
        # Taut modern vertical graphic fabric banner
        make_beveled_box("banner_core", "banner_modern", 0.32, 0.355, 0.486, 0.80, 0.885, 0.514, bevel=0.006),
        make_face_plate("banner_f", "banner_modern", 0.325, 0.36, 0.480, 0.795, 0.88, 0.494),
        make_face_plate("banner_b", "banner_modern", 0.325, 0.36, 0.506, 0.795, 0.88, 0.520, front_face="south"),
    ]
    return parts


def build_dumpster_compactor():
    parts = [
        # Heavy steel skid rails
        make_beveled_box("skid_l", "iron", 0.10, 0.0, 0.10, 0.22, 0.06, 0.90, bevel=0.008),
        make_beveled_box("skid_r", "iron", 0.78, 0.0, 0.10, 0.90, 0.06, 0.90, bevel=0.008),
        # Sleek matte-charcoal modern compactor enclosure body
        make_beveled_box("body", "charcoal_matte", 0.08, 0.05, 0.14, 0.92, 0.72, 0.90, bevel=0.022, segs=3),
        # Brushed aluminum vertical structural ribs
        *[make_beveled_box(f"rib_{x}", "aluminum_anodized", x - 0.018, 0.08, 0.132, x + 0.018, 0.70, 0.16, bevel=0.004)
          for x in (0.14, 0.86)],
        # Angled modern front feed chute hood
        make_beveled_box("chute_hood", "steel_dark", 0.14, 0.48, 0.06, 0.86, 0.84, 0.36, bevel=0.018, segs=2).rotate_x(0.28, pivot=(0.50, 0.66, 0.26)),
        make_beveled_box("chute_flap", "aluminum_anodized", 0.20, 0.56, 0.075, 0.80, 0.76, 0.12, bevel=0.008).rotate_x(0.28, pivot=(0.50, 0.66, 0.26)),
        # Top access lid & compact status panel with green LED
        make_beveled_box("top_cap", "aluminum_anodized", 0.10, 0.71, 0.28, 0.90, 0.76, 0.88, bevel=0.012),
        make_beveled_box("ctrl_box", "iron", 0.74, 0.24, 0.115, 0.87, 0.42, 0.16, bevel=0.006),
        make_beveled_box("ctrl_led", "glow_green", 0.77, 0.35, 0.108, 0.84, 0.385, 0.124, bevel=0.002),
    ]
    return parts


# ---------------------------------------------------------------------------
# Modern Metro / Transit (3)
# ---------------------------------------------------------------------------

def build_digital_arrival_sign():
    parts = [
        # Ceiling twin suspension drop rods
        make_tube("rod_l", "aluminum_anodized", (0.20, 0.78, 0.50), (0.20, 1.0, 0.50), 0.016, n_seg=10),
        make_tube("rod_r", "aluminum_anodized", (0.80, 0.78, 0.50), (0.80, 1.0, 0.50), 0.016, n_seg=10),
        make_lathe("mount_l", "charcoal_matte", [(0.045, 0.97), (0.045, 1.0)], n_seg=14, center=(0.20, 0.0, 0.50)),
        make_lathe("mount_r", "charcoal_matte", [(0.045, 0.97), (0.045, 1.0)], n_seg=14, center=(0.80, 0.0, 0.50)),
        # Sleek brushed-steel double-sided suspended display housing
        make_beveled_box("housing", "aluminum_anodized", 0.04, 0.42, 0.41, 0.96, 0.80, 0.59, bevel=0.022, segs=3),
        make_beveled_box("bezel_f", "charcoal_matte", 0.06, 0.44, 0.402, 0.94, 0.78, 0.43, bevel=0.008),
        make_face_plate("eta_f", "screen_arrival_led", 0.085, 0.465, 0.396, 0.915, 0.755, 0.412),
        make_beveled_box("bezel_b", "charcoal_matte", 0.06, 0.44, 0.57, 0.94, 0.78, 0.598, bevel=0.008),
        make_face_plate("eta_b", "screen_arrival_led", 0.085, 0.465, 0.588, 0.915, 0.755, 0.604, front_face="south"),
        # Bottom subtle cyan edge status strip
        make_beveled_box("led_bar", "glow_cyan", 0.16, 0.412, 0.47, 0.84, 0.426, 0.53, bevel=0.002),
    ]
    return parts


def build_fare_validator_post():
    parts = [
        # Bolted stainless floor flange
        make_lathe("flange", "aluminum_anodized", [(0.15, 0.0), (0.15, 0.03), (0.11, 0.055)], n_seg=22),
        # Sleek tapered charcoal transit pillar
        make_beveled_box("pillar", "charcoal_matte", 0.39, 0.045, 0.40, 0.61, 0.78, 0.60, bevel=0.024, segs=3),
        make_beveled_box("front_inlay", "aluminum_anodized", 0.42, 0.12, 0.388, 0.58, 0.70, 0.42, bevel=0.008),
        # Angled NFC tap-card reader head
        make_beveled_box("head", "charcoal_matte", 0.36, 0.72, 0.34, 0.64, 0.90, 0.62, bevel=0.024, segs=3).rotate_x(0.38, pivot=(0.50, 0.81, 0.48)),
        # Glowing cyan NFC tap pad ring
        make_beveled_box("pad_face", "white_matte", 0.39, 0.755, 0.326, 0.61, 0.88, 0.36, bevel=0.008).rotate_x(0.38, pivot=(0.50, 0.81, 0.48)),
        make_torus("nfc_ring", "glow_cyan", (0.50, 0.818, 0.322), 0.068, 0.011, n_major=22, n_minor=8, axis="z").rotate_x(0.38, pivot=(0.50, 0.81, 0.48)),
    ]
    return parts


def build_hand_sanitizer_stand():
    parts = [
        # Heavy flat brushed stainless circular base
        make_lathe("base", "aluminum_anodized", [(0.19, 0.0), (0.19, 0.022), (0.175, 0.036)], n_seg=24),
        # Slim minimalist tubular stainless mast
        make_lathe("mast", "steel", [(0.028, 0.03), (0.024, 0.76)], n_seg=18),
        # Rounded white matte dispenser housing
        make_beveled_box("dispenser", "white_matte", 0.41, 0.68, 0.38, 0.59, 0.94, 0.52, bevel=0.024, segs=3),
        make_beveled_box("window", "glass_tint", 0.47, 0.76, 0.372, 0.53, 0.88, 0.392, bevel=0.004),
        make_beveled_box("nozzle_led", "glow_cyan", 0.475, 0.672, 0.41, 0.525, 0.688, 0.44, bevel=0.002),
        # Projecting lower drip tray
        make_beveled_box("drip_tray", "charcoal_matte", 0.40, 0.52, 0.32, 0.60, 0.56, 0.50, bevel=0.012),
    ]
    return parts


# ---------------------------------------------------------------------------
# Modern Office / Living / Tech (10)
# ---------------------------------------------------------------------------

def build_laptop_open():
    parts = [
        # Ultra-thin anodized aluminum chassis base
        make_beveled_box("base", "aluminum_anodized", 0.14, 0.0, 0.24, 0.86, 0.036, 0.72, bevel=0.008, segs=2),
        # Recessed dark chiclet keyboard & centered trackpad
        make_face_plate("kbd", "keyboard_modern", 0.16, 0.034, 0.26, 0.84, 0.042, 0.70, front_face="top"),
        # Slim dark cylindrical hinge
        make_tube("hinge", "charcoal_matte", (0.20, 0.038, 0.71), (0.80, 0.038, 0.71), 0.014, n_seg=10),
        # Ultra-thin angled anodized lid + crisp bright display
        make_beveled_box("lid", "aluminum_anodized", 0.14, 0.035, 0.70, 0.86, 0.50, 0.728, bevel=0.008).rotate_x(-0.24, pivot=(0.50, 0.038, 0.71)),
        make_beveled_box("bezel", "charcoal_matte", 0.155, 0.05, 0.692, 0.845, 0.485, 0.708, bevel=0.004).rotate_x(-0.24, pivot=(0.50, 0.038, 0.71)),
        make_face_plate("screen", "screen_laptop_ui", 0.17, 0.068, 0.686, 0.83, 0.47, 0.700).rotate_x(-0.24, pivot=(0.50, 0.038, 0.71)),
    ]
    return parts


def build_lcd_monitor():
    parts = [
        # Minimal slim brushed aluminum base plate & angled neck stand
        make_beveled_box("base", "aluminum_anodized", 0.34, 0.0, 0.38, 0.66, 0.022, 0.64, bevel=0.007),
        make_beveled_box("neck", "aluminum_anodized", 0.46, 0.02, 0.54, 0.54, 0.36, 0.585, bevel=0.008).rotate_x(-0.14, pivot=(0.50, 0.02, 0.56)),
        # Frameless ultra-thin modern widescreen LCD panel
        make_beveled_box("panel_back", "charcoal_matte", 0.08, 0.19, 0.45, 0.92, 0.64, 0.495, bevel=0.012, segs=2),
        make_beveled_box("chin", "aluminum_anodized", 0.08, 0.185, 0.442, 0.92, 0.21, 0.462, bevel=0.004),
        make_face_plate("screen", "screen_lcd_ui", 0.095, 0.212, 0.440, 0.905, 0.625, 0.456),
        # Tiny power indicator LED
        make_beveled_box("pwr_led", "glow_cyan", 0.84, 0.192, 0.436, 0.87, 0.204, 0.448, bevel=0.001),
    ]
    return parts


def build_desktop_tower_modern():
    parts = [
        # 4 minimalist machined aluminum feet
        *[make_tube(f"foot_{x}_{z}", "aluminum_anodized", (x, 0.0, z), (x, 0.032, z), 0.026, n_seg=12)
          for x in (0.34, 0.66) for z in (0.26, 0.74)],
        # Sleek matte-charcoal modern ATX mid-tower chassis
        make_beveled_box("chassis", "charcoal_matte", 0.29, 0.03, 0.18, 0.71, 0.78, 0.82, bevel=0.018, segs=3),
        # Front brushed aluminum intake panel & vertical cyan LED accent bar
        make_beveled_box("front_panel", "aluminum_anodized", 0.31, 0.06, 0.168, 0.69, 0.75, 0.198, bevel=0.008),
        make_beveled_box("front_led", "glow_cyan", 0.335, 0.10, 0.160, 0.358, 0.71, 0.178, bevel=0.002),
        # Front I/O buttons/ports on top edge
        make_beveled_box("io_bar", "iron", 0.38, 0.768, 0.20, 0.62, 0.79, 0.25, bevel=0.004),
        # Tempered glass side panel on -X with subtle glowing cyan fan rings inside
        make_beveled_box("glass_side", "glass_tint", 0.278, 0.08, 0.22, 0.298, 0.73, 0.78, bevel=0.005),
        make_torus("fan_glow_1", "glow_cyan", (0.276, 0.50, 0.38), 0.085, 0.010, n_major=20, n_minor=8, axis="x"),
        make_torus("fan_glow_2", "glow_cyan", (0.276, 0.28, 0.38), 0.085, 0.010, n_major=20, n_minor=8, axis="x"),
    ]
    return parts


def build_printer_copier():
    parts = [
        # Lower caster-base commercial paper-tray pedestal
        make_beveled_box("lower_body", "white_matte", 0.14, 0.03, 0.18, 0.86, 0.54, 0.82, bevel=0.018, segs=3),
        *[make_sphere(f"wheel_{x}_{z}", "rubber", (x, 0.025, z), 0.025, 0.025, 0.025, n_lat=6, n_lon=8)
          for x in (0.20, 0.80) for z in (0.24, 0.76)],
        # Charcoal upper output bin recess
        make_beveled_box("output_bin", "charcoal_matte", 0.18, 0.52, 0.20, 0.72, 0.66, 0.78, bevel=0.01),
        # Stacked matte-white paper trays on front face
        make_beveled_box("tray_1", "aluminum_anodized", 0.18, 0.32, 0.165, 0.82, 0.48, 0.20, bevel=0.008),
        make_beveled_box("tray_2", "aluminum_anodized", 0.18, 0.12, 0.165, 0.82, 0.28, 0.20, bevel=0.008),
        make_beveled_box("grip_1", "charcoal_matte", 0.42, 0.41, 0.155, 0.58, 0.44, 0.175, bevel=0.003),
        make_beveled_box("grip_2", "charcoal_matte", 0.42, 0.21, 0.155, 0.58, 0.24, 0.175, bevel=0.003),
        # Top flatbed scanner & ADF lid
        make_beveled_box("scanner_top", "white_matte", 0.12, 0.64, 0.18, 0.88, 0.78, 0.82, bevel=0.018, segs=3),
        make_beveled_box("adf_lid", "charcoal_matte", 0.16, 0.77, 0.22, 0.84, 0.83, 0.76, bevel=0.014),
        # Angled floating modern touchscreen UI panel
        make_beveled_box("ui_pod", "charcoal_matte", 0.62, 0.62, 0.10, 0.86, 0.74, 0.22, bevel=0.01).rotate_x(0.42, pivot=(0.74, 0.68, 0.16)),
        make_face_plate("ui_scr", "screen_printer_ui", 0.645, 0.64, 0.092, 0.835, 0.72, 0.112).rotate_x(0.42, pivot=(0.74, 0.68, 0.16)),
    ]
    return parts


def build_router_wifi_wall():
    parts = [
        # Wall-mounted rear bracket near +Z wall
        make_beveled_box("mount", "aluminum_anodized", 0.34, 0.36, 0.86, 0.66, 0.68, 0.94, bevel=0.012),
        # Sleek curved-edge matte-white mesh Wi-Fi / AP puck enclosure
        make_beveled_box("body", "white_matte", 0.26, 0.28, 0.72, 0.74, 0.76, 0.89, bevel=0.042, segs=3),
        # Subtle recessed brushed-silver perimeter accent
        make_beveled_box("trim", "aluminum_anodized", 0.30, 0.32, 0.712, 0.70, 0.72, 0.73, bevel=0.02),
        # Soft glowing cyan status LED ring/pill
        make_beveled_box("led_bar", "glow_cyan", 0.44, 0.38, 0.706, 0.56, 0.405, 0.724, bevel=0.003),
    ]
    return parts


def build_smart_speaker_hub():
    parts = [
        # Minimalist weighted rubberized bottom base
        make_lathe("base", "charcoal_matte", [(0.16, 0.0), (0.165, 0.03), (0.16, 0.05)], n_seg=28),
        # Heather-gray acoustic fabric-wrapped cylindrical body
        make_lathe("fabric_body", "fabric_light_gray", [
            (0.162, 0.045), (0.168, 0.18), (0.165, 0.32), (0.155, 0.36)
        ], n_seg=28),
        # Crisp flat matte top touch surface
        make_lathe("top_cap", "white_matte", [(0.152, 0.355), (0.152, 0.375), (0.138, 0.382)], n_seg=28),
        # Subtle glowing cyan top assistant light ring
        make_torus("light_ring", "glow_cyan", (0.50, 0.380, 0.50), 0.118, 0.008, n_major=28, n_minor=8, axis="y"),
    ]
    return parts


def build_mini_fridge_glass():
    parts = [
        # Leveling rubber feet
        *[make_tube(f"foot_{x}_{z}", "rubber", (x, 0.0, z), (x, 0.03, z), 0.026, n_seg=10)
          for x in (0.22, 0.78) for z in (0.24, 0.76)],
        # Matte-charcoal insulated mini-fridge cabinet
        make_beveled_box("body", "charcoal_matte", 0.16, 0.028, 0.20, 0.84, 0.78, 0.82, bevel=0.022, segs=3),
        # Illuminated interior beverage cooler display face behind glass door
        make_face_plate("interior", "cooler_interior", 0.22, 0.10, 0.194, 0.78, 0.70, 0.22),
        # Sleek brushed-aluminum glass door frame
        make_beveled_box("frame_l", "aluminum_anodized", 0.18, 0.06, 0.175, 0.23, 0.74, 0.205, bevel=0.006),
        make_beveled_box("frame_r", "aluminum_anodized", 0.77, 0.06, 0.175, 0.82, 0.74, 0.205, bevel=0.006),
        make_beveled_box("frame_t", "aluminum_anodized", 0.18, 0.69, 0.175, 0.82, 0.74, 0.205, bevel=0.006),
        make_beveled_box("frame_b", "aluminum_anodized", 0.18, 0.06, 0.175, 0.82, 0.11, 0.205, bevel=0.006),
        # Minimal vertical matte-black pull handle
        make_tube("handle", "charcoal_matte", (0.21, 0.24, 0.145), (0.21, 0.56, 0.145), 0.011, n_seg=8),
        make_tube("hdl_t", "charcoal_matte", (0.21, 0.54, 0.145), (0.21, 0.54, 0.185), 0.009, n_seg=8),
        make_tube("hdl_b", "charcoal_matte", (0.21, 0.26, 0.145), (0.21, 0.26, 0.185), 0.009, n_seg=8),
    ]
    return parts


def build_sink_modern_vanity():
    parts = [
        # Floating minimalist matte-charcoal vanity cabinet mounted to +Z wall
        make_beveled_box("cabinet", "charcoal_matte", 0.08, 0.34, 0.30, 0.92, 0.68, 0.94, bevel=0.016, segs=2),
        # Warm oak slat drawer fronts for clean contemporary contrast
        make_beveled_box("drw_hi", "oak_warm", 0.10, 0.52, 0.286, 0.90, 0.65, 0.312, bevel=0.006),
        make_beveled_box("drw_lo", "oak_warm", 0.10, 0.37, 0.286, 0.90, 0.50, 0.312, bevel=0.006),
        # Crisp white marble countertop slab
        make_beveled_box("counter", "marble", 0.06, 0.675, 0.27, 0.94, 0.72, 0.95, bevel=0.01),
        # Sculpted white ceramic vessel basin sitting on counter
        make_lathe("basin_outer", "porcelain", [
            (0.14, 0.715), (0.185, 0.755), (0.20, 0.835), (0.19, 0.845), (0.165, 0.835), (0.13, 0.755), (0.04, 0.745)
        ], n_seg=26, center=(0.50, 0.0, 0.56)),
        # Slim matte-black waterfall gooseneck faucet
        make_polyline_tube("faucet", "charcoal_matte", [
            (0.50, 0.715, 0.80), (0.50, 0.90, 0.80), (0.50, 0.94, 0.74), (0.50, 0.92, 0.62), (0.50, 0.88, 0.60)
        ], 0.014, n_seg=10),
        make_tube("lever", "charcoal_matte", (0.55, 0.76, 0.80), (0.60, 0.78, 0.76), 0.009, n_seg=8),
        # Floating minimalist mirror bar accent at rear edge
        make_beveled_box("mirror_accent", "aluminum_anodized", 0.14, 0.84, 0.91, 0.86, 0.99, 0.95, bevel=0.008),
        make_beveled_box("mirror_glass", "glass_clear", 0.165, 0.865, 0.902, 0.835, 0.975, 0.92, bevel=0.004),
    ]
    return parts


def build_trash_can_pedal():
    parts = [
        # Matte-black non-slip bottom rim
        make_lathe("base_rim", "charcoal_matte", [(0.195, 0.0), (0.20, 0.045), (0.19, 0.06)], n_seg=28),
        # Sleek brushed stainless cylindrical body
        make_lathe("body", "aluminum_anodized", [(0.192, 0.05), (0.196, 0.62), (0.188, 0.66)], n_seg=28),
        # Soft-close domed lid collar
        make_lathe("lid", "charcoal_matte", [(0.204, 0.645), (0.204, 0.675), (0.175, 0.705), (0.04, 0.715)], n_seg=28),
        # Front stainless foot pedal & recessed pedal bay
        make_beveled_box("pedal_bay", "iron", 0.42, 0.01, 0.28, 0.58, 0.075, 0.34, bevel=0.006),
        make_beveled_box("pedal", "aluminum_anodized", 0.43, 0.028, 0.21, 0.57, 0.052, 0.30, bevel=0.006),
        # Rear soft-close hinge block
        make_beveled_box("hinge", "charcoal_matte", 0.45, 0.58, 0.69, 0.55, 0.66, 0.73, bevel=0.006),
    ]
    return parts


def build_coat_rack_modern():
    parts = [
        # Center minimalist matte-black steel hub ring
        make_lathe("hub", "charcoal_matte", [(0.055, 0.56), (0.055, 0.64)], n_seg=18),
    ]
    # 3 splayed black-steel/oak tripod legs & 3 tall upper spines
    for i in range(3):
        a = math.tau * i / 3 + 0.35
        lx, lz = 0.50 + 0.30 * math.cos(a), 0.50 + 0.30 * math.sin(a)
        ux, uz = 0.50 + 0.14 * math.cos(a + math.pi), 0.50 + 0.14 * math.sin(a + math.pi)
        parts.append(make_tube(f"leg_lo_{i}", "charcoal_matte", (0.50, 0.60, 0.50), (lx, 0.02, lz), 0.016, 0.013, n_seg=10))
        parts.append(make_tube(f"tip_{i}", "oak_warm", (lx, 0.0, lz), (lx, 0.06, lz), 0.014, 0.015, n_seg=10))
        parts.append(make_tube(f"spine_{i}", "charcoal_matte", (0.50, 0.60, 0.50), (ux, 0.94, uz), 0.015, 0.012, n_seg=10))
        # Angled warm oak coat pegs along upper spines
        parts.append(make_tube(f"peg_{i}", "oak_warm", (ux, 0.86, uz),
                               (ux + 0.08 * math.cos(a + math.pi), 0.92, uz + 0.08 * math.sin(a + math.pi)),
                               0.012, 0.010, n_seg=8))
    return parts


# ---------------------------------------------------------------------------
# Modern Tactical / Extraction (4)
# ---------------------------------------------------------------------------

def build_hard_case_pelican():
    parts = [
        # Main ribbed waterproof matte-OD hard equipment rifle case
        make_beveled_box("case_lower", "pelican_od", 0.04, 0.0, 0.24, 0.96, 0.16, 0.76, bevel=0.022, segs=3),
        make_beveled_box("case_upper", "pelican_od", 0.04, 0.155, 0.24, 0.96, 0.25, 0.76, bevel=0.022, segs=3),
        # Waterproof perimeter gasket seam
        make_beveled_box("seal", "charcoal_matte", 0.036, 0.148, 0.236, 0.964, 0.168, 0.764, bevel=0.004),
    ]
    # Raised structural top lid ribs
    for i, x in enumerate((0.18, 0.34, 0.50, 0.66, 0.82)):
        parts.append(make_beveled_box(f"rib_{i}", "pelican_od", x - 0.028, 0.24, 0.28, x + 0.028, 0.27, 0.72, bevel=0.006))
    # Double heavy-duty front compression latches
    for i, x in enumerate((0.24, 0.76)):
        parts.append(make_beveled_box(f"latch_{i}", "charcoal_matte", x - 0.045, 0.10, 0.215, x + 0.045, 0.205, 0.255, bevel=0.006))
    # Center carry handle & pressure equalization purge valve
    parts.append(make_beveled_box("hdl_post_l", "charcoal_matte", 0.40, 0.08, 0.19, 0.43, 0.13, 0.25, bevel=0.004))
    parts.append(make_beveled_box("hdl_post_r", "charcoal_matte", 0.57, 0.08, 0.19, 0.60, 0.13, 0.25, bevel=0.004))
    parts.append(make_tube("handle", "rubber", (0.41, 0.105, 0.185), (0.59, 0.105, 0.185), 0.016, n_seg=10))
    parts.append(make_lathe("valve", "aluminum_anodized", [(0.026, 0.0), (0.026, 0.015)], n_seg=14, center=(0.50, 0.0, 0.24)).rotate_x(math.pi / 2, pivot=(0.50, 0.08, 0.24)))
    return parts


def build_drone_crate():
    parts = [
        # Ruggedized UAV transport case body with yellow/slate graphics
        make_beveled_box("body", "drone_case_face", 0.10, 0.02, 0.16, 0.90, 0.54, 0.84, bevel=0.024, segs=3),
        # Charcoal foam gasket lip around lid split
        make_beveled_box("foam_lip", "charcoal_matte", 0.095, 0.36, 0.155, 0.905, 0.39, 0.845, bevel=0.004),
        # 8 heavy protective rubber corner bumpers
        *[make_beveled_box(f"bump_{xi}_{yi}_{zi}", "charcoal_matte",
                           x - 0.036, y - 0.032, z - 0.036, x + 0.036, y + 0.032, z + 0.036, bevel=0.01)
          for xi, x in enumerate((0.11, 0.89))
          for yi, y in enumerate((0.04, 0.52))
          for zi, z in enumerate((0.17, 0.83))],
        # Hazard amber latch accents on front face
        make_beveled_box("latch_l", "amber", 0.24, 0.31, 0.135, 0.34, 0.43, 0.175, bevel=0.006),
        make_beveled_box("latch_r", "amber", 0.66, 0.31, 0.135, 0.76, 0.43, 0.175, bevel=0.006),
        # Top folding aluminum grab handle
        make_polyline_tube("top_hdl", "aluminum_anodized", [
            (0.40, 0.54, 0.48), (0.40, 0.60, 0.48), (0.60, 0.60, 0.48), (0.60, 0.54, 0.48)
        ], 0.014, n_seg=8),
    ]
    return parts


def build_portable_light_tower():
    parts = [
        # Heavy wheeled tripod base hub
        make_lathe("hub", "charcoal_matte", [(0.075, 0.12), (0.075, 0.24), (0.055, 0.28)], n_seg=18),
    ]
    for i in range(3):
        a = math.tau * i / 3 + 0.52
        ex, ez = 0.50 + 0.32 * math.cos(a), 0.50 + 0.32 * math.sin(a)
        parts.append(make_tube(f"leg_{i}", "amber", (0.50, 0.18, 0.50), (ex, 0.06, ez), 0.02, n_seg=10))
        parts.append(make_sphere(f"wheel_{i}", "rubber", (ex, 0.04, ez), 0.04, 0.04, 0.04, n_lat=6, n_lon=10))
    parts.extend([
        # Telescoping anodized aluminum LED mast
        make_lathe("mast_lo", "charcoal_matte", [(0.036, 0.24), (0.036, 0.56)], n_seg=16),
        make_lathe("mast_hi", "aluminum_anodized", [(0.024, 0.54), (0.024, 0.80)], n_seg=16),
        # Crossbar & twin bright cool-white LED floodlight heads
        make_tube("crossbar", "charcoal_matte", (0.28, 0.80, 0.50), (0.72, 0.80, 0.50), 0.018, n_seg=10),
        make_beveled_box("head_l", "charcoal_matte", 0.22, 0.78, 0.42, 0.46, 0.94, 0.52, bevel=0.012).rotate_x(0.20, pivot=(0.34, 0.86, 0.47)),
        make_beveled_box("led_l", "glow_cool", 0.245, 0.805, 0.408, 0.435, 0.915, 0.432, bevel=0.004).rotate_x(0.20, pivot=(0.34, 0.86, 0.47)),
        make_beveled_box("head_r", "charcoal_matte", 0.54, 0.78, 0.42, 0.78, 0.94, 0.52, bevel=0.012).rotate_x(0.20, pivot=(0.66, 0.86, 0.47)),
        make_beveled_box("led_r", "glow_cool", 0.565, 0.805, 0.408, 0.755, 0.915, 0.432, bevel=0.004).rotate_x(0.20, pivot=(0.66, 0.86, 0.47)),
    ])
    return parts


def build_tactical_map_table():
    parts = [
        # Heavy angled dark steel pedestal legs with cross braces
        make_beveled_box("foot_l", "charcoal_matte", 0.14, 0.0, 0.18, 0.22, 0.045, 0.82, bevel=0.008),
        make_beveled_box("foot_r", "charcoal_matte", 0.78, 0.0, 0.18, 0.86, 0.045, 0.82, bevel=0.008),
        make_tube("leg_l1", "steel_dark", (0.18, 0.04, 0.26), (0.20, 0.54, 0.34), 0.024, n_seg=10),
        make_tube("leg_l2", "steel_dark", (0.18, 0.04, 0.74), (0.20, 0.54, 0.66), 0.024, n_seg=10),
        make_tube("leg_r1", "steel_dark", (0.82, 0.04, 0.26), (0.80, 0.54, 0.34), 0.024, n_seg=10),
        make_tube("leg_r2", "steel_dark", (0.82, 0.04, 0.74), (0.80, 0.54, 0.66), 0.024, n_seg=10),
        make_tube("cross", "steel_dark", (0.20, 0.24, 0.50), (0.80, 0.24, 0.50), 0.02, n_seg=10),
        # Angled steel briefing console frame (tilted toward -Z front so operator sees screen)
        make_beveled_box("console", "charcoal_matte", 0.04, 0.50, 0.10, 0.96, 0.60, 0.90, bevel=0.02, segs=3).rotate_x(-0.24, pivot=(0.50, 0.55, 0.50)),
        # Glowing dark-mode tactical map glass screen inset
        make_face_plate("map_screen", "screen_tactical_map", 0.09, 0.594, 0.15, 0.91, 0.608, 0.85, front_face="top").rotate_x(-0.24, pivot=(0.50, 0.55, 0.50)),
        # Subtle cyan illuminated perimeter accent strips
        make_beveled_box("accent_l", "glow_cyan", 0.055, 0.59, 0.14, 0.072, 0.604, 0.86, bevel=0.002).rotate_x(-0.24, pivot=(0.50, 0.55, 0.50)),
        make_beveled_box("accent_r", "glow_cyan", 0.928, 0.59, 0.14, 0.945, 0.604, 0.86, bevel=0.002).rotate_x(-0.24, pivot=(0.50, 0.55, 0.50)),
    ]
    return parts


TIER7_MODERN_PROPS = {
    # Modern Street / Commercial (7)
    "ev_charger_station": build_ev_charger_station,
    "escooter_dock": build_escooter_dock,
    "outdoor_heater": build_outdoor_heater,
    "menu_aframe": build_menu_aframe,
    "rooftop_skylight_unit": build_rooftop_skylight_unit,
    "flagpole_banner": build_flagpole_banner,
    "dumpster_compactor": build_dumpster_compactor,
    # Modern Metro / Transit (3)
    "digital_arrival_sign": build_digital_arrival_sign,
    "fare_validator_post": build_fare_validator_post,
    "hand_sanitizer_stand": build_hand_sanitizer_stand,
    # Modern Office / Living / Tech (10)
    "laptop_open": build_laptop_open,
    "lcd_monitor": build_lcd_monitor,
    "desktop_tower_modern": build_desktop_tower_modern,
    "printer_copier": build_printer_copier,
    "router_wifi_wall": build_router_wifi_wall,
    "smart_speaker_hub": build_smart_speaker_hub,
    "mini_fridge_glass": build_mini_fridge_glass,
    "sink_modern_vanity": build_sink_modern_vanity,
    "trash_can_pedal": build_trash_can_pedal,
    "coat_rack_modern": build_coat_rack_modern,
    # Modern Tactical / Extraction (4)
    "hard_case_pelican": build_hard_case_pelican,
    "drone_crate": build_drone_crate,
    "portable_light_tower": build_portable_light_tower,
    "tactical_map_table": build_tactical_map_table,
}
