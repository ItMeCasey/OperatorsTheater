"""Every wrecked vehicle and how it is painted. North is the front; coordinates are sixteenths over the whole vehicle."""
import math

from models import box
from rounds import part, rod, tire
from weather import turned

ANGLES = (0, 22.5, -22.5, 45, -45)


def tilt(start, end, material, axis, angle, middle=None):
    """A box turned around its own middle, or around {@code middle}."""
    e = box(list(start), list(end), material)
    if angle:
        e["turn"] = (axis, angle, middle or [(a + b) / 2 for a, b in zip(start, end)])
    return e


def slope(a, b, lo, hi, paint, thick=1.0, span="x", back=None, deep=.5):
    """
    A sloped plate whose outer face runs from {@code a} to {@code b}, each given in the two axes that are not {@code span}, in the order x, y, z. It lies to the
    right of that way. {@code back} (axis, value) fills the wedge behind it as far as that in steps.
    """
    s = "xyz".index(span)
    p, q = [k for k in range(3) if k != s]
    d = (b[0] - a[0], b[1] - a[1])
    long = math.hypot(*d)
    way = (d[0] / long, d[1] / long)
    out = []
    for along, other in ((p, q), (q, p)):
        for angle in ANGLES:
            m, _ = turned((span, angle, (0, 0, 0)))
            v = m[:, along]
            if abs(abs(v[p] * way[0] + v[q] * way[1]) - 1) < 2e-3:
                n = (way[1], -way[0])
                middle = [0, 0, 0]
                middle[p], middle[q] = (a[0] + b[0]) / 2 + n[0] * thick / 2, (a[1] + b[1]) / 2 + n[1] * thick / 2
                count = max(1, math.ceil((hi - lo) / 32))
                for k in range(count):
                    middle[s] = lo + (hi - lo) * (k + .5) / count
                    half = [0, 0, 0]
                    half[along], half[other], half[s] = long / 2, thick / 2, (hi - lo) / count / 2
                    out.append(tilt([c - h for c, h in zip(middle, half)], [c + h for c, h in zip(middle, half)], paint, span, angle))
                break
        if out:
            break
    assert out, f"no angle for {a} {b}"
    if back:
        k = "xyz".index(back[0])
        i, j = (0, 1) if k == p else (1, 0)
        other = q if k == p else p
        steps = max(1, round(abs(b[j] - a[j]) / deep))
        for n in range(steps):
            u0, u1 = (a[j] + (b[j] - a[j]) * (n + c) / steps for c in (0, 1))
            r0, r1 = (a[i] + (b[i] - a[i]) * (n + c) / steps for c in (0, 1))
            edge = max(r0, r1) + .05 if back[1] > max(r0, r1) else min(r0, r1) - .05
            start, end = [0, 0, 0], [0, 0, 0]
            start[k], end[k] = min(edge, back[1]), max(edge, back[1])
            start[other], end[other] = min(u0, u1), max(u0, u1)
            start[s], end[s] = lo + .04, hi - .04
            if end[k] - start[k] > .05:
                out.append(box(start, end, paint))
    return out


def tube(middle, r, lo, hi, paint, axis=2, cap=None, look="plain", ends=(True, True)):
    """A round thing of any length, in pieces no longer than two blocks."""
    n = max(1, math.ceil((hi - lo) / 28))
    at = [lo + (hi - lo) * k / n for k in range(n + 1)]
    return [e for k in range(n) for e in rod(middle, r, at[k], at[k + 1], paint, axis, cap, look=look, ends=(ends[0] and k == 0, ends[1] and k == n - 1))]


def dome(x, z, y, r, tall, paint, layers=16):
    """Cast armor: rings that draw in toward the top."""
    out = []
    for k in range(layers):
        lo, hi = y + tall * k / layers, y + tall * (k + 1) / layers
        out += rod((x, z), r * math.sqrt(max(.05, 1 - ((k + .5) / layers) ** 2 * .82)), lo, hi, paint, 1, (paint, "dome"), look="flat", ends=(False, True))
    return out


def panel(x0, x1, y0, y1, z0, z1, holes, paint, step=1.0):
    """The side of a body with round openings (z, y, r) for the wheels."""
    out, at = [], z0
    cuts = sorted((c - r, c + r, c, y, r) for c, y, r in holes)
    for lo, hi, c, y, r in cuts:
        if lo > at:
            out.append(box([x0, y0, at], [x1, y1, lo], paint))
        a = max(lo, z0)
        while a < min(hi, z1) - 1e-6:
            b = min(a + step, hi, z1)
            top = y + math.sqrt(max(0, r * r - min((a - c) ** 2, (b - c) ** 2)))
            if top < y1 - .05:
                out.append(box([x0, max(y0, top), a], [x1, y1, b], paint))
            a = b
        at = max(at, hi)
    if at < z1:
        out.append(box([x0, y0, at], [x1, y1, z1], paint))
    return out


def lip(x0, x1, z, y, r, paint, turns=(-67.5, -45, -22.5, 0, 22.5, 45, 67.5)):
    """The flared edge over a wheel."""
    long = 2 * r * math.tan(math.radians(11.25)) + .15
    out = []
    for t in turns:
        s, c = math.sin(math.radians(t)), math.cos(math.radians(t))
        pz, py = z + r * s, y + r * c
        a = (pz - long / 2 * c, py + long / 2 * s)
        b = (pz + long / 2 * c, py - long / 2 * s)
        out += slope((a[1], a[0]), (b[1], b[0]), x0, x1, paint, .8)
    return out


def wheel(x, z, r=5.5, wide=5, flat=False, rim="steel", y=0.0):
    """(x, z) is its low side and its middle. A flat one has sunk."""
    m = (y + r - (r * .2 if flat else 0), z)
    b = tire(m, r, x, wide, 0, r * .6) + rod(m, r * .61, x + wide * .16, x + wide * .84, rim, 0, (rim, "hub")) + rod(m, r * .17, x + wide * .06, x + wide * .94, "gunmetal", 0, ("gunmetal", "lid"))
    if flat:
        b.append(box([x - .4, y + .02, z - r * .75], [x + wide + .4, y + r * .24, z + r * .75], "rubber"))
    return b


def blocks_under(x, z, wide=5, tall=5):
    """Bricks where a wheel was, and the bare hub on them."""
    return [box([x, 0, z - 3.6], [x + wide, tall * .5, z + 3.4], "concrete"), box([x + .4, tall * .5, z - 3], [x + wide - .4, tall, z + 2.8], "concrete")] + rod((tall + 1.6, z), 1.7, x + .6, x + wide - .4, "rust", 0, ("rust", "lid"))


def lamp(x, y, z, r=1.5, whole=True, face="north"):
    lo, hi = (z, z + 1.6) if face == "north" else (z - 1.6, z)
    look = ("glass" if whole else "black", "plain")
    return rod((x, y), r, lo + (.3 if face == "north" else 0), hi - (0 if face == "north" else .3), "steel", 2, look) + rod((x, y), r + .35, lo + .15, hi - .15, "gunmetal", 2, hole=r)


def text(face, start, end, digits):
    return part(start, end, ("mark", digits), (face,))


def grab(x, y, z0, z1, out=1):
    """A rail along z that stands off a wall to the side {@code out}."""
    a, b = sorted((x, x + out))
    return [box([b - .5 if out > 0 else a, y, z0], [b if out > 0 else a + .5, y + .5, z1], "steel")] + [box([a, y, z], [b, y + .5, z + .5], "steel") for z in (z0, z1 - .5)]


def rail(points, y, paint="steel", thick=.7):
    """Rails between neighboring (x, z) points at one height."""
    return [box([min(a[0], b[0]), y, min(a[1], b[1])], [max(a[0], b[0]) + thick, y + thick, max(a[1], b[1]) + thick], paint) for a, b in zip(points, points[1:])]


# ------------------------------------------------------------------ what the army left

def link(x, wide, y, z, angle, upright=False):
    """One link of a track with its raised bar and the guide in its middle."""
    long, thick = 3.1, 1.3
    if upright:
        start, end = [x, y - long / 2, z - thick / 2], [x + wide, y + long / 2, z + thick / 2]
    else:
        start, end = [x, y - thick / 2, z - long / 2], [x + wide, y + thick / 2, z + long / 2]
    e = tilt(start, end, "gunmetal", "x", angle)
    middle = [x + wide / 2, y, z]
    flat, along = (2, 1) if upright else (1, 2)
    grow = [.9 if k == along else -.25 if k == flat else .5 for k in range(3)]
    return [e, tilt([a + g for a, g in zip(start, grow)], [a - g for a, g in zip(end, grow)], "dark", "x", angle, middle)]


def track(x, wide, gone=()):
    """All around the wheels; {@code gone} is a range of z where its lower run and front are missing."""
    out, lost = [], lambda z, y: gone and gone[0] <= z <= gone[1] and y < 13
    front, rear, axle, r = 44, 129, 9, 5.3
    z = 52.0
    while z < 122.5:
        out += [] if lost(z, .8) else link(x, wide, .8, z, 0)
        z += 3.25
    z = front
    while z < rear + 1:
        # it hangs a little between the rollers
        out += link(x, wide, axle + r - .5 * math.sin((z - front) / 85 * math.pi * 3) ** 2, z, 0)
        z += 3.25
    for middle, side in ((front, -1), (rear, 1)):
        for t in (22.5, 45, 67.5, 90, 112.5, 135, 157.5):
            s, c = math.sin(math.radians(t)), math.cos(math.radians(t))
            pz, py = middle + side * r * s, axle + r * c
            if lost(pz, py):
                continue
            if 45 < t < 135:
                out += link(x, wide, py, pz, (90 - t) * -side * -1, True)
            else:
                out += link(x, wide, py, pz, t * side if t <= 45 else (t - 180) * side)
        for k in (1, 2):
            pz, py = middle + side * (r * .38 - 3 * k * .92) + side * 0, axle - r * .92 - 3 * k * .38
            pz = middle - side * (-r * .38 + 3.1 * k * .924)
            py = axle - r * .924 - 3.1 * k * .383
            if py > 1 and not lost(pz, py):
                out += link(x, wide, py, pz, -22.5 * side)
    return out


def battle_tank():
    b = track(1, 9) + track(38, 9, (30, 84))
    for x, side in ((1, 0), (38, 1)):
        for k in range(6):
            z = 53.5 + k * 13.6
            if side and k == 1:
                b += rod((7, z), 2, x, x + 5, "rust", 0, ("rust", "lid"))
                continue
            for lo in (x + .9, x + 5.1):
                b += rod((6.9, z), 5.5, lo, lo + 3, "rubber", 0, ("rubber", "plain"), look="band") + rod((6.9, z), 4.6, lo - .1, lo + 3.1, "olive_flat", 0, ("olive_flat", "hub"))
            b += rod((6.9, z), 1.6, x + .4, x + 8.6, "olive", 0, ("olive", "lid"))
        for z, r in ((44, 4.4), (129, 4.5)):
            b += rod((9, z), r, x + 1.2, x + 3.4, "olive_flat", 0, ("olive_flat", "hub")) + rod((9, z), r, x + 5.6, x + 7.8, "olive_flat", 0, ("olive_flat", "hub")) + rod((9, z), 1.7, x + .5, x + 8.5, "gunmetal", 0, ("gunmetal", "lid"))
        # fender with boxes on it, bent up in front
        lo, hi = (.3, 10.4) if side == 0 else (37.6, 47.7)
        b += [box([lo, 15.8, 41], [hi, 16.5, 138], "olive")]
        skirt = lo if side == 0 else hi - .5
        b += [box([skirt, 13.6, z], [skirt + .5, 15.9, z + 17.6], "olive") for z in ((42, 60, 78, 114) if side == 0 else (60, 96, 114))]
        for z, long, tall in ((70, 15, 4), (87, 18, 4.6), (107, 12, 4)) if side == 0 else ((66, 20, 4.4), (104, 14, 4)):
            q = lo + .9 if side == 0 else hi - 6.4
            b += [box([q, 16.4, z], [q + 5.5, 16.4 + tall, z + long], "olive"), box([q - .15, 15.9 + tall, z - .15], [q + 5.65, 16.8 + tall, z + long + .15], "olive_flat")]
            b += [box([q - .4 if side == 0 else q + 5.4, 15 + tall, z + long * f], [q + .1 if side == 0 else q + 5.9, 16.6 + tall, z + long * f + .9], "steel") for f in (.2, .72)]
    # hull: a long sloped plate in front, one below it that falls back
    b += [box([10, 4.6, 43], [38, 15.9, 137], "olive_flat"), box([10, 15.6, 63], [38, 22, 136], "olive")]
    b += slope((11, 36.4), (22, 36.4 + 11 / math.tan(math.radians(22.5))), 10, 38, "olive", 1.2, back=("z", 64))[:]
    b += slope((4.8, 42.6), (11, 36.4), 10, 38, "olive", 1, back=("z", 44))
    # on the front plate: splash board, spare links, lamps in cages, hooks, the driver's hatch
    for k in range(5):
        b += [tilt([13 + k * 4.4, 16.4, 43.6], [16.8 + k * 4.4, 17.8, 48.4], "rust" if k == 3 else "gunmetal", "x", -22.5, [24, 16.6, 46])]
    b += [tilt([11, 18.4, 50], [37, 20.8, 50.8], "olive_flat", "x", -22.5, [24, 18.6, 50.4])]
    for x, ok in ((12.6, True), (35.4, False)):
        b += lamp(x, 16.2, 39.4, 1.5, ok) + [box([x - 2.2, 13.2, 40.4], [x + 2.2, 14.6, 42.6], "olive_flat")] + [box([x + q, 14, 38.6], [x + q + .4, 18.6, 39], "steel") for q in (-2.2, -.2, 1.8)] + [box([x - 2.2, 18.4, 38.6], [x + 2.2, 18.8, 41.6], "steel")]
        b += [box([x - 1, 8.6, 36.6], [x + 1, 11.4, 38.8], "gunmetal"), box([x - .5, 9.3, 35.4], [x + .5, 10.7, 37], "steel")]
    b += rod((16.6, 66), 3.2, 22, 22.9, "olive_flat", 1, ("olive_flat", "lid")) + [box([14.4, 22.3, 60.8], [18.8, 23.7, 62.2], "glass")]
    # turret: cast, low and round, with the gun in a canvas cuff
    b += rod((24, 86), 15.4, 21.8, 23, "gunmetal", 1) + dome(24, 86, 22.8, 16, 11.4, "olive", 19)
    b += rod((28, 70.4), 4.7, 17.6, 30.4, "olive_flat", 0, ("olive_flat", "plain")) + [box([18.4, 24, 69], [29.6, 32, 80], "olive")]
    b += rod((24, 28), 3.5, 61.6, 68, "burlap", 2, look="hoops") + tube((24, 28), 2.35, 34, 62, "olive_flat") + tube((24, 28), 2.05, 3, 34, "olive_flat") + rod((24, 28), 3.1, 17, 26, "olive", 2) + rod((24, 28), 2.5, 15.6, 27.4, "olive_flat", 2) + rod((24, 28), 2.6, 1.4, 4, "gunmetal", 2, ("gunmetal", "open"))
    b += rod((19.4, 28), .8, 62, 66.4, "gunmetal", 2, ("gunmetal", "open"))
    # commander's hatch open, loader's shut, the machine gun, the lamp beside the gun
    b += rod((30.4, 89), 5.2, 32.6, 34.8, "olive_flat", 1, ("black", "open")) + rod((30.4, 39.4), 4.7, 94, 95, "olive", 2, ("olive_flat", "lid")) + [box([29.4, 34.4, 93.4], [31.4, 36, 95], "gunmetal")]
    b += [tilt([29.6, 33.6, 83.4], [31.2, 35.4, 84.6], "glass", "y", a, [30.4, 34, 89]) for a in (-45, -22.5, 0, 22.5, 45)]
    b += rod((17.4, 90), 4.4, 33, 34, "olive_flat", 1, ("olive_flat", "lid"))
    b += [box([16.7, 34, 83.4], [18.1, 38.4, 84.8], "gunmetal"), box([15.8, 38, 81], [19, 41, 91], "gunmetal"), box([19, 37.4, 83], [22.4, 41.4, 87.4], "olive"), box([16.8, 38.4, 91], [18, 39.2, 94], "dark")] + rod((17.4, 39.8), .75, 66, 81, "gunmetal", 2, ("gunmetal", "open")) + rod((17.4, 39.8), 1.15, 74, 81, "dark", 2, look="hoops")
    b += rod((35, 31.6), 2.8, 69.4, 73, "olive_flat", 2, ("glass", "plain")) + [box([34, 27.4, 71], [36, 30, 73.6], "gunmetal")]
    # smoke tubes, rails, bins and a roll of canvas behind, an antenna
    for x, way in ((9.4, -1), (38.6, 1)):
        b += [q for k in range(4) for q in rod((26.4 + (k % 2) * 2.4, 78 + (k // 2) * 3), 1, x - 1.6, x + 1.6, "olive_flat", 0, ("black", "open"))]
        b += grab(x + (0 if way < 0 else -1), 29.6, 86, 96, way)
    b += [box([13, 24.4, 99], [35, 31.6, 107], "olive"), box([12.8, 30.9, 98.8], [35.2, 32, 107.2], "olive_flat"), box([23.7, 24.2, 107], [24.3, 31.6, 107.3], "dark"), box([17, 28.6, 107], [19, 30.6, 107.5], "steel"), box([29, 28.6, 107], [31, 30.6, 107.5], "steel")]
    b += rod((34, 103), 1.9, 14.6, 33.4, "burlap", 0, ("burlap", "rings"), look="hoops") + [box([18, 31.9, 100.8], [18.7, 36.1, 105.2], "dark"), box([29, 31.9, 100.8], [29.7, 36.1, 105.2], "dark")]
    b += rod((12.6, 96), .8, 32, 34, "gunmetal", 1) + [box([12.4, 34, 95.8], [12.8, 47.6, 96.2], "black")]
    b += [text("west", [12.7, 25.4, 99.4], [12.7, 29.8, 106.6], "207"), text("east", [35.3, 25.4, 99.4], [35.3, 29.8, 106.6], "207")]
    # engine deck
    b += [box([11, 21.9, 109], [37, 22.6, 135], "olive_flat")] + [box([x, 22.5, z], [x + 10.4, 23, z + 1], "dark") for x in (12.6, 25) for z in range(111, 124, 2)] + rod((18, 129.6), 3.8, 22.5, 23.2, "gunmetal", 1, ("dark", "hub")) + rod((30, 129.6), 3.8, 22.5, 23.2, "gunmetal", 1, ("dark", "hub")) + [box([23.6, 22.5, 109.4], [24.4, 23, 134.6], "steel")]
    b += [box([10.4, 8, 136.8], [37.6, 20.8, 138.2], "olive")]
    for x in (11, 25.2):
        b += tube((18.6, 139.9), 3.9, x, x + 12, "olive_flat", 0, ("olive_flat", "lid"), "hoops") + [box([x + q, 14.2, 137.6], [x + q + .8, 23, 143.9], "gunmetal") for q in (2.2, 9)]
    b += [box([15, 9, 138], [18, 12, 139.6], "gunmetal"), box([30, 9, 138], [33, 12, 139.6], "gunmetal"), box([39.4, 12.6, 136], [45, 15, 138.6], "red")]
    # a tow cable along the hull, and the track that came off in front of the wheels
    b += rod((11.4, 23.2), .55, 64, 74, "steel", 2, look="cable")
    for k in range(8):
        b += link(37.6 + (k % 3) * .3, 9, .8, 70.4 - k * 3.25, 0)
    return [e for e in b if e]


def troop_carrier():
    paint, r = "olive", 7.6
    axles = (22, 45, 77, 100)
    roof, waist, nose = 29, 17, 6
    b = [box([10, 6.4, 16], [38, 15.6, 116], "dark"), box([8, waist, 36], [40, roof - .1, 118], paint)]
    # the sides lean in above the waist, the bow is a long plate over a short one
    lean = (roof - waist) * math.tan(math.radians(22.5))
    b += slope((3, waist), (3 + lean, roof), 35, 119, paint, 1, "z", ("x", 12)) + slope((45, waist), (45 - lean, roof), 35, 119, paint, 1, "z", ("x", 36))
    dz = (roof - waist) / math.tan(math.radians(22.5))
    b += slope((waist, nose), (roof, nose + dz), 8.4, 39.6, paint, 1.1)
    for k in range(24):
        y = waist + k * .5
        b.append(box([8.6, y, nose + (y - waist) / math.tan(math.radians(22.5)) + 1.2], [39.4, y + .5, 38], paint))
    b += slope((7, 16), (waist, 6), 6, 42, paint, 1, back=("z", 18))
    # mudguards with an arch over every wheel
    for x0, x1 in ((2, 8), (40, 46)):
        b += panel(x0, x1, 8.6, waist + .2, 12, 117, [(z, r - .2, r + 1.2) for z in axles], paint)
        b += [e for z in axles for e in lip(x0 - .4, x1 + .4, z, r - .2, r + 1.1, "olive_flat", (-45, -22.5, 0, 22.5, 45))]
    for i, z in enumerate(axles):
        b += wheel(1.4, z, r, 7.4, i == 1, "olive_flat") + (wheel(39.2, z, r, 7.4, i == 3, "olive_flat") if i else blocks_under(39.6, z, 6, 6))
    # small turret with a long thin gun
    b += rod((24, 47), 9.4, roof - .2, roof + .8, "gunmetal", 1)
    b += dome(24, 47, roof + .8, 9, 6.2, paint, 10)
    b += [box([20.6, roof + 1.4, 36], [27.4, roof + 6, 44], paint), box([28, roof + 1.8, 35.6], [31, roof + 5, 40], "olive_flat"), box([28.4, roof + 2.3, 35.3], [30.6, roof + 4.4, 35.8], "glass")] + tube((24, roof + 3.8), 1.05, 12, 37, "gunmetal", 2) + rod((24, roof + 3.8), 1.5, 9.4, 13, "gunmetal", 2, ("gunmetal", "open")) + rod((24, roof + 3.8), 1.6, 28, 36.4, "olive_flat", 2) + rod((21.6, roof + 3.4), .6, 30, 37, "gunmetal", 2, ("gunmetal", "open"))
    b += rod((27.6, 50), 2.8, roof + 6.8, roof + 7.6, "olive_flat", 1, ("olive_flat", "lid")) + [q for k in range(3) for q in rod((roof + 2.4 + k * 1.9, 52), .9, 13.4, 16.6, "olive_flat", 0, ("black", "open"))]
    # on the roof: hatches, one open, a grille, boxes, a roll, an antenna
    b += [box([12, roof - .1, 62], [22.4, roof + .8, 74], "olive_flat"), box([25.6, roof - .1, 62], [36, roof + .3, 74], "black"), tilt([35.4, roof + .2, 62], [36.4, roof + 10, 74], "olive_flat", "z", -22.5, [36, roof, 68]), box([16, roof + .7, 66], [18, roof + 1.3, 70], "steel")]
    b += [box([14, roof - .1, 98], [34, roof + .5, 114], "olive_flat")] + [box([15.4, roof + .4, z], [32.6, roof + 1, z + 1], "dark") for z in range(100, 113, 2)] + [box([10.4, roof, 80], [17.6, roof + 5, 92], "olive"), box([10.2, roof + 4.4, 79.8], [17.8, roof + 5.4, 92.2], "olive_flat")] + rod((roof + 2, 87), 2, 21, 36, "burlap", 0, ("burlap", "rings"), look="hoops")
    b += rod((37, 80), .7, roof, roof + 2, "gunmetal", 1) + [box([36.8, roof + 2, 79.8], [37.2, roof + 16, 80.2], "black")] + [box([x, roof, 95.4], [x + 1, roof + 2, 96.4], "steel") for x in (11, 36)] + [box([11, roof + 1.6, 95.5], [37, roof + 2.3, 96.2], "steel")]
    # driver's windows with lids, lamps in cages, a board against waves, hooks, tools
    for x in (12, 27.4):
        b += [tilt([x, roof - 4.6, 28.6], [x + 8.4, roof - 1.4, 30.4], "glass", "x", 22.5), tilt([x - .3, roof - 1.5, 27], [x + 8.7, roof - .7, 32.6], "olive_flat", "x", -22.5)]
    b += [tilt([11, 20.4, 12.4], [37, 21.2, 23], "olive_flat", "x", -22.5)]
    for x, ok in ((8.6, True), (39.4, False)):
        b += lamp(x, 19.6, 8.4, 1.6, ok) + [box([x - 2, 17, 9.4], [x + 2, 18.8, 12.4], paint)] + [box([x + q, 18, 7.4], [x + q + .4, 22.6, 7.8], "steel") for q in (-2, -.2, 1.6)] + [box([x - 2, 22.4, 7.4], [x + 2, 22.8, 10.6], "steel")]
    b += [box([x, 11, 8.6], [x + 2, 13.6, 12], "gunmetal") for x in (13, 33)]
    # sides: a door between the axles, firing ports, rails, exhaust, stowage
    for side, x in ((0, 3), (1, 45)):
        s = 1 if side == 0 else -1
        b += [box([x - .5 if side == 0 else x - 1, 9, 56], [x + 1 if side == 0 else x + .5, waist - .3, 66], "olive_flat")]
        plate = lambda y0, y1, z0, z1, m, far=.3: tilt([x - far if side == 0 else x - .4, y0, z0], [x + .4 if side == 0 else x + far, y1, z1], m, "z", -22.5 * s, [x, waist, 60])
        b += [plate(18, 28, 56, 66, "olive_flat"), plate(22.6, 24.4, 57, 58.4, "steel", .8)] + [plate(23.4, 26, z, z + 2.6, "black", .35) for z in (70, 80, 90)] + [plate(23, 26.4, z - .4, z + 3, "olive_flat", .32) for z in (70, 80, 90)]
        b += [plate(18.4, 19, 72, 96, "steel", 1.2), plate(20.4, 24, 40, 53, "olive", .1)]
    b += tube((43.4, 22.4), 1.7, 97, 116, "rust", 2, ("rust", "open"), "hoops") + tube((4.6, 22.4), 1.7, 97, 116, "rust", 2, ("rust", "open"), "hoops")
    b += [tilt([3.2, 19, 38], [3.2 + .02, 25.6, 53], "olive", "z", -22.5, [3, waist, 45])]
    e = part([2.75, 18.8, 40], [2.75, 25.2, 53], ("mark", "314"), ("west",)); e["turn"] = ("z", -22.5, [3, waist, 45]); b.append(e)
    e = part([45.25, 18.8, 40], [45.25, 25.2, 53], ("mark", "314"), ("east",)); e["turn"] = ("z", 22.5, [45, waist, 45]); b.append(e)
    # the back: two doors, one open
    b += [box([9, 9, 116], [39, 28, 118.6], paint), box([24.4, 11, 118.5], [36, 27, 119.4], "olive_flat"), box([12, 11, 118.4], [23.6, 27, 118.9], "black"), box([10.6, 11, 118.6], [11.8, 27, 127.6], "olive_flat"), box([11.7, 17, 124], [12.3, 18, 127], "steel"), box([33.4, 18, 119.3], [34.4, 21, 120], "steel"), box([27, 21, 119.3], [31, 24, 119.7], "glass"), box([14, 7.6, 116], [34, 9.2, 123], "gunmetal")]
    b += [box([5, 18, 118.4], [8, 20.4, 119.4], "red"), box([40, 18, 118.4], [43, 20.4, 119.4], "red"), box([40.4, 9.6, 116.6], [44.6, 16, 119], "olive")]
    return b


def scout_car():
    paint, r = "tan", 6.2
    b = [box([6, 6, 5], [26, 8.6, 77], "dark"), box([8.4, 8.4, 5], [23.6, 17, 27], "dark")]
    # hood: high in the middle, it falls to the front; round wings beside it
    b += [box([7.6, 16.2, 7], [24.4, 18.6, 27], paint), box([14.6, 18.4, 8], [17.4, 19, 26], paint), box([7.4, 8, 4.6], [24.6, 17.6, 7.2], paint)]
    b += [box([10 + k * 1.9, 10.4, 4.3], [11 + k * 1.9, 16.4, 5], "black") for k in range(7)] + lamp(8.9, 14.4, 3.7, 1.3, True) + lamp(23.1, 14.4, 3.7, 1.3, False)
    b += slope((16.2, 6.8), (18.6, 9.2), 7.6, 24.4, paint, .8)
    for x0, x1, inner in ((1.6, 8, 0), (24, 30.4, 1)):
        for z in (15, 63):
            b += lip(x0, x1, z, r, r + 1.7, paint, (-67.5, -45, -22.5, 0, 22.5, 45, 67.5))
            b += [box([x0 + .3, r + r + 1.2, z - 2.6], [x1 - .3, r + r + 2.3, z + 2.6], paint)]
        side = x1 - 1.6 if inner == 0 else x0
        b += panel(side - (0 if inner else 2.6), side + (2.6 if inner else 0) + 1.6 * (inner == 0), 7, 15.4, 9, 74, [(15, r, r + 1.6), (63, r, r + 1.6)], paint)
        out = x0 + 1 if inner == 0 else x1 - 1.8
        b += [box([out, 6.2, 24], [out + .8, 13.6, 54], paint), box([out - .1, 13.4, 24], [out + 3 if inner == 0 else out + .9, 14.2, 34], paint), box([out - .5 if inner == 0 else out, 6, 23.6], [out + .8 if inner == 0 else out + 1.3, 7.4, 54.4], "gunmetal")]
        b += [box([out - .1, 13.4, 46], [out + .9, 19.4, 74], paint), box([out - .3, 19.1, 46], [out + 1.1, 20, 74.4], paint)]
    b += [box([4, 7.6, 26], [28, 8.8, 74], "gunmetal"), box([4.4, 7.8, 25.6], [27.6, 18.4, 27.4], paint), box([4, 8, 73], [28, 19.4, 74.6], paint), box([4, 8.7, 53], [28, 15, 74], paint), box([5, 14.9, 54], [27, 15.4, 73], "gunmetal")]
    # wheels, bumper with a winch and hooks
    b += wheel(1.6, 15, r, 5.6, False, "tan") + wheel(24.8, 15, r, 5.6, True, "tan") + wheel(1.6, 63, r, 5.6, True, "tan") + wheel(24.8, 63, r, 5.6, False, "tan")
    b += [box([3, 7, 1.4], [29, 10, 3.2], "gunmetal"), box([10.4, 9.8, 1.6], [21.6, 10.6, 4.4], "gunmetal"), box([10.4, 10.4, 1.8], [11.4, 13, 4.2], "gunmetal"), box([20.6, 10.4, 1.8], [21.6, 13, 4.2], "gunmetal")] + rod((11.9, 3), 1, 11.4, 20.6, "steel", 0, look="cable") + [box([x, 7.8, .4], [x + 1.4, 9.2, 1.8], "red") for x in (6, 24.6)] + [box([x, 9.8, 1.8], [x + 1, 14.6, 2.8], "gunmetal") for x in (7.4, 23.6)] + [box([7.4, 14.4, 1.8], [24.6, 15.4, 2.8], "gunmetal")]
    # windshield raked back, one pane gone
    turn = lambda e: {**e, "turn": ("x", 22.5, [16, 18.6, 27])}
    b += [turn(box([4.2, 18.4, 26.4], [27.8, 19.8, 27.6], paint)), turn(box([4.2, 28, 26.4], [27.8, 29.2, 27.6], paint))] + [turn(box([x, 19.7, 26.42], [x + 1.4, 28.1, 27.58], paint)) for x in (4.2, 15.3, 26.4)] + [turn(box([5.5, 19.7, 26.8], [15.4, 28.1, 27.2], "glass")), turn(box([20, 19.8, 25.8], [20.4, 26, 26.3], "black"))]
    # inside: dash, wheel, levers, seats of worn canvas
    b += [box([5, 14, 27.3], [27, 18.2, 30], "dark"), box([7, 15.6, 29.8], [13, 17.4, 30.4], "gunmetal")] + [q for x in (8, 10, 12) for q in rod((x, 16.5), .7, 30.2, 30.7, "steel", 2, ("white", "plain"))] + rod((21.6, 18.6), 2.9, 32.6, 33.3, "black", 2, hole=2.3) + [box([21.1, 15.9, 32.7], [22.1, 21.3, 33.2], "black"), box([21.2, 16.6, 29.8], [22, 18.8, 33], "gunmetal"), box([15.4, 8.7, 33], [16, 15, 33.6], "gunmetal"), box([15.1, 14.8, 32.7], [16.3, 16, 33.9], "black")]
    for x in (5.8, 18):
        b += [box([x, 8.7, 37], [x + 8, 12, 45], "gunmetal"), box([x + .2, 11.8, 36.4], [x + 7.8, 13.8, 45], "cloth"), tilt([x + .3, 13.4, 44.4], [x + 7.7, 22.4, 46.2], "cloth", "x", 22.5)]
    b += [box([14.4, 13.7, 40], [15, 14.4, 44], "burlap")]
    # roll bar with the gun, stowage behind
    for x in (4.6, 26):
        b += [q for q in rod((x + .7, 50), .8, 15, 30, "gunmetal", 1)] + [tilt([x, 22.4, 49.4], [x + 1.4, 23.6, 64], "gunmetal", "x", 22.5, [x, 28.6, 50])]
    b += rod((30, 50), .85, 4.4, 27.6, "gunmetal", 0) + [box([15.2, 30, 49], [16.8, 32, 51], "gunmetal"), box([14.6, 29.4, 46.8], [17.4, 31.9, 56], "gunmetal"), box([11.4, 28.8, 48.4], [14.6, 31.6, 52.4], "olive"), box([15.2, 29.6, 56], [16.8, 30.8, 59], "dark")] + rod((16, 30.7), .7, 34, 47, "gunmetal", 2, ("gunmetal", "open")) + rod((16, 30.7), 1, 41, 46.9, "dark", 2, look="hoops")
    b += [box([6, 15.3, 57], [10.6, 23, 65], "olive"), box([6.6, 22.9, 59], [10, 24.2, 63], "olive_flat"), box([11.2, 15.3, 57.4], [15.8, 23, 65.4], "olive"), box([11.8, 22.9, 59.4], [15.2, 24.2, 63.4], "olive_flat"), box([18, 15.3, 56], [26.4, 20, 66], "wood"), box([17.8, 17, 57.6], [26.6, 17.6, 58.4], "steel")] + rod((17.6, 70), 2.3, 6, 26, "burlap", 0, ("burlap", "rings"), look="hoops")
    # behind: spare wheel, lamps, tow hook; on the side a spade and a mirror
    b += rod((16, 13.6), 5.6, 74.6, 78, "rubber", 2, ("rubber", "tire"), look="tread") + rod((16, 13.6), 3.4, 74.6, 78.3, "tan", 2, ("tan", "hub")) + [box([x, 14, 74.5], [x + 2, 16, 75.3], "red") for x in (5, 25)] + [box([3, 7, 74.8], [29, 9, 76.6], "gunmetal"), box([15, 6.6, 76], [17, 8.6, 79], "gunmetal")]
    b += [box([1.9, 11, 30], [2.5, 11.8, 46], "wood"), box([1.8, 9.6, 46], [2.5, 13, 50], "steel"), box([2.6, 20, 27], [4.4, 20.6, 27.6], "gunmetal"), box([.6, 19, 26.6], [2.8, 23, 27.2], "gunmetal"), box([.9, 19.4, 27.1], [2.5, 22.6, 27.4], "glass")]
    return b + [text("east", [30.25, 8.2, 28], [30.25, 12.4, 38], "45")]


def field_gun():
    b = [e for x in (4, 38) for e in wheel(x, 40, 9.4, 5.6, x > 20, "olive_flat")] + rod((9.4, 40), 1.8, 9, 39, "olive_flat", 0) + rod((9.4, 40), 2.6, 12, 15, "gunmetal", 0) + rod((9.4, 40), 2.6, 33, 36, "gunmetal", 0)
    # barrel in its cradle, the recoil tubes above and below it, breech open
    b += tube((24, 19), 2.5, 28, 50, "olive_flat") + tube((24, 19), 2.05, 9, 28, "olive_flat") + rod((24, 19), 2.4, 8.4, 9.4, "olive_flat", 2) + rod((24, 19), 3.2, 3.4, 8.4, "gunmetal", 2) + rod((24, 19), 2.7, 1, 3.6, "gunmetal", 2, ("gunmetal", "open")) + [box([20.6, 17.8, 4.4], [27.4, 20.2, 5.6], "dark"), box([20.6, 17.8, 6.4], [27.4, 20.2, 7.6], "dark")]
    b += tube((24, 23.2), 1.6, 22, 50, "olive", 2, ("steel", "lid")) + [box([21.2, 14.4, 22], [26.8, 17.2, 56], "olive"), box([20.8, 14, 21.6], [27.2, 24.6, 23.2], "olive_flat"), box([20.8, 14, 34], [27.2, 24.6, 35.4], "olive_flat")]
    b += [box([19.6, 14.6, 48], [28.4, 24, 57], "gunmetal")] + rod((24, 19), 2.2, 56.9, 57.3, "black", 2, ("black", "open")) + [box([28.3, 15.6, 52.4], [31.4, 22.6, 56], "steel"), box([18.4, 21, 50], [19.7, 27, 51.4], "steel")] + rod((27.6, 50.7), 1, 17.4, 20.4, "wood", 0)
    # carriage with its elevating arc and the two hand wheels
    b += [box([17.6, 6.4, 33], [30.4, 12.6, 48], "olive"), box([18.6, 12.4, 36], [20.6, 20, 44], "olive"), box([27.4, 12.4, 36], [29.4, 20, 44], "olive")] + rod((18, 40), 2, 17.8, 30.2, "gunmetal", 0, ("gunmetal", "lid"))
    for x, y, z in ((14.4, 18.4, 45), (33.6, 15.4, 45)):
        b += rod((x, y), 2.9, z, z + .8, "steel", 2, hole=2.3) + [box([x - .3, y - 2.6, z + .1], [x + .3, y + 2.6, z + .7], "steel"), box([x - 2.6, y - .3, z + .12], [x + 2.6, y + .3, z + .68], "steel"), box([min(x, 20 if x < 24 else 28), y - .5, z - .6], [max(x, 20 if x < 24 else 28), y + .5, z + .4], "gunmetal")]
    b += [box([16.8, 22.4, 46], [18.6, 26.4, 48], "gunmetal")] + rod((17.7, 25.6), .8, 44, 50, "dark", 2, ("glass", "plain"))
    # shield: two leaning wings with folds, rivets come from the paint
    lean = lambda x0, x1, y0, y1, m="olive", z0=29.8, z1=30.8: tilt([x0, y0, z0], [x1, y1, z1], m, "x", 22.5, [(x0 + x1) / 2, 9, 30.3])
    b += [lean(9.4, 20.6, 9, 29), lean(27.4, 38.6, 9, 27.4), lean(20.5, 27.5, 9, 14.6), lean(20.5, 27.5, 25.6, 28), lean(9.2, 20.4, 18, 18.8, "olive_flat", 29.6), lean(27.6, 38.8, 18, 18.8, "olive_flat", 29.6), lean(13, 14, 9.4, 28, "olive_flat", 30.7, 31.5), lean(34, 35, 9.4, 27, "olive_flat", 30.7, 31.5)]
    b += [tilt([11, 12.6, 33], [12.2, 13.6, 42], "steel", "x", 22.5), tilt([35.8, 12.6, 33], [37, 13.6, 42], "steel", "x", 22.5)]
    # trails spread out, spades dug in, a handspike and a rammer on them
    for s, x in ((-1, 19), (1, 29)):
        at = [x, 5, 46]
        a = 22.5 * s
        b += [tilt([x - 2.4, 3, 44], [x + 2.4, 8, 68], "olive", "y", a, at), tilt([x - 2.1, 2.6, 68], [x + 2.1, 7, 92], "olive", "y", a, at), tilt([x - 2.6, 2.4, 66.6], [x + 2.6, 8.2, 69], "olive_flat", "y", a, at), tilt([x - 5, 0, 91], [x + 5, 8, 92.4], "gunmetal", "y", a, at), tilt([x - .7, 7, 80], [x + .7, 9.4, 81.4], "gunmetal", "y", a, at), tilt([x - .6, 8.1, 50], [x + .6, 9.2, 66], "wood" if s < 0 else "steel", "y", a, at), tilt([x - 1.6, 7, 86], [x + 1.6, 8.2, 91], "gunmetal", "y", a, at)]
    return b


def helicopter():
    """It came down flat: skids spread, nose stove in, doors open, tail gone."""
    paint = "olive"
    b = [box([10, 3, 18], [38, 4.4, 98], "olive_flat"), box([13, 30.6, 34], [35, 32, 98], paint)]
    # roof and belly are rounded off along the sides
    for x, s in ((9, 1), (39, -1)):
        b += slope((x, 28), (x + 4 * s, 32), 32, 98, paint, 1.2, "z") + slope((x + 4 * s, 3), (x, 7), 16, 98, paint, 1.2, "z")
        w = (x, x + 1.4) if s > 0 else (x - 1.4, x)
        # walls: behind the door, a post, the front door's sill
        b += [box([w[0], 6.8, 76], [w[1], 28.2, 98], paint), box([w[0], 6.8, 40], [w[1], 28.2, 43], paint), box([w[0], 6.8, 18], [w[1], 13, 40.2], paint), box([w[0], 24, 30], [w[1], 28.2, 40.2], paint), box([w[0], 27, 42.8], [w[1], 28.4, 76.2], "olive_flat")]
        b += [box([w[0] + .4, 13, 27], [w[1] - .4, 24.2, 40], "glass"), box([w[0] - .1, 13, 26], [w[1] + .1, 24.6, 27.4], paint)]
        b += [text("west" if s > 0 else "east", [x - .04 * s, 19, 80], [x - .04 * s, 23.6, 95], "4417"), box([w[0] - .2, 9, 80], [w[1] + .2, 15.6, 92], "olive_flat")] + [box([w[0] - .35, 9.8 + k * 1.4, 81], [w[1] + .35, 10.4 + k * 1.4, 91], "dark") for k in range(4)]
    b += [box([10, 4.3, 96.6], [38, 30.8, 98], paint), box([10.4, 4.3, 75.6], [37.6, 30.7, 76.6], "burlap")]
    # nose: windshield at a steep rake, then a short hood that is crushed on one side, chin windows
    b += slope((16.6, 17), (30.6 + .4, 31.4), 12, 36, "glass", .8) + [q for x in (11, 23.3, 35.6) for q in slope((16, 16), (31.6, 31.6), x, x + 1.4, paint, 1.4)]
    b += slope((31.6 - 2, 31), (31.6, 33), 13, 35, paint, 1)[:1]
    b += slope((12.6, 8.6), (16.4, 8.6 + 3.8 / math.tan(math.radians(22.5))), 13, 35, paint, 1, back=("z", 19)) + [box([13, 7.6, 7.4], [35, 12.8, 18], paint)] + slope((3, 12), (7.6, 7.4), 13, 35, paint, 1, back=("z", 18))
    for x, s in ((9, 1), (39, -1)):
        lo, hi = (9.2, 13.4) if s > 0 else (34.6, 38.8)
        b += [tilt([x + 2 * s - 3, 5, 9], [x + 2 * s + 3, 16, 10], paint, "y", 45 * s if s > 0 else -45)]
        b += [box([min(x, x + 5 * s), 6.8, 12], [max(x, x + 5 * s), 16.6, 18.4], paint), tilt([x + .3 if s > 0 else x - 1.1, 13, 15.4], [x + 1.1 if s > 0 else x - .3, 16.2, 27], paint, "x", -45, [x, 16, 17])]
        b += [box([lo + .4, 3.6, 12], [hi - .4, 6.9, 17], "glass")]
    b += lamp(24, 9.6, 6.2, 1.8, False) + [box([20, 2.4, 14], [28, 3.2, 20], "burnt"), box([23.6, 13.4, 1], [24.1, 13.9, 9], "steel")]
    # cockpit: panel, column between, seats with harness; bench and boxes behind
    b += [box([13, 12, 19], [35, 17.4, 22.4], "dark"), box([20.6, 4.3, 21], [27.4, 12.4, 36], "dark")] + [q for x in (15.4, 18, 30, 32.6) for y in (13.6, 15.9) for q in rod((x, y), .9, 22.2, 22.8, "steel", 2, ("white", "plain"))]
    for x in (13, 28):
        b += [box([x + 1, 4.3, 33], [x + 6, 8, 39], "gunmetal"), box([x, 7.8, 31.6], [x + 7, 10, 40], "cloth"), tilt([x + .2, 9.6, 39], [x + 6.8, 23.4, 41], "cloth", "x", 0), box([x + 1.6, 22.8, 39.2], [x + 5.4, 26, 40.8], "cloth"), box([x + 1.4, 10, 38.6], [x + 2, 22, 39.1], "burlap"), box([x + 5, 10, 38.6], [x + 5.6, 22, 39.1], "burlap")] + rod((x + 3.5, 28), .5, 5, 13, "gunmetal", 1)
    b += [box([11, 8.6, 69], [37, 10, 75.4], "cloth"), box([11, 10, 74], [37, 21, 75.4], "cloth")] + [box([x, 4.3, 69.4], [x + .8, 8.7, 70.2], "steel") for x in (12, 24, 35)] + [box([13, 4.3, 46], [22, 10, 58], "olive"), box([12.8, 8.4, 45.8], [22.2, 10.4, 58.2], "olive_flat"), box([25, 4.3, 50], [33, 7.4, 60], "burlap"), box([24, 4.35, 44], [36, 4.7, 49], "burnt")]
    # doors: slid back on one side, off its rail on the other
    door = [box([0, 0, 0], [1, 22, 24], "olive_flat"), box([-.2, 10, 3], [1.2, 19, 12], "glass"), box([-.2, 10, 13], [1.2, 19, 21.4], "glass"), box([-.6, 6, 2], [0, 7, 5], "steel")]
    b += [box([8 - e["to"][0] + .8, e["from"][1] + 6, e["from"][2] + 74.4 - 2], [8 - e["from"][0] + .8, e["to"][1] + 6, e["to"][2] + 74.4 - 2], e["material"]) for e in door]
    for e in door:
        b.append(tilt([39 + e["from"][0], e["from"][1] + 4, e["from"][2] + 45], [39 + e["to"][0], e["to"][1] + 4, e["to"][2] + 45], e["material"], "x", 22.5, [39.5, 26, 46]))
    # housing of the engine: a round back that falls to the tail, intakes, one exhaust
    b += slope((31.8, 40), (31.8 + 6, 40 + 6 / math.tan(math.radians(22.5))), 16, 32, paint, 1, back=("z", 56)) + [box([16, 31.8, 54.4], [32, 37.8, 86], paint)]
    b += slope((37.8, 86), (31.8, 92), 16, 32, paint, 1, back=("z", 85))
    for x, s in ((13.4, 1), (34.6, -1)):
        b += slope((x, 35.2 - 2.6), (x + 2.6 * s, 35.2), 56, 86, "olive_flat", .8, "z") + [box([min(x, x + 3 * s), 31.8, 56], [max(x, x + 3 * s), 32.8, 86], paint), box([15.6 if s > 0 else 31.6, 33.4, 60], [16.4 if s > 0 else 32.4, 36.8, 74], "vent")]
    b += tube((24, 40.4), 4, 66, 90, paint, 2, ("dark", "plain")) + rod((24, 40.4), 3.3, 90, 96, "burnt", 2, ("black", "open")) + rod((24, 40.4), 4.2, 72, 73, "olive_flat", 2) + rod((24, 40.4), 4.2, 82, 83, "olive_flat", 2)
    # mast, hub and what is left of two broad blades
    b += rod((24, 60), 1.5, 37.6, 47, "steel", 1) + rod((24, 60), 2.7, 38, 40, "gunmetal", 1) + rod((24, 60), 2.6, 43.6, 45.6, "gunmetal", 1, ("gunmetal", "lid")) + [q for x in (21.6, 26.4) for q in rod((x, 60), .45, 39.8, 44, "steel", 1)] + [tilt([14, 46, 59.4], [34, 46.6, 60.6], "steel", "y", -22.5)]
    b += [box([21.6, 43.9, 45], [26.4, 45.1, 75], "gunmetal"), box([21, 44, 74], [27, 45, 90], "dark"), box([20.9, 43.95, 74.2], [22, 45.05, 89.8], "steel"), box([21, 44, 36], [27, 45, 46], "dark"), tilt([21.4, 39.6, 26], [26.6, 40.5, 37.4], "dark", "x", -22.5, [24, 44, 37])]
    # the stump of the tail
    for k in range(4):
        b += rod((24, 19), 11 - k * .5, 98 + k * 3, 101 + k * 3, paint, 2, look="flat", ends=(False, k == 3), cap=("black", "open"))
    b += [tilt([x, y, 109], [x + w, y + h, 109 + l], "olive_flat" if k % 2 else "rust", ax, a) for k, (x, y, w, h, l, ax, a) in enumerate(((14.6, 13, .6, 5, 8, "y", 22.5), (32.6, 15, .6, 6, 11, "y", -22.5), (20, 28, 6, .6, 9, "x", -22.5), (19, 9.4, 5, .6, 9, "x", 22.5), (27, 10, 4, .6, 7, "x", 22.5), (15.6, 22, .6, 4, 6, "y", 22.5)))]
    b += [q for x, y, l, m in ((22.4, 18, 14, "copper"), (24, 20.4, 11, "red"), (25.6, 17.6, 16, "black")) for q in rod((x, y), .35, 109, 109 + l, m, 2)]
    # skids, spread flat, with round struts
    for x, y in ((5.4, 1), (42.6, 1)):
        b += tube((x, y), .95, 26, 82, "olive_flat", 2) + [tilt([x - .7, .5, 19], [x + .7, 1.6, 27], "olive_flat", "x", 22.5, [x, 1, 26.6])]
    for z in (38, 70):
        b += rod((2.2, z), .8, 6, 42, "olive_flat", 0)
    return b


def helicopter_tail():
    b, n = [], 18
    for k in range(n):
        lo, hi = 2 + k * 4.8, 6.8 + k * 4.8
        b += rod((16, 8.4), 8.3 - k * .27, lo, hi, "red" if k in (11, 12) else "olive", 2, look="flat", ends=(False, True))
    b += rod((16, 8.4), 8.2, 1.9, 2, "olive", 2, ("black", "open"))
    # swept fin with its cap, a plane on either side, skid
    b += [tilt([14.9, 8, 84], [17.1, 37, 95], "olive", "x", 22.5, [16, 12, 88]), tilt([14.6, 36.4, 83.6], [17.4, 38, 95.6], "olive_flat", "x", 22.5, [16, 12, 88]), tilt([15.2, 10, 95], [16.8, 36, 96.6], "olive_flat", "x", 22.5, [16, 12, 88])]
    b += [box([3, 9.8, 66], [29, 11, 75], "olive"), box([2.6, 9.5, 65.8], [3.6, 11.3, 75.4], "olive_flat"), box([28.4, 9.5, 65.8], [29.4, 11.3, 75.4], "olive_flat"), box([3.2, 10.1, 74.8], [28.8, 10.7, 76.6], "olive_flat")]
    b += rod((34, 100), 2, 17, 19, "olive_flat", 0, ("olive_flat", "lid")) + rod((34, 100), .9, 18.8, 21, "steel", 0) + [tilt([19.7, 34, 98.6], [20.4, 46, 101.4], "dark", "x", a, [20, 34, 100]) for a in (22.5,)] + [tilt([19.7, 25, 98.6], [20.4, 34, 101.4], "dark", "x", 22.5, [20, 34, 100])]
    b += tube((16, 16.6), .9, 8, 60, "olive_flat", 2) + [box([15, 15, z], [17, 17.8, z + 1.6], "gunmetal") for z in (14, 30, 46)]
    b += [tilt([x, y, -3.5], [x + w, y + h, 4], "rust" if k % 2 else "olive_flat", ax, a) for k, (x, y, w, h, ax, a) in enumerate(((8, 6, .6, 6, "y", -22.5), (23.2, 4, .6, 6, "y", 22.5), (13, 15.6, 6, .6, "x", 22.5), (12, 1.4, 5, .6, "x", -22.5)))]
    b += [part([8.9, 6.6, 36], [8.9, 10.8, 50], ("mark", "4417"), ("west",)), part([23.1, 6.6, 36], [23.1, 10.8, 50], ("mark", "4417"), ("east",))]
    return b


def rotor_blade():
    turn = lambda e: {**e, "turn": ("x", -22.5, [8, 1.2, 50])}
    return [box([4.6, .6, 6], [11.4, 1.7, 50], "dark"), box([4.5, .5, 6.2], [5.7, 1.8, 49.8], "steel"), box([6.4, .3, .4], [9.6, 2, 7], "gunmetal"), turn(box([4.6, .6, 50], [11.4, 1.7, 78], "dark")), turn(box([4.5, .5, 50.2], [5.7, 1.8, 77.6], "steel")), turn(box([4.55, .55, 70], [11.45, 1.75, 74], "warning"))] + rod((8, 2.6), .8, .1, 2.6, "steel", 1)


# ------------------------------------------------------------------ cars and trucks

def cabin(x0, x1, y0, y1, z0, z1, rake, back, paint, glass=(), posts=(), lean=0):
    """Roof, posts and windows. The windshield starts at z0 and leans by {@code rake} degrees from upright; so does the rear one, by {@code back}."""
    tall = y1 - y0
    f, r = tall * math.tan(math.radians(rake)), tall * math.tan(math.radians(back))
    # a slanted post ends lower by what its corner would stand out of the roof
    top = lambda thick, a, z, way: (y1 - thick * math.sin(math.radians(a)), z + way * (1 - thick * math.sin(math.radians(a)) / tall))
    b = [box([x0 + .2, y1 - 1, z0 + f], [x1 - .2, y1, z1 - r], paint), box([x0 + 1.4, y1 - .1, z0 + f + 1.4], [x1 - 1.4, y1 + .7, z1 - r - 1.4], paint)]
    for x in (x0, x1 - 1.3):
        b += slope((y0, z0), top(1.5, rake, z0, f), x, x + 1.3, paint, 1.5) if rake else [box([x, y0, z0], [x + 1.3, y1, z0 + 1.5], paint)]
        b += slope(top(1.8, back, z1, -r), (y0, z1), x, x + 1.3, paint, 1.8) if back else [box([x, y0, z1 - 1.8], [x + 1.3, y1, z1], paint)]
        b += [box([x, y1 - 1.2, z0 + f], [x + 1.3, y1 - .1, z1 - r], paint)] + [box([x, y0, z], [x + 1.3, y1 - .9, z + 1.6], paint) for z in posts]
    shrink = lambda a, b, k: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    if "front" in glass:
        b += slope((y0, z0 + .4), (y1, z0 + f + .4), x0 + 1.2, x1 - 1.2, "glass", .4) if rake else [box([x0 + 1.2, y0, z0 + .4], [x1 - 1.2, y1 - .9, z0 + .8], "glass")]
    if "back" in glass:
        b += slope((y1, z1 - r - .5), (y0, z1 - .5), x0 + 1.2, x1 - 1.2, "glass", .4) if back else [box([x0 + 1.2, y0, z1 - 1], [x1 - 1.2, y1 - .9, z1 - .6], "glass")]
    return b


def side_glass(x, y0, y1, z0, z1, rake=0, back=0):
    """A pane with slanted ends, in steps."""
    out, n = [], 5 if rake or back else 1
    for k in range(n):
        lo, hi = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
        f, r = ((hi - y0) * math.tan(math.radians(a)) for a in (rake, back))
        out.append(box([x, lo, z0 + f], [x + .4, hi, z1 - r], "glass"))
    return out


def seams(x, side, spots, y0, y1):
    """Door gaps, as dark lines on the outside."""
    a, b = (x - .06, x + .3) if side == 0 else (x - .3, x + .06)
    return [box([a, y0, z], [b, y1, z + .3], "black") for z in spots]


def handle(x, side, y, z):
    return [box([x - .5 if side == 0 else x - .2, y, z], [x + .2 if side == 0 else x + .5, y + .7, z + 2.6], "steel")]


def mirror(x, side, y, z):
    a, b = (x - 1.8, x) if side == 0 else (x, x + 1.8)
    return [box([a, y, z], [b, y + 2, z + 1.2], "gunmetal"), box([a + .2, y + .2, z + 1.1], [b - .4, y + 1.8, z + 1.35], "glass")]


def car(paint, trim, burnt):
    """A four-door sedan, short in the back."""
    r, front, rear = 5, 13, 50
    arches = [(front, 4.8, 6), (rear, 4.8, 6)]
    b = [box([6.6, 2.8, 3], [25.4, 11, 61], "dark")]
    for x0, x1, s in ((2, 6.8, 0), (25.2, 30, 1)):
        b += panel(x0, x1, 3.4, 12, 3.4, 60.6, arches, paint)
        out = x0 if s == 0 else x1
        b += [e for z, y, q in arches for e in lip(x0 - .25, x1 + .25, z, y, q + .4, paint, (-67.5, -45, -22.5, 0, 22.5, 45, 67.5))]
        b += seams(out, s, (21, 34, 45), 4.4, 12) + ([] if burnt else handle(out, s, 10, 31) + handle(out, s, 10, 42)) + [box([out - .15 if s == 0 else out - .3, 7.6, 20], [out + .3 if s == 0 else out + .15, 8.3, 44.6], trim), box([out - .1 if s == 0 else out - .6, 2.9, 19.6], [out + .6 if s == 0 else out + .1, 4.4, 43.6], "gunmetal")]
        # shoulder, a little in from the doors
        b += slope((out, 12), (out + (1.2 if s == 0 else -1.2), 13.2), 5, 59, paint, .8, "z")
    # hood falls to the front, trunk to the back
    b += [box([3.2, 11, 7], [28.8, 13, 20], paint), box([3.2, 11, 48], [28.8, 13.6, 60], paint)] + slope((9.8, 3.8), (13, 7), 3, 29, paint, .8, back=("z", 8)) + slope((13.6, 58.6), (11, 61.2), 3, 29, paint, .8, back=("z", 57)) + [box([3, 4, 58], [29, 11.2, 61.2], paint), box([3, 4, 3.8], [29, 10, 8], paint)]
    # bumpers with round ends, grille, lamps, plates
    for z0, z1, y in ((1.6, 4, 3.6), (60.8, 63, 3.8)):
        b += [box([3.4, y, z0], [28.6, y + 3, z1], trim if not burnt else "gunmetal"), box([2, y + .1, z0 + .8], [3.6, y + 2.9, z1 + (3 if z0 < 30 else 0)], trim if not burnt else "gunmetal"), box([28.4, y + .1, z0 + .8], [30, y + 2.9, z1 + (3 if z0 < 30 else 0)], trim if not burnt else "gunmetal")]
    b += [box([9.4, 6.9, 3.4], [22.6, 9.4, 4.2], "black")] + [box([9.6, 7.2 + k * .8, 3.2], [22.4, 7.6 + k * .8, 3.8], trim) for k in range(3)] + lamp(6.2, 8.2, 2.8, 1.4, not burnt) + lamp(25.8, 8.2, 2.8, 1.4, False)
    b += [box([4, 7.4, 61], [9.4, 9.8, 61.8], "red" if not burnt else "dark"), box([22.6, 7.4, 61], [28, 9.8, 61.8], "red" if not burnt else "dark"), box([12.6, 7, 61], [19.4, 9.4, 61.6], "white"), box([8, 2.6, 61], [9.6, 3.8, 64], "rust")]
    b += cabin(3.6, 28.4, 13, 23, 19.4, 49.4, 45, 45, paint, () if burnt else ("front", "back"), (34,))
    if not burnt:
        b += side_glass(4, 13, 22, 21, 34, 45) + side_glass(4, 13, 22, 35.4, 48, 0, 45) + side_glass(27.6, 13, 16, 21, 34, 45) + side_glass(27.6, 13, 22, 35.4, 48, 0, 45) + mirror(2.4, 0, 13, 22.6) + mirror(29.6, 1, 13, 22.6)
        b += [box([12, 13.3, 18.2], [12.4, 13.6, 19.8], "black"), box([3.4, 13, 17.6], [28.6, 13.5, 19.8], "black")] + [box([15.7, 12.9, 8], [16.3, 13.25, 18], paint)]
    else:
        # the hood is up, the engine bare
        b += [box([5, 12.9, 7.6], [27, 13.3, 18], "dark"), box([10, 13, 9], [20, 15.6, 17], "rust"), box([11, 14.8, 10], [19, 15.95, 16], "gunmetal"), tilt([4.4, 13.2, 7], [27.6, 13.9, 19.4], paint, "x", -22.5, [16, 13.4, 19.4])]
    seat = "cloth" if not burnt else "rust"
    b += [box([4.4, 10.6, 20], [27.6, 11.6, 48], "black"), box([5, 11.5, 21], [27, 15, 24.6], "dark")] + rod((22, 16), 2.4, 25.4, 26, "black", 2, hole=1.9) + [box([21.7, 14, 25.4], [22.3, 18, 25.9], "black")]
    for x in (6.2, 18):
        b += [box([x, 11.5, 28], [x + 7.6, 13.6, 35], seat), tilt([x + .3, 13, 34], [x + 7.3, 19.6, 35.6], seat, "x", 22.5), box([x + 2, 19.4, 36.4], [x + 5.6, 21.4, 37.6], seat)]
    b += [box([6, 11.5, 40], [26, 13.4, 45.6], seat), box([6.2, 13.2, 45], [25.8, 18, 46.6], seat)]
    rim = "steel" if not burnt else "rust"
    if burnt:
        # nothing is left of the tires but wire
        return b + [e for x in (2, 25.4) for z in (front, rear) for e in rod((3.2, z), 3.2, x, x + 4.4, "rust", 0, ("rust", "hub"))]
    return b + wheel(1.9, front, r, 4.6, True, rim) + wheel(25.5, front, r, 4.6, False, rim) + wheel(1.9, rear, r, 4.6, False, rim) + blocks_under(25.4, rear, 4.6, 4.4)


def pickup():
    paint, trim, r = "cream", "steel", 5.8
    front, rear = 14, 62
    arches = [(front, 5.6, 7), (rear, 5.6, 7)]
    b = [box([7, 4.4, 4], [25, 7.6, 77], "dark"), box([7, 7, 5], [25, 14.6, 21], "dark"), box([3, 7, 21], [29, 8.4, 44], "gunmetal")]
    for x0, x1, s in ((1.6, 7, 0), (25, 30.4, 1)):
        out = x0 if s == 0 else x1
        b += panel(x0, x1, 5, 14.4, 4, 21, arches[:1], paint) + [box([out if s == 0 else out - 1.4, 5, 21], [out + 1.4 if s == 0 else out, 16, 43.6], paint)]
        b += panel(x0, x0 + 1.4 if s == 0 else x1, 7, 19.4, 44.4, 78, arches[1:], paint) if s == 0 else panel(x1 - 1.4, x1, 7, 19.4, 44.4, 78, arches[1:], paint)
        b += [e for z, y, q in arches for e in lip(x0 - .3, x1 + .3, z, y, q + .4, paint, (-67.5, -45, -22.5, 0, 22.5, 45, 67.5))]
        b += [box([out - .4 if s == 0 else out - 2, 19.2, 44.2], [out + 2 if s == 0 else out + .4, 20.4, 78.2], paint)] + seams(out, s, (22, 42.6), 6, 16) + handle(out, s, 13.4, 38.6) + [box([out - .4 if s == 0 else out - .6, 4, 22], [out + .6 if s == 0 else out + .4, 5.6, 43], "gunmetal"), box([out - .1 if s == 0 else out - .3, 10, 22.4], [out + .3 if s == 0 else out + .1, 11.4, 42.4], "red")]
        b += slope((out, 14.4), (out + (1.6 if s == 0 else -1.6), 16), 6.4, 21.6, paint, .8, "z")
        b += [box([out + 1.3 if s == 0 else out - 6, 12, 54], [out + 6 if s == 0 else out - 1.3, 16.8, 70], "rust")]
    # hood with a raised middle, square front with a chrome frame
    b += [box([3, 13, 6], [29, 15.2, 21.6], paint), box([9, 15.1, 7.4], [23, 15.95, 21], paint), box([2, 6, 3.4], [30, 13.8, 6.4], paint)] + slope((13.6, 4), (15.2, 5.6), 3, 29, paint, .8)
    b += [box([3, 8, 2.8], [29, 13.6, 3.8], trim), box([9, 8.6, 2.5], [23, 13, 3.2], "black")] + [box([9, 9.2 + k * 1.3, 2.3], [23, 9.7 + k * 1.3, 2.9], trim) for k in range(3)] + lamp(6, 10.8, 1.7, 1.7, True) + lamp(26, 10.8, 1.7, 1.7, False)
    b += [box([1.6, 4.2, .8], [30.4, 7.2, 2.8], trim), box([12, 4.6, .4], [20, 6.8, 1], "white"), box([1.4, 4.4, 77.8], [30.6, 7.2, 79.4], trim), box([3.8, 14, 77.3], [5.4, 18, 78.6], "red"), box([26.6, 14, 77.3], [28.2, 18, 78.6], "red")]
    # cab
    b += cabin(3, 29, 16, 28, 21, 43.8, 22.5, 0, paint, ("front",), ()) + side_glass(28, 16, 27, 23, 42, 22.5) + [box([4.2, 16, 42.8], [18, 27.2, 43.2], "glass"), box([3, 8, 42.6], [29, 16.4, 44], paint)] + mirror(2, 0, 17, 25)
    b += [box([4, 12, 22], [28, 17, 25.4], "dark"), box([4.4, 8.4, 31], [27.6, 13, 41], "gunmetal"), box([4.4, 12.8, 31], [27.6, 15, 41], "cloth"), box([4.6, 14.8, 39.4], [27.4, 23, 41.6], "cloth"), box([12, 14.9, 32], [19, 15.4, 38], "burlap")] + rod((22, 18), 2.8, 27, 27.7, "black", 2, hole=2.2) + [box([21.6, 15.4, 27], [22.4, 20.6, 27.6], "black")]
    # bed: ribbed floor, the tailgate hangs open, tires and boxes in it
    b += [box([3, 9.4, 44.2], [29, 11, 78], "rust")] + [box([x, 10.9, 45], [x + 1.2, 11.5, 77.6], "gunmetal") for x in range(5, 28, 3)] + [box([2.8, 10, 44.2], [29.2, 19.4, 45.4], paint), box([3.2, 9.6, 78], [28.8, 10.7, 79.9], paint)]
    b += rod((14, 56), 5.4, 11.4, 15, "rubber", 1, ("rubber", "tire"), look="tread") + rod((14, 56), 3.2, 11.5, 15.2, "steel", 1, ("steel", "hub")) + [box([18.4, 11.4, 66], [24.6, 17, 74.6], "wood"), box([18.2, 13.4, 65.8], [24.8, 14.2, 74.8], "old_wood"), box([20, 11.4, 47.6], [23.6, 17.6, 53], "red"), box([20.6, 17.5, 48.6], [23, 18.4, 52], "red"), tilt([8, 11.6, 62], [9.6, 12.8, 77], "old_wood", "y", 22.5)]
    return b + wheel(1.4, front, r, 5.4) + wheel(25.2, front, r, 5.4, True) + wheel(1.4, rear, r, 5.4, True) + blocks_under(25.2, rear, 5.2, 5)


def delivery():
    paint, trim, r = "white", "gunmetal", 5.6
    front, rear = 15, 62
    arches = [(front, 5.4, 6.8), (rear, 5.4, 6.8)]
    b = [box([7, 4, 4], [25, 8, 77], "dark"), box([7, 7.8, 5], [25, 15, 15], "dark"), box([3, 7.6, 15], [29, 9.2, 77], "gunmetal")]
    for x0, x1, s in ((1.6, 7, 0), (25, 30.4, 1)):
        out = x0 if s == 0 else x1
        wall = (out, out + 1.3) if s == 0 else (out - 1.3, out)
        b += panel(x0, x1, 4.6, 18, 4, 22, arches[:1], paint) + panel(*wall, 4.6, 18, 22, 78, arches[1:], paint)
        b += [e for z, y, q in arches for e in lip(x0 - .25, x1 + .25, z, y, q + .4, trim, (-67.5, -45, -22.5, 0, 22.5, 45, 67.5))]
        # the load side is open on the left, closed on the right
        b += [box([wall[0], 17.8, 56 if s == 0 else 34], [wall[1], 34, 78], paint), box([wall[0], 32.6, 24], [wall[1], 34.2, 78], paint)] + seams(out, s, (22, 33.4, 55.6), 6, 32)
        b += [box([out - .15 if s == 0 else out - .3, 13.4, 23], [out + .3 if s == 0 else out + .15, 14.2, 55 if s else 33], trim), box([out - .12 if s == 0 else out - .1, 21, 60 if s == 0 else 40], [out + .1 if s == 0 else out + .12, 23, 76], "blue"), box([out - .12 if s == 0 else out - .1, 23.6, 60 if s == 0 else 40], [out + .1 if s == 0 else out + .12, 24.4, 76], "blue")] + handle(out, s, 15, 30)
        b += slope((out, 34), (out + (2.4 if s == 0 else -2.4), 36.4), 24, 78, paint, 1, "z")
        # doors in front: post, sill and glass
        b += [box([wall[0], 17.8, 31.8], [wall[1], 33, 34.4], paint)]
    b += [box([4, 35.2, 23], [28, 36.4, 78], paint)] + [box([x, 36.2, 28], [x + 1.4, 37, 74], paint) for x in (8, 15.3, 22.6)]
    # short nose, raked windshield
    b += slope((14, 3.6), (18, 3.6 + 4 / math.tan(math.radians(22.5))), 2.4, 29.6, paint, 1, back=("z", 18)) + [box([2.4, 5, 3.4], [29.6, 14.2, 7], paint)] + slope((18, 13), (36, 13 + 18 * math.tan(math.radians(22.5))), 3, 29, "glass", .6)
    b += [q for x in (1.7, 28.7) for q in slope((17.8, 12.6), (36, 12.6 + 18.2 * math.tan(math.radians(22.5))), x, x + 1.6, paint, 1.8)] + side_glass(28.8, 18, 32.4, 15, 31.8, 22.5) + [box([9, 17.8, 11], [15, 18.3, 12.8], "black")]
    b += [box([2, 4, 1.4], [30, 7.4, 3.6], trim), box([1.5, 4.1, 2.2], [3, 7.3, 6], trim), box([29, 4.1, 2.2], [30.5, 7.3, 6], trim), box([9, 8.6, 2.9], [23, 12.4, 3.7], "black")] + [box([9, 9 + k * 1.1, 2.7], [23, 9.4 + k * 1.1, 3.3], trim) for k in range(3)] + lamp(5.8, 10.4, 2.4, 1.7, False) + lamp(26.2, 10.4, 2.4, 1.7, True) + mirror(1.9, 0, 19, 18)
    b += [box([3.4, 9, 15], [28.6, 18.6, 20.6], "dark")] + rod((22.4, 19.6), 2.8, 21.4, 22, "black", 2, hole=2.2) + [box([22, 16.9, 21.4], [22.8, 22.3, 21.9], "black")]
    for x in (5, 18.6):
        b += [box([x, 9, 24], [x + 8.4, 14, 31], "gunmetal"), box([x, 13.8, 23.6], [x + 8.4, 16, 31.4], "cloth"), box([x + .3, 15.8, 30], [x + 8.1, 26, 32], "cloth")]
    b += [box([3, 9.2, 33.6], [29, 34, 34.4], "gunmetal")]
    # load, back doors: one shut, one swung out
    b += [box([5, 9.2, 40], [15, 18, 50], "wood"), box([4.8, 12, 39.8], [15.2, 13, 50.2], "old_wood"), box([16, 9.2, 60], [27, 17, 72], "card"), box([17, 16.9, 61], [25, 22.6, 70], "card"), box([20.8, 9.2, 40], [27, 14, 47], "bag")]
    b += [box([3, 5, 76.6], [15.8, 33.4, 78], paint), box([5, 21, 77.9], [13.8, 30, 78.3], "glass"), box([14, 15, 77.9], [14.8, 20, 78.6], "steel"), box([2, 10, 77.8], [3.2, 15, 78.7], "red"), box([28.8, 10, 77.8], [30, 15, 78.7], "red"), box([2, 4, 77.8], [30, 7, 79.4], trim)]
    return b + wheel(1.4, front, r, 5.2, True) + wheel(25.4, front, r, 5.2) + blocks_under(1.6, rear, 5, 5) + wheel(25.4, rear, r, 5.2, True)


def truck_cab(paint, flat):
    """Of a heavy truck with a long hood; it ends at z 41."""
    r, front = 7, 17
    b = [box([12, 9, 4], [36, 13, 44], "dark"), box([11, 12, 5], [37, 21, 22], "dark")]
    # hood that narrows to the front, its slats, the grille behind a guard
    b += [box([11.4, 21, 5], [36.6, 24.4, 23], paint), box([11.2, 13, 4.4], [36.8, 22, 6.4], paint), box([22.6, 24.3, 6], [25.4, 25, 22.6], paint)] + [box([11 if x < 20 else 36.4, 14.4, 6.4], [11.6 if x < 20 else 37, 21.4, 22.6], paint) for x in (11, 36)] + [box([10.8 if x < 20 else 36.9, 15 + k * 1.5, 9], [11.1 if x < 20 else 37.2, 15.7 + k * 1.5, 20], "dark") for x in (11, 36) for k in range(4)]
    b += slope((22.2, 4.6), (24.4, 6.8), 11.4, 36.6, paint, .9)
    b += [box([14 + k * 2.6, 13.6, 3.9], [15.4 + k * 2.6, 21.4, 4.8], "black") for k in range(8)] + [box([13, 12.4, 1.8], [35, 13.4, 2.8], "gunmetal"), box([13, 19.6, 1.8], [35, 20.6, 2.8], "gunmetal")] + [box([x, 12, 1.82], [x + 1.2, 20.6, 2.78], "gunmetal") for x in (13, 23.4, 33.8)]
    b += [box([2.6, 8, 1.4], [45.4, 12.2, 3.6], "gunmetal"), box([10, 9, .6], [12, 11, 1.8], "red"), box([36, 9, .6], [38, 11, 1.8], "red")]
    for x0, x1, s in ((2.8, 11, 0), (37, 45.2, 1)):
        out = x0 if s == 0 else x1
        b += lip(x0, x1, front, r, r + 2, paint, (-67.5, -45, -22.5, 0, 22.5, 45, 67.5))
        b += [box([x0 + .4, 2 * r + 1.4, front - 3.6], [x1 - .4, 2 * r + 2.4, front + 3.6], paint), box([x0, 6, 26], [x1, 7.4, 36], "gunmetal"), box([x0, 6, 25.6], [x1 - .4, 13, 26.4], paint)]
        b += lamp(6.6 if s == 0 else 41.4, 18.4, 6, 2, s == 0) + [box([(6.6 if s == 0 else 41.4) - .6, 15.6, 7], [(6.6 if s == 0 else 41.4) + .6, 17, 8.4], "gunmetal")]
        b += [box([out + (1.4 if s == 0 else -2.6), 13, 24], [out + (2.6 if s == 0 else -1.4), 25.6, 40], flat if s else paint)] + seams(out + (1.4 if s == 0 else -1.4), s, (25.6, 38.6), 14, 25.6) + handle(out + (1.4 if s == 0 else -1.4), s, 22, 35)
    # cab with a flat, slightly raked windshield
    b += [box([4.4, 12.4, 22], [43.6, 14, 41], paint), box([4.4, 13.6, 22], [43.6, 25.6, 23.6], paint)] + cabin(4.2, 43.8, 25.4, 38, 22, 41, 22.5, 0, paint, (), ()) + [box([4.4, 13.8, 39.4], [43.6, 27, 41], paint), box([5.4, 26.8, 39.8], [18, 37, 40.2], "glass"), box([18, 26, 39.4], [30, 38, 41], paint)] + [box([10, 38.6, 30], [16, 39.4, 38], flat)]
    b += [q for q in slope((25.6, 22.5), (37.4, 22.5 + 11.8 * math.tan(math.radians(22.5))), 5.4, 23.2, "glass", .4)] + [q for q in slope((25.4, 22), (38, 22 + 12.6 * math.tan(math.radians(22.5))), 23.2, 24.8, paint, 1.2)]
    b += side_glass(43, 25.6, 36.8, 24, 39.4, 22.5) + mirror(3.4, 0, 28, 26) + [box([1.6, 24.6, 26.4], [4.4, 25.2, 27], "gunmetal")]
    b += [box([6, 14, 23.5], [42, 25, 27], "dark"), box([8, 14, 30], [40, 18, 38], "gunmetal"), box([8, 17.8, 29.6], [40, 20.4, 38.4], "cloth"), box([8.2, 20.2, 37], [39.8, 31, 39.2], "cloth")] + rod((33, 26), 3.4, 28, 28.8, "black", 2, hole=2.7) + [box([32.6, 22.8, 28], [33.4, 29.2, 28.7], "black")]
    # air cleaner, exhaust stack
    b += rod((41, 43.4), 1.5, 13, 41, "rust", 1, ("rust", "open")) + rod((41, 43.4), 2.3, 18, 32, "gunmetal", 1, look="hoops")
    return b + wheel(3, front, r, 6.6, False, flat) + wheel(38.4, front, r, 6.6, True, flat)


def frame(axles, length, r=7, bare=()):
    b = [box([13, 10, 40], [16.4, 13.6, length], "dark"), box([31.6, 10, 40], [35, 13.6, length], "dark")]
    for k, z in enumerate(axles):
        b += rod((r, z), 1.6, 10, 38, "gunmetal", 0) + rod((r, z), 3.4, 21, 27, "gunmetal", 0, ("gunmetal", "lid")) + [box([x, 8.8, z - 8], [x + 2.4, 10.1, z + 8], "rust") for x in (12, 33.6)]
    return b


def army_truck():
    b = truck_cab("olive", "olive_flat") + frame((80, 96), 109)
    for k, z in enumerate((80, 96)):
        b += wheel(2.8, z, 7, 7.6, k == 1, "olive_flat") + (wheel(37.6, z, 7, 7.6, False, "olive_flat") if k == 0 else blocks_under(38, z, 6.6, 6))
    # tank and box under the bed, mud flaps
    b += rod((9.4, 9), 3.8, 50, 66, "olive_flat", 2, ("olive_flat", "lid"), look="hoops") + [box([36, 6, 50], [44, 13, 64], "olive"), box([43.9, 9, 55], [44.5, 10.4, 59], "steel"), box([3, 3, 105], [10, 13, 105.6], "rubber"), box([38, 3, 105], [45, 13, 105.6], "rubber")]
    # bed of boards with steel corners; bows, some bent, and a torn canvas over the front of it
    b += [box([3, 16, 44], [45, 17.4, 110], "gunmetal")] + [box([3.2 + k * 5.96, 17.3, 44.2], [9 + k * 5.96, 18.4, 109.8], "wood" if k % 3 else "old_wood") for k in range(7)] + [box([10, 13.5, z], [38, 16.1, z + 2.4], "gunmetal") for z in (48, 64, 88, 104)]
    b += [box([x, y, 44.4], [x + 1.4, y + 3.2, 109.6], "olive" if y != 23 else "olive_flat") for x in (3, 43.6) for y in (19, 23, 27)] + [box([x - .2, 18.4, z], [x + 1.6, 30.6, z + 1.8], "gunmetal") for x in (3, 43.6) for z in (44.4, 60, 76, 92, 107.8)] + [box([4.4, y, 44.3], [43.6, y + 3.2, 45.6], "olive") for y in (19, 23, 27)] + [box([4.4, 17, 109.8], [43.6, 17.8, 111.9], "olive")]
    for k, z in enumerate((46, 60.2, 76.2, 92.2)):
        top = 45
        b += [box([x, 30, z], [x + 1, 41, z + 1], "gunmetal") for x in (3.4, 43.6)] + slope((3.4, 41), (7.4, top), z, z + 1, "gunmetal", 1, "z") + slope((44.6, 41), (40.6, top), z, z + 1, "gunmetal", 1, "z") + ([box([7.2, top - 1, z], [40.8, top, z + 1], "gunmetal")] if k != 3 else [box([7.2, top - 1, z], [19, top, z + 1], "gunmetal"), tilt([19, top - 1, z], [30, top, z + 1], "gunmetal", "z", -22.5, [19, top, z])])
    b += [box([7, 45, 44.4], [41, 45.6, 66], "burlap"), box([2.8, 30, 44.4], [3.4, 41.2, 61], "burlap"), box([44.6, 34, 44.4], [45.2, 41.2, 56], "burlap"), box([3.4, 28, 43.8], [44.6, 45, 44.4], "burlap")] + slope((2.8, 41), (7.2, 45.4), 44.4, 64, "burlap", .6, "z") + slope((45.2, 41), (40.8, 45.4), 44.4, 58, "burlap", .6, "z")
    b += [box([8, 18.4, 50], [20, 28, 62], "wood"), box([7.8, 21, 49.8], [20.2, 22, 62.2], "old_wood"), box([24, 18.4, 48], [40, 24, 60], "olive"), box([23.8, 22.4, 47.8], [40.2, 24.4, 60.2], "olive_flat"), box([12, 18.4, 76], [22, 22.6, 86], "burlap"), box([28, 18.4, 92], [39, 27, 102], "wood")]
    return b + [box([5, 12.6, 110], [9, 15, 111], "red"), box([39, 12.6, 110], [43, 15, 111], "red"), box([22, 9.4, 109], [26, 12.4, 111.8], "gunmetal"), text("west", [4.1, 16, 27.4], [4.1, 20.4, 37], "82"), text("east", [43.9, 16, 27.4], [43.9, 20.4, 37], "82")]


def tanker():
    b = truck_cab("cream", "cream") + frame((92, 108, 126), 141) + [box([10, 13, 47], [38, 17, 140], "gunmetal")]
    middle, r = (24, 29.2), 18.4
    b += tube(middle, r, 47, 141, "white", 2, ("white", "plain"))
    b += [e for k in range(7) for e in rod(middle, r + .4, 50 + k * 14.4, 51.4 + k * 14.4, "steel", 2, hole=r - .5)]
    # it bulges at both ends, with a stripe along the sides
    b += rod(middle, r - 2, 45.8, 47.2, "white", 2) + rod(middle, r - 2, 140.8, 142, "white", 2)
    b += [box([x, 27.4, z], [x + .5, 31, z + 26], "red") for x in (5.2, 42.3) for z in (53, 81, 109)]
    for z in (68, 106):
        b += rod((24, z), 5, 45.6, 47.8, "gunmetal", 1, ("gunmetal", "lid"))
    b += [box([16.4, 46, 50], [17.2, 46.8, 138], "steel"), box([30.8, 46, 50], [31.6, 46.8, 138], "steel")] + [box([17, 46.1, z], [31, 46.6, z + 6], "gunmetal") for z in range(76, 100, 8)]
    b += [box([20, 30, 141.9], [28, 38, 142.3], "warning"), box([4, 8, 139], [44, 11.4, 142], "gunmetal"), box([7, 16, 142], [8, 44, 143], "steel"), box([13, 16, 142], [14, 44, 143], "steel")] + [box([7.8, y, 142.1], [13.2, y + .8, 142.9], "steel") for y in range(18, 44, 4)] + [box([5, 12, 141.6], [9, 14.6, 142.6], "red"), box([39, 12, 141.6], [43, 14.6, 142.6], "red")]
    # valves and hoses on one side
    b += [box([37, 6, 56], [44, 13, 78], "gunmetal")] + [e for z in (61, 67, 73) for e in rod((9.6, z), 1.7, 43.6, 46, "steel", 0, ("rust", "lid"))] + rod((9.4, 8.4), 3.4, 56, 80, "gunmetal", 2, ("gunmetal", "lid"), look="cable")
    for z, a, c in ((92, 0, 1), (108, 0, 0), (126, 1, 0)):
        b += wheel(2.8, z, 7, 7.6, a) + wheel(37.6, z, 7, 7.6, c)
    return b


def forklift():
    paint = "warning"
    b = [box([6, 3.4, 18], [26, 9, 46], "dark"), box([5, 8, 18], [27, 12, 30], paint), box([5, 10, 30], [27, 18, 46], paint)] + [box([6, 17.8, 32], [26, 19.4, 45], "gunmetal"), box([5, 5, 40], [27, 17, 48], paint), box([8, 8, 47.8], [24, 14.6, 48], "dark")] + [box([9, 8.8 + k * 1.3, 47.7], [23, 9.4 + k * 1.3, 48], "black") for k in range(4)]
    for x0, x1 in ((3.6, 8.4), (23.6, 28.4)):
        b += lip(x0, x1, 23.6, 5, 6.2, paint, (-45, -22.5, 0, 22.5, 45))
    b += [box([9, 13, 29], [23, 16.6, 38], "cloth"), tilt([9.2, 16.2, 36.4], [22.8, 26, 38.2], "cloth", "x", 22.5), box([14.6, 12, 20.4], [17.4, 20, 22.4], "gunmetal"), box([5.4, 11.9, 18.4], [26.6, 16, 20.4], paint)] + rod((16, 25), 3.2, 20.6, 21.4, "black", 1, hole=2.5) + [box([13, 20.7, 24.6], [19, 21.3, 25.4], "black")] + [box([x, 16, 20], [x + .5, 21, 20.5], "black") for x in (20.4, 22, 23.6)]
    b += [box([x, 12, 18.6], [x + 1.4, 36, 20], "gunmetal") for x in (5.2, 25.4)] + [box([x, 19, 42], [x + 1.4, 36, 43.4], "gunmetal") for x in (5.2, 25.4)] + [box([x, 35, 18.6], [x + 1.4, 36.4, 43.4], "gunmetal") for x in (5.2, 25.4)] + [box([6, 35.2, z], [26, 36.2, z + 1.4], "gunmetal") for z in range(19, 43, 4)] + rod((22, 40), 1.2, 36.3, 38.4, "warning", 1)
    # mast with chains, carriage, fork
    b += [box([x, 1, 13], [x + 2.2, 44, 16], "gunmetal") for x in (7, 22.8)] + [box([x, 1.6, 11.8], [x + 1.6, 40, 13.2], "steel") for x in (9, 21.4)] + [box([9, y, 13.4], [23, y + 1.8, 15.4], "gunmetal") for y in (4, 22, 42)] + rod((14, 14.4), 1.1, 3, 36, "steel", 1) + rod((18, 14.4), 1.1, 3, 36, "steel", 1) + [box([15.6, 5, 12.4], [16.4, 41, 12.9], "rust")]
    b += [box([6, y, 10.2], [26, y + 2, 11.9], "gunmetal") for y in (2, 9)] + [box([x, 10.8, 10.4], [x + 1, 20, 11.4], "gunmetal") for x in (6, 11, 15.5, 20, 25)] + [box([6, 19.6, 10.3], [26, 20.8, 11.5], "gunmetal")]
    b += [box([x, .4, 1], [x + 3, 1.4, 10.4], "steel") for x in (8.2, 20.8)] + [box([x + .1, .5, 9.4], [x + 2.9, 11, 10.5], "steel") for x in (8.2, 20.8)]
    return b + wheel(3.6, 23.6, 5, 4.8, False, "steel") + wheel(23.6, 23.6, 5, 4.8, True, "steel") + wheel(4, 41, 3.8, 4.4, False, "steel") + wheel(23.6, 41, 3.8, 4.4, False, "steel")


GREENS = ((84, 88, 60), (56, 64, 46), (104, 90, 66))
SANDS = ((160, 142, 106), (132, 114, 82), (112, 108, 78))
# name -> (its parts, how it is painted)
VEHICLES = {
    "battle_tank_wreck": (battle_tank, dict(seed=3, camo=GREENS, dirt=17, rust=.34, burns=((30, 24, 120, 17), (31, 35, 90, 6)), seams=27, dust=.4)),
    "troop_carrier_wreck": (troop_carrier, dict(seed=5, camo=GREENS, dirt=17, rust=.3, burns=((44, 20, 104, 13),), seams=23, dust=.35)),
    "scout_car_wreck": (scout_car, dict(seed=7, camo=SANDS, dirt=11, rust=.22, dust=.3)),
    "field_gun": (field_gun, dict(seed=8, camo=GREENS, dirt=8, rust=.32, dust=.3)),
    "helicopter_wreck": (helicopter, dict(seed=9, camo=((78, 84, 60), (68, 74, 54), (78, 84, 60)), dirt=9, rust=.14, burns=((24, 9, 5, 13), (24, 40, 94, 12), (24, 20, 112, 13)), seams=16, dust=.25)),
    "helicopter_tail": (helicopter_tail, dict(seed=10, camo=((78, 84, 60), (68, 74, 54), (78, 84, 60)), dirt=6, rust=.14, burns=((16, 8, 0, 14),), dust=.2)),
    "rotor_blade": (rotor_blade, dict(seed=11, dirt=1.5, rust=.1, dust=.35)),
    "burnt_car": (lambda: car("burnt", "gunmetal", True), dict(seed=12, dirt=7, rust=.5, burns=((16, 14, 32, 24),), dust=.25)),
    "abandoned_car": (lambda: car("blue", "steel", False), dict(seed=13, dirt=9, rust=.34, dust=.45)),
    "pickup_wreck": (pickup, dict(seed=14, dirt=10, rust=.42, dust=.4)),
    "van_wreck": (delivery, dict(seed=15, dirt=11, rust=.34, dust=.35)),
    "truck_wreck": (army_truck, dict(seed=16, camo=GREENS, dirt=15, rust=.34, dust=.4)),
    "tanker_wreck": (tanker, dict(seed=17, dirt=14, rust=.38, dust=.3)),
    "forklift_wreck": (forklift, dict(seed=18, dirt=8, rust=.36, dust=.3)),
}
