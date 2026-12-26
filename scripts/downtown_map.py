"""Downtown, 352 x 352: a Ground Zero-style urban high-rise core dominated by the Twin Corporate Spire.
Wide asphalt avenues with lane stripes, crosswalks, sidewalks, concrete planters, jersey barriers,
multi-story concrete/glass office towers and apartment blocks, an elevated steel/glass skybridge across
the central avenue, and a subterranean parking garage beneath the central plaza.

python scripts/downtown_map.py [--picture]
"""
import sys

import mapkit
from parts import *

W, L = 352, 352
GARAGE_Y = 54
GLASS = [("industrial_window", 0), ("broken_industrial_window", .35)]
TOWER_CONCRETE = [("stained_concrete", 0), ("cracked_concrete", .08)]
TOWER_DARK = [("asphalt", 0), ("stained_concrete", .30)]
SIDEWALK = [("stained_concrete", 0), ("cracked_concrete", .14)]
STRIPE = "whitewashed_brick"
w = None


def main():
    global w
    w = mapkit.World(W, L, 32, 160, 42)
    use(w)
    ground(G)
    x, z = grids()
    out = np.maximum.reduce([22 - x, x - (W - 23), 22 - z, z - (L - 23), np.zeros_like(x)])
    height = 63 + np.round(np.clip(out, 0, 12) * .45 * w.noise(16)).astype(int)
    w.land(height, ROCK, GROUND)
    # Level urban core inside the perimeter wall
    w.fill(22, 32, 22, W - 23, G - 1, L - 23, ROCK)
    w.fill(22, G - 1, 22, W - 23, G - 1, L - 23, SIDEWALK)
    w.clear(22, G, 22, W - 23, 159, L - 23)

    avenues()
    garage()
    twin_corporate_spire()
    west_plaza_tower()
    skybridge()
    surrounding_blocks()
    streetscape()
    outside()
    wrecks()
    lights()

    # Tactical faction scenes and locked rooms inside the perimeter
    army(26, 26, 326, 160, ["checkpoint", "armor", "carrier"])
    army(26, 190, 326, 322, ["checkpoint", "camp", "crash"])
    locked("downtown", 260, 78, 326, 160, "vault")
    ground(GARAGE_Y)
    locked("downtown", 108, 116, 244, 232, "store", open_sky=False)
    ground(64)

    # Subtle outskirts trees/debris beyond perimeter wall
    x, z = grids()
    woods(out > 2, 420, .35, 3)
    thickets(out > 2, 220)
    flora(out > 1, 9000)

    w.connect()
    ivy(8)
    return finish(
        "downtown",
        settings(35, 12, 4, 12),
        ((176, 40), (G + 6, 72), (GARAGE_Y + 3, 52), (G + 30, 88)),
    )


def avenues():
    # Central North-South Boulevard
    w.fill(162, G - 1, 0, 189, G - 1, L - 1, ROAD)
    # Midtown East-West Avenue
    w.fill(0, G - 1, 164, W - 1, G - 1, 185, ROAD)
    # Secondary grid streets
    for x0, x1 in ((76, 90), (262, 276)):
        w.fill(x0, G - 1, 24, x1, G - 1, L - 25, ROAD)
    for z0, z1 in ((82, 94), (256, 268)):
        w.fill(24, G - 1, z0, W - 25, G - 1, z1, ROAD)

    # Dashed center lane stripes on main avenues
    for z in range(28, L - 28):
        if z % 8 < 4 and not (160 <= z <= 189):
            w.set(175, G - 1, z, STRIPE)
            w.set(176, G - 1, z, STRIPE)
    for x in range(28, W - 28):
        if x % 8 < 4 and not (158 <= x <= 193):
            w.set(x, G - 1, 174, STRIPE)
            w.set(x, G - 1, 175, STRIPE)

    # Crosswalks around the central intersection
    for z in (161, 162, 163, 186, 187, 188):
        for x in range(164, 188, 3):
            w.fill(x, G - 1, z, x + 1, G - 1, z, STRIPE)
    for x in (159, 160, 161, 190, 191, 192):
        for z in range(166, 184, 3):
            w.fill(x, G - 1, z, x, G - 1, z + 1, STRIPE)

    # Raised curbs / sidewalks framing the central boulevard & cross avenue
    for x in (161, 190):
        for z in range(24, L - 24):
            if not (164 <= z <= 185) and not (82 <= z <= 94) and not (256 <= z <= 268):
                w.set(x, G - 1, z, "town_stone")
    for z in (163, 186):
        for x in range(24, W - 24):
            if not (162 <= x <= 189) and not (76 <= x <= 90) and not (262 <= x <= 276):
                w.set(x, G - 1, z, "town_stone")


def garage():
    """Subterranean parking garage underneath the central plaza & boulevard."""
    x0, z0, x1, z1 = 104, 112, 248, 236
    w.fill(x0 - 1, GARAGE_Y - 1, z0 - 1, x1 + 1, GARAGE_Y + 6, z1 + 1, CONCRETE)
    w.clear(x0, GARAGE_Y, z0, x1, GARAGE_Y + 4, z1)
    w.fill(x0, GARAGE_Y - 1, z0, x1, GARAGE_Y - 1, z1, ROAD)
    # Keep street slab roof solid at G-1
    w.fill(x0 - 1, GARAGE_Y + 5, z0 - 1, x1 + 1, G - 2, z1 + 1, CONCRETE)

    # Painted driving lanes & bay stripes
    for x in range(x0 + 6, x1 - 5):
        if x % 8 < 4:
            w.set(x, GARAGE_Y - 1, 174, STRIPE)
    for z in (132, 152, 196, 216):
        for x in range(x0 + 8, x1 - 8, 6):
            w.fill(x, GARAGE_Y - 1, z, x, GARAGE_Y - 1, z + 6, STRIPE)

    # Structural concrete pillars
    for x in range(x0 + 12, x1 - 8, 12):
        for z in range(z0 + 12, z1 - 8, 12):
            if abs(z - 174) <= 5:
                continue
            w.fill(x, GARAGE_Y, z, x + 1, GARAGE_Y + 4, z + 1, TOWER_CONCRETE)

    # Fluorescent lighting along the garage ceiling
    lamps(x0 + 6, z0 + 6, x1 - 6, z1 - 6, GARAGE_Y + 4, 10, .48, "east")

    # Accessible entry/exit descents from street level
    # North boulevard ramp/stairs (south: widens -x, so x=171..174, z=96..105 -> bottom at z=106)
    p0, p1 = descent(174, 96, "south", G, GARAGE_Y, 4)
    passage(p0 - 3, p1, p0, z0 + 2, GARAGE_Y, 4, lit=.45)
    w.clear(p0 - 3, GARAGE_Y, p1 - 2, p0, GARAGE_Y + 4, z0 + 3)
    w.clear(p0 - 3, G, 95, p0, G + 3, 98)
    rail(p0 - 4, 95, p0 - 4, 106, G, "east")
    rail(p0 + 1, 95, p0 + 1, 106, G, "west")

    # South plaza stairs down into the garage (north: widens +x, so x=174..177, z=252..243 -> bottom at z=242)
    s0, s1 = descent(174, 252, "north", G, GARAGE_Y, 4)
    passage(s0, z1 - 2, s0 + 3, s1, GARAGE_Y, 4, lit=.45)
    w.clear(s0, GARAGE_Y, z1 - 3, s0 + 3, GARAGE_Y + 4, s1 + 2)
    w.clear(s0, G, 250, s0 + 3, G + 3, 253)
    rail(s0 - 1, 242, s0 - 1, 253, G, "east")
    rail(s0 + 4, 242, s0 + 4, 253, G, "west")

    # Side flanking stairwells from West & East plazas
    w0, w1 = descent(92, 152, "east", G, GARAGE_Y, 3)
    passage(w0, 152, x0 + 2, 154, GARAGE_Y, 4, lit=.35)
    w.clear(w0 - 2, GARAGE_Y, 152, x0 + 3, GARAGE_Y + 4, 154)
    w.clear(90, G, 152, 93, G + 3, 154)

    e0, e1 = descent(260, 152, "west", G, GARAGE_Y, 3)
    passage(x1 - 2, 150, e0, 152, GARAGE_Y, 4, lit=.35)
    w.clear(x1 - 3, GARAGE_Y, 150, e0 + 2, GARAGE_Y + 4, 152)
    w.clear(259, G, 150, 262, G + 3, 152)

    # Tactical cover & parked wrecks inside garage
    for x, z, face in ((120, 124, "east"), (146, 138, "west"), (204, 138, "east"), (224, 124, "west"),
                       (124, 206, "east"), (198, 208, "west"), (228, 212, "north")):
        w.vehicle(pick(["burnt_car", "abandoned_car", "van_wreck"]), x, GARAGE_Y, z, face)
    for x in (136, 160, 192, 216):
        w.fill(x, GARAGE_Y, 166, x + 2, GARAGE_Y, 166, state("concrete_barrier", facing="north"))
        w.fill(x, GARAGE_Y, 182, x + 2, GARAGE_Y, 182, state("concrete_barrier", facing="south"))
    scatter(x0 + 6, z0 + 6, x1 - 6, z1 - 6, GARAGE_Y, ["wooden_crate", "concrete_rubble", "metal_scrap", "old_tire", "cardboard_boxes", "trash_bags"], 48)
    ROOMS.append(("underground garage", 176, GARAGE_Y, 174))


def twin_corporate_spire():
    """Iconic central landmark: stepped dual-tower glass skyscraper with lobby, 2nd-floor vantage gallery,
    high-altitude skybridge, rooftop parapets, and twin beacon antennas."""
    x0, z0, x1, z1 = 196, 98, 256, 158
    # Grand ground-floor podium & atrium lobby (G..G+11)
    w.fill(x0, G - 1, z0, x1, G - 1, z1, TILE)
    w.clear(x0, G, z0, x1, G + 11, z1)
    w.walls(x0, G, z0, x1, G + 11, z1, TOWER_CONCRETE)
    # Curtain wall glazing bands on lobby & 2nd floor
    for lo, hi in ((1, 4), (7, 10)):
        for x in range(x0 + 3, x1 - 2, 6):
            w.fill(x, G + lo, z0, x + 3, G + hi, z0, GLASS)
            w.fill(x, G + lo, z1, x + 3, G + hi, z1, GLASS)
        for z in range(z0 + 3, z1 - 2, 6):
            w.fill(x0, G + lo, z, x0, G + hi, z + 3, GLASS)
            w.fill(x1, G + lo, z, x1, G + hi, z + 3, GLASS)

    # Grand open lobby entrances (west onto Main Blvd, south onto Midtown Cross, north)
    opening(x0, 122, x0, 132, 5, G)
    opening(222, z1, 232, z1, 5, G)
    opening(222, z0, 232, z0, 5, G)

    # 2nd-floor vantage gallery deck (y = G+6) around the atrium
    w.fill(x0 + 1, G + 5, z0 + 1, x1 - 1, G + 5, z1 - 1, TILE)
    w.clear(x0 + 12, G + 5, z0 + 12, x1 - 12, G + 5, z1 - 12)
    rail(x0 + 12, z0 + 12, x1 - 12, z0 + 12, G + 6, "south")
    rail(x0 + 12, z1 - 12, x1 - 12, z1 - 12, G + 6, "north")
    rail(x0 + 12, z0 + 12, x0 + 12, z1 - 12, G + 6, "east")
    rail(x1 - 12, z0 + 12, x1 - 12, z1 - 12, G + 6, "west")

    # Podium ceiling / terrace roof at G+12
    w.fill(x0, G + 12, z0, x1, G + 12, z1, [("roof_felt", 0), ("cracked_concrete", .18)])
    w.walls(x0, G + 13, z0, x1, G + 13, z1, TOWER_CONCRETE)

    # Lobby columns, reception desks & interior cover
    for x in (x0 + 12, x1 - 12):
        for z in (z0 + 12, z1 - 12):
            w.fill(x, G, z, x + 1, G + 11, z + 1, TOWER_CONCRETE)
    against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, OFFICE, 28)
    against(x0 + 2, z0 + 2, x1 - 2, z1 - 2, G + 6, OFFICE, 24)
    lamps(x0 + 4, z0 + 4, x1 - 4, z1 - 4, G + 4, 8, .65, "east")
    lamps(x0 + 4, z0 + 4, x1 - 4, z1 - 4, G + 11, 8, .55, "north")

    # Interior stairwell from lobby to 2nd-floor gallery & podium terrace
    w.flight(x0 + 4, G, z0 + 8, "south", 6, 3, "stained_concrete_stairs", "stained_concrete")
    w.clear(x0 + 4, G + 6, z0 + 11, x0 + 6, G + 8, z0 + 15)
    w.flight(x1 - 8, G + 6, z1 - 14, "north", 6, 3, "stained_concrete_stairs", "stained_concrete")
    w.clear(x1 - 8, G + 12, z1 - 20, x1 - 6, G + 15, z1 - 14)

    # Stepped Dual Skyscraper Shafts: North Tower & South Tower
    def spire_shaft(tx0, tz0, tx1, tz1, top_h, spire_h):
        # Base shaft
        y_base = G + 13
        w.fill(tx0, y_base, tz0, tx1, G + top_h, tz1, TOWER_CONCRETE)
        # Glass bands wrapped around all 4 facades
        for y in range(y_base + 2, G + top_h - 1, 5):
            for x in range(tx0 + 2, tx1 - 1, 4):
                w.fill(x, y, tz0, x + 1, y + 2, tz0, GLASS)
                w.fill(x, y, tz1, x + 1, y + 2, tz1, GLASS)
            for z in range(tz0 + 2, tz1 - 1, 4):
                w.fill(tx0, y, z, tx0, y + 2, z + 1, GLASS)
                w.fill(tx1, y, z, tx1, y + 2, z + 1, GLASS)
        # Hollow upper floor interior
        w.clear(tx0 + 2, y_base, tz0 + 2, tx1 - 2, G + top_h - 2, tz1 - 2)
        # Stepped crown setback
        s1_y = G + top_h + 1
        w.fill(tx0 + 2, s1_y, tz0 + 2, tx1 - 2, s1_y + 9, tz1 - 2, TOWER_DARK)
        for y in range(s1_y + 2, s1_y + 8, 3):
            for x in range(tx0 + 4, tx1 - 3, 3):
                w.set(x, y, tz0 + 2, pick(["industrial_window", "industrial_window", "broken_industrial_window"]))
                w.set(x, y, tz1 - 2, pick(["industrial_window", "industrial_window", "broken_industrial_window"]))
            for z in range(tz0 + 4, tz1 - 3, 3):
                w.set(tx0 + 2, y, z, pick(["industrial_window", "industrial_window", "broken_industrial_window"]))
                w.set(tx1 - 2, y, z, pick(["industrial_window", "industrial_window", "broken_industrial_window"]))
        w.walls(tx0, s1_y, tz0, tx1, s1_y, tz1, TOWER_CONCRETE)
        # Uppermost cap & parapet
        cap_y = s1_y + 10
        w.fill(tx0 + 5, cap_y, tz0 + 5, tx1 - 5, cap_y + 6, tz1 - 5, TOWER_CONCRETE)
        w.walls(tx0 + 2, cap_y, tz0 + 2, tx1 - 2, cap_y, tz1 - 2, "steel_plate")
        # Antenna spire + beacon light
        mx, mz = (tx0 + tx1) // 2, (tz0 + tz1) // 2
        w.fill(mx, cap_y + 7, mz, mx, G + spire_h, mz, state("steel_beam", axis="y"))
        w.set(mx, G + spire_h + 1, mz, state("work_light", facing="north"))
        w.set(mx + 2, cap_y + 7, mz, state("steel_beam", axis="y"))
        w.set(mx + 2, cap_y + 8, mz, state("emergency_light", facing="north"))

    spire_shaft(200, 102, 224, 126, 38, 70)
    spire_shaft(228, 130, 252, 154, 46, 78)

    # High-altitude Twin Spire Skybridge connecting both shafts
    w.fill(218, G + 32, 124, 234, G + 32, 132, "steel_plate")
    w.fill(218, G + 36, 124, 234, G + 36, 132, "steel_plate")
    for z in (124, 132):
        w.fill(218, G + 33, z, 234, G + 35, z, GLASS)

    ROOMS.extend([("twin spire lobby", 226, G, 128), ("twin spire gallery", 204, G + 6, 128)])


def west_plaza_tower():
    """3-story walkable office tower directly across Main Avenue from the Twin Spire, connected via the skybridge."""
    x0, z0, x1, z1 = 96, 98, 156, 158
    quarters(x0, z0, x1, z1, 3, "stained_concrete", OFFICE, ("east", "south", "north"))
    # Upper stepped glass facade rising above walkable floors to reinforce skyscraper skyline
    top = G + 18
    w.fill(x0 + 6, top, z0 + 6, x1 - 6, top + 14, z1 - 6, TOWER_CONCRETE)
    for y in range(top + 3, top + 12, 4):
        for x in range(x0 + 8, x1 - 7, 5):
            w.fill(x, y, z0 + 6, x + 2, y + 1, z0 + 6, GLASS)
            w.fill(x, y, z1 - 6, x + 2, y + 1, z1 - 6, GLASS)
        for z in range(z0 + 8, z1 - 7, 5):
            w.fill(x0 + 6, y, z, x0 + 6, y + 1, z + 2, GLASS)
            w.fill(x1 - 6, y, z, x1 - 6, y + 1, z + 2, GLASS)
    w.walls(x0 + 6, top + 15, z0 + 6, x1 - 6, top + 15, z1 - 6, "steel_plate")
    # Ensure skybridge entrance door at 2nd floor east wall (y = G+6, z = 124..128)
    w.fill(x1 - 1, G + 5, 122, x1 + 1, G + 5, 130, "stained_concrete")
    w.clear(x1 - 2, G + 6, 124, x1 + 1, G + 8, 128)
    # Stairs from ground lobby directly up to 2nd floor near east side
    w.flight(x1 - 10, G, 114, "south", 6, 3, "stained_concrete_stairs", "stained_concrete")
    w.clear(x1 - 10, G + 6, 117, x1 - 8, G + 8, 121)
    ROOMS.append(("west plaza tower", 126, G, 128))


def skybridge():
    """Elevated steel & glass enclosed walkway spanning across Main Avenue between West Plaza Tower and Twin Spire."""
    x0, x1 = 156, 196
    z0, z1 = 123, 129
    y_floor = G + 5
    # Clear path across the bridge
    w.fill(x0, y_floor, z0, x1, y_floor, z1, "steel_plate")
    w.fill(x0, y_floor + 4, z0, x1, y_floor + 4, z1, "steel_plate")
    w.clear(x0, y_floor + 1, z0 + 1, x1, y_floor + 3, z1 - 1)
    # Glass side walls with steel mullions
    for x in range(x0, x1 + 1):
        mat = state("steel_beam", axis="y") if (x - x0) % 5 == 0 else GLASS
        w.fill(x, y_floor + 1, z0, x, y_floor + 3, z0, mat)
        w.fill(x, y_floor + 1, z1, x, y_floor + 3, z1, mat)
    # Support steel trusses down to sidewalk curbs
    for x in (161, 190):
        w.fill(x, G, z0, x, y_floor - 1, z0, state("steel_beam", axis="y"))
        w.fill(x, G, z1, x, y_floor - 1, z1, state("steel_beam", axis="y"))
    # Clear entry openings into both towers' 2nd floor galleries
    w.clear(x0 - 2, y_floor + 1, z0 + 1, x0 + 1, y_floor + 3, z1 - 1)
    w.clear(x1 - 1, y_floor + 1, z0 + 1, x1 + 2, y_floor + 3, z1 - 1)
    # Interior lights & tactical cover
    for x in range(x0 + 4, x1 - 3, 8):
        w.set(x, y_floor + 3, (z0 + z1) // 2, state("tube_light" if chance(.65) else "broken_tube_light", facing="east"))
    prop(170, y_floor + 1, z0 + 2, "wooden_crate")
    prop(182, y_floor + 1, z1 - 2, "concrete_barrier", "west")
    ROOMS.append(("skybridge", 176, G + 6, 126))


def surrounding_blocks():
    # NW Apartment Block
    quarters(30, 30, 72, 76, 3, "office_plaster", HOME, ("east", "south"))
    ROOMS.append(("nw apartments", 51, G, 53))

    # NE Bank & Exchange
    quarters(280, 30, 324, 76, 2, "town_stone", OFFICE, ("west", "south"))
    ROOMS.append(("ne bank", 302, G, 53))

    # SW Civic Apartments
    quarters(30, 192, 72, 250, 3, "factory_brick", HOME, ("east", "north"))
    ROOMS.append(("sw apartments", 51, G, 221))

    # South-Central Commerce Tower (walkable lobby + retail + upper setback)
    quarters(96, 192, 156, 250, 3, "whitewashed_brick", OFFICE, ("east", "north", "south"))
    w.fill(104, G + 18, 200, 148, G + 26, 242, TOWER_CONCRETE)
    w.walls(104, G + 27, 200, 148, G + 27, 242, "steel_plate")
    ROOMS.append(("commerce tower", 126, G, 221))

    # SE Tech Plaza
    quarters(196, 192, 256, 250, 3, "stained_concrete", OFFICE, ("west", "north", "south"))
    w.fill(204, G + 18, 200, 248, G + 29, 242, TOWER_DARK)
    w.walls(204, G + 30, 200, 248, G + 30, 242, "steel_plate")
    ROOMS.append(("tech plaza", 226, G, 221))

    # East Mid-Rise Apartments
    quarters(280, 192, 324, 250, 3, "ochre_plaster", HOME, ("west", "north"))
    ROOMS.append(("east apartments", 302, G, 221))

    # North & South edge commercial blocks framing the skyline vista
    hall(96, 32, 156, 74, 8, "stained_concrete", [("south", 122, 128, True), ("east", 50, 56, True)], OFFICE, JUNK, 45, windows=((3, 4),))
    hall(196, 32, 256, 74, 8, "town_stone", [("south", 222, 228, True), ("west", 50, 56, True)], OFFICE, JUNK, 45, windows=((3, 4),))
    quarters(96, 276, 156, 320, 2, "rose_plaster", HOME, ("north", "east"))
    quarters(196, 276, 256, 320, 2, "factory_brick", HOME, ("north", "west"))
    ROOMS.extend([("north west store", 126, G, 53), ("north east store", 226, G, 53),
                  ("south west flats", 126, G, 298), ("south east flats", 226, G, 298)])


def streetscape():
    # Concrete sidewalk planters with dead urban trees/shrubs along central boulevard
    for x in (159, 192):
        for z in (106, 146, 202, 240):
            w.fill(x - 1, G, z - 1, x + 1, G, z + 1, "stained_concrete")
            w.set(x, G, z, "dead_turf")
            if chance(.7):
                w.set(x, G + 1, z, state("dead_log", axis="y"))
                w.set(x, G + 2, z, "dead_branch")
            else:
                w.set(x, G + 1, z, "bush")
    # Jersey barriers & traffic chicanes along the central intersection
    chicane(164, 150, 187, 160, "x")
    chicane(164, 189, 187, 199, "x")
    chicane(144, 166, 156, 183, "z")
    chicane(194, 166, 206, 183, "z")
    # Rubble & debris cover scattered across avenues
    cover(162, 30, 189, 158, 12)
    cover(162, 190, 189, 320, 12)
    cover(28, 164, 158, 185, 10)
    cover(194, 164, 324, 185, 10)
    # Street benches & bins on sidewalks
    for x in (158, 193):
        for z in (116, 138, 212, 232):
            prop(x, G, z, "park_bench", "east" if x < 176 else "west")


def wrecks():
    for box, n in (
        ((163, 30, 188, 158), 6),
        ((163, 190, 188, 320), 6),
        ((30, 165, 158, 184), 5),
        ((194, 165, 322, 184), 5),
        ((77, 30, 89, 320), 4),
        ((263, 30, 275, 320), 4),
        ((30, 83, 322, 93), 3),
        ((30, 257, 322, 267), 3),
    ):
        park(*box, n)


def lights():
    for x in (160, 191):
        lamp_line(x, 30, x, 156, "east" if x < 176 else "west", 20)
        lamp_line(x, 194, x, 318, "east" if x < 176 else "west", 20)
    for z in (162, 187):
        lamp_line(30, z, 156, z, "south" if z < 175 else "north", 22)
        lamp_line(196, z, 322, z, "south" if z < 175 else "north", 22)


def outside():
    gates = (
        (162, 22, 189, 22),
        (162, L - 23, 189, L - 23),
        (W - 23, 164, W - 23, 185),
        (22, 164, 22, 185),
    )
    ring_wall(22, 22, W - 23, L - 23, 7, CONCRETE, gaps=gates, wire=True)
    # Corner barrier guard posts
    for a, b, c, d in ((162, 0, 189, 25), (162, L - 26, 189, L - 1), (W - 26, 164, W - 1, 185), (0, 164, 25, 185)):
        w.clear(a, G, b, c, G + 6, d)
        w.fill(a, G - 1, b, c, G - 1, d, ROAD)

    # 4 named extracts
    exit_to("skyline_plaza", (168, G, 26), (183, G + 3, 35))
    exit_to("garage_exit", (148, GARAGE_Y, 224), (158, GARAGE_Y + 3, 234), 10)
    exit_to("east_boulevard", (330, G, 168), (344, G + 3, 181))
    # North-west subway exit alcove
    w.clear(46, G, 80, 56, G + 4, 83)
    exit_to("north_subway", (46, G, 78), (56, G + 3, 86), chance=.75)

    # 12 balanced perimeter spawns
    spawns = (
        (36, 174, -90),
        (82, 36, 0),
        (175, 44, 0),
        (269, 36, 0),
        (316, 174, 90),
        (316, 88, 90),
        (316, 262, 90),
        (269, 314, 180),
        (175, 314, 180),
        (82, 314, 180),
        (36, 262, -90),
        (36, 88, -90),
    )
    for x, z, yaw in spawns:
        spawn(x, z, yaw, G)


if __name__ == "__main__":
    sys.exit(main())
