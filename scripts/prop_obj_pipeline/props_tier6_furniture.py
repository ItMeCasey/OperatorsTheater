"""Tier 6 — Expanded Furniture, Shelving, Seating & Planters OBJ props (37 props)."""

import math
from core import (
    make_beveled_box, make_box, make_face_plate, make_lathe, make_tube,
    make_polyline_tube, make_torus, make_sphere, make_prism_x, make_prism_z,
    make_hollow_ring,
)


# ============================================================
# Shelves & Bookcases (8)
# ============================================================

def build_bookshelf_tall_oak():
    parts = [
        # Recessed plinth base + crown molding
        make_beveled_box("plinth", "oak_warm", 0.08, 0.0, 0.56, 0.92, 0.06, 0.94, bevel=0.01),
        make_beveled_box("side_l", "oak_warm", 0.06, 0.05, 0.54, 0.12, 0.96, 0.96, bevel=0.008),
        make_beveled_box("side_r", "oak_warm", 0.88, 0.05, 0.54, 0.94, 0.96, 0.96, bevel=0.008),
        make_beveled_box("back", "wood_dark", 0.10, 0.05, 0.91, 0.90, 0.96, 0.96, bevel=0.005),
        make_beveled_box("crown", "oak_warm", 0.04, 0.94, 0.51, 0.96, 0.99, 0.98, bevel=0.012),
    ]
    for i, sy in enumerate((0.06, 0.28, 0.50, 0.72)):
        parts.append(make_beveled_box(f"sh_{i}", "oak_warm", 0.11, sy, 0.55, 0.89, sy + 0.032, 0.92, bevel=0.006))
        if i < 3:
            parts.append(make_face_plate(f"books_{i}", "book_spines", 0.14, sy + 0.032, 0.62, 0.86, sy + 0.20, 0.86))
    parts.append(make_face_plate("books_top", "book_spines", 0.14, 0.752, 0.62, 0.64, 0.91, 0.86))
    parts.append(make_lathe("vase", "ceramic_sage", [(0.055, 0.752), (0.072, 0.81), (0.045, 0.89), (0.055, 0.91)], n_seg=16, center=(0.76, 0.0, 0.72)))
    return parts


def build_bookshelf_low_modern():
    parts = [
        # Tapered walnut mid-century splayed legs
        *[make_tube(f"leg_{x}_{z}", "walnut", (x, 0.0, z), (x + (0.03 if x < 0.5 else -0.03), 0.16, z), 0.022, 0.018, n_seg=10)
          for x in (0.14, 0.86) for z in (0.48, 0.86)],
        # Sleek open credenza body
        make_beveled_box("bot", "walnut", 0.06, 0.14, 0.42, 0.94, 0.19, 0.92, bevel=0.01),
        make_beveled_box("top", "walnut", 0.06, 0.54, 0.42, 0.94, 0.59, 0.92, bevel=0.01),
        make_beveled_box("side_l", "walnut", 0.06, 0.18, 0.42, 0.11, 0.55, 0.92, bevel=0.008),
        make_beveled_box("side_r", "walnut", 0.89, 0.18, 0.42, 0.94, 0.55, 0.92, bevel=0.008),
        make_beveled_box("div_c", "walnut", 0.48, 0.18, 0.44, 0.52, 0.55, 0.90, bevel=0.006),
        make_beveled_box("back", "wood_dark", 0.10, 0.18, 0.87, 0.90, 0.55, 0.92, bevel=0.004),
        # Books left, sliding white cabinet right
        make_face_plate("books", "book_spines", 0.13, 0.19, 0.50, 0.46, 0.46, 0.82),
        make_beveled_box("door_r", "white", 0.53, 0.20, 0.44, 0.88, 0.53, 0.48, bevel=0.008),
        make_beveled_box("knob", "brass", 0.57, 0.34, 0.415, 0.60, 0.39, 0.445, bevel=0.006),
    ]
    return parts


def build_bookshelf_corner():
    # L-shaped quarter-round corner bookcase
    parts = [
        make_beveled_box("side_l", "oak_warm", 0.06, 0.0, 0.86, 0.12, 0.94, 0.94, bevel=0.008),
        make_beveled_box("side_r", "oak_warm", 0.86, 0.0, 0.06, 0.94, 0.94, 0.12, bevel=0.008),
        make_beveled_box("post_c", "oak_warm", 0.86, 0.0, 0.86, 0.94, 0.94, 0.94, bevel=0.008),
    ]
    poly_xz = [(0.92, 0.92)] + [(0.92 - 0.82 * math.cos(math.pi * 0.5 * i / 10),
                                  0.92 - 0.82 * math.sin(math.pi * 0.5 * i / 10)) for i in range(11)]
    for i, sy in enumerate((0.06, 0.34, 0.62, 0.90)):
        parts.append(make_prism_x(f"sh_{i}", "oak_warm", [(sy, 0.16), (sy + 0.036, 0.16), (sy + 0.036, 0.92), (sy, 0.92)], 0.16, 0.92))
        if i < 3:
            parts.append(make_face_plate(f"bk_{i}", "book_spines", 0.34, sy + 0.036, 0.48, 0.86, sy + 0.25, 0.84))
    return parts


def build_wire_rack_shelf():
    parts = [
        *[make_tube(f"post_{x}_{z}", "chrome", (x, 0.0, z), (x, 0.96, z), 0.018, n_seg=10)
          for x in (0.12, 0.88) for z in (0.28, 0.72)],
        *[make_sphere(f"cap_{x}_{z}", "rubber", (x, 0.96, z), 0.022, 0.018, 0.022, n_lat=6, n_lon=8)
          for x in (0.12, 0.88) for z in (0.28, 0.72)],
    ]
    for i, sy in enumerate((0.12, 0.40, 0.68, 0.92)):
        parts.append(make_beveled_box(f"rim_f_{i}", "chrome", 0.11, sy, 0.27, 0.89, sy + 0.028, 0.30, bevel=0.005))
        parts.append(make_beveled_box(f"rim_b_{i}", "chrome", 0.11, sy, 0.70, 0.89, sy + 0.028, 0.73, bevel=0.005))
        for wx in (0.22, 0.34, 0.46, 0.58, 0.70, 0.80):
            parts.append(make_tube(f"w_{i}_{wx}", "steel", (wx, sy + 0.014, 0.28), (wx, sy + 0.014, 0.72), 0.006, n_seg=6))
    parts.append(make_beveled_box("bin_1", "cardboard", 0.20, 0.425, 0.34, 0.52, 0.62, 0.64, bevel=0.01))
    parts.append(make_beveled_box("bin_2", "teal", 0.56, 0.705, 0.34, 0.82, 0.86, 0.64, bevel=0.012))
    return parts


def build_industrial_rack_tall():
    parts = [
        *[make_beveled_box(f"post_{x}_{z}", "navy", x - 0.025, 0.0, z - 0.025, x + 0.025, 0.98, z + 0.025, bevel=0.005)
          for x in (0.08, 0.92) for z in (0.22, 0.78)],
    ]
    for i, sy in enumerate((0.08, 0.38, 0.68, 0.94)):
        parts.append(make_beveled_box(f"beam_f_{i}", "orange", 0.06, sy, 0.20, 0.94, sy + 0.04, 0.25, bevel=0.006))
        parts.append(make_beveled_box(f"beam_b_{i}", "orange", 0.06, sy, 0.75, 0.94, sy + 0.04, 0.80, bevel=0.006))
        parts.append(make_beveled_box(f"deck_{i}", "pallet_wood", 0.09, sy + 0.036, 0.24, 0.91, sy + 0.058, 0.76, bevel=0.004))
    parts.append(make_beveled_box("box_1", "cardboard", 0.14, 0.138, 0.30, 0.50, 0.35, 0.70, bevel=0.01))
    parts.append(make_beveled_box("box_2", "wood", 0.54, 0.438, 0.28, 0.86, 0.66, 0.70, bevel=0.012))
    parts.append(make_beveled_box("tote_3", "blue", 0.18, 0.738, 0.30, 0.54, 0.90, 0.68, bevel=0.012))
    return parts


def build_display_shelf_glass():
    parts = [
        *[make_tube(f"post_{x}_{z}", "brass", (x, 0.0, z), (x, 0.96, z), 0.018, n_seg=12)
          for x in (0.14, 0.86) for z in (0.30, 0.70)],
        make_beveled_box("base", "marble", 0.12, 0.0, 0.28, 0.88, 0.05, 0.72, bevel=0.01),
        make_beveled_box("top_bar", "brass", 0.12, 0.94, 0.28, 0.88, 0.97, 0.72, bevel=0.008),
    ]
    for i, sy in enumerate((0.28, 0.52, 0.76)):
        parts.append(make_beveled_box(f"gl_{i}", "glass_clear", 0.14, sy, 0.30, 0.86, sy + 0.022, 0.70, bevel=0.004))
    parts.append(make_lathe("vase_a", "ceramic_white", [(0.05, 0.302), (0.075, 0.37), (0.04, 0.46)], n_seg=16, center=(0.34, 0.0, 0.50)))
    parts.append(make_sphere("orb_b", "amber", (0.64, 0.60, 0.50), 0.06, 0.06, 0.06, n_lat=8, n_lon=14))
    return parts


def build_wall_floating_shelf():
    parts = [
        make_beveled_box("shelf_lo", "oak_warm", 0.08, 0.46, 0.62, 0.92, 0.51, 0.96, bevel=0.01),
        make_beveled_box("shelf_hi", "oak_warm", 0.18, 0.72, 0.68, 0.92, 0.77, 0.96, bevel=0.01),
        make_lathe("pot", "terracotta", [(0.05, 0.51), (0.068, 0.61)], n_seg=16, center=(0.28, 0.0, 0.78)),
        make_sphere("plant", "foliage_mid", (0.28, 0.65, 0.78), 0.08, 0.065, 0.08, n_lat=8, n_lon=12),
        make_face_plate("books", "book_spines", 0.48, 0.51, 0.69, 0.84, 0.68, 0.90),
        make_lathe("cup", "ceramic_sage", [(0.045, 0.77), (0.052, 0.87)], n_seg=14, center=(0.74, 0.0, 0.80)),
    ]
    return parts


def build_spice_kitchen_shelf():
    parts = [
        make_beveled_box("back", "oak_warm", 0.12, 0.28, 0.88, 0.88, 0.88, 0.94, bevel=0.008),
        make_beveled_box("shelf_1", "oak_warm", 0.10, 0.30, 0.68, 0.90, 0.34, 0.90, bevel=0.008),
        make_beveled_box("shelf_2", "oak_warm", 0.10, 0.58, 0.68, 0.90, 0.62, 0.90, bevel=0.008),
        make_tube("rail_1", "brass", (0.12, 0.39, 0.70), (0.88, 0.39, 0.70), 0.008, n_seg=8),
        make_tube("rail_2", "brass", (0.12, 0.67, 0.70), (0.88, 0.67, 0.70), 0.008, n_seg=8),
    ]
    for idx, (cx, cy, mat) in enumerate([
        (0.24, 0.34, "amber"), (0.39, 0.34, "coral"), (0.54, 0.34, "ceramic_sage"), (0.72, 0.34, "cream"),
        (0.26, 0.62, "terracotta"), (0.44, 0.62, "glass_clear"), (0.64, 0.62, "amber"),
    ]):
        parts.append(make_lathe(f"jar_{idx}", mat, [(0.042, cy), (0.042, cy + 0.11), (0.03, cy + 0.13)], n_seg=14, center=(cx, 0.0, 0.78)))
        parts.append(make_lathe(f"lid_{idx}", "walnut", [(0.033, cy + 0.128), (0.033, cy + 0.15)], n_seg=12, center=(cx, 0.0, 0.78)))
    return parts


# ============================================================
# Tables & Desks (10)
# ============================================================

def build_executive_desk():
    parts = [
        # Heavy bevel-edged walnut executive slab
        make_beveled_box("top", "walnut", 0.02, 0.72, 0.08, 0.98, 0.78, 0.92, bevel=0.016),
        # Leather desk blotter pad
        make_beveled_box("pad", "leather_dark", 0.24, 0.776, 0.22, 0.76, 0.79, 0.66, bevel=0.008),
        # Twin flanking drawer pedestals
        make_beveled_box("ped_l", "walnut", 0.04, 0.0, 0.14, 0.30, 0.73, 0.88, bevel=0.014),
        make_beveled_box("ped_r", "walnut", 0.70, 0.0, 0.14, 0.96, 0.73, 0.88, bevel=0.014),
        # Recessed front modesty panel
        make_beveled_box("modesty", "walnut", 0.28, 0.16, 0.76, 0.72, 0.72, 0.84, bevel=0.01),
    ]
    for side, x0, x1 in [("l", 0.06, 0.28), ("r", 0.72, 0.94)]:
        for i, (y0, y1) in enumerate([(0.50, 0.68), (0.28, 0.47), (0.06, 0.25)]):
            parts.append(make_beveled_box(f"drw_{side}_{i}", "walnut", x0, y0, 0.125, x1, y1, 0.155, bevel=0.007))
            parts.append(make_beveled_box(f"pull_{side}_{i}", "brass", x0 + 0.06, (y0 + y1) * 0.5, 0.112, x1 - 0.06, (y0 + y1) * 0.5 + 0.022, 0.132, bevel=0.004))
    return parts


def build_writing_desk_wood():
    parts = [
        make_beveled_box("top", "oak_warm", 0.04, 0.70, 0.16, 0.96, 0.75, 0.84, bevel=0.014),
        make_beveled_box("apron", "oak_warm", 0.08, 0.58, 0.20, 0.92, 0.71, 0.80, bevel=0.008),
        make_beveled_box("drw_l", "cream", 0.11, 0.60, 0.188, 0.48, 0.69, 0.21, bevel=0.006),
        make_beveled_box("drw_r", "cream", 0.52, 0.60, 0.188, 0.89, 0.69, 0.21, bevel=0.006),
        make_sphere("knob_l", "brass", (0.30, 0.645, 0.175), 0.016, 0.016, 0.016, n_lat=6, n_lon=8),
        make_sphere("knob_r", "brass", (0.70, 0.645, 0.175), 0.016, 0.016, 0.016, n_lat=6, n_lon=8),
        *[make_tube(f"leg_{x}_{z}", "oak_warm", (x, 0.0, z), (x, 0.62, z), 0.022, 0.032, n_seg=10)
          for x in (0.12, 0.88) for z in (0.24, 0.76)],
    ]
    return parts


def build_conference_table_end():
    parts = [
        # Semi-rounded D-end slab
        make_beveled_box("top", "oak_warm", 0.06, 0.71, 0.0, 0.94, 0.76, 0.56, bevel=0.016),
        make_lathe("top_end", "oak_warm", [(0.44, 0.71), (0.44, 0.76)], n_seg=28, center=(0.50, 0.0, 0.56)),
        # Steel pedestal leg
        make_beveled_box("base", "steel_dark", 0.26, 0.0, 0.36, 0.74, 0.05, 0.74, bevel=0.014),
        make_lathe("col", "steel_dark", [(0.11, 0.04), (0.09, 0.72)], n_seg=20, center=(0.50, 0.0, 0.55)),
    ]
    return parts


def build_conference_table_mid():
    parts = [
        make_beveled_box("top", "oak_warm", 0.06, 0.71, 0.0, 0.94, 0.76, 1.0, bevel=0.014),
        # Center brushed steel cable hatch
        make_beveled_box("hatch", "steel", 0.34, 0.758, 0.32, 0.66, 0.77, 0.68, bevel=0.005),
        # Twin angled steel beam supports
        make_beveled_box("beam_l", "steel_dark", 0.22, 0.0, 0.16, 0.30, 0.72, 0.84, bevel=0.01),
        make_beveled_box("beam_r", "steel_dark", 0.70, 0.0, 0.16, 0.78, 0.72, 0.84, bevel=0.01),
        make_beveled_box("cross", "steel_dark", 0.28, 0.20, 0.44, 0.72, 0.28, 0.56, bevel=0.008),
    ]
    return parts


def build_drafting_table():
    parts = [
        # Industrial steel trestle frame
        *[make_tube(f"leg_f_{x}", "steel_dark", (x, 0.0, 0.20), (x, 0.68, 0.34), 0.024, n_seg=10) for x in (0.14, 0.86)],
        *[make_tube(f"leg_b_{x}", "steel_dark", (x, 0.0, 0.80), (x, 0.76, 0.66), 0.024, n_seg=10) for x in (0.14, 0.86)],
        make_tube("foot_l", "steel_dark", (0.14, 0.03, 0.18), (0.14, 0.03, 0.82), 0.024, n_seg=10),
        make_tube("foot_r", "steel_dark", (0.86, 0.03, 0.18), (0.86, 0.03, 0.82), 0.024, n_seg=10),
        make_tube("cross", "steel_dark", (0.14, 0.28, 0.50), (0.86, 0.28, 0.50), 0.02, n_seg=10),
        # Tilted cream drafting board + metal pencil lip
        make_beveled_box("board", "cream", 0.04, 0.70, 0.12, 0.96, 0.745, 0.88, bevel=0.012).rotate_x(0.32, pivot=(0.50, 0.72, 0.50)),
        make_beveled_box("lip", "iron", 0.04, 0.735, 0.11, 0.96, 0.77, 0.14, bevel=0.004).rotate_x(0.32, pivot=(0.50, 0.72, 0.50)),
    ]
    return parts


def build_round_dining_table():
    parts = [
        # Sculpted splayed mid-century base
        make_lathe("hub", "walnut", [(0.10, 0.26), (0.08, 0.70)], n_seg=20),
        *[make_tube(f"leg_{i}", "walnut", (0.5, 0.28, 0.5),
                    (0.5 + 0.30 * math.cos(a), 0.0, 0.5 + 0.30 * math.sin(a)), 0.032, 0.024, n_seg=12)
          for i, a in enumerate((0.4, 0.4 + math.pi * 0.5, 0.4 + math.pi, 0.4 + math.pi * 1.5))],
        # Thick round beveled oak tabletop
        make_lathe("top", "oak_warm", [(0.45, 0.69), (0.47, 0.71), (0.47, 0.74), (0.45, 0.755)], n_seg=32),
    ]
    return parts


def build_kitchen_island_block():
    parts = [
        # Dark recessed kickplate
        make_beveled_box("kick", "steel_dark", 0.08, 0.0, 0.14, 0.92, 0.08, 0.86, bevel=0.008),
        # Painted sage/teal cabinet base
        make_beveled_box("cab", "ceramic_sage", 0.06, 0.07, 0.10, 0.94, 0.80, 0.90, bevel=0.016),
        # Thick overhanging white marble countertop
        make_beveled_box("top", "marble", 0.02, 0.79, 0.04, 0.98, 0.87, 0.96, bevel=0.014),
        # Double front cabinet doors & brass pulls
        make_beveled_box("door_l", "ceramic_sage", 0.10, 0.12, 0.085, 0.49, 0.74, 0.115, bevel=0.008),
        make_beveled_box("door_r", "ceramic_sage", 0.51, 0.12, 0.085, 0.90, 0.74, 0.115, bevel=0.008),
        make_tube("pull_l", "brass", (0.43, 0.44, 0.068), (0.43, 0.58, 0.068), 0.011, n_seg=8),
        make_tube("pull_r", "brass", (0.57, 0.44, 0.068), (0.57, 0.58, 0.068), 0.011, n_seg=8),
        # Wooden cutting board on counter
        make_beveled_box("board", "oak_warm", 0.24, 0.865, 0.28, 0.68, 0.895, 0.62, bevel=0.006),
    ]
    return parts


def build_side_end_table():
    parts = [
        *[make_tube(f"leg_{i}", "brass", (0.5 + 0.22 * math.cos(a), 0.0, 0.5 + 0.22 * math.sin(a)),
                    (0.5 + 0.19 * math.cos(a), 0.54, 0.5 + 0.19 * math.sin(a)), 0.014, n_seg=10)
          for i, a in enumerate((0.0, math.tau / 3, 2 * math.tau / 3))],
        make_lathe("lower_ring", "brass", [(0.20, 0.18), (0.215, 0.18), (0.215, 0.20), (0.20, 0.20)], n_seg=24),
        make_lathe("top", "marble", [(0.28, 0.53), (0.29, 0.545), (0.28, 0.57)], n_seg=28),
    ]
    return parts


def build_nightstand_wood():
    parts = [
        *[make_tube(f"leg_{x}_{z}", "oak_warm", (x, 0.0, z), (x, 0.14, z), 0.02, 0.026, n_seg=10)
          for x in (0.26, 0.74) for z in (0.30, 0.72)],
        make_beveled_box("body", "oak_warm", 0.20, 0.12, 0.24, 0.80, 0.56, 0.78, bevel=0.016, segs=3),
        make_beveled_box("top", "oak_warm", 0.18, 0.54, 0.22, 0.82, 0.58, 0.80, bevel=0.012),
        # Twin drawers with brass knobs
        make_beveled_box("drw_1", "cream", 0.24, 0.35, 0.225, 0.76, 0.51, 0.25, bevel=0.008),
        make_beveled_box("drw_2", "cream", 0.24, 0.16, 0.225, 0.76, 0.32, 0.25, bevel=0.008),
        make_sphere("kn_1", "brass", (0.50, 0.43, 0.208), 0.018, 0.018, 0.018, n_lat=6, n_lon=8),
        make_sphere("kn_2", "brass", (0.50, 0.24, 0.208), 0.018, 0.018, 0.018, n_lat=6, n_lon=8),
        # Small ceramic lamp on top
        make_lathe("lamp_b", "ceramic_white", [(0.065, 0.58), (0.08, 0.65), (0.03, 0.72)], n_seg=16, center=(0.50, 0.0, 0.52)),
        make_lathe("shade", "cream", [(0.11, 0.71), (0.085, 0.85)], n_seg=20, center=(0.50, 0.0, 0.52)),
    ]
    return parts


def build_reception_counter():
    parts = [
        # Dark recessed kickplate
        make_beveled_box("kick", "steel_dark", 0.02, 0.0, 0.18, 0.98, 0.08, 0.92, bevel=0.006),
        # Warm slatted front desk facade
        make_beveled_box("core", "white", 0.0, 0.07, 0.14, 1.0, 0.90, 0.90, bevel=0.012),
        *[make_beveled_box(f"slat_{i}", "oak_warm", 0.04 + i * 0.095, 0.10, 0.115, 0.10 + i * 0.095, 0.84, 0.15, bevel=0.006)
          for i in range(10)],
        # Marble upper transaction ledge
        make_beveled_box("ledge", "marble", 0.0, 0.88, 0.06, 1.0, 0.95, 0.44, bevel=0.012),
        # Lower interior work counter
        make_beveled_box("work", "oak_warm", 0.0, 0.68, 0.42, 1.0, 0.73, 0.94, bevel=0.01),
    ]
    return parts


# ============================================================
# Chairs, Sofas & Couches (11)
# ============================================================

def _sofa_base_parts(mat="fabric_teal"):
    return [
        *[make_tube(f"leg_{x}_{z}", "walnut", (x, 0.0, z), (x, 0.12, z), 0.028, 0.022, n_seg=10)
          for x in (0.14, 0.86) for z in (0.22, 0.82)],
        make_beveled_box("frame", "walnut", 0.0, 0.10, 0.16, 1.0, 0.18, 0.88, bevel=0.01),
        make_beveled_box("seat", mat, 0.01, 0.17, 0.14, 0.99, 0.42, 0.86, bevel=0.04, segs=3),
        make_beveled_box("back", mat, 0.01, 0.36, 0.68, 0.99, 0.82, 0.90, bevel=0.045, segs=3),
    ]


def build_sofa_modern_left():
    parts = _sofa_base_parts("fabric_teal")
    parts.append(make_beveled_box("arm_l", "fabric_teal", 0.0, 0.16, 0.16, 0.16, 0.62, 0.88, bevel=0.036, segs=3))
    parts.append(make_beveled_box("pillow", "fabric_mustard", 0.18, 0.40, 0.42, 0.36, 0.68, 0.68, bevel=0.036, segs=3).rotate_z(-0.22, pivot=(0.27, 0.54, 0.55)))
    return parts


def build_sofa_modern_mid():
    return _sofa_base_parts("fabric_teal")


def build_sofa_modern_right():
    parts = _sofa_base_parts("fabric_teal")
    parts.append(make_beveled_box("arm_r", "fabric_teal", 0.84, 0.16, 0.16, 1.0, 0.62, 0.88, bevel=0.036, segs=3))
    parts.append(make_beveled_box("pillow", "cream", 0.64, 0.40, 0.42, 0.82, 0.68, 0.68, bevel=0.036, segs=3).rotate_z(0.22, pivot=(0.73, 0.54, 0.55)))
    return parts


def build_loveseat_leather():
    return [
        *[make_tube(f"leg_{x}_{z}", "walnut", (x, 0.0, z), (x, 0.11, z), 0.026, 0.02, n_seg=10)
          for x in (0.14, 0.86) for z in (0.24, 0.80)],
        make_beveled_box("base", "leather_brown", 0.06, 0.10, 0.18, 0.94, 0.28, 0.86, bevel=0.028, segs=3),
        make_beveled_box("seat_l", "leather_brown", 0.14, 0.26, 0.15, 0.50, 0.44, 0.72, bevel=0.038, segs=3),
        make_beveled_box("seat_r", "leather_brown", 0.50, 0.26, 0.15, 0.86, 0.44, 0.72, bevel=0.038, segs=3),
        make_beveled_box("back", "leather_brown", 0.08, 0.36, 0.66, 0.92, 0.80, 0.88, bevel=0.044, segs=3),
        make_beveled_box("arm_l", "leather_brown", 0.04, 0.22, 0.16, 0.17, 0.60, 0.86, bevel=0.038, segs=3),
        make_beveled_box("arm_r", "leather_brown", 0.83, 0.22, 0.16, 0.96, 0.60, 0.86, bevel=0.038, segs=3),
    ]


def build_sectional_corner():
    return [
        make_beveled_box("frame", "walnut", 0.0, 0.08, 0.12, 0.88, 0.16, 0.88, bevel=0.01),
        make_beveled_box("seat", "fabric_navy", 0.0, 0.15, 0.10, 0.90, 0.42, 0.90, bevel=0.04, segs=3),
        make_beveled_box("back_b", "fabric_navy", 0.0, 0.36, 0.68, 0.90, 0.82, 0.92, bevel=0.042, segs=3),
        make_beveled_box("back_r", "fabric_navy", 0.68, 0.36, 0.10, 0.92, 0.82, 0.90, bevel=0.042, segs=3),
        make_beveled_box("pillow", "fabric_coral", 0.44, 0.40, 0.44, 0.68, 0.66, 0.68, bevel=0.04, segs=3).rotate_y(0.78, pivot=(0.56, 0.53, 0.56)),
    ]


def build_ottoman_tufted():
    parts = [
        *[make_tube(f"leg_{x}_{z}", "walnut", (x, 0.0, z), (x, 0.11, z), 0.026, 0.02, n_seg=10)
          for x in (0.24, 0.76) for z in (0.24, 0.76)],
        make_beveled_box("plinth", "walnut", 0.16, 0.09, 0.16, 0.84, 0.15, 0.84, bevel=0.012),
        make_beveled_box("cushion", "leather_brown", 0.14, 0.14, 0.14, 0.86, 0.40, 0.86, bevel=0.055, segs=3),
    ]
    # Tufted button dimples
    for bx in (0.34, 0.50, 0.66):
        for bz in (0.34, 0.50, 0.66):
            parts.append(make_sphere(f"btn_{bx}_{bz}", "leather_dark", (bx, 0.395, bz), 0.018, 0.012, 0.018, n_lat=6, n_lon=8))
    return parts


def build_bar_stool_chrome():
    return [
        make_lathe("base", "chrome", [(0.23, 0.0), (0.23, 0.025), (0.12, 0.05), (0.045, 0.06)], n_seg=24),
        make_tube("shaft", "chrome", (0.5, 0.05, 0.5), (0.5, 0.70, 0.5), 0.032, n_seg=18),
        make_torus("footrest", "chrome", (0.5, 0.28, 0.5), 0.19, 0.014, n_major=24, n_minor=8, axis="y"),
        make_tube("strut", "chrome", (0.5, 0.28, 0.31), (0.5, 0.28, 0.69), 0.012, n_seg=8),
        make_lathe("seat", "leather_dark", [(0.21, 0.68), (0.22, 0.72), (0.21, 0.76), (0.18, 0.78)], n_seg=24),
    ]


def build_folding_chair_steel():
    return [
        # X-folding steel legs
        make_tube("leg_fl", "steel_dark", (0.24, 0.0, 0.20), (0.24, 0.84, 0.76), 0.016, n_seg=10),
        make_tube("leg_fr", "steel_dark", (0.76, 0.0, 0.20), (0.76, 0.84, 0.76), 0.016, n_seg=10),
        make_tube("leg_bl", "steel_dark", (0.24, 0.0, 0.76), (0.24, 0.44, 0.32), 0.016, n_seg=10),
        make_tube("leg_br", "steel_dark", (0.76, 0.0, 0.76), (0.76, 0.44, 0.32), 0.016, n_seg=10),
        make_tube("bar_f", "steel_dark", (0.24, 0.14, 0.29), (0.76, 0.14, 0.29), 0.012, n_seg=8),
        make_tube("bar_b", "steel_dark", (0.24, 0.14, 0.69), (0.76, 0.14, 0.69), 0.012, n_seg=8),
        # Contoured seat & back pan
        make_beveled_box("seat", "navy", 0.25, 0.41, 0.26, 0.75, 0.45, 0.72, bevel=0.016),
        make_beveled_box("back", "navy", 0.25, 0.64, 0.69, 0.75, 0.84, 0.75, bevel=0.016).rotate_x(-0.18, pivot=(0.50, 0.74, 0.72)),
    ]


def build_bench_waiting_room():
    return [
        # Beam rail & legs
        make_tube("beam", "steel_dark", (0.04, 0.24, 0.50), (0.96, 0.24, 0.50), 0.032, n_seg=12),
        make_beveled_box("leg_l", "chrome", 0.12, 0.0, 0.24, 0.18, 0.28, 0.76, bevel=0.01),
        make_beveled_box("leg_r", "chrome", 0.82, 0.0, 0.24, 0.88, 0.28, 0.76, bevel=0.01),
        # Upholstered charcoal bench seats & backrests
        make_beveled_box("seat_l", "fabric_charcoal", 0.04, 0.36, 0.22, 0.49, 0.44, 0.72, bevel=0.026, segs=3),
        make_beveled_box("seat_r", "fabric_charcoal", 0.51, 0.36, 0.22, 0.96, 0.44, 0.72, bevel=0.026, segs=3),
        make_beveled_box("back_l", "fabric_charcoal", 0.04, 0.46, 0.66, 0.49, 0.78, 0.74, bevel=0.026, segs=3),
        make_beveled_box("back_r", "fabric_charcoal", 0.51, 0.46, 0.66, 0.96, 0.78, 0.74, bevel=0.026, segs=3),
        # Center chrome armrest loop
        make_polyline_tube("arm", "chrome", [(0.50, 0.40, 0.28), (0.50, 0.56, 0.32), (0.50, 0.56, 0.68)], 0.014, n_seg=10),
    ]


def build_beanbag_chair():
    def _puff(dx, dy, dz):
        return 1.0 + 0.08 * math.sin(dx * 3.5 + dz * 4.0) - (0.18 if dy < -0.2 else 0.0)
    return [
        make_sphere("bag", "fabric_coral", (0.50, 0.30, 0.52), 0.38, 0.31, 0.40, n_lat=12, n_lon=20, deform_fn=_puff),
        make_sphere("back_lump", "fabric_coral", (0.50, 0.46, 0.68), 0.30, 0.24, 0.22, n_lat=10, n_lon=16, deform_fn=_puff),
    ]


def build_lounge_chair_midcentury():
    # Solid Scandinavian mid-century walnut cradle frame + flush-seated mustard cushions (zero floating parts!)
    seat_pitch = -0.14
    seat_piv = (0.50, 0.32, 0.46)
    back_pitch = -0.26
    back_piv = (0.50, 0.48, 0.67)
    return [
        # 4 tapered walnut legs planted firmly on Y=0, meeting the armrests cleanly at top
        make_tube("leg_fl", "walnut", (0.18, 0.006, 0.18), (0.18, 0.55, 0.24), 0.028, 0.022, n_seg=12),
        make_tube("leg_fr", "walnut", (0.82, 0.006, 0.18), (0.82, 0.55, 0.24), 0.028, 0.022, n_seg=12),
        make_tube("leg_bl", "walnut", (0.18, 0.006, 0.82), (0.18, 0.51, 0.72), 0.028, 0.022, n_seg=12),
        make_tube("leg_br", "walnut", (0.82, 0.006, 0.82), (0.82, 0.51, 0.72), 0.028, 0.022, n_seg=12),
        # Contoured walnut armrests joining front & rear leg tops flush
        make_beveled_box("arm_l", "walnut", 0.14, 0.51, 0.20, 0.22, 0.56, 0.77, bevel=0.014).rotate_x(0.08, pivot=(0.18, 0.535, 0.48)),
        make_beveled_box("arm_r", "walnut", 0.78, 0.51, 0.20, 0.86, 0.56, 0.77, bevel=0.014).rotate_x(0.08, pivot=(0.82, 0.535, 0.48)),
        # Side seat rails (aprons) locking front legs solidly to rear legs beneath the seat
        make_tube("rail_l", "walnut", (0.18, 0.30, 0.21), (0.18, 0.23, 0.77), 0.024, 0.022, n_seg=10),
        make_tube("rail_r", "walnut", (0.82, 0.30, 0.21), (0.82, 0.23, 0.77), 0.024, 0.022, n_seg=10),
        # Front & rear horizontal walnut cross-stretchers connecting left & right frames
        make_tube("stretcher_front", "walnut", (0.18, 0.29, 0.22), (0.82, 0.29, 0.22), 0.022, 0.022, n_seg=10),
        make_tube("stretcher_back", "walnut", (0.18, 0.24, 0.75), (0.82, 0.24, 0.75), 0.022, 0.022, n_seg=10),
        # Rear angled backrest spine struts tying rear frame solidly into the backrest cushion
        make_tube("spine_l", "walnut", (0.28, 0.24, 0.73), (0.28, 0.68, 0.78), 0.020, 0.018, n_seg=10),
        make_tube("spine_r", "walnut", (0.72, 0.24, 0.73), (0.72, 0.68, 0.78), 0.020, 0.018, n_seg=10),
        # Wooden seat deck resting solidly on the side rails & cross-stretchers
        make_beveled_box("seat_deck", "walnut", 0.20, 0.255, 0.21, 0.80, 0.295, 0.72, bevel=0.010).rotate_x(seat_pitch, pivot=seat_piv),
        # Plush mustard seat cushion resting flush on the wooden seat deck
        make_beveled_box("seat", "fabric_mustard", 0.20, 0.285, 0.19, 0.80, 0.41, 0.72, bevel=0.036, segs=3).rotate_x(seat_pitch, pivot=seat_piv),
        # Reclined backrest cushion tucked snugly into the rear edge of the seat cushion (no floating gap!)
        make_beveled_box("back", "fabric_mustard", 0.20, 0.30, 0.61, 0.80, 0.78, 0.75, bevel=0.038, segs=3).rotate_x(back_pitch, pivot=back_piv),
    ]


# ============================================================
# Planters & Indoor Greenery (8)
# ============================================================

def build_planter_round_concrete():
    parts = [
        make_lathe("pot", "concrete", [(0.24, 0.0), (0.31, 0.14), (0.34, 0.36), (0.35, 0.42), (0.31, 0.43), (0.30, 0.38)], n_seg=28),
        make_lathe("soil", "soil", [(0.305, 0.36), (0.305, 0.405)], n_seg=24),
    ]
    for i in range(6):
        a = math.tau * i / 6
        parts.append(make_sphere(f"leaf_{i}", "foliage_mid" if i % 2 == 0 else "foliage_bright",
                                 (0.5 + 0.12 * math.cos(a), 0.54 + (i % 2) * 0.06, 0.5 + 0.12 * math.sin(a)),
                                 0.14, 0.13, 0.14, n_lat=8, n_lon=12))
    return parts


def build_planter_tall_ceramic():
    parts = [
        make_lathe("pot", "ceramic_sage", [(0.16, 0.0), (0.19, 0.16), (0.24, 0.48), (0.22, 0.58), (0.19, 0.58)], n_seg=24),
        make_lathe("soil", "soil", [(0.195, 0.52), (0.195, 0.56)], n_seg=20),
        make_sphere("fol_c", "foliage_dark", (0.50, 0.72, 0.50), 0.19, 0.22, 0.19, n_lat=8, n_lon=14),
        make_sphere("fol_t", "foliage_bright", (0.52, 0.84, 0.48), 0.13, 0.12, 0.13, n_lat=8, n_lon=12),
    ]
    return parts


def build_planter_window_box():
    parts = [
        make_beveled_box("box", "terracotta", 0.08, 0.0, 0.30, 0.92, 0.26, 0.70, bevel=0.018),
        make_beveled_box("rim", "terracotta", 0.06, 0.23, 0.28, 0.94, 0.29, 0.72, bevel=0.012),
        make_beveled_box("soil", "soil", 0.10, 0.24, 0.32, 0.90, 0.28, 0.68, bevel=0.008),
    ]
    for i, (cx, mat) in enumerate([(0.24, "foliage_mid"), (0.50, "foliage_bright"), (0.76, "foliage_dark")]):
        parts.append(make_sphere(f"pl_{i}", mat, (cx, 0.38, 0.50), 0.15, 0.13, 0.15, n_lat=8, n_lon=12))
    parts.append(make_sphere("blm_1", "coral", (0.28, 0.48, 0.46), 0.045, 0.045, 0.045, n_lat=6, n_lon=8))
    parts.append(make_sphere("blm_2", "amber", (0.68, 0.46, 0.52), 0.045, 0.045, 0.045, n_lat=6, n_lon=8))
    return parts


def build_planter_corner_wood():
    parts = [
        make_beveled_box("base", "oak_warm", 0.18, 0.0, 0.18, 0.88, 0.44, 0.88, bevel=0.016),
        make_beveled_box("trim", "walnut", 0.16, 0.41, 0.16, 0.90, 0.47, 0.90, bevel=0.012),
        make_beveled_box("soil", "soil", 0.22, 0.43, 0.22, 0.84, 0.465, 0.84, bevel=0.006),
        make_sphere("f1", "foliage_dark", (0.48, 0.64, 0.54), 0.22, 0.20, 0.22, n_lat=8, n_lon=14),
        make_sphere("f2", "foliage_bright", (0.62, 0.72, 0.44), 0.15, 0.16, 0.15, n_lat=8, n_lon=12),
    ]
    return parts


def build_planter_hanging_fern():
    parts = [
        # Ceiling hook & 3 hanging wires
        make_sphere("hook", "iron", (0.50, 0.97, 0.50), 0.025, 0.025, 0.025, n_lat=6, n_lon=8),
        *[make_tube(f"wire_{i}", "steel", (0.50, 0.97, 0.50),
                    (0.50 + 0.20 * math.cos(a), 0.56, 0.50 + 0.20 * math.sin(a)), 0.005, n_seg=6)
          for i, a in enumerate((0.0, math.tau / 3, 2 * math.tau / 3))],
        make_lathe("bowl", "terracotta", [(0.08, 0.36), (0.18, 0.44), (0.21, 0.56), (0.19, 0.57)], n_seg=22),
        make_lathe("soil", "soil", [(0.19, 0.52), (0.19, 0.555)], n_seg=18),
    ]
    for i in range(8):
        a = math.tau * i / 8
        pts = [(0.50, 0.56, 0.50),
               (0.50 + 0.18 * math.cos(a), 0.60, 0.50 + 0.18 * math.sin(a)),
               (0.50 + 0.30 * math.cos(a), 0.46, 0.50 + 0.30 * math.sin(a))]
        parts.append(make_polyline_tube(f"frond_{i}", "foliage_bright" if i % 2 == 0 else "foliage_mid", pts, 0.022, n_seg=6))
    return parts


def build_potted_monstera():
    parts = [
        make_lathe("pot", "ceramic_white", [(0.17, 0.0), (0.22, 0.22), (0.23, 0.34), (0.20, 0.35)], n_seg=24),
        make_lathe("soil", "soil", [(0.20, 0.30), (0.20, 0.34)], n_seg=20),
    ]
    # Iconic arching broad monstera leaf fans
    for i in range(7):
        a = math.tau * i / 7 + 0.2
        h = 0.62 + (i % 3) * 0.10
        r = 0.22 + (i % 2) * 0.06
        ex, ez = 0.50 + r * math.cos(a), 0.50 + r * math.sin(a)
        parts.append(make_tube(f"stem_{i}", "foliage_dark", (0.50, 0.32, 0.50), (ex, h, ez), 0.012, 0.008, n_seg=6))
        leaf = make_sphere(f"leaf_{i}", "foliage_mid" if i % 2 == 0 else "foliage_dark", (ex, h, ez), 0.13, 0.024, 0.10, n_lat=6, n_lon=10)
        leaf.rotate_y(a, pivot=(ex, h, ez))
        parts.append(leaf)
    return parts


def build_potted_ficus_tree():
    parts = [
        make_lathe("pot", "terracotta", [(0.16, 0.0), (0.21, 0.26), (0.23, 0.30), (0.19, 0.31)], n_seg=24),
        make_lathe("soil", "soil", [(0.19, 0.26), (0.19, 0.30)], n_seg=18),
        # Slender curved woody trunk + branches
        make_polyline_tube("trunk", "bark", [(0.50, 0.28, 0.50), (0.48, 0.48, 0.52), (0.51, 0.66, 0.49)], 0.028, n_seg=10),
        make_tube("br_1", "bark", (0.49, 0.54, 0.51), (0.36, 0.72, 0.46), 0.016, n_seg=8),
        make_tube("br_2", "bark", (0.50, 0.58, 0.50), (0.64, 0.74, 0.54), 0.016, n_seg=8),
        # Lush layered ficus canopy
        make_sphere("can_1", "foliage_dark", (0.50, 0.78, 0.50), 0.24, 0.18, 0.23, n_lat=8, n_lon=14),
        make_sphere("can_2", "foliage_mid", (0.37, 0.75, 0.46), 0.16, 0.14, 0.15, n_lat=8, n_lon=12),
        make_sphere("can_3", "foliage_bright", (0.62, 0.78, 0.54), 0.15, 0.13, 0.15, n_lat=8, n_lon=12),
        make_sphere("can_4", "foliage_bright", (0.48, 0.90, 0.49), 0.14, 0.11, 0.14, n_lat=8, n_lon=12),
    ]
    return parts


def build_potted_snake_plant():
    parts = [
        make_lathe("pot", "ceramic_white", [(0.16, 0.0), (0.20, 0.26), (0.21, 0.30), (0.18, 0.305)], n_seg=22),
        make_lathe("soil", "soil", [(0.18, 0.26), (0.18, 0.295)], n_seg=18),
    ]
    # Vertical sword-like arching blades
    for i in range(9):
        a = math.tau * i / 9
        r = 0.04 + (i % 3) * 0.04
        bx, bz = 0.50 + r * math.cos(a), 0.50 + r * math.sin(a)
        h = 0.64 + (i % 3) * 0.14
        blade = make_beveled_box(f"blade_{i}", "foliage_dark" if i % 2 == 0 else "foliage_bright",
                                 bx - 0.036, 0.28, bz - 0.012, bx + 0.036, h, bz + 0.012, bevel=0.008)
        blade.rotate_y(a, pivot=(bx, 0.45, bz))
        parts.append(blade)
    return parts


TIER6_FURNITURE_PROPS = {
    # Shelves & Bookcases (8)
    "bookshelf_tall_oak": build_bookshelf_tall_oak,
    "bookshelf_low_modern": build_bookshelf_low_modern,
    "bookshelf_corner": build_bookshelf_corner,
    "wire_rack_shelf": build_wire_rack_shelf,
    "industrial_rack_tall": build_industrial_rack_tall,
    "display_shelf_glass": build_display_shelf_glass,
    "wall_floating_shelf": build_wall_floating_shelf,
    "spice_kitchen_shelf": build_spice_kitchen_shelf,
    # Tables & Desks (10)
    "executive_desk": build_executive_desk,
    "writing_desk_wood": build_writing_desk_wood,
    "conference_table_end": build_conference_table_end,
    "conference_table_mid": build_conference_table_mid,
    "drafting_table": build_drafting_table,
    "round_dining_table": build_round_dining_table,
    "kitchen_island_block": build_kitchen_island_block,
    "side_end_table": build_side_end_table,
    "nightstand_wood": build_nightstand_wood,
    "reception_counter": build_reception_counter,
    # Chairs, Sofas & Couches (11)
    "sofa_modern_left": build_sofa_modern_left,
    "sofa_modern_mid": build_sofa_modern_mid,
    "sofa_modern_right": build_sofa_modern_right,
    "loveseat_leather": build_loveseat_leather,
    "sectional_corner": build_sectional_corner,
    "ottoman_tufted": build_ottoman_tufted,
    "bar_stool_chrome": build_bar_stool_chrome,
    "folding_chair_steel": build_folding_chair_steel,
    "bench_waiting_room": build_bench_waiting_room,
    "beanbag_chair": build_beanbag_chair,
    "lounge_chair_midcentury": build_lounge_chair_midcentury,
    # Planters & Indoor Greenery (8)
    "planter_round_concrete": build_planter_round_concrete,
    "planter_tall_ceramic": build_planter_tall_ceramic,
    "planter_window_box": build_planter_window_box,
    "planter_corner_wood": build_planter_corner_wood,
    "planter_hanging_fern": build_planter_hanging_fern,
    "potted_monstera": build_potted_monstera,
    "potted_ficus_tree": build_potted_ficus_tree,
    "potted_snake_plant": build_potted_snake_plant,
}
