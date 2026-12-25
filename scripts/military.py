"""What the army left: tank, troop carrier, scout car, field gun, helicopter, and gear. North is the front; coordinates are sixteenths over the whole thing."""
from models import box
from rounds import rod, tire


def tilt(start, end, material, axis, angle, whole=None, glows=False):
    """A box turned around its own middle. {@code whole} is a point of the block that draws it when it is part of something larger."""
    e = box(start, end, material, glows)
    middle = [(a + b) / 2 for a, b in zip(start, end)]
    e["turn"] = (axis, angle, middle)
    if whole is not None:
        e["whole"] = [int(q // 16) for q in (middle if whole is True else whole)]
    return e


def camp_bed():
    b = [box([x, 6, 1], [x + 1, 7, 31], "wood") for x in (1.4, 13.6)] + [box([2, 6.3, 1.4], [14, 7.3, 30.6], "olive_flat"), box([2.6, 7.2, 24], [13.4, 9.4, 30], "burlap"), box([2.2, 7.1, 4], [13.8, 8.6, 17], "olive")]
    return b + [tilt([x - 5, 2.7, z], [x + 5, 3.7, z + 1], "wood", "z", a, (x, 3, z)) for x in (8,) for z in (3, 15.4, 27.6) for a in (22.5, -22.5)]


def tank_trap():
    """Three steel beams crossed."""
    b = []
    for axis, angle, along in (("z", 45, 0), ("z", -45, 0), ("x", 45, 2)):
        for lo, hi, thick in ((-1.7, -1.2, 1.5), (1.2, 1.7, 1.5), (-1.3, 1.3, .35)):
            start, end = [8 - thick, 7.4 + lo, 8 - thick], [8 + thick, 7.4 + hi, 8 + thick]
            start[along], end[along] = -1.4, 17.4
            if along == 0:
                off = 1.7 if angle > 0 else -1.7
                start[2], end[2] = start[2] + off, end[2] + off
            e = tilt(start, end, "rust", axis, angle)
            e["turn"] = (axis, angle, [8, 7.4, 8])
            b.append(e)
    return b + [box([5.4, 6, 5], [10.6, 9, 11], "gunmetal")]


def ammo_crates():
    b = []
    for x, y, z, w, l, open_ in ((.6, 0, 1, 7, 14, False), (8.4, 0, 1.6, 7, 13.4, False), (2, 5.2, 2, 7, 13, False), (9.4, 5.2, 3, 5.6, 9, True)):
        b += [box([x, y + .4, z], [x + w, y + 4.6 - open_, z + l], "olive"), *[box([x - .15, y, z + q], [x + w + .15, y + 5 - open_, z + q + 1], "olive_flat") for q in (1.6, l - 2.6)], box([x + w * .3, y + 2, z - .3], [x + w * .7, y + 2.8, z + .2], "burlap")]
        if open_:
            b += [box([x + .5, y + 3.5, z + .5], [x + w - .5, y + 3.7, z + l - .5], "black")] + [e for k in range(3) for e in rod((x + 1.3 + k * 1.5, y + 4.1), .6, z + 1, z + l - 1.4, "brass", 2, ("copper", "plain"))]
        else:
            b.append(box([x + w * .25, y + 4.55, z + l * .4], [x + w * .75, y + 4.75, z + l * .6], "white"))
    return b


def artillery_shells():
    b = [box([.6, 0, .6], [15.4, 2.4, 15.4], "wood"), *[box([a, 2.2, c], [d, 4, e], "old_wood") for a, c, d, e in ((.4, .4, 15.6, 1.4), (.4, 14.6, 15.6, 15.6), (.42, 1.3, 1.4, 14.7), (14.6, 1.3, 15.58, 14.7))]]
    for i in range(9):
        x, z = 3.4 + i % 3 * 4.6, 3.4 + i // 3 * 4.6
        if i in (4, 8):
            continue
        b += rod((x, z), 1.7, 2.4, 7.4, "brass", ends=(False, True)) + rod((x, z), 1.45, 7.4, 11.4, "olive", ends=(False, True)) + rod((x, z), 1.05, 11.4, 13, "olive", ends=(False, True)) + rod((x, z), .6, 13, 14.2, "steel", ends=(False, True))
    return b


def shell_casings():
    b = []
    for a, x, y, l in ((0, 2, 4, 5), (0, 9, 11, 5), (2, 4, 9, 5), (2, 12, 2.6, 5), (0, 6, 7, 4.4), (2, 8, 1, 4.6)):
        b += rod((1.1, y), 1.1, x, x + l, "brass", 0, ("brass", "open")) if a == 0 else rod((x, 1.1), 1.1, y, y + l, "brass", 2, ("brass", "open"))
    return b


def field_radio():
    return [box([2, 0, 4], [14, 9, 13], "olive"), box([1.6, 0, 3.6], [14.4, .8, 13.4], "gunmetal"), box([1.6, 8.6, 3.6], [14.4, 9.4, 13.4], "gunmetal"), box([2.8, 1.4, 3.5], [8, 5, 4.2], "vent"), box([2.8, 5.8, 3.5], [8, 8, 4.2], "screen"), *[e for x, y in ((10, 6.6), (12.4, 6.6), (10, 3.4), (12.4, 3.4)) for e in rod((x, y), .8, 3, 4.2, "steel", 2)],
            box([11.8, 9.3, 11], [12.4, 16, 11.6], "black"), box([3, 9.4, 5.4], [9, 10.8, 7], "black"), box([3, 9.4, 5.3], [4.8, 11.4, 7.1], "black"), box([7.2, 9.4, 5.3], [9, 11.4, 7.1], "black"), box([5, 9.4, 9], [7, 11, 10.6], "brass")]
