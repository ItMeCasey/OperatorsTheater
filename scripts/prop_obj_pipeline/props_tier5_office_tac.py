"""Tier 5 — Interior, Office & Military Tactical OBJ props (14 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


def build_office_desk_modern():
    parts = [
        # Beveled warm oak tabletop
        make_beveled_box("top", "oak_warm", 0.02, 0.72, 0.12, 0.98, 0.77, 0.88, bevel=0.014),
        # Cable grommet cap on rear corner
        make_lathe("grommet", "iron", [(0.04, 0.768), (0.04, 0.778)], n_seg=14, center=(0.20, 0.0, 0.76)),
        # Left cantilevered steel C-frame leg
        make_beveled_box("leg_foot", "steel_dark", 0.08, 0.0, 0.18, 0.14, 0.045, 0.82, bevel=0.008),
        make_beveled_box("leg_post", "steel_dark", 0.08, 0.04, 0.22, 0.14, 0.73, 0.28, bevel=0.008),
        make_beveled_box("leg_post_b", "steel_dark", 0.08, 0.04, 0.72, 0.14, 0.73, 0.78, bevel=0.008),
        # Modesty rear panel
        make_beveled_box("modesty", "steel_dark", 0.13, 0.34, 0.76, 0.64, 0.72, 0.80, bevel=0.008),
        # Right 3-drawer hanging pedestal
        make_beveled_box("ped", "white", 0.62, 0.04, 0.16, 0.94, 0.73, 0.84, bevel=0.014),
    ]
    for i, (y0, y1) in enumerate([(0.52, 0.69), (0.31, 0.49), (0.09, 0.28)]):
        parts.append(make_beveled_box(f"drw_{i}", "white", 0.64, y0, 0.148, 0.92, y1, 0.172, bevel=0.007))
        parts.append(make_beveled_box(f"pull_{i}", "chrome", 0.72, (y0 + y1) * 0.5 + 0.02, 0.136, 0.84, (y0 + y1) * 0.5 + 0.036, 0.154, bevel=0.003))
    return parts


def build_office_chair_mesh():
    parts = [
        # Gas lift cylinder
        make_lathe("lift", "chrome", [(0.032, 0.08), (0.032, 0.42), (0.05, 0.44)], n_seg=16),
        # 5-star caster base
    ]
    for i in range(5):
        a = math.tau * i / 5
        ex, ez = 0.5 + 0.29 * math.cos(a), 0.5 + 0.29 * math.sin(a)
        parts.append(make_tube(f"spoke_{i}", "steel_dark", (0.5, 0.11, 0.5), (ex, 0.05, ez), 0.018, n_seg=10))
        parts.append(make_sphere(f"wheel_{i}", "rubber", (ex, 0.032, ez), 0.032, 0.032, 0.032, n_lat=6, n_lon=10))
    parts.extend([
        # Sculpted cushioned seat
        make_beveled_box("seat", "fabric_charcoal", 0.24, 0.43, 0.24, 0.76, 0.50, 0.76, bevel=0.032, segs=3),
        # Adjustable T-armrests
        make_tube("arm_p_l", "steel_dark", (0.23, 0.45, 0.50), (0.20, 0.66, 0.50), 0.018, n_seg=10),
        make_tube("arm_p_r", "steel_dark", (0.77, 0.45, 0.50), (0.80, 0.66, 0.50), 0.018, n_seg=10),
        make_beveled_box("arm_l", "rubber", 0.16, 0.65, 0.34, 0.25, 0.685, 0.66, bevel=0.012),
        make_beveled_box("arm_r", "rubber", 0.75, 0.65, 0.34, 0.84, 0.685, 0.66, bevel=0.012),
        # Spine + curved mesh backrest frame & panel
        make_polyline_tube("spine", "steel_dark", [(0.5, 0.43, 0.56), (0.5, 0.48, 0.78), (0.5, 0.82, 0.80)], 0.024, n_seg=10),
        make_beveled_box("back_frame", "steel_dark", 0.26, 0.54, 0.74, 0.74, 0.94, 0.80, bevel=0.032, segs=3),
        make_beveled_box("back_mesh", "mesh_black", 0.30, 0.58, 0.734, 0.70, 0.90, 0.77, bevel=0.014),
    ])
    return parts


def build_computer_monitor():
    ang = 0.28  # ~16 deg concave inward toe-in facing user at -Z
    piv_l = (0.492, 0.35, 0.47)
    piv_r = (0.508, 0.35, 0.47)
    parts = [
        # Minimal brushed aluminum stand base & central column
        make_beveled_box("base", "steel", 0.34, 0.0, 0.44, 0.66, 0.024, 0.68, bevel=0.008),
        make_beveled_box("neck", "steel_dark", 0.47, 0.02, 0.54, 0.53, 0.37, 0.58, bevel=0.006),
        # Angled V-shaped dual monitor support arms connecting cleanly behind both monitors
        make_tube("arm_l", "steel_dark", (0.50, 0.33, 0.55), (0.28, 0.33, 0.46), 0.018, n_seg=10),
        make_tube("arm_r", "steel_dark", (0.50, 0.33, 0.55), (0.72, 0.33, 0.46), 0.018, n_seg=10),
        # Dual concave-angled ultrawide LCD panels tilted INWARD toward viewer (-Z)
        # Note: rotate_y(-ang) pulls -X forward (-Z); rotate_y(+ang) pulls +X forward (-Z)
        make_beveled_box("mon_l", "iron", 0.04, 0.16, 0.45, 0.495, 0.54, 0.49, bevel=0.01).rotate_y(-ang, pivot=piv_l),
        make_face_plate("scr_l", "screen_atm", 0.06, 0.185, 0.444, 0.478, 0.515, 0.46).rotate_y(-ang, pivot=piv_l),
        make_beveled_box("mon_r", "iron", 0.505, 0.16, 0.45, 0.96, 0.54, 0.49, bevel=0.01).rotate_y(ang, pivot=piv_r),
        make_face_plate("scr_r", "screen_metro", 0.522, 0.185, 0.444, 0.94, 0.515, 0.46).rotate_y(ang, pivot=piv_r),
        # Slim keyboard & wireless mouse in front
        make_beveled_box("keyboard", "steel_dark", 0.24, 0.0, 0.16, 0.72, 0.026, 0.32, bevel=0.006),
        make_beveled_box("mouse", "iron", 0.78, 0.0, 0.20, 0.85, 0.032, 0.31, bevel=0.014, segs=3),
    ]
    return parts


def build_server_rack_half():
    parts = [
        # 4 leveling feet
        *[make_tube(f"foot_{x}_{z}", "iron", (x, 0.0, z), (x, 0.04, z), 0.028, n_seg=10)
          for x in (0.18, 0.82) for z in (0.20, 0.80)],
        # Dark steel cabinet enclosure
        make_beveled_box("cabinet", "iron", 0.12, 0.035, 0.14, 0.88, 0.96, 0.86, bevel=0.02, segs=3),
        # Perforated front rack face with blinking server LEDs
        make_face_plate("rack_face", "server_front", 0.16, 0.08, 0.132, 0.84, 0.91, 0.155),
        # Tinted glass door border frame
        make_beveled_box("door_l", "steel_dark", 0.13, 0.06, 0.12, 0.18, 0.94, 0.15, bevel=0.006),
        make_beveled_box("door_r", "steel_dark", 0.82, 0.06, 0.12, 0.87, 0.94, 0.15, bevel=0.006),
        make_beveled_box("door_t", "steel_dark", 0.13, 0.90, 0.12, 0.87, 0.94, 0.15, bevel=0.006),
        make_beveled_box("door_b", "steel_dark", 0.13, 0.06, 0.12, 0.87, 0.10, 0.15, bevel=0.006),
        # Top exhaust fan vents
        make_torus("top_fan_l", "steel_dark", (0.34, 0.962, 0.50), 0.10, 0.012, n_major=18, n_minor=8, axis="y"),
        make_torus("top_fan_r", "steel_dark", (0.66, 0.962, 0.50), 0.10, 0.012, n_major=18, n_minor=8, axis="y"),
    ]
    return parts


def build_water_cooler():
    parts = [
        # Slim white floor tower base
        make_beveled_box("body", "white", 0.28, 0.0, 0.28, 0.72, 0.64, 0.72, bevel=0.022, segs=3),
        # Front recessed drip tray alcove
        make_beveled_box("alcove", "steel_dark", 0.34, 0.36, 0.265, 0.66, 0.58, 0.36, bevel=0.01),
        make_beveled_box("drip_tray", "steel", 0.32, 0.35, 0.22, 0.68, 0.38, 0.32, bevel=0.006),
        # Hot (red) & cold (blue) spigots
        make_beveled_box("tap_hot", "red", 0.40, 0.50, 0.24, 0.45, 0.56, 0.28, bevel=0.006),
        make_beveled_box("tap_cold", "blue", 0.55, 0.50, 0.24, 0.60, 0.56, 0.28, bevel=0.006),
        # Inverted 5-gal blue water jug on top
        make_lathe("jug_collar", "white", [(0.14, 0.635), (0.14, 0.675), (0.11, 0.685)], n_seg=22),
        make_lathe("jug_water", "water_blue", [
            (0.09, 0.67), (0.175, 0.71), (0.185, 0.88), (0.175, 0.94), (0.13, 0.97), (0.04, 0.98)
        ], n_seg=24),
    ]
    return parts


def build_coffee_machine():
    parts = [
        # Countertop brushed stainless brewer base
        make_beveled_box("base", "steel_dark", 0.20, 0.0, 0.22, 0.80, 0.08, 0.78, bevel=0.012),
        make_beveled_box("tower", "steel", 0.24, 0.07, 0.42, 0.76, 0.54, 0.76, bevel=0.018, segs=3),
        make_beveled_box("head", "steel_dark", 0.22, 0.38, 0.24, 0.78, 0.58, 0.76, bevel=0.018, segs=3),
        # Brew head group & portafilter handle
        make_lathe("group", "chrome", [(0.06, 0.32), (0.06, 0.39)], n_seg=18, center=(0.50, 0.0, 0.36)),
        make_tube("portafilter", "iron", (0.50, 0.32, 0.36), (0.50, 0.30, 0.14), 0.02, n_seg=10),
        # Warming plate + glass coffee carafe
        make_lathe("plate", "iron", [(0.11, 0.075), (0.11, 0.095)], n_seg=20, center=(0.50, 0.0, 0.36)),
        make_lathe("carafe", "glass_clear", [(0.095, 0.095), (0.105, 0.18), (0.075, 0.26), (0.082, 0.29)], n_seg=20, center=(0.50, 0.0, 0.36)),
        make_beveled_box("carafe_hdl", "iron", 0.59, 0.13, 0.34, 0.65, 0.26, 0.38, bevel=0.008),
        # Front power LED & buttons
        make_beveled_box("led", "glow_green", 0.30, 0.47, 0.228, 0.34, 0.50, 0.25, bevel=0.003),
        make_beveled_box("btn", "amber", 0.38, 0.47, 0.228, 0.42, 0.50, 0.25, bevel=0.003),
        # Top steam rail & ceramic cup
        make_lathe("cup", "ceramic_white", [(0.055, 0.575), (0.065, 0.665)], n_seg=18, center=(0.36, 0.0, 0.58)),
    ]
    return parts


def build_microwave_oven():
    parts = [
        # Rubber feet
        *[make_tube(f"foot_{x}_{z}", "rubber", (x, 0.0, z), (x, 0.03, z), 0.026, n_seg=10)
          for x in (0.18, 0.82) for z in (0.28, 0.72)],
        # Stainless oven body
        make_beveled_box("body", "steel", 0.10, 0.025, 0.22, 0.90, 0.48, 0.78, bevel=0.02, segs=3),
        # Dark glass viewing door
        make_beveled_box("door", "iron", 0.13, 0.06, 0.20, 0.68, 0.44, 0.23, bevel=0.012),
        make_beveled_box("window", "glass_tint", 0.18, 0.11, 0.194, 0.61, 0.39, 0.212, bevel=0.006),
        # Vertical chrome door handle
        make_tube("handle", "chrome", (0.64, 0.10, 0.155), (0.64, 0.40, 0.155), 0.014, n_seg=10),
        make_tube("hdl_t", "chrome", (0.64, 0.38, 0.155), (0.64, 0.38, 0.205), 0.011, n_seg=8),
        make_tube("hdl_b", "chrome", (0.64, 0.12, 0.155), (0.64, 0.12, 0.205), 0.011, n_seg=8),
        # Right control keypad & glowing digital clock
        make_beveled_box("ctrl", "steel_dark", 0.70, 0.06, 0.205, 0.87, 0.44, 0.23, bevel=0.008),
        make_beveled_box("clock", "glow_green", 0.73, 0.36, 0.196, 0.84, 0.405, 0.212, bevel=0.003),
        make_tube("dial", "chrome", (0.785, 0.16, 0.185), (0.785, 0.16, 0.21), 0.032, n_seg=14),
    ]
    return parts


def build_whiteboard_stand():
    parts = [
        # Wheeled T-leg feet
        make_beveled_box("foot_l", "steel_dark", 0.14, 0.04, 0.28, 0.20, 0.085, 0.72, bevel=0.01),
        make_beveled_box("foot_r", "steel_dark", 0.80, 0.04, 0.28, 0.86, 0.085, 0.72, bevel=0.01),
        *[make_sphere(f"wheel_{x}_{z}", "rubber", (x, 0.028, z), 0.028, 0.028, 0.028, n_lat=6, n_lon=10)
          for x in (0.17, 0.83) for z in (0.31, 0.69)],
        # Vertical aluminum uprights + bottom crossbar
        make_tube("post_l", "steel", (0.17, 0.07, 0.50), (0.17, 0.88, 0.50), 0.022, n_seg=12),
        make_tube("post_r", "steel", (0.83, 0.07, 0.50), (0.83, 0.88, 0.50), 0.022, n_seg=12),
        make_tube("cross", "steel", (0.17, 0.22, 0.50), (0.83, 0.22, 0.50), 0.018, n_seg=10),
        # Framed dry-erase board
        make_beveled_box("frame", "steel", 0.06, 0.34, 0.46, 0.94, 0.94, 0.54, bevel=0.014),
        make_face_plate("board_f", "whiteboard", 0.095, 0.375, 0.452, 0.905, 0.905, 0.468),
        make_face_plate("board_b", "whiteboard", 0.095, 0.375, 0.532, 0.905, 0.905, 0.548),
        # Marker tray & markers
        make_beveled_box("tray", "steel_dark", 0.22, 0.32, 0.39, 0.78, 0.35, 0.46, bevel=0.006),
        make_tube("m_red", "red", (0.30, 0.362, 0.42), (0.44, 0.362, 0.42), 0.01, n_seg=8),
        make_tube("m_blue", "blue", (0.48, 0.362, 0.42), (0.62, 0.362, 0.42), 0.01, n_seg=8),
    ]
    return parts


def build_cot_folding():
    parts = [
        # Aluminum X-frame folding legs (front, middle, rear)
        *[make_tube(f"x1_{z}", "steel", (0.16, 0.0, z), (0.84, 0.38, z), 0.018, n_seg=10) for z in (0.14, 0.50, 0.86)],
        *[make_tube(f"x2_{z}", "steel", (0.84, 0.0, z), (0.16, 0.38, z), 0.018, n_seg=10) for z in (0.14, 0.50, 0.86)],
        # Side longitudinal aluminum rails
        make_tube("rail_l", "steel", (0.16, 0.39, 0.02), (0.16, 0.39, 0.98), 0.022, n_seg=12),
        make_tube("rail_r", "steel", (0.84, 0.39, 0.02), (0.84, 0.39, 0.98), 0.022, n_seg=12),
        # Stretched olive canvas sleeping deck
        make_beveled_box("canvas", "fabric_olive", 0.17, 0.37, 0.03, 0.83, 0.42, 0.97, bevel=0.014),
        # Folded cream pillow at head end
        make_beveled_box("pillow", "pillow", 0.24, 0.415, 0.06, 0.76, 0.51, 0.30, bevel=0.036, segs=3),
    ]
    return parts


def build_ammo_can_open():
    parts = [
        # Olive drab steel ammo box base
        make_beveled_box("base", "ammo_stencil", 0.24, 0.0, 0.30, 0.76, 0.34, 0.72, bevel=0.014),
        # Dark interior rim opening
        make_beveled_box("interior", "iron", 0.27, 0.28, 0.33, 0.73, 0.345, 0.69, bevel=0.004),
        # Brass cartridge tips peeking inside
        *[make_tube(f"rd_{x}", "brass", (x, 0.26, 0.46), (x, 0.375, 0.46), 0.02, n_seg=10)
          for x in (0.34, 0.41, 0.48, 0.55, 0.62)],
        # Hinged lid propped open backward
        make_beveled_box("lid", "olive", 0.23, 0.34, 0.69, 0.77, 0.76, 0.77, bevel=0.014).rotate_x(-0.35, pivot=(0.50, 0.34, 0.72)),
        # Front latch lever
        make_beveled_box("latch", "steel_dark", 0.44, 0.20, 0.27, 0.56, 0.33, 0.31, bevel=0.006),
        # Side carry wire handle
        make_polyline_tube("carry", "steel", [(0.76, 0.22, 0.42), (0.81, 0.28, 0.44), (0.81, 0.28, 0.58), (0.76, 0.22, 0.60)], 0.01, n_seg=8),
    ]
    return parts


def build_radio_antenna_tripod():
    parts = [
        # 3 splayed folding tripod legs with rubber feet
        *[make_tube(f"leg_{i}", "olive", (0.5, 0.52, 0.5),
                    (0.5 + 0.38 * math.cos(a), 0.02, 0.5 + 0.38 * math.sin(a)), 0.018, n_seg=10)
          for i, a in enumerate((0.0, math.tau / 3, 2 * math.tau / 3))],
        *[make_sphere(f"foot_{i}", "rubber",
                      (0.5 + 0.38 * math.cos(a), 0.02, 0.5 + 0.38 * math.sin(a)), 0.03, 0.02, 0.03, n_lat=6, n_lon=8)
          for i, a in enumerate((0.0, math.tau / 3, 2 * math.tau / 3))],
        # Center tactical comms junction hub
        make_lathe("hub", "steel_dark", [(0.085, 0.48), (0.085, 0.58), (0.06, 0.62)], n_seg=16),
        make_beveled_box("radio_box", "olive", 0.40, 0.56, 0.40, 0.60, 0.68, 0.60, bevel=0.012),
        # Tall vertical telescopic whip antenna
        make_tube("whip", "chrome", (0.5, 0.66, 0.5), (0.5, 0.99, 0.5), 0.014, 0.005, n_seg=10),
        # Angled directional dipole cross elements
        make_tube("dip_1", "steel", (0.20, 0.80, 0.50), (0.80, 0.80, 0.50), 0.009, n_seg=8),
        make_tube("dip_2", "steel", (0.30, 0.88, 0.50), (0.70, 0.88, 0.50), 0.008, n_seg=8),
    ]
    return parts


def build_medical_cart():
    parts = [
        # 4 swivel caster wheels
        *[make_sphere(f"wheel_{x}_{z}", "rubber", (x, 0.04, z), 0.04, 0.04, 0.04, n_lat=6, n_lon=10)
          for x in (0.18, 0.82) for z in (0.24, 0.76)],
        # 4 chrome tubular uprights
        *[make_tube(f"post_{x}_{z}", "chrome", (x, 0.06, z), (x, 0.82, z), 0.018, n_seg=10)
          for x in (0.18, 0.82) for z in (0.24, 0.76)],
        # Lower & upper lipped stainless trays
        make_beveled_box("tray_lo", "steel", 0.14, 0.22, 0.20, 0.86, 0.27, 0.80, bevel=0.012),
        make_beveled_box("tray_hi", "steel", 0.14, 0.66, 0.20, 0.86, 0.71, 0.80, bevel=0.012),
        # Top perimeter guardrail
        make_polyline_tube("guard", "chrome", [
            (0.18, 0.82, 0.24), (0.18, 0.82, 0.76), (0.82, 0.82, 0.76), (0.82, 0.82, 0.24)
        ], 0.012, n_seg=8),
        # Red first-aid kit box on top tray
        make_beveled_box("med_kit", "red", 0.26, 0.70, 0.34, 0.56, 0.84, 0.62, bevel=0.014),
        make_beveled_box("cross_h", "white", 0.36, 0.76, 0.334, 0.46, 0.79, 0.35, bevel=0.002),
        make_beveled_box("cross_v", "white", 0.395, 0.725, 0.334, 0.425, 0.825, 0.35, bevel=0.002),
        # White bottle on tray
        make_lathe("bottle", "white", [(0.048, 0.70), (0.048, 0.84), (0.025, 0.87)], n_seg=14, center=(0.68, 0.0, 0.48)),
    ]
    return parts


def build_generator_solar_panel():
    parts = [
        # Ground folding aluminum tripod legs
        make_tube("leg_l", "steel", (0.18, 0.0, 0.28), (0.28, 0.42, 0.50), 0.018, n_seg=10),
        make_tube("leg_r", "steel", (0.82, 0.0, 0.28), (0.72, 0.42, 0.50), 0.018, n_seg=10),
        make_tube("leg_b", "steel", (0.50, 0.0, 0.84), (0.50, 0.46, 0.54), 0.018, n_seg=10),
        make_tube("brace", "steel_dark", (0.24, 0.22, 0.39), (0.76, 0.22, 0.39), 0.014, n_seg=8),
        # Tilted anodized aluminum solar panel frame & cell array
        make_beveled_box("panel_frame", "steel", 0.06, 0.40, 0.14, 0.94, 0.46, 0.86, bevel=0.014).rotate_x(0.52, pivot=(0.50, 0.43, 0.50)),
        make_beveled_box("panel_cells", "solar_cell", 0.10, 0.44, 0.18, 0.90, 0.475, 0.82, bevel=0.004).rotate_x(0.52, pivot=(0.50, 0.43, 0.50)),
        # Small battery pack on ground under stand
        make_beveled_box("battery", "iron", 0.36, 0.0, 0.44, 0.64, 0.16, 0.64, bevel=0.012),
        make_beveled_box("batt_led", "glow_green", 0.44, 0.10, 0.432, 0.56, 0.13, 0.446, bevel=0.002),
    ]
    return parts


def build_weapon_rack_wall():
    parts = [
        # Heavy dark steel pegboard backplate mounted near rear (+Z)
        make_beveled_box("backplate", "steel_dark", 0.08, 0.08, 0.84, 0.92, 0.94, 0.94, bevel=0.014),
        # Side frame rails
        make_beveled_box("rail_l", "iron", 0.06, 0.06, 0.72, 0.12, 0.96, 0.94, bevel=0.008),
        make_beveled_box("rail_r", "iron", 0.88, 0.06, 0.72, 0.94, 0.96, 0.94, bevel=0.008),
        # Lower buttstock cradle shelf
        make_beveled_box("base_tray", "olive", 0.08, 0.08, 0.58, 0.92, 0.14, 0.92, bevel=0.01),
        # Upper padded barrel-rest comb bar
        make_beveled_box("comb_bar", "rubber", 0.10, 0.68, 0.68, 0.90, 0.74, 0.84, bevel=0.01),
    ]
    # Vertical empty slot dividers along lower tray & upper comb
    for i in range(5):
        x = 0.16 + i * 0.17
        parts.append(make_beveled_box(f"div_lo_{i}", "steel", x - 0.014, 0.13, 0.60, x + 0.014, 0.22, 0.82, bevel=0.004))
        parts.append(make_beveled_box(f"div_hi_{i}", "steel", x - 0.014, 0.69, 0.62, x + 0.014, 0.79, 0.76, bevel=0.004))
    return parts


TIER5_OFFICE_TAC_PROPS = {
    "office_desk_modern": build_office_desk_modern,
    "office_chair_mesh": build_office_chair_mesh,
    "computer_monitor": build_computer_monitor,
    "server_rack_half": build_server_rack_half,
    "water_cooler": build_water_cooler,
    "coffee_machine": build_coffee_machine,
    "microwave_oven": build_microwave_oven,
    "whiteboard_stand": build_whiteboard_stand,
    "cot_folding": build_cot_folding,
    "ammo_can_open": build_ammo_can_open,
    "radio_antenna_tripod": build_radio_antenna_tripod,
    "medical_cart": build_medical_cart,
    "generator_solar_panel": build_generator_solar_panel,
    "weapon_rack_wall": build_weapon_rack_wall,
}
