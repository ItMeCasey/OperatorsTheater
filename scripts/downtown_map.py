"""Downtown, 480 x 640: a dense, lived-in MODERN urban district.

Features:
- Organic irregular district perimeter with wooded fringe parks, staging yards, and a raised highway viaduct
- Distinct modern architectural palette (zero red brick!): teal/blue/smoked curtain-wall glass, architectural white,
  warm limestone & sandstone precast panels, dark charcoal & cool slate metal cladding, timber slat podiums,
  and contemporary amber/teal/navy/coral transit & retail accents
- High-contrast ground hierarchy: dark asphalt roads with crisp white crosswalks & yellow centerlines,
  bright limestone curbs, light granite paver sidewalks, and lush emerald urban landscaping
- Tree-lined grand diagonal boulevard ("Varga Ave") & avenues with planted central medians, raised tree pits,
  pocket plazas, setback planter beds, and rooftop sky-garden terraces
- Real service alleys (5-7 blocks wide) & back-of-house loading yards packed with roll-up docks, dumpsters,
  stacked pallets/crates, HVAC units, overhead pipes, bollards, delivery vans, and moody wall lamps
- Lived-in modern streetscape: bus shelters, sleek wood/steel benches, coffee/transit kiosks, trash/recycling bins,
  bollards, street planters, and properly connected street lamps
- Twin Corporate Spire landmark, Civic Bank & Exchange, U/L-shaped tech mid-rises, construction tower with crane,
  collapsed atrium, elevated glass skybridges, subterranean garage/subway concourse, and Varga Central Park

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

# Modern architectural & streetscape material palettes (ZERO red brick!)
GLASS = [("curtain_glass_smoke", 0), ("broken_industrial_window", .14)]
GLASS_CLEAN = [("curtain_glass_teal", 0), ("curtain_glass_blue", .15)]
GLASS_TEAL = [("curtain_glass_teal", 0)]
GLASS_BLUE = [("curtain_glass_blue", 0)]
GLASS_SMOKE = [("curtain_glass_smoke", 0)]

# Ground hierarchy (clearly separated!)
DARK_ROAD = [("dark_asphalt", 0), ("asphalt", .16), ("cracked_asphalt", .06)]
ALLEY_ROAD = [("asphalt", 0), ("cracked_asphalt", .24), ("oily_concrete", .14)]
CURB = "limestone_curb"
SIDEWALK = [("granite_paver", 0), ("cracked_concrete", .04)]
PLAZA_STONE = [("granite_paver", 0), ("limestone_curb", .18), ("cut_stone", .08)]
STRIPE = "lane_stripe"
YSTRIPE = "yellow_stripe"

# Distinct modern tower & facade materials
WHITE_CLAD = [("architectural_white", 0), ("cracked_concrete", .03)]
LIMESTONE = [("limestone_panel", 0), ("cut_stone", .08)]
SANDSTONE = [("sandstone_panel", 0), ("limestone_panel", .12)]
CHARCOAL = [("charcoal_cladding", 0), ("steel_plate", .08)]
SLATE = [("slate_panel", 0), ("charcoal_cladding", .08)]
TIMBER = [("timber_slats", 0)]
TOWER_CONCRETE = [("architectural_white", 0), ("slate_panel", .12)]
TOWER_DARK = [("charcoal_cladding", 0), ("slate_panel", .10)]
TOWER_SLAB = [("slate_panel", 0), ("stained_concrete", .12)]
CIVIC_STONE = [("limestone_panel", 0), ("limestone_curb", .22), ("architectural_white", .12)]
ROOF_DARK = [("roof_gravel", 0), ("roof_felt", .16)]
ROOF_GRAVEL = [("roof_gravel", 0), ("cracked_concrete", .06)]
ACCENTS = ("accent_teal", "accent_navy", "accent_amber", "accent_coral")

# Lush modern urban foliage
GREEN_CANOPY = [("lush_leaves", 0), ("green_leaves", .18)]
AUTUMN_CANOPY = [("maple_leaves", 0), ("autumn_leaves", .16)]
LAWN = [("ornamental_grass", 0), ("dead_turf", .08)]

# Distinct curated tower palettes: (wall_mat_str, glass_palette, spandrel_mat, accent_mat, podium_mat)
TOWER_PALETTES = [
    ("curtain_glass_teal", GLASS_TEAL, "architectural_white", "accent_teal", "timber_slats"),
    ("curtain_glass_blue", GLASS_BLUE, "charcoal_cladding", "accent_navy", "slate_panel"),
    ("curtain_glass_smoke", GLASS_SMOKE, "limestone_panel", "accent_amber", "timber_slats"),
    ("limestone_panel", GLASS_SMOKE, "slate_panel", "accent_coral", "charcoal_cladding"),
    ("sandstone_panel", GLASS_TEAL, "charcoal_cladding", "accent_amber", "timber_slats"),
    ("architectural_white", GLASS_BLUE, "slate_panel", "accent_teal", "charcoal_cladding"),
    ("slate_panel", GLASS_TEAL, "architectural_white", "accent_navy", "timber_slats"),
    ("charcoal_cladding", GLASS_SMOKE, "architectural_white", "accent_amber", "limestone_panel"),
]

# Simple counters for reporting
TREE_COUNT = 0
ALLEY_COUNT = 0
BUS_SHELTER_COUNT = 0
PLANTER_COUNT = 0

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
    global w, INSIDE_MASK, TREE_COUNT, ALLEY_COUNT, BUS_SHELTER_COUNT, PLANTER_COUNT
    TREE_COUNT = ALLEY_COUNT = BUS_SHELTER_COUNT = PLANTER_COUNT = 0
    w = mapkit.World(W, L, 32, 288, 42)
    use(w)
    ground(G)

    x, z = grids()
    INSIDE_MASK = build_district_mask(x, z)
    # Rolling outskirts flush with city ground (avoids sunken bowl)
    out = np.maximum.reduce([34 - x, x - (W - 35), 34 - z, z - (L - 35), np.zeros_like(x)])
    height = (G - 1) + np.round(np.clip(out, 0, 12) * 0.15 * w.noise(20) + 1.0 * (~INSIDE_MASK) * w.noise(12)).astype(int)
    height = np.where(INSIDE_MASK, G - 1, height)
    w.land(height, ROCK, GROUND)

    # Light granite paver sidewalk base inside the organic mask
    ys = np.arange(w.low, w.low + w.h)[None, :, None]
    w.a[(ys == G - 1) & INSIDE_MASK[:, None, :]] = w.id(SIDEWALK[0][0])
    w.paint((ys == G - 1) & INSIDE_MASK[:, None, :], SIDEWALK)
    w.a[(ys >= G) & INSIDE_MASK[:, None, :]] = 0

    # Road network, planted medians & central plaza
    road_network(x, z)
    central_plaza()
    raised_viaduct()

    # Subterranean garage / subway concourse beneath central plaza
    garage()

    # Modern landmark & district architecture (zero red brick!)
    twin_corporate_spire()
    brutalist_civic_bank()
    west_plaza_u_tower()
    south_tech_l_campus()
    north_office_block()
    modern_apartments()
    south_arcade_block()
    construction_tower()
    collapsed_atrium_block()
    skybridges()
    pocket_parks()
    se_parking_and_depot()

    # Dense infill blocks, extended South Midtown & Varga Central Park
    infill_blocks()

    # Real service alleys & back-of-house loading yards
    service_alleys()

    # Lush streetscape, tree-lined boulevards, bus shelters, kiosks, planters, wrecks & lighting
    urban_foliage_and_boulevards()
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

    # Lush outskirts woods & fringe vegetation outside the district
    outside_mask = ~INSIDE_MASK
    woods(outside_mask, 780, 0.35, 3)
    thickets(outside_mask, 360)
    flora(outside_mask, 16000)

    clear_garage_entries()
    w.connect()
    ivy(8)
    print(f"downtown stats: trees={TREE_COUNT} alleys={ALLEY_COUNT} bus_shelters={BUS_SHELTER_COUNT} planters={PLANTER_COUNT}")
    return finish(
        "downtown",
        settings(38, 12, 4, 18),
        ((232, 48), (G + 6, 92), (GARAGE_Y + 3, 66), (G + 36, 112)),
    )


# ---------------------------------------------------------------------------
# Helpers: trees, planters, rooftop sky-gardens, canopies, bus shelters
# ---------------------------------------------------------------------------

def park_tree(x, y, z, autumn=False, tall=None):
    """Full urban street/park tree with trunk and lush layered emerald/maple canopy."""
    global TREE_COUNT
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
    TREE_COUNT += 1


def street_tree_pit(x, z, autumn=False, tall=6):
    """Raised limestone/timber urban tree pit with lush canopy and groundcover."""
    if not (28 <= x <= W - 29 and 28 <= z <= L - 29):
        return
    # Avoid overwriting roads
    if w.name(x, G - 1, z) in ("dark_asphalt", "asphalt", "cracked_asphalt", "lane_stripe", "yellow_stripe"):
        return
    # Check clear 3x3 at G
    if not w.free(x, G, z):
        return
    curb_mat = "limestone_curb" if chance(0.6) else "timber_slats"
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if abs(dx) == 1 or abs(dz) == 1:
                if w.free(x + dx, G, z + dz):
                    w.set(x + dx, G, z + dz, curb_mat)
    w.set(x, G - 1, z, "ornamental_grass")
    w.set(x, G, z, "ornamental_grass")
    park_tree(x, G + 1, z, autumn=autumn, tall=tall)


def planter_bed(x0, z0, x1, z1, y=G, trees=0, autumn=False):
    """Modern raised architectural planter bed with limestone/timber rim, lush grass, hedges & optional trees."""
    global PLANTER_COUNT
    if x1 <= x0 + 1 or z1 <= z0 + 1:
        return
    rim = "limestone_curb" if (x0 + z0) % 2 == 0 else "timber_slats"
    w.walls(x0, y, z0, x1, y, z1, rim)
    w.fill(x0 + 1, y - 1, z0 + 1, x1 - 1, y - 1, z1 - 1, "ornamental_grass")
    w.fill(x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1, "ornamental_grass")
    # Trimmed modern hedges inside the bed
    for px in range(x0 + 1, x1):
        for pz in range(z0 + 1, z1):
            if chance(0.45):
                w.set(px, y + 1, pz, "lush_hedge")
            elif chance(0.25):
                w.set(px, y + 1, pz, pick(["ferns", "dead_grass", "weeds"]))
    if trees > 0:
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        if trees == 1:
            park_tree(cx, y + 1, cz, autumn=autumn, tall=int(w.r.integers(6, 9)))
        else:
            step = max(4, (x1 - x0) // trees)
            for idx, tx in enumerate(range(x0 + 2, x1 - 1, step)):
                if idx >= trees:
                    break
                park_tree(tx, y + 1, cz, autumn=(autumn ^ (idx % 2 == 1)), tall=int(w.r.integers(6, 9)))
    PLANTER_COUNT += 1


def rooftop_details(x0, z0, x1, z1, y, helipad=False, water_tower=False, mast=False, skylights=True,
                    parapet_mat=CHARCOAL, green_roof=False, accent=None):
    """Modern rooftop: sleek parapets, HVAC banks, elevator bulkhead, skylights, optional green sky-garden & accent trim."""
    w.walls(x0, y + 1, z0, x1, y + 1, z1, parapet_mat)
    if accent:
        for cx, cz in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            w.set(cx, y + 2, cz, accent)
    else:
        for cx, cz in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            w.set(cx, y + 2, cz, "charcoal_cladding")

    bw, bd = x1 - x0, z1 - z0
    if bw < 10 or bd < 10:
        return

    # Modern dark mechanical/elevator bulkhead
    bx0, bz0 = x0 + 3, z0 + 3
    bx1, bz1 = min(x0 + 9, x1 - 4), min(z0 + 8, z1 - 4)
    if bx1 > bx0 + 2 and bz1 > bz0 + 2:
        w.fill(bx0, y + 1, bz0, bx1, y + 4, bz1, SLATE)
        w.fill(bx0, y + 5, bz0, bx1, y + 5, bz1, accent or "charcoal_cladding")
        w.door(bx1, y + 1, (bz0 + bz1) // 2, "east", "steel_door")

    # HVAC condenser banks & ducting
    hx0 = x1 - min(10, bw // 3)
    hz0 = z0 + 3
    for i in range(hx0, x1 - 2, 3):
        w.fill(i, y + 1, hz0, i + 1, y + 2, hz0 + 2, "slate_panel")
        if chance(0.65):
            w.set(i, y + 3, hz0 + 1, "air_duct")

    # Optional green rooftop sky-garden terrace!
    if green_roof and bw >= 16 and bd >= 14:
        gx0, gz0 = x0 + 3, z1 - min(10, bd // 2)
        gx1, gz1 = min(x1 - 4, x0 + bw // 2 + 4), z1 - 3
        if gx1 > gx0 + 3 and gz1 > gz0 + 2:
            w.fill(gx0, y, gz0, gx1, y, gz1, "timber_slats")
            planter_bed(gx0 + 1, gz0 + 1, gx1 - 1, gz1 - 1, y=y + 1, trees=1 if (gx1 - gx0 >= 7) else 0, autumn=chance(0.45))

    # Optional modern skylights
    if skylights and bw >= 22 and bd >= 20:
        sx0, sx1 = x0 + bw // 3, x0 + (2 * bw) // 3
        sz0, sz1 = z0 + bd // 2 - 2, z0 + bd // 2 + 2
        w.fill(sx0, y, sz0, sx1, y, sz1, GLASS_TEAL)
        w.walls(sx0 - 1, y + 1, sz0 - 1, sx1 + 1, y + 1, sz1 + 1, "charcoal_cladding")
        w.clear(sx0, y + 1, sz0, sx1, y + 1, sz1)

    # Optional modern cylindrical mechanical tank instead of rustic wood water tower
    if water_tower and bw >= 18 and bd >= 18:
        tx, tz = x0 + 5, z1 - 5
        for ax in (tx - 1, tx + 1):
            for az in (tz - 1, tz + 1):
                w.fill(ax, y + 1, az, ax, y + 3, az, state("steel_beam", axis="y"))
        w.fill(tx - 2, y + 4, tz - 2, tx + 2, y + 7, tz + 2, SLATE)
        w.fill(tx - 1, y + 8, tz - 1, tx + 1, y + 8, tz + 1, "charcoal_cladding")

    # Optional communications mast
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
                    w.set(hx + a, y, hz + b, YSTRIPE)
                elif d < 5.7:
                    w.set(hx + a, y, hz + b, "dark_asphalt")
        w.fill(hx - 3, y, hz - 3, hx - 3, y, hz + 3, STRIPE)
        w.fill(hx + 3, y, hz - 3, hx + 3, y, hz + 3, STRIPE)
        w.fill(hx - 3, y, hz, hx + 3, y, hz, STRIPE)
        for dx, dz in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
            w.set(hx + dx, y + 1, hz + dz, state("work_light", facing="north"))


def add_modern_canopy_and_balconies(x0, z0, x1, z1, floors, tall=5, sides=("south", "east"),
                                    accent="accent_teal", balcony_mat="charcoal_cladding"):
    """Modern ground-floor timber-slat & accent canopies with sleek protruding upper balconies."""
    canopy_slab = "timber_slats_slab"
    for side in sides:
        if side in ("north", "south"):
            z_edge = z0 - 1 if side == "north" else z1 + 1
            for x in range(x0 + 3, x1 - 3, 6):
                w.fill(x, G + 3, z_edge, min(x + 4, x1 - 2), G + 3, z_edge, state(canopy_slab, type="top", waterlogged=False))
                if chance(0.45):
                    w.set(x, G + 3, z_edge, accent)
            for k in range(1, floors):
                by = G + k * tall
                for x in range(x0 + 5, x1 - 5, 10):
                    w.fill(x, by - 1, z_edge, x + 3, by - 1, z_edge, balcony_mat)
                    rail(x, z_edge, x + 3, z_edge, by, "south" if side == "north" else "north")
        else:
            x_edge = x0 - 1 if side == "west" else x1 + 1
            for z in range(z0 + 3, z1 - 3, 6):
                w.fill(x_edge, G + 3, z, x_edge, G + 3, min(z + 4, z1 - 2), state(canopy_slab, type="top", waterlogged=False))
                if chance(0.45):
                    w.set(x_edge, G + 3, z, accent)
            for k in range(1, floors):
                by = G + k * tall
                for z in range(z0 + 5, z1 - 5, 10):
                    w.fill(x_edge, by - 1, z, x_edge, by - 1, z + 3, balcony_mat)
                    rail(x_edge, z, x_edge, z + 3, by, "east" if side == "west" else "west")


def bus_shelter(x, z, facing="east", accent="accent_teal"):
    """Sleek modern glass & charcoal steel transit bus shelter with timber slat bench and sign accent."""
    global BUS_SHELTER_COUNT
    if facing in ("east", "west"):
        w.fill(x, G, z, x + 2, G + 3, z + 6, "air")
        for dx, dz in ((0, 0), (2, 0), (0, 6), (2, 6)):
            w.fill(x + dx, G, z + dz, x + dx, G + 2, z + dz, state("steel_beam", axis="y"))
        bx = x if facing == "east" else x + 2
        w.fill(bx, G, z + 1, bx, G + 2, z + 5, "curtain_glass_smoke")
        w.fill(x, G + 3, z, x + 2, G + 3, z + 6, "charcoal_cladding")
        w.fill(x + 1, G + 3, z + 1, x + 1, G + 3, z + 5, accent)
        prop(x + 1, G, z + 3, "park_bench", facing)
        prop(x + 1, G, z + 6, "trash_bin", facing)
    else:
        w.fill(x, G, z, x + 6, G + 3, z + 2, "air")
        for dx, dz in ((0, 0), (6, 0), (0, 2), (6, 2)):
            w.fill(x + dx, G, z + dz, x + dx, G + 2, z + dz, state("steel_beam", axis="y"))
        bz = z if facing == "south" else z + 2
        w.fill(x + 1, G, bz, x + 5, G + 2, bz, "curtain_glass_smoke")
        w.fill(x, G + 3, z, x + 6, G + 3, z + 2, "charcoal_cladding")
        w.fill(x + 1, G + 3, z + 1, x + 5, G + 3, z + 1, accent)
        prop(x + 3, G, z + 1, "park_bench", facing)
        prop(x + 6, G, z + 1, "trash_bin", facing)
    BUS_SHELTER_COUNT += 1


# ---------------------------------------------------------------------------
# Road network, curved diagonal boulevard, planted medians & central plaza
# ---------------------------------------------------------------------------

def blvd_center_x(z):
    """Smooth S-curved diagonal boulevard X center from SW (68, 438) through (232, 236) to NE (408, 48)."""
    t = (z - 48.0) / (438.0 - 48.0)
    return 408.0 + (68.0 - 408.0) * t + 26.0 * math.sin(t * math.pi * 2.0 - 0.5)


def road_network(x, z):
    """Crisp dark asphalt roads, bright limestone curbs, white crosswalks, yellow centerlines & planted medians."""
    ys = np.arange(w.low, w.low + w.h)[None, :, None]

    # 1. Curved diagonal grand boulevard ("Varga Ave")
    t = (z - 48.0) / (438.0 - 48.0)
    cx = 408.0 + (68.0 - 408.0) * t + 26.0 * np.sin(t * math.pi * 2.0 - 0.5)
    dx = np.abs(x - cx)
    diag_road = (dx <= 6.2) & ((INSIDE_MASK) | ((z >= 26) & (z <= L - 27)))
    w.paint((ys == G - 1) & diag_road[:, None, :], DARK_ROAD)
    diag_curb = (dx > 6.2) & (dx <= 7.2) & INSIDE_MASK
    w.a[(ys == G - 1) & diag_curb[:, None, :]] = w.id(CURB)
    plaza_dist = np.hypot(x - CX, z - CZ)
    stripe_mask = (dx <= 0.6) & ((z % 9) < 5) & (plaza_dist > 30) & INSIDE_MASK
    w.a[(ys == G - 1) & stripe_mask[:, None, :]] = w.id(YSTRIPE)

    # 2. East Boulevard (z=229..241)
    w.fill(260, G - 1, 229, W - 1, G - 1, 241, DARK_ROAD)
    for px in range(268, W - 16, 9):
        w.fill(px, G - 1, 235, px + 4, G - 1, 235, YSTRIPE)
    for cz in (228, 242):
        for px in range(262, W - 26):
            if not (348 <= px <= 358):
                w.set(px, G - 1, cz, CURB)

    # 3. West Avenue (z=230..242)
    w.fill(0, G - 1, 230, 204, G - 1, 242, DARK_ROAD)
    for px in range(18, 198, 9):
        w.fill(px, G - 1, 236, px + 4, G - 1, 236, YSTRIPE)
    for cz in (229, 243):
        for px in range(28, 204):
            if not (118 <= px <= 139):
                w.set(px, G - 1, cz, CURB)

    # 4. North Avenue (x=226..238)
    w.fill(226, G - 1, 0, 238, G - 1, 210, DARK_ROAD)
    for pz in range(18, 204, 9):
        w.fill(232, G - 1, pz, 232, G - 1, pz + 4, YSTRIPE)
    for cx_curb in (225, 239):
        for pz in range(28, 210):
            if not (122 <= pz <= 144):
                w.set(cx_curb, G - 1, pz, CURB)

    # 5. South Avenue (x=222..232)
    w.fill(222, G - 1, 262, 232, G - 1, L - 1, DARK_ROAD)
    for pz in range(270, L - 18, 9):
        w.fill(227, G - 1, pz, 227, G - 1, pz + 4, YSTRIPE)
    for cx_curb in (221, 233):
        for pz in range(264, L - 26):
            if not (332 <= pz <= 366):
                w.set(cx_curb, G - 1, pz, CURB)

    # 6. Offset Secondary Cross Streets
    w.fill(44, G - 1, 123, 226, G - 1, 131, DARK_ROAD)
    w.fill(238, G - 1, 136, 442, G - 1, 143, DARK_ROAD)
    w.fill(44, G - 1, 357, 222, G - 1, 365, DARK_ROAD)
    w.fill(232, G - 1, 333, 424, G - 1, 341, DARK_ROAD)
    # Subtle lane dashes & limestone curbs on cross streets
    for px in range(52, 220, 10):
        w.fill(px, G - 1, 127, px + 3, G - 1, 127, STRIPE)
        w.fill(px, G - 1, 361, px + 3, G - 1, 361, STRIPE)
        w.set(px, G - 1, 122, CURB)
        w.set(px, G - 1, 132, CURB)
    for px in range(244, 434, 10):
        w.fill(px, G - 1, 139, px + 3, G - 1, 139, STRIPE)
    for px in range(238, 418, 10):
        w.fill(px, G - 1, 337, px + 3, G - 1, 337, STRIPE)

    # 7. Offset North-South Secondary Arterials
    w.fill(119, G - 1, 48, 127, G - 1, 230, DARK_ROAD)
    w.fill(130, G - 1, 242, 138, G - 1, 434, DARK_ROAD)
    w.fill(349, G - 1, 56, 357, G - 1, 404, DARK_ROAD)
    for pz in range(56, 224, 10):
        w.fill(123, G - 1, pz, 123, G - 1, pz + 3, STRIPE)
    for pz in range(64, 396, 10):
        w.fill(353, G - 1, pz, 353, G - 1, pz + 3, STRIPE)

    # Crisp white zebra crosswalks at central plaza & major intersections
    for pz in (208, 209, 210, 262, 263, 264):
        for px in range(226, 239, 2):
            w.set(px, G - 1, pz, STRIPE)
    for px in (202, 203, 204, 259, 260, 261):
        for pz in range(229, 242, 2):
            w.set(px, G - 1, pz, STRIPE)
    # Secondary crosswalks
    for pz in (122, 132, 356, 366):
        for px in range(120, 127, 2):
            w.set(px, G - 1, pz, STRIPE)
    for px in (225, 239):
        for pz in range(124, 131, 2):
            w.set(px, G - 1, pz, STRIPE)
    for pz in (135, 144, 332, 342):
        for px in range(350, 357, 2):
            w.set(px, G - 1, pz, STRIPE)

    # Planted central medians on the wide main avenues (raised limestone curb + lush turf + ornamental shrubs & small trees!)
    # North Ave medians (x=232)
    for z0, z1 in ((52, 92), (104, 118), (150, 192)):
        w.fill(231, G - 1, z0, 233, G - 1, z1, CURB)
        w.fill(232, G - 1, z0 + 1, 232, G - 1, z1 - 1, "ornamental_grass")
        for mz in range(z0 + 2, z1 - 1, 3):
            w.set(232, G, mz, "lush_hedge")
        mid_z = (z0 + z1) // 2
        park_tree(232, G, mid_z, autumn=(z0 % 2 == 0), tall=6)

    # East Blvd medians (z=235)
    for x0, x1 in ((280, 316), (370, 412)):
        w.fill(x0, G - 1, 234, x1, G - 1, 236, CURB)
        w.fill(x0 + 1, G - 1, 235, x1 - 1, G - 1, 235, "ornamental_grass")
        for mx in range(x0 + 2, x1 - 1, 3):
            w.set(mx, G, 235, "lush_hedge")
        park_tree((x0 + x1) // 2, G, 235, autumn=(x0 > 320), tall=6)

    # West Ave medians (z=236)
    for x0, x1 in ((64, 102), (152, 188)):
        w.fill(x0, G - 1, 235, x1, G - 1, 237, CURB)
        w.fill(x0 + 1, G - 1, 236, x1 - 1, G - 1, 236, "ornamental_grass")
        for mx in range(x0 + 2, x1 - 1, 3):
            w.set(mx, G, 236, "lush_hedge")
        park_tree((x0 + x1) // 2, G, 236, autumn=(x0 < 100), tall=6)


def central_plaza():
    """Lush modern Memorial Plaza (radius 28) with granite paver grid, fountain, modern kiosks, trees & seating."""
    for a in range(-29, 30):
        for b in range(-29, 30):
            d = math.hypot(a, b)
            px, pz = CX + a, CZ + b
            if 18.0 <= d <= 28.0:
                w.set(px, G - 1, pz, "limestone_curb" if ((a + b) % 6 == 0) else "granite_paver")
                w.clear(px, G, pz, px, G + 12, pz)
                if 26.2 <= d <= 27.6 and (abs(a) > 7 and abs(b) > 7):
                    w.set(px, G, pz, "limestone_curb")
            elif 16.0 <= d < 18.0:
                if abs(a) <= 5 or abs(b) <= 5 or abs(abs(a) - abs(b)) <= 3:
                    w.set(px, G - 1, pz, "limestone_curb")
                else:
                    w.set(px, G - 1, pz, "ornamental_grass")
                    w.set(px, G, pz, "lush_hedge")
            elif d < 16.0:
                w.set(px, G - 1, pz, "limestone_curb" if ((a + b) % 4 == 0) else "granite_paver")
                w.clear(px, G, pz, px, G + 14, pz)

    # Radial slate walkways across the plaza
    for k in range(-28, 29):
        for t in (-2, -1, 0, 1, 2):
            w.set(CX + k, G - 1, CZ + t, "slate_panel" if abs(t) == 2 else "granite_paver")
            w.set(CX + t, G - 1, CZ + k, "slate_panel" if abs(t) == 2 else "granite_paver")

    # Modern circular stone fountain & sleek glass/steel memorial sculpture
    for a in range(-8, 9):
        for b in range(-8, 9):
            d = math.hypot(a, b)
            px, pz = CX + a, CZ + b
            if 6.2 <= d <= 7.8:
                w.set(px, G, pz, "limestone_curb")
                w.set(px, G - 1, pz, "slate_panel")
            elif d < 6.2:
                w.set(px, G - 1, pz, "curtain_glass_teal")
                w.set(px, G, pz, "water[level=0]")
    w.fill(CX - 2, G, CZ - 2, CX + 2, G + 2, CZ + 2, CIVIC_STONE)
    w.fill(CX - 1, G + 3, CZ - 1, CX + 1, G + 9, CZ + 1, "architectural_white")
    w.set(CX, G + 10, CZ, "curtain_glass_teal")
    w.set(CX, G + 11, CZ, state("work_light", facing="north"))

    # Lush canopy ring framing the fountain quadrants
    for a, b, aut in ((-14, -14, True), (14, -14, False), (-14, 14, False), (14, 14, True),
                      (-21, -9, False), (21, -9, True), (-21, 9, True), (21, 9, False),
                      (-9, -21, False), (9, -21, True), (-9, 21, True), (9, 21, False)):
        w.fill(CX + a - 1, G, CZ + b - 1, CX + a + 1, G, CZ + b + 1, "limestone_curb")
        w.set(CX + a, G, CZ + b, "ornamental_grass")
        park_tree(CX + a, G + 1, CZ + b, autumn=aut, tall=int(w.r.integers(6, 9)))

    # 4 corner modern coffee / transit kiosks with distinct contemporary accent roofs & timber slats
    for kx, kz, acc in ((CX - 24, CZ - 24, "accent_teal"), (CX + 18, CZ - 24, "accent_amber"),
                        (CX - 24, CZ + 18, "accent_coral"), (CX + 18, CZ + 18, "accent_navy")):
        w.fill(kx, G - 1, kz, kx + 6, G - 1, kz + 6, "granite_paver")
        w.walls(kx, G, kz, kx + 6, G + 3, kz + 6, "charcoal_cladding")
        w.fill(kx, G + 1, kz, kx + 6, G + 2, kz + 6, "curtain_glass_smoke")
        w.clear(kx + 1, G, kz + 1, kx + 5, G + 2, kz + 5)
        w.fill(kx - 1, G + 4, kz - 1, kx + 7, G + 4, kz + 7, acc)
        w.fill(kx, G + 3, kz, kx + 6, G + 3, kz + 6, "timber_slats")
        opening(kx + 2, kz + 6 if kz < CZ else kz, kx + 4, kz + 6 if kz < CZ else kz, 3, G)
        opening(kx + 6 if kx < CX else kx, kz + 2, kx + 6 if kx < CX else kx, kz + 4, 3, G)
        scatter(kx + 1, kz + 1, kx + 5, kz + 5, G, ["shelf", "wooden_crate", "cardboard_boxes", "cash_register"], 3)

    # Modern benches & café seating
    for a, b, face in ((-11, -11, "south"), (11, -11, "south"), (-11, 11, "north"), (11, 11, "north")):
        prop(CX + a, G, CZ + b, "park_bench", face)
        prop(CX + a + 2, G, CZ + b, "trash_bin", face)
        prop(CX + a - 3, G, CZ + b + 1, "dining_table", face)
        prop(CX + a - 4, G, CZ + b + 1, "wooden_chair", "east")
        prop(CX + a - 2, G, CZ + b + 1, "wooden_chair", "west")

    # Modern city transit bus stopped on SW flank
    bx, bz = CX - 13, CZ + 6
    w.fill(bx, G, bz, bx + 11, G, bz + 3, "charcoal_cladding")
    w.fill(bx, G + 1, bz, bx + 11, G + 2, bz + 3, "accent_teal")
    w.clear(bx + 1, G + 1, bz + 1, bx + 10, G + 2, bz + 2)
    w.fill(bx + 1, G + 3, bz, bx + 10, G + 3, bz + 3, "architectural_white")
    for px in range(bx + 2, bx + 10, 2):
        w.set(px, G + 2, bz, "curtain_glass_smoke")
        w.set(px, G + 2, bz + 3, "curtain_glass_smoke")
    w.clear(bx + 5, G + 1, bz, bx + 7, G + 2, bz + 3)

    # Bollards & tactical cover around plaza perimeter
    for px, pz, face in ((CX - 13, CZ - 5, "east"), (CX + 13, CZ - 5, "west"), (CX + 10, CZ + 12, "north")):
        w.vehicle(pick(["burnt_car", "abandoned_car", "van_wreck"]), px, G, pz, face)
    for px, pz, face in ((CX - 5, CZ - 19, "north"), (CX + 3, CZ - 19, "north"),
                         (CX - 5, CZ + 19, "south"), (CX + 3, CZ + 19, "south"),
                         (CX - 19, CZ - 4, "west"), (CX + 19, CZ + 3, "east")):
        w.fill(px, G, pz, px + 2, G, pz, state("concrete_barrier", facing=face))

    ROOMS.append(("memorial plaza", CX, G, CZ + 12))


def raised_viaduct():
    """Elevated modern concrete highway viaduct running along the western edge with piers, barriers & ramps."""
    x0, x1 = 28, 39
    z0, z1 = 104, 386
    w.fill(x0, VIADUCT_Y - 1, z0, x1, VIADUCT_Y - 1, z1, DARK_ROAD)
    w.fill(x0, VIADUCT_Y - 2, z0, x1, VIADUCT_Y - 2, z1, SLATE)
    for pz in range(z0 + 8, z1 - 8, 9):
        w.fill(33, VIADUCT_Y - 1, pz, 34, VIADUCT_Y - 1, pz + 4, YSTRIPE)
    w.fill(x0, VIADUCT_Y, z0, x0, VIADUCT_Y + 1, z1, "limestone_curb")
    w.fill(x1, VIADUCT_Y, z0, x1, VIADUCT_Y + 1, z1, "limestone_curb")
    for pz in range(z0 + 12, z1 - 10, 22):
        w.fill(x0 + 1, G, pz, x0 + 2, VIADUCT_Y - 3, pz + 2, "slate_panel")
        w.fill(x1 - 2, G, pz, x1 - 1, VIADUCT_Y - 3, pz + 2, "slate_panel")
    for pz in range(z0 + 16, z1 - 12, 26):
        w.fill(x1, VIADUCT_Y + 2, pz, x1, VIADUCT_Y + 5, pz, state("lamp_post", facing="north"))
        w.set(x1, VIADUCT_Y + 6, pz, state("street_lamp" if chance(0.65) else "broken_street_lamp", facing="west"))
    for end_z, way in ((z0 - 1, "north"), (z1 + 1, "south")):
        w.flight(31, VIADUCT_Y - 8, end_z + (-7 if way == "north" else 7),
                 "south" if way == "north" else "north", 8, 5, "limestone_curb_stairs", "limestone_curb")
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
    w.fill(x0, GARAGE_Y - 1, z0, x1, GARAGE_Y - 1, z1, DARK_ROAD)
    w.fill(x0 - 1, GARAGE_Y + 5, z0 - 1, x1 + 1, G - 2, z1 + 1, CONCRETE)

    for px in range(x0 + 8, x1 - 7):
        if px % 8 < 4:
            w.set(px, GARAGE_Y - 1, CZ, YSTRIPE)
    for pz in (198, 218, 256, 278):
        for px in range(x0 + 10, x1 - 10, 6):
            w.fill(px, GARAGE_Y - 1, pz, px, GARAGE_Y - 1, pz + 6, STRIPE)

    for px in range(x0 + 12, x1 - 8, 14):
        for pz in range(z0 + 12, z1 - 8, 14):
            if abs(pz - CZ) <= 6:
                continue
            w.fill(px, GARAGE_Y, pz, px + 1, GARAGE_Y + 4, pz + 1, SLATE)

    lamps(x0 + 6, z0 + 6, x1 - 6, z1 - 6, GARAGE_Y + 4, 11, 0.52, "east")

    def metro_canopy(cx0, cz0, cx1, cz1, face):
        """Sleek modern charcoal/teal glass subway headhouse."""
        w.fill(cx0, G + 4, cz0, cx1, G + 4, cz1, "charcoal_cladding")
        w.fill(cx0 + 1, G + 4, cz0 + 1, cx1 - 1, G + 4, cz1 - 1, "curtain_glass_teal")
        for sx in (cx0, cx1):
            for sz in (cz0, cz1):
                w.fill(sx, G, sz, sx, G + 3, sz, state("steel_beam", axis="y"))
        if face in ("north", "south"):
            z_closed = cz1 if face == "north" else cz0
            w.fill(cx0, G, z_closed, cx1, G + 3, z_closed, "curtain_glass_smoke")
        else:
            x_closed = cx1 if face == "west" else cx0
            w.fill(x_closed, G, cz0, x_closed, G + 3, cz1, "curtain_glass_smoke")
        w.set((cx0 + cx1) // 2, G + 3, (cz0 + cz1) // 2, state("work_light", facing="north"))

    # North metro ramp (west sidewalk x=218..221)
    p0, p1 = descent(221, 160, "south", G, GARAGE_Y, 4)
    passage(p0 - 3, p1, p0, z0 + 2, GARAGE_Y, 4, lit=0.45)
    w.clear(p0 - 3, GARAGE_Y + 1, p1 - 1, p0, GARAGE_Y + 4, p1 - 1)
    w.clear(p0 - 3, GARAGE_Y, p1, p0, GARAGE_Y + 4, z0 + 3)
    w.clear(p0 - 3, G, 159, p0, G + 3, 162)
    rail(p0 - 4, 159, p0 - 4, 170, G, "east")
    rail(p0 + 1, 159, p0 + 1, 170, G, "west")
    metro_canopy(p0 - 4, 159, p0 + 1, 170, "north")

    # South metro ramp (east sidewalk x=236..239)
    s0, s1 = descent(236, 320, "north", G, GARAGE_Y, 4)
    passage(s0, z1 - 2, s0 + 3, s1, GARAGE_Y, 4, lit=0.45)
    w.clear(s0, GARAGE_Y + 1, s1 + 1, s0 + 3, GARAGE_Y + 4, s1 + 1)
    w.clear(s0, GARAGE_Y, z1 - 3, s0 + 3, GARAGE_Y + 4, s1)
    w.clear(s0, G, 318, s0 + 3, G + 3, 321)
    rail(s0 - 1, 310, s0 - 1, 321, G, "east")
    rail(s0 + 4, 310, s0 + 4, 321, G, "west")
    metro_canopy(s0 - 1, 310, s0 + 4, 321, "south")

    # West stairs
    w0, w1 = descent(138, 224, "east", G, GARAGE_Y, 3)
    passage(w0, 224, x0 + 2, 226, GARAGE_Y, 4, lit=0.40)
    w.clear(w0 - 1, GARAGE_Y + 1, 224, w0 - 1, GARAGE_Y + 4, 226)
    w.clear(w0, GARAGE_Y, 224, x0 + 3, GARAGE_Y + 4, 226)
    w.clear(136, G, 224, 139, G + 3, 226)
    rail(137, 223, 148, 223, G, "south")
    rail(137, 227, 148, 227, G, "north")
    metro_canopy(137, 223, 148, 227, "west")

    # East stairs
    e0, e1 = descent(332, 250, "west", G, GARAGE_Y, 3)
    passage(x1 - 2, 248, e0, 250, GARAGE_Y, 4, lit=0.40)
    w.clear(e0 + 1, GARAGE_Y + 1, 248, e0 + 1, GARAGE_Y + 4, 250)
    w.clear(x1 - 3, GARAGE_Y, 248, e0, GARAGE_Y + 4, 250)
    w.clear(331, G, 248, 334, G + 3, 250)
    rail(322, 247, 333, 247, G, "south")
    rail(322, 251, 333, 251, G, "north")
    metro_canopy(322, 247, 333, 251, "east")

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
# Modern Landmark & District Architecture (ZERO red brick!)
# ---------------------------------------------------------------------------

def modern_skyscraper_shaft(x0, z0, x1, z1, base_y, top_y, palette_idx=0, stepped=True, spire_h=14, helipad=False):
    """Sleek modern curtain-wall skyscraper with crisp vertical mullions, horizontal spandrels & accent crown."""
    wall_block, glass_pal, frame_mat, accent_mat, _ = TOWER_PALETTES[palette_idx % len(TOWER_PALETTES)]
    is_glass_wall = wall_block.startswith("curtain_glass")
    # Shell
    w.walls(x0, base_y, z0, x1, top_y, z1, wall_block)
    w.clear(x0 + 1, base_y, z0 + 1, x1 - 1, top_y - 1, z1 - 1)
    # Corner piers
    for cx_c in (x0, x1):
        for cz_c in (z0, z1):
            w.fill(cx_c, base_y, cz_c, cx_c, top_y, cz_c, frame_mat)
    # If masonry/precast tower, carve rhythmic modern floor-to-ceiling window bands
    if not is_glass_wall:
        for y in range(base_y + 2, top_y - 1, 4):
            for px in range(x0 + 2, x1 - 1, 3):
                w.fill(px, y, z0, min(px + 1, x1 - 1), y + 2, z0, glass_pal)
                w.fill(px, y, z1, min(px + 1, x1 - 1), y + 2, z1, glass_pal)
            for pz in range(z0 + 2, z1 - 1, 3):
                w.fill(x0, y, pz, x0, y + 2, min(pz + 1, z1 - 1), glass_pal)
                w.fill(x1, y, pz, x1, y + 2, min(pz + 1, z1 - 1), glass_pal)
    else:
        # Vertical anodized mullions on glass curtain walls
        for px in range(x0 + 4, x1 - 1, 4):
            w.fill(px, base_y, z0, px, top_y, z0, frame_mat)
            w.fill(px, base_y, z1, px, top_y, z1, frame_mat)
        for pz in range(z0 + 4, z1 - 1, 4):
            w.fill(x0, base_y, pz, x0, top_y, pz, frame_mat)
            w.fill(x1, base_y, pz, x1, top_y, pz, frame_mat)
    # Floor spandrels every 5 blocks + accent mechanical band every 35 blocks
    for y in range(base_y + 5, top_y, 5):
        spandrel = accent_mat if ((y - base_y) % 35 == 0) else frame_mat
        w.walls(x0, y, z0, x1, y, z1, spandrel)
    w.fill(x0, top_y, z0, x1, top_y, z1, "roof_gravel")

    if helipad:
        rooftop_details(x0, z0, x1, z1, top_y, helipad=True, skylights=False, parapet_mat="charcoal_cladding", accent=accent_mat)
        mx, mz = x0 + 3, z0 + 3
        w.fill(mx, top_y + 1, mz, mx, top_y + spire_h, mz, state("steel_beam", axis="y"))
        w.set(mx, top_y + spire_h + 1, mz, state("emergency_light", facing="north"))
    elif stepped and (x1 - x0) >= 16 and (z1 - z0) >= 16:
        s1 = top_y + 1
        w.walls(x0, s1, z0, x1, s1, z1, accent_mat)
        w.walls(x0 + 2, s1, z0 + 2, x1 - 2, s1 + 12, z1 - 2, glass_pal)
        for cx_c in (x0 + 2, x1 - 2):
            for cz_c in (z0 + 2, z1 - 2):
                w.fill(cx_c, s1, cz_c, cx_c, s1 + 12, cz_c, frame_mat)
        for y in (s1 + 4, s1 + 8, s1 + 12):
            w.walls(x0 + 2, y, z0 + 2, x1 - 2, y, z1 - 2, frame_mat)
        cap = s1 + 13
        w.fill(x0 + 2, cap - 1, z0 + 2, x1 - 2, cap - 1, z1 - 2, "roof_gravel")
        w.walls(x0 + 5, cap, z0 + 5, x1 - 5, cap + 6, z1 - 5, accent_mat)
        w.fill(x0 + 5, cap + 6, z0 + 5, x1 - 5, cap + 6, z1 - 5, "charcoal_cladding")
        mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
        w.fill(mx, cap + 7, mz, mx, cap + 7 + spire_h, mz, state("steel_beam", axis="y"))
        w.set(mx, cap + 8 + spire_h, mz, state("emergency_light", facing="north"))
    else:
        rooftop_details(x0, z0, x1, z1, top_y, mast=True, skylights=False, green_roof=True,
                        parapet_mat=frame_mat, accent=accent_mat)


def twin_corporate_spire():
    """Center-east landmark: asymmetric teal & blue curtain-wall glass skyscrapers on a timber-slat podium with sky-garden terrace."""
    x0, z0, x1, z1 = 276, 152, 340, 220
    # Modern podium lobby with warm timber slat & architectural white base
    w.fill(x0, G - 1, z0, x1, G - 1, z1, "granite_paver")
    w.clear(x0, G, z0, x1, G + 12, z1)
    w.walls(x0, G, z0, x1, G + 12, z1, LIMESTONE)
    for px in range(x0 + 2, x1 - 1, 5):
        w.fill(px, G + 1, z0, px + 3, G + 5, z0, GLASS_TEAL)
        w.fill(px, G + 1, z1, px + 3, G + 5, z1, GLASS_TEAL)
        w.fill(px, G + 7, z0, px + 3, G + 10, z0, GLASS_TEAL)
        w.fill(px, G + 7, z1, px + 3, G + 10, z1, GLASS_TEAL)
    for pz in range(z0 + 2, z1 - 1, 5):
        w.fill(x0, G + 1, pz, x0, G + 5, pz + 3, GLASS_TEAL)
        w.fill(x1, G + 1, pz, x1, G + 5, pz + 3, GLASS_TEAL)
        w.fill(x0, G + 7, pz, x0, G + 10, pz + 3, GLASS_TEAL)
        w.fill(x1, G + 7, pz, x1, G + 10, pz + 3, GLASS_TEAL)
    # Warm timber slat lobby accent band & canopy
    w.walls(x0, G + 6, z0, x1, G + 6, z1, TIMBER)
    opening(x0, 180, x0, 192, 5, G)
    opening(302, z1, 314, z1, 5, G)
    opening(x1, 182, x1, 190, 5, G)
    w.fill(x0 - 5, G + 5, 178, x0 - 1, G + 5, 194, "charcoal_cladding")
    w.fill(x0 - 5, G + 5, 180, x0 - 2, G + 5, 192, "timber_slats")
    for pz in (179, 193):
        w.fill(x0 - 5, G, pz, x0 - 5, G + 4, pz, state("steel_beam", axis="y"))

    # 2nd-floor atrium gallery
    w.fill(x0 + 1, G + 6, z0 + 1, x1 - 1, G + 6, z1 - 1, "granite_paver")
    w.clear(x0 + 13, G + 6, z0 + 13, x1 - 13, G + 6, z1 - 13)
    rail(x0 + 13, z0 + 13, x1 - 13, z0 + 13, G + 7, "south")
    rail(x0 + 13, z1 - 13, x1 - 13, z1 - 13, G + 7, "north")
    rail(x0 + 13, z0 + 13, x0 + 13, z1 - 13, G + 7, "east")
    rail(x1 - 13, z0 + 13, x1 - 13, z1 - 13, G + 7, "west")
    w.flight(x0 + 4, G, z0 + 10, "south", 7, 3, "limestone_curb_stairs", "limestone_curb")
    w.clear(x0 + 4, G + 7, z0 + 13, x0 + 6, G + 9, z0 + 18)

    # Podium roof sky-garden terrace at G+13!
    w.fill(x0, G + 13, z0, x1, G + 13, z1, "roof_gravel")
    w.walls(x0, G + 14, z0, x1, G + 14, z1, "charcoal_cladding")
    planter_bed(x0 + 3, z1 - 12, x0 + 20, z1 - 3, y=G + 14, trees=2, autumn=True)
    planter_bed(x1 - 18, z0 + 3, x1 - 3, z0 + 12, y=G + 14, trees=2, autumn=False)

    against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, OFFICE, 30)
    against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G + 7, OFFICE, 24)
    lamps(x0 + 4, z0 + 4, x1 - 4, z1 - 4, G + 5, 8, 0.65, "east")
    lamps(x0 + 4, z0 + 4, x1 - 4, z1 - 4, G + 12, 8, 0.55, "north")

    # Twin supertall shafts: North Wing (teal glass + white + helipad), South Flagship (blue glass + charcoal + stepped crown)
    modern_skyscraper_shaft(280, 156, 308, 184, G + 14, G + 136, palette_idx=0, stepped=False, spire_h=24, helipad=True)
    modern_skyscraper_shaft(308, 186, 336, 214, G + 14, G + 168, palette_idx=1, stepped=True, spire_h=24, helipad=False)

    # Two sleek glass skybridges between the twin towers
    for by_off in (56, 108):
        w.fill(304, G + by_off, 182, 314, G + by_off, 190, "charcoal_cladding")
        w.fill(304, G + by_off + 4, 182, 314, G + by_off + 4, 190, "charcoal_cladding")
        for px in (304, 314):
            w.fill(px, G + by_off + 1, 182, px, G + by_off + 3, 190, GLASS_TEAL)

    ROOMS.extend([("twin spire lobby", 308, G, 186), ("twin spire gallery", 284, G + 7, 186)])


def brutalist_civic_bank():
    """Modern Civic Bank & Exchange: warm architectural limestone colonnade, recessed blue glass atrium, rooftop terrace."""
    x0, z0, x1, z1 = 366, 146, 436, 218
    w.fill(x0, G - 1, z0, x1, G, z1, CIVIC_STONE)
    w.clear(x0, G + 1, z0, x1, G + 15, z1)
    w.walls(x0 + 10, G + 1, z0, x1, G + 15, z1, CIVIC_STONE)
    w.fill(x0, G + 15, z0, x1, G + 16, z1, "roof_gravel")
    for pz in range(z0 + 2, z1 - 1, 8):
        w.fill(x0 + 1, G + 1, pz, x0 + 3, G + 14, pz + 2, "architectural_white")
    w.flight(x0 - 1, G, z0 + 14, "east", 1, z1 - z0 - 28, "limestone_curb_stairs", "limestone_curb")
    for pz in range(z0 + 8, z1 - 7, 8):
        w.fill(x0 + 10, G + 3, pz, x0 + 10, G + 12, pz + 4, GLASS_BLUE)
    opening(x0 + 10, 176, x0 + 10, 188, 6, G + 1)
    opening(396, z1, 406, z1, 5, G + 1)
    rooftop_details(x0, z0, x1, z1, G + 16, skylights=True, mast=True, green_roof=True,
                    parapet_mat="limestone_panel", accent="accent_navy")
    for px in (x0 + 24, x0 + 42):
        for pz in (z0 + 18, z1 - 18):
            w.fill(px, G + 1, pz, px + 2, G + 14, pz + 2, "architectural_white")
    against(x0 + 12, z0 + 2, x1 - 2, z1 - 2, G + 1, OFFICE, 14)
    lamps(x0 + 14, z0 + 6, x1 - 6, z1 - 6, G + 14, 10, 0.65, "north")
    ROOMS.append(("civic bank", 400, G + 1, 182))


def west_plaza_u_tower():
    """U-shaped modern slate & teal-glass mid-rise enclosing a lush green courtyard facing Memorial Plaza."""
    quarters(136, 152, 196, 176, 3, "slate_panel", OFFICE, ("south", "east", "west"))
    quarters(136, 176, 160, 218, 3, "architectural_white", OFFICE, ("east", "west"))
    quarters(136, 200, 196, 218, 2, "slate_panel", OFFICE, ("north", "east"))
    modern_skyscraper_shaft(142, 154, 190, 172, G + 16, G + 42, palette_idx=2, stepped=False, spire_h=10)
    # Lush courtyard inside the U
    w.fill(162, G - 1, 177, 195, G - 1, 199, "ornamental_grass")
    w.fill(168, G - 1, 183, 195, G - 1, 193, PLAZA_STONE)
    planter_bed(165, 178, 179, 184, y=G, trees=1, autumn=True)
    park_tree(186, G, 196, autumn=False, tall=7)
    park_tree(174, G, 195, autumn=False, tall=6)
    prop(178, G, 188, "park_bench", "south")
    ROOMS.append(("west plaza u-tower", 164, G, 164))


def south_tech_l_campus():
    """L-shaped smoked-glass & timber tech campus south-east of the plaza with green courtyard & sky-garden."""
    quarters(276, 260, 304, 322, 3, "charcoal_cladding", OFFICE, ("east", "west", "south"))
    quarters(304, 296, 340, 322, 2, "timber_slats", OFFICE, ("north", "south", "east"))
    rooftop_details(276, 260, 304, 322, G + 15, skylights=True, mast=True, green_roof=True,
                    parapet_mat="charcoal_cladding", accent="accent_teal")
    w.fill(305, G - 1, 262, 338, G - 1, 295, "ornamental_grass")
    w.fill(312, G - 1, 270, 332, G - 1, 288, PLAZA_STONE)
    park_tree(312, G, 268, autumn=False, tall=7)
    park_tree(332, G, 272, autumn=True, tall=6)
    park_tree(326, G, 288, autumn=False, tall=6)
    prop(320, G, 280, "park_bench", "north")
    ROOMS.append(("south tech campus", 290, G, 290))


def north_office_block():
    """Crisp architectural white mid-rise north of West Plaza U-Tower, connected via Skybridge A."""
    quarters(142, 62, 212, 112, 3, "architectural_white", OFFICE, ("south", "east", "west"))
    rooftop_details(142, 62, 212, 112, G + 15, water_tower=True, skylights=True, mast=True, green_roof=True,
                    parapet_mat="slate_panel", accent="accent_navy")
    add_modern_canopy_and_balconies(142, 62, 212, 112, 3, sides=("south", "east"), accent="accent_navy")
    ROOMS.append(("north office block", 176, G, 88))


def modern_apartments():
    """Contemporary limestone, sandstone, white & slate residential blocks with timber canopies, balconies & green roofs."""
    # NW Modern Residential Quarter (was red brick!)
    quarters(52, 140, 108, 212, 3, "limestone_panel", HOME, ("east", "south", "north"))
    add_modern_canopy_and_balconies(52, 140, 108, 212, 3, sides=("east", "south"), accent="accent_teal")
    rooftop_details(52, 140, 108, 212, G + 15, water_tower=True, green_roof=True, parapet_mat="charcoal_cladding", accent="accent_teal")
    ROOMS.append(("nw modern quarter", 80, G, 176))

    # SW Contemporary Sandstone & Slate staggered row
    quarters(52, 272, 114, 306, 2, "sandstone_panel", HOME, ("east", "north"))
    add_modern_canopy_and_balconies(52, 272, 114, 306, 2, sides=("east", "north"), accent="accent_amber")
    quarters(54, 314, 118, 348, 3, "architectural_white", HOME, ("east", "south"))
    add_modern_canopy_and_balconies(54, 314, 118, 348, 3, sides=("east", "south"), accent="accent_coral")
    rooftop_details(54, 314, 118, 348, G + 15, mast=True, green_roof=True, parapet_mat="slate_panel", accent="accent_coral")
    ROOMS.append(("sw apartments", 84, G, 330))

    # East Terrace Flats (L-shaped, limestone + timber)
    quarters(368, 254, 434, 286, 3, "sandstone_panel", HOME, ("west", "north", "south"))
    quarters(402, 286, 434, 322, 2, "timber_slats", HOME, ("west", "south"))
    opening(368, 268, 368, 274, 3, G)
    opening(396, 254, 404, 254, 3, G)
    add_modern_canopy_and_balconies(368, 254, 434, 286, 3, sides=("west", "south"), accent="accent_amber")
    rooftop_details(368, 254, 434, 286, G + 15, water_tower=True, green_roof=True, parapet_mat="charcoal_cladding")
    # Lush courtyard
    w.fill(368, G - 1, 287, 401, G - 1, 320, "ornamental_grass")
    w.fill(374, G - 1, 294, 396, G - 1, 314, PLAZA_STONE)
    park_tree(382, G, 304, autumn=True, tall=6)
    park_tree(394, G, 292, autumn=False, tall=7)
    ROOMS.append(("east terrace flats", 372, G, 271))

    # North-East Commercial Exchange (modern slate + glass)
    hall(254, 58, 332, 116, 10, SLATE, [("south", 288, 294, True), ("east", 84, 90, True)], OFFICE, JUNK, 48, windows=((3, 4),))
    rooftop_details(254, 58, 332, 116, G + 10, skylights=True, mast=True, green_roof=True,
                    parapet_mat="charcoal_cladding", accent="accent_teal")
    ROOMS.append(("ne commercial exchange", 292, G, 88))


def south_arcade_block():
    """South-Central modern corner block with covered timber-soffit arcade colonnade."""
    x0, z0, x1, z1 = 152, 376, 212, 428
    quarters(x0, z0 + 5, x1, z1, 3, "limestone_panel", HOME, ("north", "east", "west"))
    w.fill(x0, G + 4, z0, x1, G + 4, z0 + 5, "charcoal_cladding")
    w.fill(x0 + 1, G + 3, z0 + 1, x1 - 1, G + 3, z0 + 4, "timber_slats")
    w.fill(x0, G - 1, z0, x1, G - 1, z0 + 5, PLAZA_STONE)
    for px in range(x0 + 2, x1 - 1, 8):
        w.fill(px, G, z0, px + 1, G + 3, z0 + 1, "architectural_white")
    rooftop_details(x0, z0 + 5, x1, z1, G + 15, water_tower=True, green_roof=True,
                    parapet_mat="slate_panel", accent="accent_amber")
    ROOMS.append(("south arcade", 182, G, 400))


def construction_tower():
    """Half-built modern steel-and-glass high-rise tower with exposed floor plates, safety railings, staging yard & tower crane."""
    x0, z0, x1, z1 = 248, 352, 298, 408
    w.walls(x0 - 8, G, z0 - 6, x1 + 14, G + 2, z1 + 10, "chain_link_fence")
    opening(x0 - 8, z0 + 10, x0 - 8, z0 + 18, 3, G)
    opening(x0 + 16, z0 - 6, x0 + 24, z0 - 6, 3, G)
    w.fill(x0 - 7, G - 1, z0 - 5, x1 + 13, G - 1, z1 + 9, "packed_dirt")

    floors = 5
    step = 5
    for f in range(floors):
        fy = G + f * step
        ex1 = x1 - (14 if f == floors - 1 else 0)
        w.fill(x0, fy, z0, ex1, fy, z1, TOWER_SLAB)
        for px in range(x0, x1 + 1, 10):
            for pz in range(z0, z1 + 1, 10):
                if f == floors - 1 and px > ex1:
                    continue
                w.fill(px, fy + 1, pz, px + 1, fy + step - 1, pz + 1, "charcoal_cladding")
        if f >= 1:
            rail(x0, z0, ex1, z0, fy + 1, "south")
            rail(x0, z1, ex1, z1, fy + 1, "north")
            rail(x0, z0, x0, z1, fy + 1, "east")
    cx0, cz0 = x0 + 18, z0 + 20
    w.walls(cx0, G, cz0, cx0 + 10, G + floors * step + 8, cz0 + 10, "slate_panel")
    opening(cx0, cz0 + 3, cx0, cz0 + 7, 4, G)
    for f in range(3):
        fy = G + f * step
        w.flight(x0 + 6, fy, z0 + 8 + f * 6, "east", step, 3, "stained_concrete_stairs", "stained_concrete")

    # Iconic yellow/amber tower crane rising to G+58!
    tx, tz = x1 + 6, z0 + 6
    crane_top = G + 58
    for y in range(G, crane_top):
        for dx, dz in ((0, 0), (2, 0), (0, 2), (2, 2)):
            w.set(tx + dx, y, tz + dz, state("steel_beam", axis="y"))
        if y % 3 == 0:
            w.fill(tx, y, tz, tx + 2, y, tz + 2, "accent_amber")
    w.fill(tx - 1, crane_top - 4, tz - 1, tx + 3, crane_top - 1, tz + 3, "accent_amber")
    w.fill(tx - 1, crane_top - 3, tz, tx + 3, crane_top - 2, tz + 2, GLASS_SMOKE)
    jib_y = crane_top
    w.fill(tx - 46, jib_y, tz, tx + 18, jib_y, tz + 2, "accent_amber")
    w.fill(tx - 46, jib_y + 2, tz + 1, tx + 18, jib_y + 2, tz + 1, state("steel_beam", axis="x"))
    w.fill(tx + 12, jib_y - 2, tz - 1, tx + 18, jib_y, tz + 3, "charcoal_cladding")
    w.fill(tx - 32, G + 18, tz + 1, tx - 32, jib_y - 1, tz + 1, "thin_pipe")
    w.fill(tx - 33, G + 17, tz, tx - 31, G + 17, tz + 2, "steel_plate")
    w.fill(tx + 1, crane_top + 1, tz + 1, tx + 1, crane_top + 5, tz + 1, state("steel_beam", axis="y"))
    w.set(tx + 1, crane_top + 6, tz + 1, state("emergency_light", facing="north"))

    container(x0 - 4, z1 - 12, G, "z")
    container(x1 + 2, z1 - 8, G, "z")
    scatter(x0 - 5, z0 - 3, x1 + 10, z1 + 6, G,
            ["brick_pallet", "plank_stack", "cinder_blocks", "cable_reel", "pallet_stack", "paint_buckets", "traffic_cone"], 38)
    ROOMS.append(("construction tower", x0 + 12, G, z0 + 12))


def collapsed_atrium_block():
    """Shattered modern glass-and-slate atrium block with breached facade & rubble ramp to 2nd floor."""
    x0, z0, x1, z1 = 148, 272, 206, 330
    w.fill(x0, G - 1, z0, x1, G - 1, z1, "granite_paver")
    w.clear(x0, G, z0, x1, G + 16, z1)
    w.walls(x0, G, z0, x1, G + 16, z1, SLATE)
    w.fill(x0 + 1, G + 6, z0 + 1, x1 - 1, G + 6, z1 - 1, TOWER_SLAB)
    w.clear(x0 + 26, G + 5, z0, x1 + 1, G + 16, z0 + 28)
    for a in range(x0 + 24, x1 + 1):
        for b in range(z0, z0 + 30):
            if (a - x0 - 24) + (z0 + 30 - b) > 16:
                w.clear(a, G, b, a, G + 16, b)
    for px in (x0 + 14, x0 + 28, x0 + 42):
        for pz in (z0 + 14, z0 + 28, z0 + 42):
            w.fill(px, G, pz, px + 1, G + 15, pz + 1, "charcoal_cladding")
    w.flight(x1 - 12, G, z0 + 18, "west", 7, 5, "stained_concrete_stairs", state("concrete_rubble", facing="east"))
    w.fill(x0, G + 16, z0 + 24, x1 - 12, G + 16, z1, "roof_gravel")
    w.walls(x0, G + 17, z0 + 24, x1 - 12, G + 17, z1, "charcoal_cladding")
    scatter(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, ["concrete_rubble", "metal_scrap", "cinder_blocks", "office_desk"], 46)
    scatter(x0 + 2, z0 + 30, x1 - 14, z1 - 2, G + 7, ["concrete_rubble", "metal_scrap", "office_chair"], 22)
    opening(x0 + 12, z1, x0 + 20, z1, 5, G)
    opening(x0, z0 + 26, x0, z0 + 34, 5, G)
    ROOMS.append(("collapsed atrium", x0 + 16, G, z1 - 16))


def skybridges():
    """Two sleek elevated modern glass skybridges connecting major blocks."""
    x0, x1, z0, z1 = 172, 178, 112, 152
    ya = G + 5
    w.fill(x0, ya, z0, x1, ya, z1, "charcoal_cladding")
    w.fill(x0, ya + 4, z0, x1, ya + 4, z1, "charcoal_cladding")
    w.clear(x0 + 1, ya + 1, z0, x1 - 1, ya + 3, z1)
    for pz in range(z0, z1 + 1):
        mat = state("steel_beam", axis="y") if (pz - z0) % 6 == 0 else GLASS_TEAL
        w.fill(x0, ya + 1, pz, x0, ya + 3, pz, mat)
        w.fill(x1, ya + 1, pz, x1, ya + 3, pz, mat)
    w.clear(x0 + 1, ya + 1, z0 - 2, x1 - 1, ya + 3, z0 + 1)
    w.clear(x0 + 1, ya + 1, z1 - 1, x1 - 1, ya + 3, z1 + 2)
    w.flight(164, G, 100, "south", 6, 3, "limestone_curb_stairs", "limestone_curb")
    w.clear(164, G + 6, 103, 166, G + 8, 109)
    w.flight(164, G, 158, "north", 6, 3, "limestone_curb_stairs", "limestone_curb")
    w.clear(164, G + 6, 153, 166, G + 8, 157)
    ROOMS.append(("north skybridge", 175, G + 6, 132))

    bx0, bx1, bz0, bz1 = 340, 366, 178, 184
    yb = G + 11
    w.fill(bx0, yb, bz0, bx1, yb, bz1, "charcoal_cladding")
    w.fill(bx0, yb + 4, bz0, bx1, yb + 4, bz1, "charcoal_cladding")
    w.clear(bx0, yb + 1, bz0 + 1, bx1, yb + 3, bz1 - 1)
    for px in range(bx0, bx1 + 1):
        mat = state("steel_beam", axis="y") if (px - bx0) % 5 == 0 else GLASS_BLUE
        w.fill(px, yb + 1, bz0, px, yb + 3, bz0, mat)
        w.fill(px, yb + 1, bz1, px, yb + 3, bz1, mat)
    w.fill(bx0, yb, bz0 - 1, bx0, yb + 4, bz1 + 1, "charcoal_cladding")
    w.clear(bx0 - 2, yb + 1, bz0 + 1, bx1 + 12, yb + 3, bz1 - 1)
    for px in (344, 362):
        w.fill(px, G, bz0, px, yb - 1, bz0, state("steel_beam", axis="y"))
        w.fill(px, G, bz1, px, yb - 1, bz1, state("steel_beam", axis="y"))
    w.flight(bx1 + 12, G + 1, 180, "west", 11, 3, "limestone_curb_stairs", "limestone_curb")
    ROOMS.append(("east skybridge", 353, yb + 1, 181))


def pocket_parks():
    """Lush emerald urban fringe parks & pocket parks softening the city silhouette."""
    # NW Memorial Fringe Park
    w.fill(46, G - 1, 56, 108, G - 1, 114, "ornamental_grass")
    w.fill(70, G - 1, 56, 78, G - 1, 114, PLAZA_STONE)
    w.fill(46, G - 1, 82, 108, G - 1, 90, PLAZA_STONE)
    w.walls(46, G, 56, 108, G, 114, "limestone_curb")
    for cx_c, cz_c in ((70, 56), (70, 114), (46, 82), (108, 82)):
        if cz_c in (56, 114):
            w.clear(cx_c, G, cz_c, cx_c + 8, G + 2, cz_c)
        else:
            w.clear(cx_c, G, cz_c, cx_c, G + 2, cz_c + 8)
    for px, pz, aut in ((56, 66, True), (94, 68, False), (58, 102, False), (98, 102, True),
                        (86, 74, True), (62, 74, False), (88, 98, False)):
        park_tree(px, G, pz, autumn=aut, tall=int(w.r.integers(7, 10)))
    for bx, bz in ((50, 60), (96, 60), (50, 108), (96, 108)):
        w.fill(bx, G, bz, bx + 3, G, bz + 1, "lush_hedge")
    prop(68, G, 78, "park_bench", "east")
    prop(82, G, 94, "park_bench", "west")

    # SW Pocket Park (lush emerald lawn + dense tree canopy + hedges!)
    w.fill(44, G - 1, 374, 118, G - 1, 428, "ornamental_grass")
    w.fill(74, G - 1, 374, 82, G - 1, 428, PLAZA_STONE)
    w.fill(44, G - 1, 398, 118, G - 1, 404, PLAZA_STONE)
    w.walls(44, G, 374, 118, G, 428, "limestone_curb")
    w.clear(74, G, 374, 82, G + 2, 374)
    w.clear(74, G, 428, 82, G + 2, 428)
    w.clear(44, G, 398, 44, G + 2, 404)
    w.clear(118, G, 398, 118, G + 2, 404)
    for px, pz, aut in ((56, 386, False), (96, 386, True), (58, 416, True), (102, 414, False),
                        (66, 392, True), (90, 408, False), (52, 404, False), (110, 392, True),
                        (88, 382, False), (66, 420, False), (108, 420, True), (50, 382, True)):
        park_tree(px, G, pz, autumn=aut, tall=int(w.r.integers(6, 10)))
    for px, pz in ((60, 380), (92, 380), (62, 422), (98, 422), (48, 384), (112, 418)):
        w.fill(px, G, pz, px + 2, G, pz, "lush_hedge")
    for px in range(46, 117, 2):
        for pz in range(376, 427, 2):
            if w.free(px, G, pz) and w.name(px, G - 1, pz) == "ornamental_grass" and chance(0.28):
                w.set(px, G, pz, pick(["ferns", "dead_grass", "weeds"]))
    prop(72, G, 400, "park_bench", "east")
    prop(84, G, 400, "park_bench", "west")

    # NE Logistics / Transit Staging Fringe
    w.fill(368, G - 1, 66, 434, G - 1, 126, "ballast")
    for px in range(368, 435):
        w.set(px, G, 88, state("railway_track", axis="x"))
    conexes(372, 98, 428, 122, 4)
    w.vehicle("truck_wreck", 386, G, 74, "west")
    park_tree(426, G, 72, autumn=True, tall=7)
    park_tree(426, G, 120, autumn=False, tall=6)


def se_parking_and_depot():
    """SE parking garage apron, lush tree island & modern slate/glass service depot."""
    px0, pz0, px1, pz1 = 368, 352, 428, 386
    w.fill(px0, G - 1, pz0, px1, G - 1, pz1, DARK_ROAD)
    for x in range(px0 + 4, px1 - 3, 6):
        w.fill(x, G - 1, pz0 + 3, x, G - 1, pz0 + 11, STRIPE)
        w.fill(x, G - 1, pz1 - 11, x, G - 1, pz1 - 3, STRIPE)
    for vx, vz, face in ((px0 + 6, pz0 + 5, "south"), (px0 + 18, pz0 + 5, "south"),
                         (px0 + 36, pz0 + 5, "south"), (px0 + 12, pz1 - 10, "north"),
                         (px0 + 30, pz1 - 10, "north"), (px0 + 48, pz1 - 10, "north")):
        w.vehicle(pick(["abandoned_car", "burnt_car", "van_wreck", "pickup_wreck"]), vx, G, vz, face)
    planter_bed(px0 + 2, pz0 + 15, px0 + 18, pz0 + 19, y=G, trees=2, autumn=True)
    planter_bed(px0 + 30, pz0 + 15, px0 + 48, pz0 + 19, y=G, trees=2, autumn=False)

    # Modern slate/charcoal auto service depot (NO red brick!)
    dx0, dz0, dx1, dz1 = 368, 392, 412, 416
    hall(dx0, dz0, dx1, dz1, 7, SLATE, [("north", 386, 394, True), ("west", 401, 407, True)], STORE, JUNK, 26, windows=((2, 3),))
    rooftop_details(dx0, dz0, dx1, dz1, G + 7, skylights=True, mast=False, parapet_mat="charcoal_cladding", accent="accent_amber")
    ROOMS.append(("se service depot", 390, G, 404))

    w.fill(314, G - 1, 356, 342, G - 1, 410, ALLEY_ROAD)
    w.vehicle("truck_wreck", 322, G, 370, "south")
    container(318, 394, G, "x")
    park_tree(336, G, 362, autumn=False, tall=6)


def service_alleys():
    """Real narrow service alleys (5-7 blocks wide) & back-of-house loading yards packed with urban infrastructure."""
    global ALLEY_COUNT
    alleys = [
        # (x0, z0, x1, z1, axis)
        (52, 213, 108, 218, "x"),    # NW residential service alley
        (52, 307, 114, 313, "x"),    # SW residential rear service lane
        (368, 219, 434, 224, "x"),   # Behind Civic Bank loading alley
        (341, 152, 347, 220, "z"),   # Between Twin Spire & East Arterial
        (139, 152, 146, 218, "z"),   # Behind West Plaza U-Tower
        (246, 260, 253, 326, "z"),   # Behind South Plaza East block
        (139, 368, 146, 424, "z"),   # West of South Arcade loading alley
        (364, 492, 428, 496, "x"),   # Midtown SE back service yard
        (215, 438, 220, 490, "z"),   # Midtown West Tower service alley
        (343, 438, 348, 490, "z"),   # Midtown East Tower service alley
    ]
    for x0, z0, x1, z1, axis in alleys:
        ALLEY_COUNT += 1
        # Darker cracked/oily alley pavement + curb edges
        w.fill(x0, G - 1, z0, x1, G - 1, z1, ALLEY_ROAD)
        # Overhead pipes / conduit running down the alley length
        if axis == "x" and x1 - x0 >= 14:
            py = G + 4
            for px in range(x0 + 2, x1 - 1):
                w.set(px, py, z0, "rusted_pipe")
            # Back-of-house loading dock rolling door & bollards
            w.set(x0 + 8, G + 1, z0 - 1, state("rolling_door", facing="south", open="false", top="false"))
            w.set(x0 + 8, G + 2, z0 - 1, state("rolling_door", facing="south", open="false", top="true"))
            prop(x0 + 6, G, z0 + 1, "bollard", "north")
            prop(x0 + 10, G, z0 + 1, "bollard", "north")
            # Moody wall-mounted alley lights
            for lx in range(x0 + 6, x1 - 4, 16):
                w.set(lx, G + 3, z0, state("wall_lamp", facing="south"))
            # Dumpster & recycling bins
            if x1 - x0 > 18:
                w.vehicle("dumpster", x0 + 14, G, z0 + 1, "south")
            prop(x1 - 4, G, z0 + 1, "wheelie_bin", "south")
            prop(x1 - 6, G, z0 + 1, "wheelie_bin", "south")
            # Electrical transformer cabinet & HVAC unit
            prop(x0 + 2, G, z1 - 1, "electrical_cabinet", "north")
        elif axis == "z" and z1 - z0 >= 14:
            py = G + 4
            for pz in range(z0 + 2, z1 - 1):
                w.set(x0, py, pz, "painted_pipe")
            for lz in range(z0 + 6, z1 - 4, 16):
                w.set(x0, G + 3, lz, state("wall_lamp", facing="east"))
            prop(x0 + 1, G, z0 + 3, "electrical_cabinet", "east")
            prop(x0 + 1, G, z1 - 4, "wheelie_bin", "east")
            prop(x0 + 1, G, z1 - 6, "wheelie_bin", "east")
            if z1 - z0 >= 30:
                w.vehicle("van_wreck", x0 + 1, G, (z0 + z1) // 2 - 2, "south")
        # Lived-in alley clutter: pallets, crates, trash bags, occasional weeds at edges
        scatter(x0, z0, x1, z1, G, ["trash_bags", "cardboard_boxes", "pallet_stack", "wooden_crate", "old_tire", "wheelie_bin"], 12)
        for px in range(x0, x1 + 1, 3):
            for pz in (z0, z1):
                if w.free(px, G, pz) and chance(0.22):
                    w.set(px, G, pz, pick(["weeds", "dead_grass"]))


def infill_blocks():
    """Dense modern infill buildings, varied contemporary towers, extended South Midtown & Varga Central Park."""
    storefront_specs = [
        # (x0, z0, x1, z1, floors, mat, sides, accent, label)
        (48, 214, 72, 228, 2, "limestone_panel", ("south", "east"), "accent_teal", "west ave deli"),
        (75, 214, 96, 228, 3, "slate_panel", ("south", "west"), "accent_amber", "west ave pharmacy"),
        (99, 214, 117, 228, 2, "architectural_white", ("south", "east"), "accent_navy", "west ave corner"),
        (48, 245, 70, 266, 3, "sandstone_panel", ("north", "east"), "accent_coral", "west ave bakery"),
        (73, 245, 95, 266, 2, "charcoal_cladding", ("north", "west"), "accent_teal", "west ave tailor"),
        (98, 245, 127, 266, 3, "timber_slats", ("north", "east"), "accent_amber", "west ave flats"),
        (142, 245, 166, 266, 2, "architectural_white", ("north", "east"), "accent_teal", "plaza west cafe"),
        (169, 245, 195, 266, 2, "limestone_panel", ("north", "west"), "accent_navy", "plaza west bankette"),
        (264, 245, 286, 258, 2, "slate_panel", ("north", "east"), "accent_amber", "east blvd kiosk row"),
        (289, 245, 318, 258, 2, "architectural_white", ("north", "west"), "accent_teal", "east blvd market"),
        (321, 245, 346, 258, 3, "sandstone_panel", ("north", "east"), "accent_coral", "east blvd corner"),
        (362, 245, 386, 252, 2, "charcoal_cladding", ("north", "west"), "accent_teal", "bank row annex"),
        (390, 245, 430, 252, 2, "timber_slats", ("north", "south"), "accent_amber", "terrace shopfront"),
        (142, 332, 166, 353, 3, "slate_panel", ("east", "south"), "accent_navy", "south row west a"),
        (169, 332, 218, 353, 2, "limestone_panel", ("south", "east"), "accent_teal", "south row west b"),
        (236, 270, 258, 294, 3, "architectural_white", ("west", "north"), "accent_coral", "south plaza east a"),
        (236, 297, 258, 328, 2, "sandstone_panel", ("west", "south"), "accent_amber", "south plaza east b"),
        (236, 344, 245, 392, 2, "charcoal_cladding", ("west", "north"), "accent_teal", "site frontage"),
        (241, 62, 252, 118, 3, "limestone_panel", ("west", "south"), "accent_navy", "north ave east strip"),
        (241, 147, 272, 174, 3, "charcoal_cladding", ("west", "south"), "accent_teal", "spire approach shops"),
        (241, 177, 272, 206, 3, "architectural_white", ("west", "north"), "accent_amber", "spire corner plaza"),
        (198, 152, 214, 198, 3, "sandstone_panel", ("east", "south"), "accent_navy", "north plaza west block"),
        (142, 370, 150, 424, 2, "slate_panel", ("east", "north"), "accent_teal", "arcade west alley"),
        (142, 134, 172, 149, 2, "timber_slats", ("north", "south"), "accent_amber", "nw cross shops"),
        (175, 134, 222, 149, 2, "architectural_white", ("north", "east"), "accent_teal", "nw corner shops"),
        (241, 119, 278, 133, 2, "slate_panel", ("south", "west"), "accent_coral", "ne cross annex"),
        (281, 119, 344, 133, 2, "limestone_panel", ("south", "east"), "accent_navy", "ne market hall"),
        (52, 246, 114, 268, 3, "sandstone_panel", ("north", "east"), "accent_teal", "westgate tower base"),
        (366, 290, 398, 326, 2, "architectural_white", ("west", "north"), "accent_amber", "east terrace annex"),
        (142, 272, 146, 328, 2, "charcoal_cladding", ("east", "south"), "accent_coral", "atrium west alley"),
        (242, 62, 250, 118, 2, "timber_slats", ("west", "south"), "accent_teal", "north lane strip"),
        (306, 262, 340, 292, 3, "limestone_panel", ("west", "north"), "accent_navy", "tech courtyard infill"),
        (214, 62, 222, 118, 3, "sandstone_panel", ("east", "south"), "accent_amber", "north ave west strip"),
    ]
    for x0, z0, x1, z1, floors, mat, sides, accent, label in storefront_specs:
        # Leave clear space around sidewalk garage descents
        if (x0 <= 223 and x1 >= 216 and z0 <= 171 and z1 >= 156) or (x0 <= 241 and x1 >= 234 and z0 <= 324 and z1 >= 309):
            continue
        if (x0 <= 156 and x1 >= 134 and z0 <= 228 and z1 >= 222) or (x0 <= 337 and x1 >= 313 and z0 <= 252 and z1 >= 246):
            continue
        if (x1 - x0) < 13 or (z1 - z0) < 13:
            h_top = G + floors * 4 + 1
            w.fill(x0, G - 1, z0, x1, G - 1, z1, "granite_paver")
            w.clear(x0, G, z0, x1, h_top, z1)
            w.walls(x0, G, z0, x1, h_top - 1, z1, mat)
            w.fill(x0, h_top, z0, x1, h_top, z1, "roof_gravel")
            w.walls(x0, h_top + 1, z0, x1, h_top + 1, z1, accent)
            for px in range(x0 + 2, x1 - 1, 4):
                w.fill(px, G + 1, z0, min(px + 1, x1 - 1), G + 2, z0, GLASS_TEAL)
                w.fill(px, G + 1, z1, min(px + 1, x1 - 1), G + 2, z1, GLASS_TEAL)
            for pz in range(z0 + 2, z1 - 1, 4):
                w.fill(x0, G + 1, pz, x0, G + 2, min(pz + 1, z1 - 1), GLASS_TEAL)
                w.fill(x1, G + 1, pz, x1, G + 2, min(pz + 1, z1 - 1), GLASS_TEAL)
            if "west" in sides:
                opening(x0, (z0 + z1) // 2 - 1, x0, (z0 + z1) // 2 + 1, 3, G)
            if "east" in sides:
                opening(x1, (z0 + z1) // 2 - 1, x1, (z0 + z1) // 2 + 1, 3, G)
            if "north" in sides:
                opening((x0 + x1) // 2 - 1, z0, (x0 + x1) // 2 + 1, z0, 3, G)
            if "south" in sides:
                opening((x0 + x1) // 2 - 1, z1, (x0 + x1) // 2 + 1, z1, 3, G)
            scatter(x0 + 1, z0 + 1, x1 - 1, z1 - 1, G, ["shelf", "wooden_crate", "cardboard_boxes", "office_desk"], 10)
            add_modern_canopy_and_balconies(x0, z0, x1, z1, 1, sides=sides[:1], accent=accent)
            ROOMS.append((label, (x0 + x1) // 2, G, (z0 + z1) // 2))
            continue
        quarters(x0, z0, x1, z1, floors, mat, STORE if floors == 2 else HOME, sides)
        add_modern_canopy_and_balconies(x0, z0, x1, z1, floors, sides=sides[:1], accent=accent)
        rooftop_details(x0, z0, x1, z1, G + floors * 5,
                        skylights=(x1 - x0 >= 16 and z1 - z0 >= 14),
                        water_tower=(floors >= 3 and chance(0.35)),
                        green_roof=(x1 - x0 >= 18 and z1 - z0 >= 16 and chance(0.55)),
                        parapet_mat="charcoal_cladding", accent=accent)
        ROOMS.append((label, (x0 + x1) // 2, G, (z0 + z1) // 2))

    # Plaza-facing modern bollards & planter barriers
    for px, pz, face in ((210, 212, "south"), (252, 212, "south"), (210, 258, "north"), (252, 258, "north")):
        w.fill(px, G, pz, px + 3, G, pz, state("concrete_barrier", facing=face))
        prop(px + 1, G, pz + (1 if face == "south" else -1), "trash_bin", face)

    # 12 varied modern skyscrapers across the core skyline (every tower gets a distinct palette!)
    skyscrapers = [
        # (x0, z0, x1, z1, base_y, top_y, palette_idx, stepped, spire_h)
        (244, 150, 270, 174, G + 15, G + 118, 2, True, 20),   # Smoked glass + limestone
        (244, 180, 270, 204, G + 15, G + 92, 5, True, 14),    # Architectural white + blue glass
        (148, 66, 186, 108, G + 15, G + 112, 1, True, 22),    # Blue glass + charcoal
        (258, 62, 294, 96, G + 10, G + 124, 3, True, 20),     # Limestone precast + coral accent
        (56, 144, 92, 180, G + 15, G + 106, 0, True, 18),     # Teal glass + white
        (58, 316, 94, 344, G + 15, G + 86, 4, True, 14),      # Sandstone + teal glass
        (372, 256, 404, 284, G + 15, G + 102, 7, True, 18),   # Charcoal + amber accent
        (158, 384, 198, 422, G + 15, G + 90, 6, True, 14),    # Slate + teal glass
        (278, 264, 302, 296, G + 15, G + 82, 0, False, 12),   # Teal glass tech tower
        (376, 154, 428, 210, G + 16, G + 74, 3, True, 14),    # Civic Bank Upper Tower
        (144, 156, 168, 174, G + 15, G + 78, 5, False, 12),   # White + blue glass peak
        (288, 120, 324, 132, G + 10, G + 60, 4, False, 10),   # Sandstone market tower
    ]
    for spec in skyscrapers:
        modern_skyscraper_shaft(*spec)

    # EXTENDED SOUTH MIDTOWN DISTRICT (z=440..616)
    w.fill(44, G - 1, 496, 434, G - 1, 504, DARK_ROAD)
    w.fill(44, G - 1, 566, 434, G - 1, 574, DARK_ROAD)
    w.fill(130, G - 1, 434, 138, G - 1, 610, DARK_ROAD)
    w.fill(349, G - 1, 404, 357, G - 1, 610, DARK_ROAD)
    # Cross street striping
    for px in range(52, 426, 10):
        w.fill(px, G - 1, 500, px + 3, G - 1, 500, STRIPE)
        w.fill(px, G - 1, 570, px + 3, G - 1, 570, STRIPE)

    midtown_bases = [
        (52, 438, 122, 490, 3, "slate_panel", ("east", "south"), "accent_teal", "midtown sw north"),
        (146, 438, 214, 490, 3, "limestone_panel", ("east", "south"), "accent_amber", "midtown plaza w"),
        (240, 438, 342, 490, 3, "architectural_white", ("west", "south"), "accent_navy", "midtown plaza e"),
        (364, 438, 428, 490, 3, "sandstone_panel", ("west", "south"), "accent_coral", "midtown se north"),
        (52, 510, 122, 560, 3, "architectural_white", ("east", "north"), "accent_teal", "midtown sw mid"),
        (146, 510, 214, 560, 3, "charcoal_cladding", ("east", "north"), "accent_amber", "midtown center w"),
        (240, 510, 342, 560, 3, "limestone_panel", ("west", "north"), "accent_navy", "midtown center e"),
    ]
    for x0, z0, x1, z1, floors, mat, sides, accent, label in midtown_bases:
        quarters(x0, z0, x1, z1, floors, mat, HOME, sides)
        add_modern_canopy_and_balconies(x0, z0, x1, z1, floors, sides=sides[:1], accent=accent)
        rooftop_details(x0, z0, x1, z1, G + floors * 5, skylights=True, water_tower=chance(0.4),
                        green_roof=True, parapet_mat="charcoal_cladding", accent=accent)
        ROOMS.append((label, (x0 + x1) // 2, G, (z0 + z1) // 2))

    # VARGA CENTRAL PARK — lush emerald 66x92 urban park with pond, timber bridge, modern pavilion & 24 trees!
    px0, pz0, px1, pz1 = 364, 510, 430, 602
    pcx, pcz = (px0 + px1) // 2, (pz0 + pz1) // 2
    w.fill(px0, G - 1, pz0, px1, G - 1, pz1, "ornamental_grass")
    w.clear(px0, G, pz0, px1, G + 14, pz1)
    w.walls(px0, G, pz0, px1, G, pz1, "limestone_curb")
    w.clear(pcx - 4, G, pz0, pcx + 4, G + 2, pz0)
    w.clear(pcx - 4, G, pz1, pcx + 4, G + 2, pz1)
    w.clear(px0, G, pcz - 4, px0, G + 2, pcz + 4)
    w.clear(px1, G, pcz - 4, px1, G + 2, pcz + 4)
    w.fill(pcx - 2, G - 1, pz0, pcx + 2, G - 1, pz1, PLAZA_STONE)
    w.fill(px0, G - 1, pcz - 2, px1, G - 1, pcz + 2, PLAZA_STONE)
    for a in range(-22, 23):
        for b in range(-26, 27):
            d = math.hypot(a / 1.0, b / 1.2)
            if 16.0 <= d <= 19.0:
                w.set(pcx + a, G - 1, pcz + b, "granite_paver")
    for a in range(-14, 15):
        for b in range(-17, 18):
            d = math.hypot(a / 1.0, b / 1.25)
            if 11.2 <= d <= 12.6:
                w.set(pcx + a, G - 1, pcz + b, "limestone_curb")
                w.set(pcx + a, G, pcz + b, "limestone_curb")
            elif d < 11.2:
                w.set(pcx + a, G - 2, pcz + b, "curtain_glass_teal")
                w.set(pcx + a, G - 1, pcz + b, "water[level=0]")
    w.fill(pcx - 13, G, pcz - 2, pcx + 13, G, pcz + 2, "timber_slats")
    rail(pcx - 12, pcz - 2, pcx + 12, pcz - 2, G + 1, "south")
    rail(pcx - 12, pcz + 2, pcx + 12, pcz + 2, G + 1, "north")
    # Modern park pavilion / cafe canopy on north lawn
    gx0, gz0, gx1, gz1 = pcx - 5, pz0 + 9, pcx + 5, pz0 + 19
    w.fill(gx0, G - 1, gz0, gx1, G - 1, gz1, "granite_paver")
    for cx_g in (gx0, gx1):
        for cz_g in (gz0, gz1):
            w.fill(cx_g, G, cz_g, cx_g, G + 5, cz_g, "charcoal_cladding")
    w.fill(gx0 - 1, G + 6, gz0 - 1, gx1 + 1, G + 6, gz1 + 1, "timber_slats")
    w.fill(gx0 + 1, G + 7, gz0 + 1, gx1 - 1, G + 7, gz1 - 1, "accent_teal")
    prop(pcx, G, gz0 + 5, "dining_table", "north")
    park_tree_spots = [
        (px0 + 9, pz0 + 10, True), (px0 + 20, pz0 + 14, False), (px1 - 9, pz0 + 12, False), (px1 - 20, pz0 + 16, True),
        (px0 + 8, pz0 + 28, False), (px1 - 8, pz0 + 30, True), (px0 + 11, pcz - 10, True), (px1 - 11, pcz - 10, False),
        (px0 + 10, pcz + 12, False), (px1 - 10, pcz + 14, True), (px0 + 14, pz1 - 14, True), (px1 - 14, pz1 - 12, False),
        (pcx - 16, pz1 - 18, False), (pcx + 16, pz1 - 18, True), (pcx - 6, pz1 - 9, True), (pcx + 6, pz1 - 9, False),
        (px0 + 6, pcz - 20, False), (px1 - 6, pcz - 20, True), (px0 + 6, pcz + 24, True), (px1 - 6, pcz + 24, False),
        (px0 + 16, pcz - 24, False), (px1 - 16, pcz - 24, True), (px0 + 18, pcz + 22, True), (px1 - 18, pcz + 22, False),
    ]
    for tx, tz, aut in park_tree_spots:
        park_tree(tx, G, tz, autumn=aut, tall=int(w.r.integers(7, 11)))
    for bx_s, bz_s in ((px0 + 14, pz0 + 18), (px1 - 14, pz0 + 18), (px0 + 14, pz1 - 22), (px1 - 14, pz1 - 22),
                       (px0 + 20, pcz - 22), (px1 - 20, pcz + 22)):
        w.fill(bx_s, G, bz_s, bx_s + 2, G, bz_s + 1, "lush_hedge")
    for px_g in range(px0 + 2, px1 - 1, 2):
        for pz_g in range(pz0 + 2, pz1 - 1, 2):
            if w.free(px_g, G, pz_g) and w.name(px_g, G - 1, pz_g) == "ornamental_grass" and chance(0.32):
                w.set(px_g, G, pz_g, pick(["ferns", "dead_grass", "weeds"]))
    for bx, bz, face in ((pcx - 8, pz0 + 24, "east"), (pcx + 8, pz0 + 24, "west"),
                         (pcx - 8, pz1 - 22, "east"), (pcx + 8, pz1 - 22, "west"),
                         (px0 + 16, pcz - 4, "south"), (px1 - 16, pcz + 4, "north")):
        prop(bx, G, bz, "park_bench", face)
        prop(bx + 2, G, bz, "trash_bin", face)
    for lz in (pz0 + 6, pz0 + 22, pz1 - 26, pz1 - 14):
        w.fill(pcx - 3, G, lz, pcx - 3, G + 4, lz, state("lamp_post", facing="north"))
        w.set(pcx - 3, G + 5, lz, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="east"))
    ROOMS.append(("varga central park", pcx, G, pz0 + 22))

    # 6 varied modern supertall South Midtown skyscrapers
    midtown_towers = [
        (60, 444, 108, 484, G + 15, G + 104, 1, True, 18),
        (154, 444, 206, 484, G + 15, G + 128, 3, True, 20),
        (248, 444, 304, 484, G + 15, G + 138, 0, True, 24),
        (372, 444, 420, 484, G + 15, G + 98, 4, True, 16),
        (154, 516, 206, 554, G + 15, G + 114, 7, True, 18),
        (250, 516, 300, 554, G + 15, G + 108, 5, True, 18),
    ]
    for spec in midtown_towers:
        modern_skyscraper_shaft(*spec)


def urban_foliage_and_boulevards():
    """Dense tree-lined avenues, setback planter beds, corner pocket plazas & lush green edges."""
    # North Ave tree-lined sidewalks every 14 blocks
    for i, pz in enumerate(range(44, 206, 14)):
        street_tree_pit(223, pz, autumn=(i % 3 == 0), tall=int(w.r.integers(6, 9)))
        street_tree_pit(241, pz, autumn=(i % 3 == 1), tall=int(w.r.integers(6, 9)))

    # South Ave tree-lined sidewalks
    for i, pz in enumerate(range(274, 600, 16)):
        street_tree_pit(219, pz, autumn=(i % 3 == 1), tall=int(w.r.integers(6, 9)))
        street_tree_pit(235, pz, autumn=(i % 3 == 0), tall=int(w.r.integers(6, 9)))

    # East Blvd tree-lined sidewalks
    for i, px in enumerate(range(268, 442, 16)):
        street_tree_pit(px, 226, autumn=(i % 3 == 0), tall=int(w.r.integers(6, 9)))
        street_tree_pit(px, 244, autumn=(i % 3 == 2), tall=int(w.r.integers(6, 9)))

    # West Ave tree-lined sidewalks
    for i, px in enumerate(range(48, 200, 16)):
        street_tree_pit(px, 227, autumn=(i % 3 == 1), tall=int(w.r.integers(6, 9)))
        street_tree_pit(px, 245, autumn=(i % 3 == 0), tall=int(w.r.integers(6, 9)))

    # Secondary East/West arterial tree pits
    for i, pz in enumerate(range(70, 396, 18)):
        street_tree_pit(346, pz, autumn=(i % 2 == 0), tall=6)
        street_tree_pit(360, pz, autumn=(i % 2 == 1), tall=6)
    for i, pz in enumerate(range(60, 220, 20)):
        street_tree_pit(116, pz, autumn=(i % 2 == 1), tall=6)
        street_tree_pit(130, pz, autumn=(i % 2 == 0), tall=6)

    # Diagonal boulevard ("Varga Ave") signature tree-lined edges!
    for i, pz in enumerate(range(64, 428, 16)):
        cx = int(round(blvd_center_x(pz)))
        if math.hypot(cx - CX, pz - CZ) < 34:
            continue
        street_tree_pit(cx - 9, pz, autumn=(i % 3 == 0), tall=int(w.r.integers(6, 9)))
        street_tree_pit(cx + 9, pz, autumn=(i % 3 == 1), tall=int(w.r.integers(6, 9)))

    # Landscaped setback planter beds filling previously empty concrete aprons along the perimeter!
    setback_planters = [
        # North edge landscaped setbacks
        (110, 42, 134, 50, 2, False),
        (254, 42, 286, 50, 3, True),
        (306, 42, 340, 50, 3, False),
        (366, 42, 392, 50, 2, True),
        # East edge landscaped setbacks
        (438, 154, 446, 186, 3, False),
        (438, 258, 446, 294, 3, True),
        (438, 356, 446, 392, 3, False),
        (438, 444, 446, 480, 3, True),
        # South edge landscaped setbacks
        (58, 578, 114, 594, 4, False),
        (148, 578, 204, 594, 4, True),
        (246, 578, 336, 594, 5, False),
        # West edge green buffer alongside viaduct
        (42, 144, 48, 188, 3, True),
        (42, 276, 48, 324, 3, False),
        (42, 446, 48, 484, 3, True),
        # Interior plaza-adjacent pocket planters
        (266, 212, 274, 224, 1, False),
        (338, 212, 346, 224, 1, True),
        (206, 268, 216, 286, 1, True),
        (312, 330, 336, 344, 2, False),
    ]
    for x0, z0, x1, z1, n_trees, aut in setback_planters:
        planter_bed(x0, z0, x1, z1, y=G, trees=n_trees, autumn=aut)


def streetscape():
    """Modern street furniture, transit bus shelters, bollards, benches, barriers & tactical cover."""
    # Modern glass & charcoal bus shelters at key avenue stops
    bus_shelter(222, 146, "east", "accent_teal")
    bus_shelter(239, 96, "west", "accent_amber")
    bus_shelter(282, 225, "south", "accent_navy")
    bus_shelter(166, 243, "north", "accent_coral")
    bus_shelter(346, 294, "east", "accent_teal")
    bus_shelter(235, 396, "west", "accent_amber")
    bus_shelter(219, 468, "east", "accent_navy")

    # Sidewalk benches, trash bins & bollards near major crosswalks
    for bx, bz, face in ((219, 210, "east"), (242, 210, "west"), (219, 264, "east"), (242, 264, "west"),
                         (262, 227, "south"), (262, 243, "north"), (200, 227, "south"), (200, 243, "north")):
        prop(bx, G, bz, "bollard", face)
        prop(bx, G, bz + 2 if face in ("east", "west") else bz, "trash_bin", face)

    # Jersey barriers & chicanes around major intersections
    chicane(226, 198, 238, 206, "x")
    chicane(222, 266, 232, 274, "x")
    chicane(194, 231, 202, 241, "z")
    chicane(262, 230, 270, 240, "z")

    # Dense tactical cover along main & secondary avenues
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
    """Properly connected street lamps (street_lamp ALWAYS directly on top of lamp_post!)."""
    for pz in range(44, 204, 20):
        w.fill(225, G, pz, 225, G + 4, pz, state("lamp_post", facing="north"))
        w.set(225, G + 5, pz, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="east"))
        if pz % 40 == 4:
            w.fill(239, G, pz + 10, 239, G + 4, pz + 10, state("lamp_post", facing="north"))
            w.set(239, G + 5, pz + 10, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="west"))
    for px in range(268, 436, 22):
        w.fill(px, G, 228, px, G + 4, 228, state("lamp_post", facing="north"))
        w.set(px, G + 5, 228, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="south"))
    for px in range(52, 200, 24):
        w.fill(px, G, 229, px, G + 4, 229, state("lamp_post", facing="north"))
        w.set(px, G + 5, 229, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="south"))
    for pz in range(64, 392, 26):
        w.fill(348, G, pz, 348, G + 4, pz, state("lamp_post", facing="north"))
        w.set(348, G + 5, pz, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="east"))
    for pz in range(280, 588, 28):
        w.fill(221, G, pz, 221, G + 4, pz, state("lamp_post", facing="north"))
        w.set(221, G + 5, pz, state("street_lamp" if chance(0.75) else "broken_street_lamp", facing="east"))


def perimeter_and_objectives():
    """Organic perimeter wall/fence tracing the district mask + gates, 6 named extracts & 18 balanced spawns."""
    edge = INSIDE_MASK & ~(
        np.roll(INSIDE_MASK, 1, 0) & np.roll(INSIDE_MASK, -1, 0)
        & np.roll(INSIDE_MASK, 1, 1) & np.roll(INSIDE_MASK, -1, 1)
    )
    gate_rects = (
        (218, 18, 246, 36),
        (216, L - 36, 240, L - 18),
        (W - 36, 220, W - 18, 250),
        (18, 222, 36, 250),
        (394, 18, 424, 38),
        (54, L - 38, 86, L - 18),
    )
    for px, pz in np.argwhere(edge):
        px, pz = int(px), int(pz)
        if any(a <= px <= c and b <= pz <= d for a, b, c, d in gate_rects):
            continue
        w.fill(px, G, pz, px, G + 5, pz, SLATE)
        w.set(px, G + 6, pz, "barbed_wire")

    for a, b, c, d in gate_rects:
        w.clear(a, G, b, c, G + 7, d)
        w.fill(a, G - 1, b, c, G - 1, d, DARK_ROAD)

    exit_to("skyline_plaza", (224, G, 38), (240, G + 3, 48))
    exit_to("garage_exit", (166, GARAGE_Y, 286), (178, GARAGE_Y + 3, 298), 10)
    exit_to("east_boulevard", (442, G, 228), (456, G + 3, 242))
    w.clear(76, G, 112, 88, G + 4, 118)
    exit_to("north_subway", (76, G, 108), (88, G + 3, 118), chance=0.75)
    exit_to("midtown_park", (392, G, 594), (402, G + 3, 602), chance=0.85)
    exit_to("south_ave", (222, G, 598), (232, G + 3, 608))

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
    """Keep all 4 sidewalk garage stair lanes clear without erasing canopy corner posts."""
    w.clear(218, G, 158, 221, G + 2, 160)
    w.clear(218, GARAGE_Y, 170, 221, GARAGE_Y + 4, 179)
    w.clear(236, G, 319, 239, G + 2, 322)
    w.clear(236, GARAGE_Y, 301, 239, GARAGE_Y + 4, 310)
    w.clear(136, G, 224, 138, G + 2, 226)
    w.clear(147, GARAGE_Y, 223, 155, GARAGE_Y + 4, 227)
    w.clear(332, G, 248, 334, G + 2, 250)
    w.clear(313, GARAGE_Y, 247, 323, GARAGE_Y + 4, 251)
    for i in range(G - GARAGE_Y):
        y = G - 1 - i
        w.clear(218, y + 1, 160 + i, 221, max(y + 3, G + 2), 160 + i)
        w.clear(236, y + 1, 320 - i, 239, max(y + 3, G + 2), 320 - i)
        w.clear(138 + i, y + 1, 224, 138 + i, max(y + 3, G + 2), 226)
        w.clear(332 - i, y + 1, 248, 332 - i, max(y + 3, G + 2), 250)


if __name__ == "__main__":
    sys.exit(main())
