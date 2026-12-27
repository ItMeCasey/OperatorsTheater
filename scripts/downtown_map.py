"""Downtown, 480 x 480: a sprawling, asymmetrical Ground Zero / Streets-of-Tarkov urban district.

Features:
- Organic irregular district perimeter with wooded fringe parks, staging yards, and a raised highway viaduct
- Curved/stepped diagonal grand boulevard ("Varga Ave") cutting SW-to-NE across the city
- Sunken central circular Memorial Plaza with cracked stone fountain, radial walkways, autumn & green trees,
  café seating, planters, jersey barriers, and an overturned city bus
- Asymmetric secondary streets, T-junctions, offset cross-streets, covered arcades, and narrow service alleys
- Multi-entry subterranean parking garage & subway concourse linking beneath the central plaza
- Twin Corporate Spire landmark (asymmetric stepped glass towers, helipad, high skybridge, twin beacons to y=158)
- Brutalist Civic Bank & Exchange (colonnade, stone steps, glass atrium, locked rear vault)
- Pre-war brick/terracotta/plaster apartments, U/L-shaped glass tech mid-rises with green courtyards
- Half-built construction tower with staging yard and towering crane jib extending over the street
- Shattered / partially collapsed atrium block with rubble ramps to the 2nd floor
- Two uneven walkable elevated glass skybridges at different heights and orientations

python scripts/downtown_map.py [--picture]
"""
import math
import sys

import mapkit
from parts import *

W, L = 480, 640
GARAGE_Y = 54
VIADUCT_Y = 72
CX, CZ = 232, 236

# Material palettes (all ot: blocks)
GLASS = [("industrial_window", 0), ("broken_industrial_window", .30)]
GLASS_CLEAN = [("industrial_window", 0), ("broken_industrial_window", .12)]
TOWER_CONCRETE = [("stained_concrete", 0), ("cracked_concrete", .05)]
TOWER_DARK = [("asphalt", 0), ("cracked_concrete", .04)]
TOWER_SLAB = [("stained_concrete", 0), ("cracked_concrete", .08)]
SIDEWALK = [("stained_concrete", 0), ("cracked_concrete", .15), ("mossy_concrete", .04)]
PLAZA_STONE = [("town_stone", 0), ("cobbled_street", .24), ("cracked_concrete", .08)]
STRIPE = "whitewashed_brick"
BRICK_WARM = [("factory_brick", 0), ("cracked_factory_brick", .14)]
BRICK_WHITE = [("whitewashed_brick", 0), ("cracked_concrete", .08)]
PLASTER_OCHRE = [("ochre_plaster", 0), ("factory_brick", .07)]
PLASTER_ROSE = [("rose_plaster", 0), ("factory_brick", .07)]
PLASTER_OFFICE = [("office_plaster", 0), ("cracked_concrete", .06)]
CIVIC_STONE = [("town_stone", 0), ("cut_stone", .28), ("stained_concrete", .10)]
ROOF_DARK = [("roof_felt", 0), ("cracked_concrete", .16)]
ROOF_TILE = [("roof_tiles", 0), ("cracked_factory_brick", .08)]
GREEN_CANOPY = [("green_leaves", 0), ("autumn_leaves", .18)]
AUTUMN_CANOPY = [("autumn_leaves", 0), ("green_leaves", .16)]

w = None
INSIDE_MASK = None


def build_district_mask(x, z):
    """Organic irregular urban footprint — taller N-S (480x640), NOT a rectangular box."""
    dx = np.maximum(0, np.abs(x - 240) - 210)
    dz = np.maximum(0, np.abs(z - 320) - 288)
    dist = np.hypot(dx, dz)

    nw_cut = ((x < 92) & (z < 96) & ((x - 92) ** 2 + (z - 96) ** 2 > 42 ** 2))
    se_cut = ((x > 392) & (z > 556) & ((x - 392) ** 2 + (z - 556) ** 2 > 46 ** 2))
    sw_cut = ((x < 80) & (z > 566) & ((x - 80) ** 2 + (z - 566) ** 2 > 38 ** 2))
    wave = 5.0 * np.sin(z * 0.032) + 4.0 * np.cos(x * 0.028)
    inside = (
        (x >= 26 + np.maximum(0, 4 * np.sin(z * 0.04)))
        & (x <= W - 27 - np.maximum(0, 4 * np.cos(z * 0.037)))
        & (z >= 26 + np.maximum(0, 4 * np.cos(x * 0.035)))
        & (z <= L - 27 - np.maximum(0, 4 * np.sin(x * 0.033)))
        & (dist < 28 + wave * 0.4)
        & ~nw_cut & ~se_cut & ~sw_cut
    )
    return inside


def main():
    global w, INSIDE_MASK
    w = mapkit.World(W, L, 32, 288, 42)
    use(w)
    ground(G)

    x, z = grids()
    INSIDE_MASK = build_district_mask(x, z)
    # Approximate distance outside the district boundary for gentle rolling outskirts flush with city ground (avoids sunken bowl)
    out = np.maximum.reduce([34 - x, x - (W - 35), 34 - z, z - (L - 35), np.zeros_like(x)])
    height = (G - 1) + np.round(np.clip(out, 0, 12) * 0.15 * w.noise(20) + 1.0 * (~INSIDE_MASK) * w.noise(12)).astype(int)
    height = np.where(INSIDE_MASK, G - 1, height)
    w.land(height, ROCK, GROUND)

    # Fill urban core sidewalk base inside the organic mask
    ys = np.arange(w.low, w.low + w.h)[None, :, None]
    w.a[(ys == G - 1) & INSIDE_MASK[:, None, :]] = w.id(SIDEWALK[0][0])
    w.paint((ys == G - 1) & INSIDE_MASK[:, None, :], SIDEWALK)
    w.a[(ys >= G) & INSIDE_MASK[:, None, :]] = 0

    # Road network & central plaza
    road_network(x, z)
    central_plaza()
    raised_viaduct()

    # Subterranean garage / subway concourse beneath central plaza
    garage()

    # Landmark & district architecture
    twin_corporate_spire()
    brutalist_civic_bank()
    west_plaza_u_tower()
    south_tech_l_campus()
    north_office_block()
    brick_apartments()
    south_arcade_block()
    construction_tower()
    collapsed_atrium_block()
    skybridges()
    pocket_parks()
    se_parking_and_depot()
    service_alleys()

    # Street life, infill density, wrecks, lighting & perimeter
    infill_blocks()
    streetscape()
    wrecks()
    lights()
    perimeter_and_objectives()

    # Tactical faction scenes and locked rooms
    army(48, 48, 210, 160, ["checkpoint", "armor"])
    army(270, 310, 420, 430, ["checkpoint", "camp", "carrier"])
    army(350, 56, 440, 130, ["crash"])
    ground(G + 1)
    locked("downtown", 376, 148, 434, 216, "vault", open_sky=False)
    ground(GARAGE_Y)
    locked("downtown", 156, 180, 312, 300, "store", open_sky=False)
    ground(64)

    # Lush outskirts woods & subtle fringe vegetation outside the district
    outside_mask = ~INSIDE_MASK
    woods(outside_mask, 780, 0.35, 3)
    thickets(outside_mask, 360)
    flora(outside_mask, 16000)

    clear_garage_entries()
    w.connect()
    ivy(10)
    return finish(
        "downtown",
        settings(38, 12, 4, 18),
        ((232, 48), (G + 6, 92), (GARAGE_Y + 3, 66), (G + 36, 112)),
    )


# ---------------------------------------------------------------------------
# Helpers: trees, rooftops, awnings, balconies, curbs
# ---------------------------------------------------------------------------

def park_tree(x, y, z, autumn=False, tall=None):
    """Full urban park tree with trunk and layered autumn/green canopy."""
    if not w.inside(x, y, z):
        return
    h = int(w.r.integers(6, 10)) if tall is None else tall
    for k in range(h):
        w.set(x, y + k, z, state("dead_log", axis="y"))
    canopy = AUTUMN_CANOPY if autumn else GREEN_CANOPY
    top_y = y + h
    for dy, rad in ((-2, 2.2), (-1, 2.8), (0, 2.6), (1, 1.9), (2, 1.0)):
        cy = top_y + dy
        ir = int(math.ceil(rad))
        for a in range(-ir, ir + 1):
            for b in range(-ir, ir + 1):
                d = math.hypot(a, b)
                if d <= rad + (0.25 if chance(0.45) else -0.15):
                    w.set(x + a, cy, z + b, pick(canopy)[0], over=False)


def rooftop_details(x0, z0, x1, z1, y, helipad=False, water_tower=False, mast=False, skylights=True, parapet_mat=TOWER_CONCRETE):
    """Add believable rooftop architecture: parapets, HVAC banks, elevator bulkhead, skylights, water tower, masts."""
    w.walls(x0, y + 1, z0, x1, y + 1, z1, parapet_mat)
    # Corner coping caps
    for cx, cz in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        w.set(cx, y + 2, cz, "steel_plate")

    bw, bd = x1 - x0, z1 - z0
    if bw < 12 or bd < 12:
        return

    # Elevator / stair bulkhead
    bx0, bz0 = x0 + 3, z0 + 3
    bx1, bz1 = min(x0 + 9, x1 - 4), min(z0 + 8, z1 - 4)
    if bx1 > bx0 + 2 and bz1 > bz0 + 2:
        w.fill(bx0, y + 1, bz0, bx1, y + 4, bz1, TOWER_CONCRETE)
        w.fill(bx0, y + 5, bz0, bx1, y + 5, bz1, "steel_plate")
        w.door(bx1, y + 1, (bz0 + bz1) // 2, "east", "steel_door")

    # HVAC banks & ducting
    hx0 = x1 - min(10, bw // 3)
    hz0 = z0 + 3
    for i in range(hx0, x1 - 2, 3):
        w.fill(i, y + 1, hz0, i + 1, y + 2, hz0 + 2, "steel_plate")
        if chance(0.65):
            w.set(i, y + 3, hz0 + 1, "rusted_pipe")

    # Optional skylights
    if skylights and bw >= 22 and bd >= 20:
        sx0, sx1 = x0 + bw // 3, x0 + (2 * bw) // 3
        sz0, sz1 = z0 + bd // 2 - 2, z0 + bd // 2 + 2
        w.fill(sx0, y, sz0, sx1, y, sz1, GLASS_CLEAN)
        w.walls(sx0 - 1, y + 1, sz0 - 1, sx1 + 1, y + 1, sz1 + 1, "steel_plate")
        w.clear(sx0, y + 1, sz0, sx1, y + 1, sz1)

    # Optional rooftop water tower
    if water_tower and bw >= 18 and bd >= 18:
        tx, tz = x0 + 5, z1 - 5
        for ax in (tx - 1, tx + 1):
            for az in (tz - 1, tz + 1):
                w.fill(ax, y + 1, az, ax, y + 4, az, state("steel_beam", axis="y"))
        w.fill(tx - 2, y + 5, tz - 2, tx + 2, y + 9, tz + 2, [("weathered_planks", 0), ("rusted_plate", .15)])
        w.fill(tx - 1, y + 10, tz - 1, tx + 1, y + 10, tz + 1, "rusted_plate")
        w.set(tx, y + 11, tz, "steel_plate")

    # Optional radio mast
    if mast:
        mx, mz = x1 - 4, z1 - 4
        mh = int(w.r.integers(9, 15))
        w.fill(mx, y + 1, mz, mx, y + mh, mz, state("steel_beam", axis="y"))
        w.set(mx, y + mh + 1, mz, state("emergency_light", facing="north"))
        w.set(mx - 1, y + mh - 3, mz, "thin_pipe")
        w.set(mx + 1, y + mh - 3, mz, "thin_pipe")

    # Optional helipad 'H'
    if helipad and bw >= 20 and bd >= 20:
        hx, hz = (x0 + x1) // 2, (z0 + z1) // 2
        for a in range(-7, 8):
            for b in range(-7, 8):
                d = math.hypot(a, b)
                if 5.7 <= d <= 6.7:
                    w.set(hx + a, y, hz + b, STRIPE)
                elif d < 5.7:
                    w.set(hx + a, y, hz + b, "asphalt")
        # White 'H'
        w.fill(hx - 3, y, hz - 3, hx - 3, y, hz + 3, STRIPE)
        w.fill(hx + 3, y, hz - 3, hx + 3, y, hz + 3, STRIPE)
        w.fill(hx - 3, y, hz, hx + 3, y, hz, STRIPE)
        for dx, dz in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
            w.set(hx + dx, y + 1, hz + dz, state("work_light", facing="north"))


def add_awnings_and_balconies(x0, z0, x1, z1, floors, tall=5, sides=("south", "east"), balcony_mat="steel_plate"):
    """Add ground-floor storefront awnings and protruding upper balconies."""
    awning_slab = state(pick(["rusted_corrugated_metal", "corrugated_metal"]) + "_slab", type="top", waterlogged=False)
    for side in sides:
        if side in ("north", "south"):
            z_edge = z0 - 1 if side == "north" else z1 + 1
            for x in range(x0 + 3, x1 - 3, 5):
                w.fill(x, G + 3, z_edge, x + 3, G + 3, z_edge, awning_slab)
            for k in range(1, floors):
                by = G + k * tall
                for x in range(x0 + 5, x1 - 5, 10):
                    w.fill(x, by - 1, z_edge, x + 3, by - 1, z_edge, balcony_mat)
                    rail(x, z_edge, x + 3, z_edge, by, "south" if side == "north" else "north")
        else:
            x_edge = x0 - 1 if side == "west" else x1 + 1
            for z in range(z0 + 3, z1 - 3, 5):
                w.fill(x_edge, G + 3, z, x_edge, G + 3, z + 3, awning_slab)
            for k in range(1, floors):
                by = G + k * tall
                for z in range(z0 + 5, z1 - 5, 10):
                    w.fill(x_edge, by - 1, z, x_edge, by - 1, z + 3, balcony_mat)
                    rail(x_edge, z, x_edge, z + 3, by, "east" if side == "west" else "west")


# ---------------------------------------------------------------------------
# Road network, curved diagonal boulevard & sunken central plaza
# ---------------------------------------------------------------------------

def blvd_center_x(z):
    """Smooth S-curved diagonal boulevard X center from SW (68, 438) through (232, 236) to NE (408, 48)."""
    t = (z - 48.0) / (438.0 - 48.0)
    # Linear SW-NE spine + gentle urban S-curve
    return 408.0 + (68.0 - 408.0) * t + 26.0 * math.sin(t * math.pi * 2.0 - 0.5)


def road_network(x, z):
    """Tight, human-scale asymmetrical city street layout: 11-13 wide main avenues, 8-9 wide secondary streets."""
    # 1. Curved diagonal grand boulevard ("Varga Ave") — tightened from 24 to 13 blocks wide
    t = (z - 48.0) / (438.0 - 48.0)
    cx = 408.0 + (68.0 - 408.0) * t + 26.0 * np.sin(t * math.pi * 2.0 - 0.5)
    dx = np.abs(x - cx)
    diag_road = (dx <= 6.2) & ((INSIDE_MASK) | ((z >= 26) & (z <= L - 27)))
    ys = np.arange(w.low, w.low + w.h)[None, :, None]
    w.paint((ys == G - 1) & diag_road[:, None, :], ROAD)
    diag_curb = (dx > 6.2) & (dx <= 7.2) & INSIDE_MASK
    w.a[(ys == G - 1) & diag_curb[:, None, :]] = w.id("town_stone")
    plaza_dist = np.hypot(x - CX, z - CZ)
    stripe_mask = (dx <= 0.6) & ((z % 9) < 5) & (plaza_dist > 30) & INSIDE_MASK
    w.a[(ys == G - 1) & stripe_mask[:, None, :]] = w.id(STRIPE)

    # 2. East Boulevard — tightened from 23 to 13 blocks wide (z=229..241)
    w.fill(260, G - 1, 229, W - 1, G - 1, 241, ROAD)
    for px in range(268, W - 16, 9):
        w.fill(px, G - 1, 235, px + 4, G - 1, 235, STRIPE)
    for cz in (228, 242):
        for px in range(262, W - 26):
            if not (348 <= px <= 358):
                w.set(px, G - 1, cz, "town_stone")

    # 3. West Avenue — tightened from 21 to 13 blocks wide (z=230..242)
    w.fill(0, G - 1, 230, 204, G - 1, 242, ROAD)
    for px in range(18, 198, 9):
        w.fill(px, G - 1, 236, px + 4, G - 1, 236, STRIPE)
    for cz in (229, 243):
        for px in range(28, 204):
            if not (118 <= px <= 139):
                w.set(px, G - 1, cz, "town_stone")

    # 4. North Avenue — tightened from 25 to 13 blocks wide (x=226..238)
    w.fill(226, G - 1, 0, 238, G - 1, 210, ROAD)
    for pz in range(18, 204, 9):
        w.fill(232, G - 1, pz, 232, G - 1, pz + 4, STRIPE)
    for cx_curb in (225, 239):
        for pz in range(28, 210):
            if not (122 <= pz <= 144):
                w.set(cx_curb, G - 1, pz, "town_stone")

    # 5. South Avenue — tightened from 19 to 11 blocks wide (x=222..232)
    w.fill(222, G - 1, 262, 232, G - 1, L - 1, ROAD)
    for pz in range(270, L - 18, 9):
        w.fill(227, G - 1, pz, 227, G - 1, pz + 4, STRIPE)
    for cx_curb in (221, 233):
        for pz in range(264, L - 26):
            if not (332 <= pz <= 366):
                w.set(cx_curb, G - 1, pz, "town_stone")

    # 6. Offset Secondary Cross Streets — tightened from 12-15 to 8-9 blocks wide
    w.fill(44, G - 1, 123, 226, G - 1, 131, ROAD)
    w.fill(238, G - 1, 136, 442, G - 1, 143, ROAD)
    w.fill(44, G - 1, 357, 222, G - 1, 365, ROAD)
    w.fill(232, G - 1, 333, 424, G - 1, 341, ROAD)

    # 7. Offset North-South Secondary Arterials — tightened from 13-17 to 9 blocks wide
    w.fill(119, G - 1, 48, 127, G - 1, 230, ROAD)
    w.fill(130, G - 1, 242, 138, G - 1, 434, ROAD)
    w.fill(349, G - 1, 56, 357, G - 1, 404, ROAD)

    # Crosswalks around the tightened central plaza approaches
    for pz in (209, 210, 262, 263):
        for px in range(227, 238, 3):
            w.fill(px, G - 1, pz, px + 1, G - 1, pz, STRIPE)
    for px in (203, 204, 259, 260):
        for pz in range(230, 241, 3):
            w.fill(px, G - 1, pz, px, G - 1, pz + 1, STRIPE)


def central_plaza():
    """Compact tactical Memorial Plaza (radius 28, down from 44) with fountain, kiosks, trees, café cover & wrecked bus."""
    for a in range(-29, 30):
        for b in range(-29, 30):
            d = math.hypot(a, b)
            px, pz = CX + a, CZ + b
            if 18.0 <= d <= 28.0:
                w.set(px, G - 1, pz, pick(["town_stone", "town_stone", "cobbled_street", "cracked_concrete"]))
                w.clear(px, G, pz, px, G + 10, pz)
                if 25.5 <= d <= 27.0 and (abs(a) > 6 and abs(b) > 6):
                    w.set(px, G, pz, "stained_concrete")
            elif 16.0 <= d < 18.0:
                if abs(a) <= 5 or abs(b) <= 5 or abs(abs(a) - abs(b)) <= 3:
                    w.set(px, G - 1, pz, "town_stone")
                else:
                    w.set(px, G - 1, pz, "stained_concrete")
                    w.set(px, G, pz, "town_stone")
            elif d < 16.0:
                w.set(px, G - 1, pz, "floor_tiles" if ((a + b) % 4 == 0) else pick(["town_stone", "cobbled_street"]))
                w.clear(px, G, pz, px, G + 14, pz)

    # Radial dark stone walkways across the plaza
    for k in range(-28, 29):
        for t in (-2, -1, 0, 1, 2):
            w.set(CX + k, G - 1, CZ + t, "cobbled_street")
            w.set(CX + t, G - 1, CZ + k, "cobbled_street")

    # Central cracked circular stone fountain & broken memorial obelisk
    for a in range(-8, 9):
        for b in range(-8, 9):
            d = math.hypot(a, b)
            px, pz = CX + a, CZ + b
            if 6.2 <= d <= 7.8:
                w.set(px, G, pz, pick(["town_stone", "town_stone", "cracked_concrete", "mossy_concrete"]))
                w.set(px, G - 1, pz, "stained_concrete")
            elif d < 6.2:
                w.set(px, G - 1, pz, "mossy_concrete")
                w.set(px, G, pz, "water[level=0]")
    w.fill(CX - 2, G, CZ - 2, CX + 2, G + 2, CZ + 2, CIVIC_STONE)
    w.fill(CX - 1, G + 3, CZ - 1, CX + 1, G + 9, CZ + 1, CIVIC_STONE)
    w.set(CX, G + 10, CZ, "cut_stone")
    w.set(CX, G + 11, CZ, "cracked_concrete")
    w.set(CX + 3, G, CZ + 1, "cut_stone")
    w.set(CX + 4, G, CZ + 2, state("concrete_rubble", facing="east"))

    # Trees tighter around the fountain quadrants so the plaza feels sheltered & framed
    for a, b, aut in ((-14, -14, True), (14, -14, False), (-14, 14, False), (14, 14, True),
                      (-21, -9, False), (21, -9, True), (-21, 9, True), (21, 9, False),
                      (-9, -21, False), (9, -21, True), (-9, 21, True), (9, 21, False)):
        w.fill(CX + a - 1, G, CZ + b - 1, CX + a + 1, G, CZ + b + 1, "stained_concrete")
        w.set(CX + a, G, CZ + b, "dead_turf")
        park_tree(CX + a, G + 1, CZ + b, autumn=aut, tall=int(w.r.integers(6, 9)))

    # 4 corner walk-in urban kiosks / newsstands framing the plaza
    for kx, kz, mat in ((CX - 24, CZ - 24, "factory_brick"), (CX + 18, CZ - 24, "whitewashed_brick"),
                        (CX - 24, CZ + 18, "ochre_plaster"), (CX + 18, CZ + 18, "rose_plaster")):
        w.fill(kx, G - 1, kz, kx + 6, G - 1, kz + 6, TILE)
        w.walls(kx, G, kz, kx + 6, G + 3, kz + 6, [(mat, 0), ("cracked_concrete", .10)])
        w.fill(kx - 1, G + 4, kz - 1, kx + 7, G + 4, kz + 7, "rusted_corrugated_metal")
        opening(kx + 2, kz + 6 if kz < CZ else kz, kx + 4, kz + 6 if kz < CZ else kz, 3, G)
        opening(kx + 6 if kx < CX else kx, kz + 2, kx + 6 if kx < CX else kx, kz + 4, 3, G)
        scatter(kx + 1, kz + 1, kx + 5, kz + 5, G, ["shelf", "wooden_crate", "cardboard_boxes", "cash_register"], 3)

    # Benches & café seating
    for a, b, face in ((-11, -11, "south"), (11, -11, "south"), (-11, 11, "north"), (11, 11, "north")):
        prop(CX + a, G, CZ + b, "park_bench", face)
        prop(CX + a + 2, G, CZ + b, "trash_bin", face)
        prop(CX + a - 3, G, CZ + b + 1, "dining_table", face)
        prop(CX + a - 4, G, CZ + b + 1, "wooden_chair", "east")
        prop(CX + a - 2, G, CZ + b + 1, "wooden_chair", "west")

    # Wrecked / overturned city bus on the SW flank of the plaza
    bx, bz = CX - 13, CZ + 6
    w.fill(bx, G, bz, bx + 11, G, bz + 3, "hull_plate")
    w.fill(bx, G + 1, bz, bx + 11, G + 2, bz + 3, [("blue_corrugated_metal", 0), ("rusted_corrugated_metal", .25)])
    w.clear(bx + 1, G + 1, bz + 1, bx + 10, G + 2, bz + 2)
    w.fill(bx + 1, G + 3, bz, bx + 10, G + 3, bz + 3, "steel_plate")
    for px in range(bx + 2, bx + 10, 2):
        w.set(px, G + 2, bz, "broken_industrial_window")
        w.set(px, G + 2, bz + 3, "broken_industrial_window")
    w.clear(bx + 5, G + 1, bz, bx + 7, G + 2, bz + 3)

    # Jersey barriers, sandbag nests & wrecked vehicles creating tight cover lanes
    for px, pz, face in ((CX - 13, CZ - 5, "east"), (CX + 13, CZ - 5, "west"), (CX + 10, CZ + 12, "north")):
        w.vehicle(pick(["burnt_car", "abandoned_car", "van_wreck"]), px, G, pz, face)
    for px, pz, face in ((CX - 5, CZ - 19, "north"), (CX + 3, CZ - 19, "north"),
                         (CX - 5, CZ + 19, "south"), (CX + 3, CZ + 19, "south"),
                         (CX - 19, CZ - 4, "west"), (CX + 19, CZ + 3, "east")):
        w.fill(px, G, pz, px + 2, G, pz, state("concrete_barrier", facing=face))

    ROOMS.append(("memorial plaza", CX, G, CZ + 12))


def raised_viaduct():
    """Elevated concrete highway viaduct running along the western/NW fringe edge with piers, barriers & ramp."""
    x0, x1 = 28, 39
    z0, z1 = 104, 386
    # Elevated deck slab
    w.fill(x0, VIADUCT_Y - 1, z0, x1, VIADUCT_Y - 1, z1, ROAD)
    w.fill(x0, VIADUCT_Y - 2, z0, x1, VIADUCT_Y - 2, z1, TOWER_CONCRETE)
    # Center dashed stripe
    for pz in range(z0 + 8, z1 - 8, 9):
        w.fill(33, VIADUCT_Y - 1, pz, 34, VIADUCT_Y - 1, pz + 4, STRIPE)
    # Concrete parapets / jersey barriers
    w.fill(x0, VIADUCT_Y, z0, x0, VIADUCT_Y + 1, z1, TOWER_CONCRETE)
    w.fill(x1, VIADUCT_Y, z0, x1, VIADUCT_Y + 1, z1, TOWER_CONCRETE)
    # Support piers down to ground
    for pz in range(z0 + 12, z1 - 10, 22):
        w.fill(x0 + 1, G, pz, x0 + 2, VIADUCT_Y - 3, pz + 2, TOWER_CONCRETE)
        w.fill(x1 - 2, G, pz, x1 - 1, VIADUCT_Y - 3, pz + 2, TOWER_CONCRETE)
    # Highway streetlights on east parapet
    for pz in range(z0 + 16, z1 - 12, 26):
        w.fill(x1, VIADUCT_Y + 2, pz, x1, VIADUCT_Y + 5, pz, state("lamp_post", facing="north"))
        w.set(x1, VIADUCT_Y + 6, pz, state("street_lamp" if chance(0.55) else "broken_street_lamp", facing="west"))
    # Access ramp down to street level at north & south ends
    for end_z, way in ((z0 - 1, "north"), (z1 + 1, "south")):
        w.flight(31, VIADUCT_Y - 8, end_z + (-7 if way == "north" else 7),
                 "south" if way == "north" else "north", 8, 5, "stained_concrete_stairs", "stained_concrete")
    # Wrecked vehicles & tactical cover on the viaduct
    for pz, face in ((132, "south"), (198, "north"), (272, "south"), (334, "north")):
        w.vehicle(pick(["truck_wreck", "burnt_car", "van_wreck", "abandoned_car"]), 31, VIADUCT_Y, pz, face)


# ---------------------------------------------------------------------------
# Subterranean parking garage & subway concourse
# ---------------------------------------------------------------------------

def garage():
    """Large multi-entry subterranean garage & subway concourse underneath the central plaza."""
    x0, z0, x1, z1 = 152, 176, 316, 304
    w.fill(x0 - 1, GARAGE_Y - 1, z0 - 1, x1 + 1, GARAGE_Y + 6, z1 + 1, CONCRETE)
    w.clear(x0, GARAGE_Y, z0, x1, GARAGE_Y + 4, z1)
    w.fill(x0, GARAGE_Y - 1, z0, x1, GARAGE_Y - 1, z1, ROAD)
    w.fill(x0 - 1, GARAGE_Y + 5, z0 - 1, x1 + 1, G - 2, z1 + 1, CONCRETE)

    # Driving lane stripes & bay lines
    for px in range(x0 + 8, x1 - 7):
        if px % 8 < 4:
            w.set(px, GARAGE_Y - 1, CZ, STRIPE)
    for pz in (198, 218, 256, 278):
        for px in range(x0 + 10, x1 - 10, 6):
            w.fill(px, GARAGE_Y - 1, pz, px, GARAGE_Y - 1, pz + 6, STRIPE)

    # Columns
    for px in range(x0 + 12, x1 - 8, 14):
        for pz in range(z0 + 12, z1 - 8, 14):
            if abs(pz - CZ) <= 6:
                continue
            w.fill(px, GARAGE_Y, pz, px + 1, GARAGE_Y + 4, pz + 1, TOWER_CONCRETE)

    lamps(x0 + 6, z0 + 6, x1 - 6, z1 - 6, GARAGE_Y + 4, 11, 0.48, "east")

    # 4 street-level descents into the garage — ALL on sidewalks inside covered headhouses (NEVER in the road!)
    def metro_canopy(cx0, cz0, cx1, cz1, face):
        """Low concrete & glass subway entrance canopy over a sidewalk stair opening."""
        w.fill(cx0, G + 4, cz0, cx1, G + 4, cz1, TOWER_CONCRETE)
        w.fill(cx0 + 1, G + 4, cz0 + 1, cx1 - 1, G + 4, cz1 - 1, GLASS_CLEAN)
        for sx in (cx0, cx1):
            for sz in (cz0, cz1):
                w.fill(sx, G, sz, sx, G + 3, sz, state("steel_beam", axis="y"))
        if face in ("north", "south"):
            z_closed = cz1 if face == "north" else cz0
            w.fill(cx0, G, z_closed, cx1, G + 3, z_closed, GLASS_CLEAN)
        else:
            x_closed = cx1 if face == "west" else cx0
            w.fill(x_closed, G, cz0, x_closed, G + 3, cz1, GLASS_CLEAN)
        w.set((cx0 + cx1) // 2, G + 3, (cz0 + cz1) // 2, state("work_light", facing="north"))

    # North metro ramp — moved OFF North Ave (x=226..238) onto the WEST sidewalk (x=218..221)!
    p0, p1 = descent(221, 160, "south", G, GARAGE_Y, 4)
    passage(p0 - 3, p1, p0, z0 + 2, GARAGE_Y, 4, lit=0.45)
    w.clear(p0 - 3, GARAGE_Y + 1, p1 - 1, p0, GARAGE_Y + 4, p1 - 1)
    w.clear(p0 - 3, GARAGE_Y, p1, p0, GARAGE_Y + 4, z0 + 3)
    w.clear(p0 - 3, G, 159, p0, G + 3, 162)
    rail(p0 - 4, 159, p0 - 4, 170, G, "east")
    rail(p0 + 1, 159, p0 + 1, 170, G, "west")
    metro_canopy(p0 - 4, 159, p0 + 1, 170, "north")

    # South metro ramp — moved OFF South Ave (x=222..232) onto the EAST sidewalk (x=236..239)!
    s0, s1 = descent(236, 320, "north", G, GARAGE_Y, 4)
    passage(s0, z1 - 2, s0 + 3, s1, GARAGE_Y, 4, lit=0.45)
    w.clear(s0, GARAGE_Y + 1, s1 + 1, s0 + 3, GARAGE_Y + 4, s1 + 1)
    w.clear(s0, GARAGE_Y, z1 - 3, s0 + 3, GARAGE_Y + 4, s1)
    w.clear(s0, G, 318, s0 + 3, G + 3, 321)
    rail(s0 - 1, 310, s0 - 1, 321, G, "east")
    rail(s0 + 4, 310, s0 + 4, 321, G, "west")
    metro_canopy(s0 - 1, 310, s0 + 4, 321, "south")

    # West stairs (sidewalk north of West Ave)
    w0, w1 = descent(138, 224, "east", G, GARAGE_Y, 3)
    passage(w0, 224, x0 + 2, 226, GARAGE_Y, 4, lit=0.40)
    w.clear(w0 - 1, GARAGE_Y + 1, 224, w0 - 1, GARAGE_Y + 4, 226)
    w.clear(w0, GARAGE_Y, 224, x0 + 3, GARAGE_Y + 4, 226)
    w.clear(136, G, 224, 139, G + 3, 226)
    rail(137, 223, 148, 223, G, "south")
    rail(137, 227, 148, 227, G, "north")
    metro_canopy(137, 223, 148, 227, "west")

    # East stairs (sidewalk south of East Blvd)
    e0, e1 = descent(332, 250, "west", G, GARAGE_Y, 3)
    passage(x1 - 2, 248, e0, 250, GARAGE_Y, 4, lit=0.40)
    w.clear(e0 + 1, GARAGE_Y + 1, 248, e0 + 1, GARAGE_Y + 4, 250)
    w.clear(x1 - 3, GARAGE_Y, 248, e0, GARAGE_Y + 4, 250)
    w.clear(331, G, 248, 334, G + 3, 250)
    rail(322, 247, 333, 247, G, "south")
    rail(322, 251, 333, 251, G, "north")
    metro_canopy(322, 247, 333, 251, "east")

    # Parked wrecks & cover inside garage
    for px, pz, face in ((170, 188, "east"), (198, 204, "west"), (260, 192, "east"), (292, 188, "west"),
                         (174, 266, "east"), (258, 270, "west"), (296, 282, "north"), (214, 284, "south")):
        w.vehicle(pick(["burnt_car", "abandoned_car", "van_wreck"]), px, GARAGE_Y, pz, face)
    for px in (184, 212, 252, 280):
        w.fill(px, GARAGE_Y, CZ - 8, px + 2, GARAGE_Y, CZ - 8, state("concrete_barrier", facing="north"))
        w.fill(px, GARAGE_Y, CZ + 8, px + 2, GARAGE_Y, CZ + 8, state("concrete_barrier", facing="south"))
    scatter(x0 + 8, z0 + 8, x1 - 8, z1 - 8, GARAGE_Y,
            ["wooden_crate", "concrete_rubble", "metal_scrap", "old_tire", "cardboard_boxes", "trash_bags"], 64)
    ROOMS.append(("underground garage", 232, GARAGE_Y, 236))


# ---------------------------------------------------------------------------
# Landmark & district buildings
# ---------------------------------------------------------------------------

def twin_corporate_spire():
    """Center-east landmark: asymmetric stepped curtain-wall glass skyscrapers, podium lobby,
    rooftop helipad on lower north wing, high skybridge, and twin pulsing beacon masts to y=158."""
    x0, z0, x1, z1 = 276, 152, 340, 220
    # Podium base lobby (G..G+12)
    w.fill(x0, G - 1, z0, x1, G - 1, z1, TILE)
    w.clear(x0, G, z0, x1, G + 12, z1)
    w.walls(x0, G, z0, x1, G + 12, z1, TOWER_CONCRETE)
    # Grand glazing bands
    for lo, hi in ((1, 4), (7, 10)):
        for px in range(x0 + 3, x1 - 2, 5):
            w.fill(px, G + lo, z0, px + 2, G + hi, z0, GLASS_CLEAN)
            w.fill(px, G + lo, z1, px + 2, G + hi, z1, GLASS_CLEAN)
        for pz in range(z0 + 3, z1 - 2, 5):
            w.fill(x0, G + lo, pz, x0, G + hi, pz + 2, GLASS_CLEAN)
            w.fill(x1, G + lo, pz, x1, G + hi, pz + 2, GLASS_CLEAN)
    # Lobby entrances & angled glass canopy facing west/plaza
    opening(x0, 180, x0, 192, 5, G)
    opening(302, z1, 314, z1, 5, G)
    opening(x1, 182, x1, 190, 5, G)
    w.fill(x0 - 5, G + 5, 178, x0 - 1, G + 5, 194, "steel_plate")
    w.fill(x0 - 5, G + 5, 180, x0 - 2, G + 5, 192, GLASS_CLEAN)
    for pz in (179, 193):
        w.fill(x0 - 5, G, pz, x0 - 5, G + 4, pz, state("steel_beam", axis="y"))

    # 2nd-floor atrium gallery
    w.fill(x0 + 1, G + 6, z0 + 1, x1 - 1, G + 6, z1 - 1, TILE)
    w.clear(x0 + 13, G + 6, z0 + 13, x1 - 13, G + 6, z1 - 13)
    rail(x0 + 13, z0 + 13, x1 - 13, z0 + 13, G + 7, "south")
    rail(x0 + 13, z1 - 13, x1 - 13, z1 - 13, G + 7, "north")
    rail(x0 + 13, z0 + 13, x0 + 13, z1 - 13, G + 7, "east")
    rail(x1 - 13, z0 + 13, x1 - 13, z1 - 13, G + 7, "west")
    w.flight(x0 + 4, G, z0 + 10, "south", 7, 3, "stained_concrete_stairs", "stained_concrete")
    w.clear(x0 + 4, G + 7, z0 + 13, x0 + 6, G + 9, z0 + 18)

    # Podium roof terrace at G+13
    w.fill(x0, G + 13, z0, x1, G + 13, z1, ROOF_DARK)
    w.walls(x0, G + 14, z0, x1, G + 14, z1, TOWER_CONCRETE)
    against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, OFFICE, 30)
    against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G + 7, OFFICE, 24)
    lamps(x0 + 4, z0 + 4, x1 - 4, z1 - 4, G + 5, 8, 0.65, "east")
    lamps(x0 + 4, z0 + 4, x1 - 4, z1 - 4, G + 12, 8, 0.55, "north")

    def tower_shaft(tx0, tz0, tx1, tz1, top_h, spire_h, helipad=False, dark=False):
        """Sleek modern full-glass curtain-wall skyscraper with crisp vertical steel mullions and floor spandrels."""
        y_base = G + 14
        top_y = G + top_h
        frame_mat = "steel_plate" if dark else "whitewashed_brick"
        # Full modern glass curtain wall shell!
        w.walls(tx0, y_base, tz0, tx1, top_y, tz1, GLASS_CLEAN)
        # Clear hollow upper core
        w.clear(tx0 + 1, y_base, tz0 + 1, tx1 - 1, top_y - 1, tz1 - 1)
        # Crisp thin corner columns
        for cx_c in (tx0, tx1):
            for cz_c in (tz0, tz1):
                w.fill(cx_c, y_base, cz_c, cx_c, top_y, cz_c, frame_mat)
        # Sleek vertical mullions every 4 blocks
        for px in range(tx0 + 4, tx1 - 1, 4):
            w.fill(px, y_base, tz0, px, top_y, tz0, frame_mat)
            w.fill(px, y_base, tz1, px, top_y, tz1, frame_mat)
        for pz in range(tz0 + 4, tz1 - 1, 4):
            w.fill(tx0, y_base, pz, tx0, top_y, pz, frame_mat)
            w.fill(tx1, y_base, pz, tx1, top_y, pz, frame_mat)
        # Thin horizontal floor spandrels every 5 blocks + recessed sky-lobby slab every 35 blocks
        for y in range(y_base + 5, top_y, 5):
            spandrel = "steel_plate" if ((y - y_base) % 35 == 0) else frame_mat
            w.walls(tx0, y, tz0, tx1, y, tz1, spandrel)
            if (y - y_base) % 35 == 0:
                w.fill(tx0 + 1, y, tz0 + 1, tx1 - 1, y, tz1 - 1, "stained_concrete")
        # Roof cap
        w.fill(tx0, top_y, tz0, tx1, top_y, tz1, "steel_plate")
        if helipad:
            rooftop_details(tx0, tz0, tx1, tz1, top_y, helipad=True, skylights=False, parapet_mat="steel_plate")
            mx, mz = tx0 + 3, tz0 + 3
            w.fill(mx, top_y + 1, mz, mx, G + spire_h, mz, state("steel_beam", axis="y"))
            w.set(mx, G + spire_h + 1, mz, state("emergency_light", facing="north"))
        else:
            # Stepped modern glass crown setbacks
            s1_y = top_y + 1
            w.walls(tx0 + 2, s1_y, tz0 + 2, tx1 - 2, s1_y + 16, tz1 - 2, GLASS_CLEAN)
            for cx_c in (tx0 + 2, tx1 - 2):
                for cz_c in (tz0 + 2, tz1 - 2):
                    w.fill(cx_c, s1_y, cz_c, cx_c, s1_y + 16, cz_c, frame_mat)
            for y in (s1_y + 5, s1_y + 10, s1_y + 16):
                w.walls(tx0 + 2, y, tz0 + 2, tx1 - 2, y, tz1 - 2, frame_mat)
            w.walls(tx0, s1_y, tz0, tx1, s1_y, tz1, "steel_plate")
            cap_y = s1_y + 17
            w.fill(tx0 + 2, cap_y - 1, tz0 + 2, tx1 - 2, cap_y - 1, tz1 - 2, "steel_plate")
            w.walls(tx0 + 5, cap_y, tz0 + 5, tx1 - 5, cap_y + 10, tz1 - 5, GLASS_CLEAN)
            w.fill(tx0 + 5, cap_y + 10, tz0 + 5, tx1 - 5, cap_y + 10, tz1 - 5, "steel_plate")
            mx, mz = (tx0 + tx1) // 2, (tz0 + tz1) // 2
            w.fill(mx, cap_y + 11, mz, mx, G + spire_h, mz, state("steel_beam", axis="y"))
            w.set(mx, G + spire_h + 1, mz, state("emergency_light", facing="north"))
            w.set(mx + 2, cap_y + 11, mz, state("steel_beam", axis="y"))
            w.set(mx + 2, cap_y + 12, mz, state("work_light", facing="north"))

    # North Wing: sleek supertall modern glass tower to y=200 + helipad & spire to y=226
    tower_shaft(280, 156, 308, 184, 136, 162, helipad=True, dark=False)
    # South Flagship Wing: taller stepped modern glass tower to y=232 + crown & spires to y=264
    tower_shaft(308, 186, 336, 214, 168, 200, helipad=False, dark=True)

    # TWO sleek glass skybridges between the twin glass towers!
    for by_off in (56, 108):
        w.fill(304, G + by_off, 182, 314, G + by_off, 190, "steel_plate")
        w.fill(304, G + by_off + 4, 182, 314, G + by_off + 4, 190, "steel_plate")
        for px in (304, 314):
            w.fill(px, G + by_off + 1, 182, px, G + by_off + 3, 190, GLASS_CLEAN)

    ROOMS.extend([("twin spire lobby", 308, G, 186), ("twin spire gallery", 284, G + 7, 186)])


def brutalist_civic_bank():
    """Brutalist Civic Bank & Exchange with grand stone steps, colonnade portico, glass atrium & rear vault."""
    x0, z0, x1, z1 = 366, 146, 436, 218
    # Raised podium floor at G+1 with wide stone steps on west/front
    w.fill(x0, G - 1, z0, x1, G, z1, CIVIC_STONE)
    w.clear(x0, G + 1, z0, x1, G + 15, z1)
    # Main building body behind the portico (x0+10..x1)
    w.walls(x0 + 10, G + 1, z0, x1, G + 15, z1, CIVIC_STONE)
    w.fill(x0, G + 15, z0, x1, G + 16, z1, CIVIC_STONE)
    # Monumental portico colonnade facing West onto East Arterial
    for pz in range(z0 + 2, z1 - 1, 8):
        w.fill(x0 + 1, G + 1, pz, x0 + 3, G + 14, pz + 2, CIVIC_STONE)
    # Grand stone steps spanning the front
    w.flight(x0 - 1, G, z0 + 14, "east", 1, z1 - z0 - 28, "town_stone_stairs", "town_stone")
    # Recessed tall glass atrium behind colonnade
    for pz in range(z0 + 8, z1 - 7, 8):
        w.fill(x0 + 10, G + 3, pz, x0 + 10, G + 12, pz + 4, GLASS_CLEAN)
    opening(x0 + 10, 176, x0 + 10, 188, 6, G + 1)
    opening(396, z1, 406, z1, 5, G + 1)
    # Skylight roof & HVAC details
    rooftop_details(x0, z0, x1, z1, G + 16, skylights=True, mast=True, parapet_mat=CIVIC_STONE)
    # Interior desks & columns
    for px in (x0 + 24, x0 + 42):
        for pz in (z0 + 18, z1 - 18):
            w.fill(px, G + 1, pz, px + 2, G + 14, pz + 2, CIVIC_STONE)
    against(x0 + 12, z0 + 2, x1 - 2, z1 - 2, G + 1, OFFICE, 14)
    lamps(x0 + 14, z0 + 6, x1 - 6, z1 - 6, G + 14, 10, 0.65, "north")
    ROOMS.append(("civic bank", 400, G + 1, 182))


def west_plaza_u_tower():
    """U-shaped walkable glass/concrete mid-rise enclosing a green courtyard opening toward the central plaza."""
    # North wing
    quarters(136, 152, 196, 176, 3, "stained_concrete", OFFICE, ("south", "east", "west"))
    # West spine
    quarters(136, 176, 160, 218, 3, "stained_concrete", OFFICE, ("east", "west"))
    # South wing
    quarters(136, 200, 196, 218, 2, "stained_concrete", OFFICE, ("north", "east"))
    # Upper stepped glass crown on north wing
    w.fill(142, G + 18, 154, 190, G + 27, 172, TOWER_DARK)
    for y in range(G + 20, G + 26, 3):
        for px in range(144, 189, 3):
            w.set(px, y, 154, "industrial_window")
            w.set(px, y, 172, "industrial_window")
    rooftop_details(142, 154, 190, 172, G + 27, water_tower=True, mast=True)
    # Green enclosed courtyard inside the U
    w.fill(162, G - 1, 177, 195, G - 1, 199, "dead_turf")
    w.fill(168, G - 1, 183, 195, G - 1, 193, PLAZA_STONE)
    park_tree(174, G, 180, autumn=True, tall=6)
    park_tree(186, G, 196, autumn=False, tall=7)
    prop(178, G, 188, "park_bench", "south")
    ROOMS.append(("west plaza u-tower", 164, G, 164))


def south_tech_l_campus():
    """L-shaped glass tech mid-rise south-east of the plaza with landscaped courtyard & rooftop terrace."""
    # North-south wing
    quarters(276, 260, 304, 322, 3, "asphalt", OFFICE, ("east", "west", "south"))
    # East-west wing
    quarters(304, 296, 340, 322, 2, "stained_concrete", OFFICE, ("north", "south", "east"))
    rooftop_details(276, 260, 304, 322, G + 18, skylights=True, mast=True, parapet_mat=TOWER_DARK)
    # Landscaped courtyard
    w.fill(305, G - 1, 262, 338, G - 1, 295, "dead_turf")
    w.fill(312, G - 1, 270, 332, G - 1, 288, PLAZA_STONE)
    park_tree(312, G, 268, autumn=False, tall=7)
    park_tree(332, G, 272, autumn=True, tall=6)
    prop(320, G, 280, "park_bench", "north")
    ROOMS.append(("south tech campus", 290, G, 290))


def north_office_block():
    """Walkable mid-rise north of West Plaza U-Tower, connected via elevated Skybridge A."""
    quarters(142, 62, 212, 112, 3, "whitewashed_brick", OFFICE, ("south", "east", "west"))
    rooftop_details(142, 62, 212, 112, G + 18, water_tower=True, skylights=True, mast=True, parapet_mat=BRICK_WHITE)
    add_awnings_and_balconies(142, 62, 212, 112, 3, sides=("south", "east"))
    ROOMS.append(("north office block", 176, G, 88))


def brick_apartments():
    """Warm pre-war brick, rose plaster, and ochre plaster residential blocks with balconies, awnings & pitched roofs."""
    # NW Brick Quarter
    quarters(52, 140, 108, 212, 3, "factory_brick", HOME, ("east", "south", "north"))
    add_awnings_and_balconies(52, 140, 108, 212, 3, sides=("east", "south"))
    rooftop_details(52, 140, 108, 212, G + 18, water_tower=True, parapet_mat=BRICK_WARM)
    ROOMS.append(("nw brick quarter", 80, G, 176))

    # SW Warm Plaster & Brick staggered row
    quarters(52, 272, 114, 306, 2, "rose_plaster", HOME, ("east", "north"))
    add_awnings_and_balconies(52, 272, 114, 306, 2, sides=("east", "north"))
    quarters(54, 314, 118, 348, 3, "ochre_plaster", HOME, ("east", "south"))
    add_awnings_and_balconies(54, 314, 118, 348, 3, sides=("east", "south"))
    rooftop_details(54, 314, 118, 348, G + 18, mast=True, parapet_mat=PLASTER_OCHRE)
    ROOMS.append(("sw apartments", 84, G, 330))

    # East Terrace Flats (L-shaped)
    quarters(368, 254, 434, 286, 3, "ochre_plaster", HOME, ("west", "north", "south"))
    quarters(402, 286, 434, 322, 2, "factory_brick", HOME, ("west", "south"))
    opening(368, 268, 368, 274, 3, G)
    opening(396, 254, 404, 254, 3, G)
    add_awnings_and_balconies(368, 254, 434, 286, 3, sides=("west", "south"))
    rooftop_details(368, 254, 434, 286, G + 18, water_tower=True, parapet_mat=PLASTER_OCHRE)
    # Small brick courtyard
    w.fill(368, G - 1, 287, 401, G - 1, 320, PLAZA_STONE)
    park_tree(382, G, 304, autumn=True, tall=6)
    ROOMS.append(("east terrace flats", 372, G, 271))

    # North-East commercial brick building
    hall(254, 58, 332, 116, 10, BRICK_WARM, [("south", 288, 294, True), ("east", 84, 90, True)], OFFICE, JUNK, 48, windows=((3, 4),))
    rooftop_details(254, 58, 332, 116, G + 10, skylights=True, mast=True, parapet_mat=BRICK_WARM)
    ROOMS.append(("ne brick exchange", 292, G, 88))


def south_arcade_block():
    """South-Central corner block with covered ground-floor arcade / colonnade walkway."""
    x0, z0, x1, z1 = 152, 376, 212, 428
    # Main building pushed in 5 blocks on north side to form covered arcade
    quarters(x0, z0 + 5, x1, z1, 3, "painted_brick", HOME, ("north", "east", "west"))
    # Arcade roof slab & stone columns
    w.fill(x0, G + 4, z0, x1, G + 4, z0 + 5, TOWER_CONCRETE)
    w.fill(x0, G - 1, z0, x1, G - 1, z0 + 5, PLAZA_STONE)
    for px in range(x0 + 2, x1 - 1, 8):
        w.fill(px, G, z0, px + 1, G + 3, z0 + 1, "town_stone")
    rooftop_details(x0, z0 + 5, x1, z1, G + 18, water_tower=True, parapet_mat=PLASTER_OFFICE)
    ROOMS.append(("south arcade", 182, G, 400))


def construction_tower():
    """Half-built concrete high-rise tower with exposed floor plates, safety railings, staging yard & towering crane."""
    x0, z0, x1, z1 = 248, 352, 298, 408
    # Staging yard perimeter fence
    w.walls(x0 - 8, G, z0 - 6, x1 + 14, G + 2, z1 + 10, "chain_link_fence")
    opening(x0 - 8, z0 + 10, x0 - 8, z0 + 18, 3, G)
    opening(x0 + 16, z0 - 6, x0 + 24, z0 - 6, 3, G)
    w.fill(x0 - 7, G - 1, z0 - 5, x1 + 13, G - 1, z1 + 9, "packed_dirt")

    # Open concrete floor plates & corner piers (5 floors, top incomplete!)
    floors = 5
    step = 5
    for f in range(floors):
        fy = G + f * step
        # Top floor partially poured
        ex1 = x1 - (14 if f == floors - 1 else 0)
        w.fill(x0, fy, z0, ex1, fy, z1, TOWER_SLAB)
        # Concrete columns
        for px in range(x0, x1 + 1, 10):
            for pz in range(z0, z1 + 1, 10):
                if f == floors - 1 and px > ex1:
                    continue
                w.fill(px, fy + 1, pz, px + 1, fy + step - 1, pz + 1, TOWER_CONCRETE)
        # Safety railings on open perimeter
        if f >= 1:
            rail(x0, z0, ex1, z0, fy + 1, "south")
            rail(x0, z1, ex1, z1, fy + 1, "north")
            rail(x0, z0, x0, z1, fy + 1, "east")
    # Central elevator core rising above the top floor
    cx0, cz0 = x0 + 18, z0 + 20
    w.walls(cx0, G, cz0, cx0 + 10, G + floors * step + 8, cz0 + 10, TOWER_CONCRETE)
    opening(cx0, cz0 + 3, cx0, cz0 + 7, 4, G)
    # Interior stair climb from ground up to 3rd floor
    for f in range(3):
        fy = G + f * step
        w.flight(x0 + 6, fy, z0 + 8 + f * 6, "east", step, 3, "stained_concrete_stairs", "stained_concrete")

    # Iconic Tower Crane rising to G+58 with long jib boom over the street!
    tx, tz = x1 + 6, z0 + 6
    crane_top = G + 58
    for y in range(G, crane_top):
        for dx, dz in ((0, 0), (2, 0), (0, 2), (2, 2)):
            w.set(tx + dx, y, tz + dz, state("steel_beam", axis="y"))
        if y % 3 == 0:
            w.fill(tx, y, tz, tx + 2, y, tz + 2, "rusted_plate")
    # Operator cab
    w.fill(tx - 1, crane_top - 4, tz - 1, tx + 3, crane_top - 1, tz + 3, state("yellow_drum", facing="north"))
    w.fill(tx - 1, crane_top - 3, tz, tx + 3, crane_top - 2, tz + 2, GLASS_CLEAN)
    # Long horizontal jib boom pointing West across the construction site & South Ave
    jib_y = crane_top
    w.fill(tx - 46, jib_y, tz, tx + 18, jib_y, tz + 2, "rusted_corrugated_metal")
    w.fill(tx - 46, jib_y + 2, tz + 1, tx + 18, jib_y + 2, tz + 1, state("steel_beam", axis="x"))
    # Counterweight block
    w.fill(tx + 12, jib_y - 2, tz - 1, tx + 18, jib_y, tz + 3, "stained_concrete")
    # Hanging cable & hook
    w.fill(tx - 32, G + 18, tz + 1, tx - 32, jib_y - 1, tz + 1, "thin_pipe")
    w.fill(tx - 33, G + 17, tz, tx - 31, G + 17, tz + 2, "steel_plate")
    # Beacon on crane mast tip
    w.fill(tx + 1, crane_top + 1, tz + 1, tx + 1, crane_top + 5, tz + 1, state("steel_beam", axis="y"))
    w.set(tx + 1, crane_top + 6, tz + 1, state("emergency_light", facing="north"))

    # Staging yard materials & containers
    container(x0 - 4, z1 - 12, G, "z")
    container(x1 + 2, z1 - 8, G, "z")
    scatter(x0 - 5, z0 - 3, x1 + 10, z1 + 6, G,
            ["brick_pallet", "plank_stack", "cinder_blocks", "cable_reel", "pallet_stack", "paint_buckets", "traffic_cone"], 38)
    ROOMS.append(("construction tower", x0 + 12, G, z0 + 12))


def collapsed_atrium_block():
    """Shattered, partially collapsed atrium block with breached façade, rubble ramp to 2nd floor & exposed columns."""
    x0, z0, x1, z1 = 148, 272, 206, 330
    # Base intact rear & side walls
    w.fill(x0, G - 1, z0, x1, G - 1, z1, TILE)
    w.clear(x0, G, z0, x1, G + 16, z1)
    w.walls(x0, G, z0, x1, G + 16, z1, TOWER_CONCRETE)
    # 2nd floor slab (partially collapsed on NE corner facing plaza!)
    w.fill(x0 + 1, G + 6, z0 + 1, x1 - 1, G + 6, z1 - 1, TOWER_SLAB)
    w.clear(x0 + 26, G + 5, z0, x1 + 1, G + 16, z0 + 28)
    # Dramatic diagonal breach cutting open the NE corner
    for a in range(x0 + 24, x1 + 1):
        for b in range(z0, z0 + 30):
            if (a - x0 - 24) + (z0 + 30 - b) > 16:
                w.clear(a, G, b, a, G + 16, b)
    # Exposed interior structural columns
    for px in (x0 + 14, x0 + 28, x0 + 42):
        for pz in (z0 + 14, z0 + 28, z0 + 42):
            w.fill(px, G, pz, px + 1, G + 15, pz + 1, TOWER_CONCRETE)
    # Angled concrete rubble ramp leading up from ground plaza breach to intact 2nd floor
    w.flight(x1 - 12, G, z0 + 18, "west", 7, 5, "stained_concrete_stairs", state("concrete_rubble", facing="east"))
    # Jagged partial roof
    w.fill(x0, G + 16, z0 + 24, x1 - 12, G + 16, z1, ROOF_DARK)
    w.walls(x0, G + 17, z0 + 24, x1 - 12, G + 17, z1, TOWER_CONCRETE)
    # Blown-out glass & rubble piles everywhere
    scatter(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, ["concrete_rubble", "brick_rubble", "metal_scrap", "cinder_blocks", "office_desk"], 46)
    scatter(x0 + 2, z0 + 30, x1 - 14, z1 - 2, G + 7, ["concrete_rubble", "metal_scrap", "office_chair"], 22)
    opening(x0 + 12, z1, x0 + 20, z1, 5, G)
    opening(x0, z0 + 26, x0, z0 + 34, 5, G)
    ROOMS.append(("collapsed atrium", x0 + 16, G, z1 - 16))


def skybridges():
    """Two uneven walkable elevated glass skybridges at different heights, lengths & orientations."""
    # Skybridge A: N-S at y=G+5 connecting North Office Block (z=112) to West Plaza U-Tower (z=152)
    x0, x1, z0, z1 = 172, 178, 112, 152
    ya = G + 5
    w.fill(x0, ya, z0, x1, ya, z1, "steel_plate")
    w.fill(x0, ya + 4, z0, x1, ya + 4, z1, "steel_plate")
    w.clear(x0 + 1, ya + 1, z0, x1 - 1, ya + 3, z1)
    for pz in range(z0, z1 + 1):
        mat = state("steel_beam", axis="y") if (pz - z0) % 6 == 0 else GLASS_CLEAN
        w.fill(x0, ya + 1, pz, x0, ya + 3, pz, mat)
        w.fill(x1, ya + 1, pz, x1, ya + 3, pz, mat)
    w.clear(x0 + 1, ya + 1, z0 - 2, x1 - 1, ya + 3, z0 + 1)
    w.clear(x0 + 1, ya + 1, z1 - 1, x1 - 1, ya + 3, z1 + 2)
    # Stairs inside North Office Block & U-Tower ensure connectivity at G+6
    w.flight(164, G, 100, "south", 6, 3, "stained_concrete_stairs", "stained_concrete")
    w.clear(164, G + 6, 103, 166, G + 8, 109)
    w.flight(164, G, 158, "north", 6, 3, "stained_concrete_stairs", "stained_concrete")
    w.clear(164, G + 6, 153, 166, G + 8, 157)
    ROOMS.append(("north skybridge", 175, G + 6, 132))

    # Skybridge B: E-W at higher y=G+11 connecting Twin Spire Podium (x=340) to Civic Bank (x=366)
    bx0, bx1, bz0, bz1 = 340, 366, 178, 184
    yb = G + 11
    w.fill(bx0, yb, bz0, bx1, yb, bz1, "steel_plate")
    w.fill(bx0, yb + 4, bz0, bx1, yb + 4, bz1, "steel_plate")
    w.clear(bx0, yb + 1, bz0 + 1, bx1, yb + 3, bz1 - 1)
    for px in range(bx0, bx1 + 1):
        mat = state("steel_beam", axis="y") if (px - bx0) % 5 == 0 else GLASS_CLEAN
        w.fill(px, yb + 1, bz0, px, yb + 3, bz0, mat)
        w.fill(px, yb + 1, bz1, px, yb + 3, bz1, mat)
    w.fill(bx0, yb, bz0 - 1, bx0, yb + 4, bz1 + 1, "steel_plate")
    w.clear(bx0 - 2, yb + 1, bz0 + 1, bx1 + 12, yb + 3, bz1 - 1)
    # Support truss piers down to sidewalks
    for px in (344, 362):
        w.fill(px, G, bz0, px, yb - 1, bz0, state("steel_beam", axis="y"))
        w.fill(px, G, bz1, px, yb - 1, bz1, state("steel_beam", axis="y"))
    # Stairs down on bank side
    w.flight(bx1 + 12, G + 1, 180, "west", 11, 3, "stained_concrete_stairs", "stained_concrete")
    ROOMS.append(("east skybridge", 353, yb + 1, 181))


def pocket_parks():
    """Wooded urban fringe parks & pocket parks softening the district silhouette."""
    # NW Memorial Fringe Park
    w.fill(46, G - 1, 56, 108, G - 1, 114, "dead_turf")
    w.fill(70, G - 1, 56, 78, G - 1, 114, PLAZA_STONE)
    w.fill(46, G - 1, 82, 108, G - 1, 90, PLAZA_STONE)
    for px, pz, aut in ((56, 66, True), (94, 68, False), (58, 102, False), (98, 102, True), (86, 74, True)):
        park_tree(px, G, pz, autumn=aut, tall=int(w.r.integers(7, 10)))
    prop(68, G, 78, "park_bench", "east")
    prop(82, G, 94, "park_bench", "west")

    # SW Pocket Park (expanded & densely planted — covers leftover diagonal asphalt!)
    w.fill(44, G - 1, 374, 118, G - 1, 428, "dead_turf")
    w.fill(74, G - 1, 374, 82, G - 1, 428, PLAZA_STONE)
    w.fill(44, G - 1, 398, 118, G - 1, 404, PLAZA_STONE)
    w.walls(44, G, 374, 118, G, 428, "town_stone")
    w.clear(74, G, 374, 82, G + 2, 374)
    w.clear(74, G, 428, 82, G + 2, 428)
    w.clear(44, G, 398, 44, G + 2, 404)
    w.clear(118, G, 398, 118, G + 2, 404)
    for px, pz, aut in ((56, 386, False), (96, 386, True), (58, 416, True), (102, 414, False),
                        (66, 392, True), (90, 408, False), (52, 404, False), (110, 392, True)):
        park_tree(px, G, pz, autumn=aut, tall=int(w.r.integers(6, 10)))
    for px, pz in ((60, 380), (92, 380), (62, 422), (98, 422), (48, 384), (112, 418)):
        w.set(px, G, pz, "bush")
        w.set(px + 1, G, pz, "bush")
    for px in range(46, 117, 2):
        for pz in range(376, 427, 2):
            if w.free(px, G, pz) and w.name(px, G - 1, pz) == "dead_turf" and chance(0.35):
                w.set(px, G, pz, pick(["dead_grass", "ferns", "dry_fern", "weeds"]))
    prop(72, G, 400, "park_bench", "east")
    prop(84, G, 400, "park_bench", "west")

    # NE Railyard / Staging Fringe
    w.fill(368, G - 1, 66, 434, G - 1, 126, "ballast")
    for px in range(368, 435):
        w.set(px, G, 88, state("railway_track", axis="x"))
    conexes(372, 98, 428, 122, 4)
    w.vehicle("truck_wreck", 386, G, 74, "west")
    park_tree(426, G, 72, autumn=True, tall=7)


def se_parking_and_depot():
    """Fills the SE district corner with a brick corner depot, painted parking lot, planters & parked cars."""
    # Painted asphalt parking lot
    px0, pz0, px1, pz1 = 368, 352, 428, 386
    w.fill(px0, G - 1, pz0, px1, G - 1, pz1, ROAD)
    for x in range(px0 + 4, px1 - 3, 6):
        w.fill(x, G - 1, pz0 + 3, x, G - 1, pz0 + 11, STRIPE)
        w.fill(x, G - 1, pz1 - 11, x, G - 1, pz1 - 3, STRIPE)
    # Parked / wrecked vehicles in bays
    for vx, vz, face in ((px0 + 6, pz0 + 5, "south"), (px0 + 18, pz0 + 5, "south"),
                         (px0 + 36, pz0 + 5, "south"), (px0 + 12, pz1 - 10, "north"),
                         (px0 + 30, pz1 - 10, "north"), (px0 + 48, pz1 - 10, "north")):
        w.vehicle(pick(["abandoned_car", "burnt_car", "van_wreck", "pickup_wreck"]), vx, G, vz, face)
    # Small concrete planter island with trees
    w.fill(px0 + 1, G, pz0 + 15, px0 + 11, G, pz0 + 19, "stained_concrete")
    w.fill(px0 + 2, G, pz0 + 16, px0 + 10, G, pz0 + 18, "dead_turf")
    park_tree(px0 + 6, G + 1, pz0 + 17, autumn=True, tall=6)

    # Small brick corner depot / auto shop south of parking lot
    dx0, dz0, dx1, dz1 = 368, 392, 412, 416
    hall(dx0, dz0, dx1, dz1, 7, BRICK_WARM, [("north", 386, 394, True), ("west", 401, 407, True)], STORE, JUNK, 26, windows=((2, 3),))
    rooftop_details(dx0, dz0, dx1, dz1, G + 7, skylights=True, mast=False, parapet_mat=BRICK_WARM)
    ROOMS.append(("se auto depot", 390, G, 404))

    # Material truck bay next to construction staging yard
    w.fill(314, G - 1, 356, 342, G - 1, 410, ROAD)
    w.vehicle("truck_wreck", 322, G, 370, "south")
    container(318, 394, G, "x")
    park_tree(336, G, 362, autumn=False, tall=6)


def service_alleys():
    """Populate narrow service alleys with dumpsters, trash bags, crates & wall clutter."""
    alleys = [
        (52, 213, 108, 224),
        (52, 307, 114, 313),
        (368, 219, 436, 223),
        (340, 152, 345, 220),
    ]
    for x0, z0, x1, z1 in alleys:
        scatter(x0, z0, x1, z1, G, ["trash_bags", "cardboard_boxes", "old_tire", "wooden_crate", "wheelie_bin"], 10)
        if x1 - x0 > 12:
            w.vehicle("dumpster", x0 + 4, G, z0 + 1, "south")


def infill_blocks():
    """Dense urban infill buildings, storefronts, narrow alleys & awnings hugging tightened avenues and plaza."""
    # Storefront / walk-up buildings filling the open strips beside West Ave (north & south)
    storefront_specs = [
        # (x0, z0, x1, z1, floors, mat, doors_sides, label)
        (48, 214, 72, 228, 2, "factory_brick", ("south", "east"), "west ave deli"),
        (75, 214, 96, 228, 3, "ochre_plaster", ("south", "west"), "west ave pharmacy"),
        (99, 214, 117, 228, 2, "whitewashed_brick", ("south", "east"), "west ave corner"),
        (48, 245, 70, 266, 3, "rose_plaster", ("north", "east"), "west ave bakery"),
        (73, 245, 95, 266, 2, "factory_brick", ("north", "west"), "west ave tailor"),
        (98, 245, 127, 266, 3, "painted_brick", ("north", "east"), "west ave flats"),
        # Tightening the gap between West Plaza U-Tower / Collapsed Atrium and West Ave
        (142, 245, 166, 266, 2, "ochre_plaster", ("north", "east"), "plaza west cafe"),
        (169, 245, 195, 266, 2, "factory_brick", ("north", "west"), "plaza west bankette"),
        # Tightening East Blvd north & south aprons (x=264..345)
        (264, 245, 286, 258, 2, "factory_brick", ("north", "east"), "east blvd kiosk row"),
        (289, 245, 318, 258, 2, "whitewashed_brick", ("north", "west"), "east blvd market"),
        (321, 245, 346, 258, 3, "rose_plaster", ("north", "east"), "east blvd corner"),
        # East Blvd further east (behind Civic Bank & East Terrace Flats)
        (362, 245, 386, 252, 2, "ochre_plaster", ("north", "west"), "bank row annex"),
        (390, 245, 430, 252, 2, "painted_brick", ("north", "south"), "terrace shopfront"),
        # South Ave flanking dense urban rowhouses (west side & east side)
        (142, 332, 166, 353, 3, "factory_brick", ("east", "south"), "south row west a"),
        (169, 332, 218, 353, 2, "ochre_plaster", ("south", "east"), "south row west b"),
        (236, 270, 258, 294, 3, "rose_plaster", ("west", "north"), "south plaza east a"),
        (236, 297, 258, 328, 2, "whitewashed_brick", ("west", "south"), "south plaza east b"),
        (236, 344, 245, 392, 2, "factory_brick", ("west", "north"), "site frontage"),
        # North Ave tight flanking townhouses (east side; west side reserved for moved metro headhouse)
        (241, 62, 252, 118, 3, "rose_plaster", ("west", "south"), "north ave east strip"),
        (241, 147, 272, 174, 3, "factory_brick", ("west", "south"), "spire approach shops"),
        (241, 177, 272, 206, 3, "whitewashed_brick", ("west", "north"), "spire corner plaza"),
        # Closing the huge empty concrete lot west of North Ave (between U-Tower and the street!)
        (198, 152, 214, 198, 3, "ochre_plaster", ("east", "south"), "north plaza west block"),
        # Additional dense blocks filling remaining SW/NW/SE concrete gaps
        (142, 370, 150, 424, 2, "painted_brick", ("east", "north"), "arcade west alley"),
        (142, 134, 172, 149, 2, "factory_brick", ("north", "south"), "nw cross shops"),
        (175, 134, 222, 149, 2, "ochre_plaster", ("north", "east"), "nw corner shops"),
        (241, 119, 278, 133, 2, "painted_brick", ("south", "west"), "ne cross annex"),
        (281, 119, 344, 133, 2, "whitewashed_brick", ("south", "east"), "ne market hall"),
        (52, 246, 114, 268, 3, "factory_brick", ("north", "east"), "westgate tower base"),
        (366, 290, 398, 326, 2, "rose_plaster", ("west", "north"), "east terrace annex"),
        (142, 272, 146, 328, 2, "factory_brick", ("east", "south"), "atrium west alley"),
        (242, 62, 250, 118, 2, "painted_brick", ("west", "south"), "north lane strip"),
        (306, 262, 340, 292, 3, "ochre_plaster", ("west", "north"), "tech courtyard infill"),
        (214, 62, 222, 118, 3, "ochre_plaster", ("east", "south"), "north ave west strip"),
    ]
    for x0, z0, x1, z1, floors, mat, sides, label in storefront_specs:
        # Leave clear space around moved sidewalk garage descents (north x=217..222, south x=235..240)
        if (x0 <= 223 and x1 >= 216 and z0 <= 171 and z1 >= 156) or (x0 <= 241 and x1 >= 234 and z0 <= 324 and z1 >= 309):
            continue
        if (x0 <= 156 and x1 >= 134 and z0 <= 228 and z1 >= 222) or (x0 <= 337 and x1 >= 313 and z0 <= 252 and z1 >= 246):
            continue
        if (x1 - x0) < 13 or (z1 - z0) < 13:
            # Narrow storefront strip: build directly as a walkable 2-story shopfront with windows, interior & roof
            h_top = G + floors * 4 + 1
            w.fill(x0, G - 1, z0, x1, G - 1, z1, TILE)
            w.clear(x0, G, z0, x1, h_top, z1)
            w.walls(x0, G, z0, x1, h_top - 1, z1, [(mat, 0), ("cracked_concrete", .08)])
            w.fill(x0, h_top, z0, x1, h_top, z1, ROOF_DARK)
            w.walls(x0, h_top + 1, z0, x1, h_top + 1, z1, [(mat, 0), ("cracked_concrete", .08)])
            # Glazed shopfront windows
            for px in range(x0 + 2, x1 - 1, 4):
                w.fill(px, G + 1, z0, min(px + 1, x1 - 1), G + 2, z0, GLASS_CLEAN)
                w.fill(px, G + 1, z1, min(px + 1, x1 - 1), G + 2, z1, GLASS_CLEAN)
            for pz in range(z0 + 2, z1 - 1, 4):
                w.fill(x0, G + 1, pz, x0, G + 2, min(pz + 1, z1 - 1), GLASS_CLEAN)
                w.fill(x1, G + 1, pz, x1, G + 2, min(pz + 1, z1 - 1), GLASS_CLEAN)
            if "west" in sides:
                opening(x0, (z0 + z1) // 2 - 1, x0, (z0 + z1) // 2 + 1, 3, G)
            if "east" in sides:
                opening(x1, (z0 + z1) // 2 - 1, x1, (z0 + z1) // 2 + 1, 3, G)
            if "north" in sides:
                opening((x0 + x1) // 2 - 1, z0, (x0 + x1) // 2 + 1, z0, 3, G)
            if "south" in sides:
                opening((x0 + x1) // 2 - 1, z1, (x0 + x1) // 2 + 1, z1, 3, G)
            scatter(x0 + 1, z0 + 1, x1 - 1, z1 - 1, G, ["shelf", "wooden_crate", "cardboard_boxes", "office_desk"], 10)
            add_awnings_and_balconies(x0, z0, x1, z1, 1, sides=sides[:1])
            ROOMS.append((label, (x0 + x1) // 2, G, (z0 + z1) // 2))
            continue
        quarters(x0, z0, x1, z1, floors, mat, STORE if floors == 2 else HOME, sides)
        add_awnings_and_balconies(x0, z0, x1, z1, floors, sides=sides[:1])
        rooftop_details(x0, z0, x1, z1, G + floors * 5, skylights=(x1 - x0 >= 16 and z1 - z0 >= 14), water_tower=(floors >= 3 and chance(0.45)), parapet_mat=[(mat, 0), ("cracked_concrete", .08)])
        ROOMS.append((label, (x0 + x1) // 2, G, (z0 + z1) // 2))

    # Plaza-facing street furniture & planter barriers closing wide gaps
    for px, pz, face in ((210, 212, "south"), (252, 212, "south"), (210, 258, "north"), (252, 258, "north")):
        w.fill(px, G, pz, px + 3, G, pz, state("concrete_barrier", facing=face))
        prop(px + 1, G, pz + (1 if face == "south" else -1), "trash_bin", face)

    # TALL SKYSCRAPER SHAFTS — turn downtown into a true vertical urban skyline (y=108..154)!
    def skyscraper_shaft(x0, z0, x1, z1, base_y, top_y, dark=False, stepped=True, spire_h=12):
        wall_mat = TOWER_DARK if dark else TOWER_CONCRETE
        w.fill(x0, base_y, z0, x1, top_y, z1, wall_mat)
        # Curtain-wall horizontal glass ribbons
        for y in range(base_y + 2, top_y - 1, 4):
            for px in range(x0 + 2, x1 - 1, 3):
                w.fill(px, y, z0, min(px + 1, x1 - 1), y + 2, z0, GLASS_CLEAN)
                w.fill(px, y, z1, min(px + 1, x1 - 1), y + 2, z1, GLASS_CLEAN)
            for pz in range(z0 + 2, z1 - 1, 3):
                w.fill(x0, y, pz, x0, y + 2, min(pz + 1, z1 - 1), GLASS_CLEAN)
                w.fill(x1, y, pz, x1, y + 2, min(pz + 1, z1 - 1), GLASS_CLEAN)
        w.clear(x0 + 2, base_y, z0 + 2, x1 - 2, top_y - 2, z1 - 2)
        if stepped and (x1 - x0) >= 16 and (z1 - z0) >= 16:
            s1 = top_y + 1
            w.fill(x0 + 3, s1, z0 + 3, x1 - 3, s1 + 10, z1 - 3, TOWER_CONCRETE if dark else TOWER_DARK)
            w.walls(x0, s1, z0, x1, s1, z1, "steel_plate")
            for y in range(s1 + 2, s1 + 9, 3):
                for px in range(x0 + 5, x1 - 4, 3):
                    w.set(px, y, z0 + 3, "industrial_window")
                    w.set(px, y, z1 - 3, "industrial_window")
                for pz in range(z0 + 5, z1 - 4, 3):
                    w.set(x0 + 3, y, pz, "industrial_window")
                    w.set(x1 - 3, y, pz, "industrial_window")
            cap = s1 + 11
            w.fill(x0 + 6, cap, z0 + 6, x1 - 6, cap + 5, z1 - 6, TOWER_CONCRETE)
            mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
            w.fill(mx, cap + 6, mz, mx, cap + 6 + spire_h, mz, state("steel_beam", axis="y"))
            w.set(mx, cap + 7 + spire_h, mz, state("emergency_light", facing="north"))
        else:
            rooftop_details(x0, z0, x1, z1, top_y, mast=True, skylights=False, parapet_mat=wall_mat)

    skyscrapers = [
        # (x0, z0, x1, z1, base_y, top_y, dark, stepped, spire_h)
        # Central & North supertall skyline (G+72 to G+132 = y=136..196+ spires!)
        (244, 150, 270, 174, G + 15, G + 118, True, True, 20),     # Grand Central North Supertall (~y=214 spire)
        (244, 180, 270, 204, G + 15, G + 92, False, True, 14),     # Grand Central South Tower (~y=182)
        (148, 66, 186, 108, G + 18, G + 112, True, True, 22),      # North Office Supertall (~y=210 spire)
        (258, 62, 294, 96, G + 10, G + 124, False, True, 20),      # Mercantile Spire NE (~y=220 spire)
        (56, 144, 92, 180, G + 18, G + 106, False, True, 18),      # Varga Financial Tower NW (~y=200 spire)
        (58, 316, 94, 344, G + 18, G + 86, True, True, 14),        # SW Residential High-Rise (~y=176)
        (372, 256, 404, 284, G + 18, G + 102, True, True, 18),     # East Exchange Tower (~y=196)
        (158, 384, 198, 422, G + 18, G + 90, False, True, 14),     # South Arcade Tower (~y=180)
        (278, 264, 302, 296, G + 18, G + 82, False, False, 12),    # Tech Campus High-Rise
        (376, 154, 428, 210, G + 16, G + 74, False, True, 14),     # Civic Bank Upper Tower
        (144, 156, 168, 174, G + 18, G + 78, True, False, 12),     # Plaza U-Tower West Peak
        (288, 120, 324, 132, G + 10, G + 60, False, False, 10),    # NE Market Tower
    ]
    for spec in skyscrapers:
        skyscraper_shaft(*spec)

    # EXTENDED SOUTH MIDTOWN DISTRICT (z=440..616) — fills the taller 480x640 city footprint!
    # Extended cross streets & arterials
    w.fill(44, G - 1, 496, 434, G - 1, 504, ROAD)
    w.fill(44, G - 1, 566, 434, G - 1, 574, ROAD)
    w.fill(130, G - 1, 434, 138, G - 1, 610, ROAD)
    w.fill(349, G - 1, 404, 357, G - 1, 610, ROAD)

    midtown_bases = [
        (52, 438, 122, 490, 3, "factory_brick", ("east", "south"), "midtown sw north"),
        (146, 438, 214, 490, 3, "ochre_plaster", ("east", "south"), "midtown plaza w"),
        (240, 438, 342, 490, 3, "rose_plaster", ("west", "south"), "midtown plaza e"),
        (364, 438, 428, 490, 3, "whitewashed_brick", ("west", "south"), "midtown se north"),
        (52, 510, 122, 560, 3, "whitewashed_brick", ("east", "north"), "midtown sw mid"),
        (146, 510, 214, 560, 3, "factory_brick", ("east", "north"), "midtown center w"),
        (240, 510, 342, 560, 3, "ochre_plaster", ("west", "north"), "midtown center e"),
    ]
    for x0, z0, x1, z1, floors, mat, sides, label in midtown_bases:
        quarters(x0, z0, x1, z1, floors, mat, HOME, sides)
        add_awnings_and_balconies(x0, z0, x1, z1, floors, sides=sides[:1])
        rooftop_details(x0, z0, x1, z1, G + floors * 5, skylights=True, water_tower=chance(0.5), parapet_mat=[(mat, 0), ("cracked_concrete", .08)])
        ROOMS.append((label, (x0 + x1) // 2, G, (z0 + z1) // 2))

    # VARGA CENTRAL PARK — lush 66x92 urban park with pond, bridge, pavilion, winding paths & trees!
    px0, pz0, px1, pz1 = 364, 510, 430, 602
    pcx, pcz = (px0 + px1) // 2, (pz0 + pz1) // 2
    w.fill(px0, G - 1, pz0, px1, G - 1, pz1, "dead_turf")
    w.clear(px0, G, pz0, px1, G + 14, pz1)
    # Low stone park perimeter wall with open entrances on all 4 sides
    w.walls(px0, G, pz0, px1, G, pz1, "town_stone")
    w.clear(pcx - 4, G, pz0, pcx + 4, G + 2, pz0)
    w.clear(pcx - 4, G, pz1, pcx + 4, G + 2, pz1)
    w.clear(px0, G, pcz - 4, px0, G + 2, pcz + 4)
    w.clear(px1, G, pcz - 4, px1, G + 2, pcz + 4)
    # Winding cross stone walkways + inner loop around the pond
    w.fill(pcx - 2, G - 1, pz0, pcx + 2, G - 1, pz1, PLAZA_STONE)
    w.fill(px0, G - 1, pcz - 2, px1, G - 1, pcz + 2, PLAZA_STONE)
    for a in range(-22, 23):
        for b in range(-26, 27):
            d = math.hypot(a / 1.0, b / 1.2)
            if 16.0 <= d <= 19.0:
                w.set(pcx + a, G - 1, pcz + b, pick(["town_stone", "cobbled_street"]))
    # Scenic central pond (sealed stone rim so zero water leaks)
    for a in range(-14, 15):
        for b in range(-17, 18):
            d = math.hypot(a / 1.0, b / 1.25)
            if 11.2 <= d <= 12.6:
                w.set(pcx + a, G - 1, pcz + b, "town_stone")
                w.set(pcx + a, G, pcz + b, pick(["town_stone", "mossy_concrete"]))
            elif d < 11.2:
                w.set(pcx + a, G - 2, pcz + b, "mossy_concrete")
                w.set(pcx + a, G - 1, pcz + b, "water[level=0]")
    # Wooden footbridge crossing E-W over the pond
    w.fill(pcx - 13, G, pcz - 2, pcx + 13, G, pcz + 2, "weathered_planks")
    rail(pcx - 12, pcz - 2, pcx + 12, pcz - 2, G + 1, "south")
    rail(pcx - 12, pcz + 2, pcx + 12, pcz + 2, G + 1, "north")
    # Park pavilion / gazebo on the north lawn (raised airy roof with stepped cap & trim)
    gx0, gz0, gx1, gz1 = pcx - 5, pz0 + 9, pcx + 5, pz0 + 19
    w.fill(gx0, G - 1, gz0, gx1, G - 1, gz1, CIVIC_STONE)
    for cx_g in (gx0, gx1):
        for cz_g in (gz0, gz1):
            w.fill(cx_g, G, cz_g, cx_g, G + 5, cz_g, CIVIC_STONE)
    w.fill(gx0 - 1, G + 6, gz0 - 1, gx1 + 1, G + 6, gz1 + 1, ROOF_TILE)
    w.fill(gx0 + 1, G + 7, gz0 + 1, gx1 - 1, G + 7, gz1 - 1, ROOF_TILE)
    w.fill(gx0 + 3, G + 8, gz0 + 3, gx1 - 3, G + 8, gz1 - 3, "steel_plate")
    prop(pcx, G, gz0 + 5, "dining_table", "north")
    # Lush groves of tall autumn & green trees + shrubs + silent short grass ground cover
    park_tree_spots = [
        (px0 + 9, pz0 + 10, True), (px0 + 20, pz0 + 14, False), (px1 - 9, pz0 + 12, False), (px1 - 20, pz0 + 16, True),
        (px0 + 8, pz0 + 28, False), (px1 - 8, pz0 + 30, True), (px0 + 11, pcz - 10, True), (px1 - 11, pcz - 10, False),
        (px0 + 10, pcz + 12, False), (px1 - 10, pcz + 14, True), (px0 + 14, pz1 - 14, True), (px1 - 14, pz1 - 12, False),
        (pcx - 16, pz1 - 18, False), (pcx + 16, pz1 - 18, True), (pcx - 6, pz1 - 9, True), (pcx + 6, pz1 - 9, False),
        (px0 + 6, pcz - 20, False), (px1 - 6, pcz - 20, True), (px0 + 6, pcz + 24, True), (px1 - 6, pcz + 24, False),
    ]
    for tx, tz, aut in park_tree_spots:
        park_tree(tx, G, tz, autumn=aut, tall=int(w.r.integers(7, 11)))
    for bx_s, bz_s in ((px0 + 14, pz0 + 18), (px1 - 14, pz0 + 18), (px0 + 14, pz1 - 22), (px1 - 14, pz1 - 22),
                       (px0 + 20, pcz - 22), (px1 - 20, pcz + 22)):
        w.fill(bx_s, G, bz_s, bx_s + 2, G, bz_s + 1, "bush")
    for px_g in range(px0 + 2, px1 - 1, 2):
        for pz_g in range(pz0 + 2, pz1 - 1, 2):
            if w.free(px_g, G, pz_g) and w.name(px_g, G - 1, pz_g) == "dead_turf" and chance(0.42):
                w.set(px_g, G, pz_g, pick(["dead_grass", "ferns", "dry_fern", "weeds"]))
    # Benches, bins, lamp posts (moved strictly OUTSIDE both the pond radius z=540..572 AND gazebo z=519..529!)
    for bx, bz, face in ((pcx - 8, pz0 + 24, "east"), (pcx + 8, pz0 + 24, "west"),
                         (pcx - 8, pz1 - 22, "east"), (pcx + 8, pz1 - 22, "west"),
                         (px0 + 16, pcz - 4, "south"), (px1 - 16, pcz + 4, "north")):
        prop(bx, G, bz, "park_bench", face)
        prop(bx + 2, G, bz, "trash_bin", face)
    for lz in (pz0 + 6, pz0 + 22, pz1 - 26, pz1 - 14):
        w.fill(pcx - 3, G, lz, pcx - 3, G + 4, lz, state("lamp_post", facing="north"))
        w.set(pcx - 3, G + 5, lz, state("street_lamp" if chance(0.7) else "broken_street_lamp", facing="east"))
    ROOMS.append(("varga central park", pcx, G, pz0 + 22))

    # 6 supertall South Midtown skyscrapers (y=164..228!)
    midtown_towers = [
        (60, 444, 108, 484, G + 15, G + 104, True, True, 18),      # Midtown West Tower
        (154, 444, 206, 484, G + 15, G + 128, False, True, 20),    # South Avenue Spire
        (248, 444, 304, 484, G + 15, G + 138, True, True, 24),     # Midtown Flagship Supertall (~y=238 spire!)
        (372, 444, 420, 484, G + 15, G + 98, False, True, 16),     # East Midtown Tower
        (154, 516, 206, 554, G + 15, G + 114, True, True, 18),     # Lower West Supertall
        (250, 516, 300, 554, G + 15, G + 108, False, True, 18),    # Lower East Supertall
    ]
    for spec in midtown_towers:
        skyscraper_shaft(*spec)


def streetscape():
    # Jersey barriers & chicanes around tightened major intersections
    chicane(226, 198, 238, 206, "x")
    chicane(222, 266, 232, 274, "x")
    chicane(194, 231, 202, 241, "z")
    chicane(262, 230, 270, 240, "z")
    # Denser tactical cover along tightened avenues
    cover(226, 44, 238, 204, 18)
    cover(222, 268, 232, 430, 16)
    cover(48, 230, 202, 242, 16)
    cover(262, 229, 440, 241, 18)
    cover(119, 56, 127, 226, 10)
    cover(130, 246, 138, 426, 10)
    cover(349, 64, 357, 396, 14)


def wrecks():
    for box, n in (
        ((227, 44, 237, 202), 7),
        ((223, 270, 231, 430), 6),
        ((48, 231, 200, 241), 6),
        ((264, 230, 436, 240), 7),
        ((120, 56, 126, 224), 4),
        ((350, 68, 356, 396), 7),
        ((48, 124, 218, 130), 4),
        ((242, 137, 432, 142), 4),
    ):
        park(*box, n)


def lights():
    for pz in range(44, 204, 20):
        w.fill(225, G, pz, 225, G + 4, pz, state("lamp_post", facing="north"))
        w.set(225, G + 5, pz, state("street_lamp" if chance(0.6) else "broken_street_lamp", facing="east"))
        if pz % 40 == 4:
            w.fill(239, G, pz + 10, 239, G + 4, pz + 10, state("lamp_post", facing="north"))
            w.set(239, G + 5, pz + 10, state("street_lamp" if chance(0.6) else "broken_street_lamp", facing="west"))
    for px in range(268, 436, 22):
        w.fill(px, G, 228, px, G + 4, 228, state("lamp_post", facing="north"))
        w.set(px, G + 5, 228, state("street_lamp" if chance(0.6) else "broken_street_lamp", facing="south"))
    for px in range(52, 200, 24):
        w.fill(px, G, 229, px, G + 4, 229, state("lamp_post", facing="north"))
        w.set(px, G + 5, 229, state("street_lamp" if chance(0.6) else "broken_street_lamp", facing="south"))
    for pz in range(64, 392, 26):
        w.fill(348, G, pz, 348, G + 4, pz, state("lamp_post", facing="north"))
        w.set(348, G + 5, pz, state("street_lamp" if chance(0.6) else "broken_street_lamp", facing="east"))


def perimeter_and_objectives():
    """Organic perimeter wall/fence tracing the district mask + gates, 4 named extracts & 14 balanced spawns."""
    x_idx, z_idx = grids()
    # Trace outer edge of INSIDE_MASK with concrete wall + barbed wire (leaving wide road gates open!)
    edge = INSIDE_MASK & ~(
        np.roll(INSIDE_MASK, 1, 0) & np.roll(INSIDE_MASK, -1, 0)
        & np.roll(INSIDE_MASK, 1, 1) & np.roll(INSIDE_MASK, -1, 1)
    )
    gate_rects = (
        (218, 18, 246, 36),       # North Ave gate
        (216, L - 36, 240, L - 18),  # South Ave gate
        (W - 36, 220, W - 18, 250),  # East Blvd gate
        (18, 222, 36, 250),       # West Ave gate
        (394, 18, 424, 38),       # NE Diag Blvd gate
        (54, L - 38, 86, L - 18), # SW Diag Blvd gate
    )
    for px, pz in np.argwhere(edge):
        px, pz = int(px), int(pz)
        if any(a <= px <= c and b <= pz <= d for a, b, c, d in gate_rects):
            continue
        w.fill(px, G, pz, px, G + 5, pz, TOWER_CONCRETE)
        w.set(px, G + 6, pz, "barbed_wire")

    # Ensure road gate approaches are clear & paved
    for a, b, c, d in gate_rects:
        w.clear(a, G, b, c, G + 7, d)
        w.fill(a, G - 1, b, c, G - 1, d, ROAD)

    # 6 named extracts (including 2 in South Midtown so southern spawns aren't stuck hiking 500 blocks!)
    exit_to("skyline_plaza", (224, G, 38), (240, G + 3, 48))
    exit_to("garage_exit", (166, GARAGE_Y, 286), (178, GARAGE_Y + 3, 298), 10)
    exit_to("east_boulevard", (442, G, 228), (456, G + 3, 242))
    # North-west subway exit alcove near NW park/road
    w.clear(76, G, 112, 88, G + 4, 118)
    exit_to("north_subway", (76, G, 108), (88, G + 3, 118), chance=0.75)
    # South Midtown extracts
    exit_to("midtown_park", (392, G, 594), (402, G + 3, 602), chance=0.85)
    exit_to("south_ave", (222, G, 598), (232, G + 3, 608))

    # 18 balanced perimeter/midtown spawns (offset cleanly from extract boxes!)
    spawns = (
        (46, 236, -90),
        (56, 126, -90),
        (122, 58, 0),
        (232, 72, 0),
        (354, 68, 0),
        (408, 52, 25),
        (444, 140, 90),
        (428, 235, 90),
        (438, 336, 90),
        (354, 396, 180),
        (228, 578, 180),
        (134, 592, 180),
        (354, 592, 180),
        (46, 360, -90),
        (46, 500, -90),
        (134, 500, 0),
        (228, 498, 180),
        (354, 500, 90),
    )
    for sx, sz, yaw in spawns:
        spawn(sx, sz, yaw, G)


def clear_garage_entries():
    """Deterministically keep all 4 sidewalk garage stair lanes clear WITHOUT erasing canopy corner posts!"""
    # Interior stair lanes only (leaving perimeter steel canopy posts at x/z corners untouched)
    w.clear(218, G, 158, 221, G + 2, 160)
    w.clear(218, GARAGE_Y, 170, 221, GARAGE_Y + 4, 179)
    w.clear(236, G, 319, 239, G + 2, 322)
    w.clear(236, GARAGE_Y, 301, 239, GARAGE_Y + 4, 310)
    w.clear(136, G, 224, 138, G + 2, 226)
    w.clear(147, GARAGE_Y, 223, 155, GARAGE_Y + 4, 227)
    w.clear(332, G, 248, 334, G + 2, 250)
    w.clear(313, GARAGE_Y, 247, 323, GARAGE_Y + 4, 251)
    # Ensure the descent stair steps themselves have full headroom
    for i in range(G - GARAGE_Y):
        y = G - 1 - i
        w.clear(218, y + 1, 160 + i, 221, max(y + 3, G + 2), 160 + i)
        w.clear(236, y + 1, 320 - i, 239, max(y + 3, G + 2), 320 - i)
        w.clear(138 + i, y + 1, 224, 138 + i, max(y + 3, G + 2), 226)
        w.clear(332 - i, y + 1, 248, 332 - i, max(y + 3, G + 2), 250)


if __name__ == "__main__":
    sys.exit(main())
