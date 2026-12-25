"""The maps' blocks and plants: textures, models, blockstates, item definitions, loot tables, tags and names.

python scripts/blocks.py            writes the assets
python scripts/blocks.py --check    only looks for faces in the same plane

What each block does is in MapBlocks.java; both lists must hold the same names, which this script checks.
"""
import itertools
import json
import random
import re
import sys

import rounds
import surfaces
from mapkit import VEHICLES, cells
from models import ASSETS, ROOT, bake, box, clash, flush, write
from rounds import rod

DATA = ASSETS.parent.parent / "data"
JAVA = ROOT / "version-26.3/src/main/java/com/itmecasey/ot/MapBlocks.java"
YAW = {"north": 0, "east": 90, "south": 180, "west": 270}
ORDER = ["north", "east", "south", "west"]


def m(name):
    return f"ot:block/{name}"


def grid(xs, zs):
    return itertools.product(xs, zs)


# ------------------------------------------------------------------ props: north is the front

def pallet(y=0.0):
    b = [box([0.4, y + 3, z], [15.6, y + 3.8, z + 2.2], "wood" if i % 2 else "old_wood") for i, z in enumerate((0.3, 3.6, 6.9, 10.2, 13.5))]
    b += [box([x, y + 0.7, 0.4], [x + 2, y + 2.95, 15.6], "old_wood") for x in (0.6, 7, 13.4)]
    b += [box([0.5, y, z], [15.5, y + 0.65, z + 2], "wood") for z in (0.5, 7, 13.5)]
    return b


def pallet_stack():
    return [e for k in range(4) for e in pallet(k * 3.95)]


def drum(paint, axis=1, middle=(8, 8), y=0.0, r=5.6, tall=15.6, lid=None):
    """A steel drum: two rolled hoops, a rim at each end and a lid with its bungs a little below it."""
    k = r / 5.6
    b = rod(middle, r - .3 * k, y + .3, y + tall - .5, paint, axis, lid or (paint, "lid"))
    b += rod(middle, r + .2 * k, y, y + .7, "gunmetal", axis, ("gunmetal", "plain"), r - .5 * k)
    b += rod(middle, r + .2 * k, y + tall - .7, y + tall, "gunmetal", axis, ("gunmetal", "plain"), r - .5 * k)
    for h in (.34, .66):
        b += rod(middle, r + .15 * k, y + tall * h - .4, y + tall * h + .4, paint, axis, (paint, "plain"), r - .5 * k)
    return b


def fallen_drum():
    # on its side, along x
    return drum("rust", 0, (5.8, 8), .2)


def shelf():
    b = [box([x, 0, z], [x + 1, 16, z + 1], "gunmetal") for x, z in grid((0.05, 14.95), (4.2, 14.8))]
    for y in (0.8, 8.2):
        b += [box([0.15, y, 4.3], [15.85, y + 0.6, 15.7], "gray"), box([0.1, y - 0.5, 4], [15.9, y + 0.75, 4.45], "steel")]
    b += [box([0.2, 14.4, 15.3], [15.8, 15.2, 15.6], "steel"), box([0.2, 6.2, 15.35], [15.8, 7, 15.65], "steel")]
    b += [box([1.6, 1.4, 6], [6.6, 5.6, 12], "tan"), box([2, 5.6, 8.7], [6.2, 5.75, 9.3], "wood"), box([8.4, 1.4, 6.4], [10.8, 4.2, 9], "rust"),
          box([11.4, 1.4, 7], [14.4, 3.4, 12.6], "olive_flat"), box([2.2, 8.8, 6.6], [4.6, 11, 9], "blue"), box([5.4, 8.8, 7], [9.6, 10, 11], "tan"),
          box([5.8, 10, 7.6], [9.2, 11.2, 10.8], "tan"), box([11, 8.8, 6.4], [14, 12.6, 11], "old_wood")]
    return b


def workbench():
    b = [box([x, 0, z], [x + 1.6, 11, z + 1.6], "gunmetal") for x, z in grid((0.6, 13.8), (1.6, 13.2))]
    b += [box([0.2, 11, 0.8], [15.8, 12.4, 15.4], "wood"), box([0.1, 10.7, 0.7], [15.9, 11.3, 1.3], "steel"),
          box([1, 2.6, 2.2], [15, 3.3, 14.2], "gray"), box([1.4, 7.6, 1.8], [7, 10.6, 13], "green"), box([2.8, 9, 1.3], [5.6, 9.5, 1.9], "steel"),
          # a vise, a hammer and a box of bolts
          box([10, 12.4, 1.4], [13.4, 13.4, 5.4], "gunmetal"), box([10.4, 13.3, 1], [13, 15.4, 2.2], "steel"), box([10.4, 13.3, 3.4], [13, 15.4, 5], "steel"),
          box([11.3, 13.7, 0.1], [12.1, 14.4, 6.2], "steel"), box([2, 12.4, 5], [2.7, 13, 11], "wood"), box([1.4, 12.4, 4], [3.4, 13.6, 5.2], "gunmetal"),
          box([5, 12.4, 9.6], [9, 14.2, 13], "rust"), box([5.4, 14, 10], [8.6, 14.4, 12.6], "steel"), box([3, 3.3, 5], [8, 5.4, 11], "tan")]
    return b


def machine_base(b):
    return [box([0.6, 0, 1.6], [15.4, 1, 15.4], "black"), box([0.2, 0.9, 1.2], [15.8, 2, 15.8], "gunmetal")] + b


def lathe():
    return machine_base([
        box([0.6, 2, 3], [5.4, 9, 14.6], "green"), box([11.4, 2, 3], [15.4, 8, 14.6], "green"), box([5.3, 2, 6], [11.5, 6, 13.6], "green"),
        box([0.4, 8, 5], [15.6, 9.4, 6.2], "steel"), box([0.4, 8, 10], [15.6, 9.4, 11.2], "steel"),
        box([0.5, 9, 3.6], [5.6, 15, 13], "green"), box([0.3, 14.9, 3.4], [5.8, 15.5, 13.2], "gunmetal"),
        box([5.5, 10, 5.6], [6.6, 13.4, 10.8], "steel"), box([6.5, 10.8, 6.6], [7.6, 12.6, 9.6], "gunmetal"), box([7.5, 11.3, 7.4], [12, 12, 8.6], "rust"),
        box([12, 9.4, 5.4], [15, 13, 11.6], "gunmetal"), box([11.4, 11.2, 7.3], [12.1, 12.2, 8.8], "steel"),
        box([8.4, 9.4, 3.6], [10.6, 11, 12], "gray"), box([9, 7, 2], [10, 10.4, 3.7], "steel"), box([8.6, 8.2, 1.5], [10.4, 9, 2.1], "black"),
        box([1.2, 11, 3.1], [4.6, 13.8, 3.7], "dark"), box([1.6, 11.4, 2.6], [2.4, 12.2, 3.2], "red"), box([3.2, 11.4, 2.7], [4, 12.2, 3.2], "steel"),
        box([1.4, 3, 2.7], [4.6, 7.6, 3.1], "vent"), box([12.2, 3, 2.7], [14.6, 6.6, 3.1], "vent"), box([5.8, 6, 5.6], [11, 6.5, 13.4], "rust")])


def press():
    return machine_base([
        box([0.8, 2, 4], [4, 14, 14], "blue"), box([12, 2, 4], [15.2, 14, 14], "blue"), box([0.6, 12, 3.6], [15.4, 16, 14.6], "blue"),
        box([3.9, 2, 5], [12.1, 5.4, 13.4], "gunmetal"), box([3.5, 5.3, 4.4], [12.5, 6.2, 13.8], "steel"), box([5, 9, 6], [11, 12.1, 12], "steel"),
        box([4.4, 8.2, 5.4], [11.6, 9.1, 12.6], "gunmetal"), box([6.4, 6.1, 7.4], [9.6, 6.9, 10.6], "rust"), box([5, 13, 3.1], [11, 15, 3.7], "tan"),
        box([12.6, 7, 3.2], [14.6, 11, 4.1], "dark"), box([13.1, 9.4, 2.7], [14.1, 10.4, 3.3], "red"), box([13.1, 7.7, 2.8], [14.1, 8.7, 3.3], "lamp"),
        box([1.2, 4, 3.6], [3.6, 10, 4.1], "vent"), box([4, 3, 13.9], [12, 11, 14.4], "vent")])


def control_panel():
    return [box([1, 0, 4], [15, 1, 15], "black"), box([1.4, 0.9, 4.4], [14.6, 9, 14.8], "gray"), box([0.8, 9, 2.2], [15.2, 10, 15], "gunmetal"),
            box([1.2, 7.6, 2.8], [14.8, 9.1, 4.5], "gray"), box([1.4, 9.9, 9.4], [14.6, 15.4, 14.6], "gray"), box([1.1, 15.3, 9], [14.9, 15.9, 14.9], "gunmetal"),
            box([2.2, 10.8, 8.9], [6, 14.4, 9.5], "dark"), box([2.6, 11.2, 8.7], [5.6, 14, 9.1], "white"), box([6.8, 12.6, 8.9], [9.2, 14.6, 9.5], "dark"),
            box([7.1, 12.9, 8.7], [8.9, 14.3, 9.1], "white"), box([10, 10.8, 8.9], [13.8, 14.6, 9.5], "vent"),
            *[box([2 + 1.7 * i, 10, 3 + 2 * j], [2.9 + 1.7 * i, 10.5, 3.9 + 2 * j], c) for (i, j), c in
              zip(grid(range(5), range(3)), ["red", "steel", "lamp", "steel", "red", "brass", "steel", "black", "steel", "lamp", "steel", "red", "brass", "steel", "black"])],
            box([11.4, 10, 4.4], [13.4, 10.5, 6.8], "dark"), box([12, 10.4, 5.2], [12.8, 12.6, 6], "red"),
            box([2.4, 1.8, 4], [7.4, 7, 4.5], "vent"), box([8.6, 1.8, 4], [13.6, 7, 4.5], "olive_flat"), box([12.4, 4, 3.6], [13, 5.4, 4.1], "steel")]


def electrical_cabinet():
    return [box([0.8, 0, 5], [15.2, 16, 15.8], "gray"), box([0.5, 0, 4.6], [15.5, 0.8, 15.9], "gunmetal"), box([1.6, 1.4, 4.4], [7.8, 15, 5.1], "gray"),
            box([8.2, 1.4, 4.4], [14.4, 15, 5.1], "gray"), box([2.6, 10.6, 4], [6.8, 13.8, 4.5], "warning"), box([9.2, 10.6, 4.05], [13.4, 13.8, 4.5], "vent"),
            box([6.6, 6.4, 3.7], [7.2, 9, 4.5], "black"), box([8.8, 6.4, 3.7], [9.4, 9, 4.5], "black"), box([2.6, 2.6, 4.05], [6.4, 5, 4.5], "vent"),
            box([9.6, 2.6, 4.05], [13.4, 5, 4.5], "vent"), box([0.5, 4, 8], [0.9, 12, 13], "vent"), box([15.1, 4, 8], [15.5, 12, 13], "vent")]


def conveyor():
    b = [box([x, 0, z], [x + 1.4, 9, z + 1.4], "gunmetal") for x, z in grid((1, 13.6), (2, 12.6))]
    b += [box([1.2, 3, 2.3], [2.2, 4, 13.7], "gunmetal"), box([13.8, 3, 2.3], [14.8, 4, 13.7], "gunmetal"),
          box([0.4, 8.6, 0], [1.6, 12.4, 16], "blue"), box([14.4, 8.6, 0], [15.6, 12.4, 16], "blue"), box([1.7, 10.9, 0], [14.3, 11.6, 16], "rubber")]
    b += [box([1.5, 9.2, z], [14.5, 10.8, z + 1.6], "steel") for z in (0.4, 3.6, 6.8, 10, 13.2)]
    b += [box([0.1, 9.8, z + 0.4], [0.5, 10.4, z + 1.2], "steel") for z in (0.4, 6.8, 13.2)] + [box([15.5, 9.8, z + 0.4], [15.9, 10.4, z + 1.2], "steel") for z in (0.4, 6.8, 13.2)]
    return b


def desk():
    return [box([0.3, 11, 1], [15.7, 12, 15], "wood"), box([0.8, 0, 2], [5.4, 11, 14.4], "old_wood"), box([14.2, 0, 2], [15.2, 11, 14.4], "old_wood"),
            box([5.3, 3, 13], [14.3, 11, 13.8], "old_wood"), *[box([1.3, y, 1.6], [4.9, y + 2.8, 2.2], "wood") for y in (1, 4.3, 7.6)],
            *[box([2.4, y + 1.1, 1.2], [3.8, y + 1.6, 1.7], "brass") for y in (1, 4.3, 7.6)], box([8, 12, 3], [12, 12.15, 8], "white"), box([9, 12.1, 4], [13, 12.3, 9], "tan"),
            box([1.6, 12, 9], [4.4, 13.2, 13], "black"), box([2, 13.1, 9.4], [2.8, 14.2, 12.6], "black")]


def chair():
    return [*[box([x, 0, z], [x + 1, 8, z + 1], "gunmetal") for x, z in grid((3, 12), (3, 12))], box([2.6, 8, 2.6], [13.4, 9.2, 13.4], "cloth"),
            box([3, 9.1, 12.2], [4, 16, 13.2], "gunmetal"), box([12, 9.1, 12.2], [13, 16, 13.2], "gunmetal"), box([2.7, 11.4, 11.8], [13.3, 15.8, 12.4], "cloth"),
            box([3.4, 3, 3.3], [4, 3.7, 12.6], "gunmetal"), box([12.2, 3, 3.3], [12.8, 3.7, 12.6], "gunmetal")]


def work_light():
    b = [box([2, 0, 3], [3, 0.8, 13], "gunmetal"), box([13, 0, 3], [14, 0.8, 13], "gunmetal"), box([2.1, 0.2, 7.4], [13.9, 1, 8.6], "gunmetal"),
         box([7.3, 0.9, 7.4], [8.7, 9, 8.6], "steel"), box([2.6, 8.8, 7], [13.4, 9.6, 9], "gunmetal"), box([1.8, 8.9, 6.6], [2.7, 14, 9.4], "gunmetal"),
         box([13.3, 8.9, 6.6], [14.2, 14, 9.4], "gunmetal"), box([2.8, 9.8, 6], [13.2, 15.6, 10], "warning"), box([3.4, 10.4, 5.6], [12.6, 15, 6.1], "light", True)]
    b += [box([x, 10, 5.1], [x + 0.4, 15.4, 5.5], "black") for x in (3.2, 6.2, 9.2, 12.2)]
    return b + [box([2.9, 9.9, 5.2], [13.1, 10.3, 5.95], "black"), box([2.9, 15.1, 5.2], [13.1, 15.5, 5.95], "black"), *[box([4 + 2 * i, 10.6, 10], [4.8 + 2 * i, 14.8, 10.8], "black") for i in range(5)],
                box([8, 0.9, 9.4], [9, 1.7, 14], "black")]


def tube_light(lit):
    tube = "light" if lit else "tube_off"
    return [box([5, 14.6, 0.4], [11, 16, 15.6], "white"), box([5.6, 13.6, 0.6], [6.8, 14.7, 1.8], "gunmetal"), box([9.2, 13.6, 0.6], [10.4, 14.7, 1.8], "gunmetal"),
            box([5.6, 13.6, 14.2], [6.8, 14.7, 15.4], "gunmetal"), box([9.2, 13.6, 14.2], [10.4, 14.7, 15.4], "gunmetal"),
            box([5.8, 13.8, 1.7], [6.6, 14.5, 14.3], tube, lit), box([9.4, 13.8, 1.7], [10.2, 14.5, 14.3 if lit else 8.2], tube, lit), box([7.4, 14.2, 2], [8.6, 14.7, 14], "gray")]


def sign(face):
    return [box([1, 4.4, 15.2], [15, 11.6, 16], "gunmetal"), box([1.4, 4.8, 14.8], [14.6, 11.2, 15.3], face, face == "exit"),
            *[box([x, 7.6, 14.6], [x + 0.6, 8.2, 14.95], "steel") for x in (1.7, 13.7)]]


def warning_sign():
    return [box([2.4, 2.4, 15.3], [13.6, 13.6, 16], "gunmetal"), box([2.8, 2.8, 15], [13.2, 13.2, 15.4], "warning")]


def concrete_barrier():
    return [box([0, 0, 2.4], [16, 2, 13.6], "concrete"), box([0, 1.9, 3.6], [16, 5, 12.4], "concrete"), box([0, 4.9, 5], [16, 12, 11], "concrete"), box([0, 11.9, 5.6], [16, 14, 10.4], "concrete"),
            box([3, 13.6, 7.6], [4, 15, 8.4], "rust"), box([12, 13.6, 7.6], [13, 15, 8.4], "rust"), box([6, 0, 2], [10, 1.4, 2.5], "black")]


def cinder_blocks():
    b = []
    for i, (x, y, z, turned) in enumerate([(0.6, 0, 1, 0), (8.4, 0, 1.6, 0), (0.8, 0, 8.6, 0), (9, 0, 8.2, 0), (2.6, 4.2, 2.2, 0), (4, 4.2, 9, 0)]):
        b += [box([x, y, z], [x + 7, y + 4, z + 1], "concrete"), box([x, y, z + 4.4], [x + 7, y + 4, z + 5.4], "concrete")]
        b += [box([x + dx, y + 0.02, z + 0.9], [x + dx + 1, y + 3.98, z + 4.5], "concrete") for dx in (0.05, 3, 5.95)]
    return b


def tire(middle, r, lo, wide, axis=1, hole=None, whole=None, flat=0.0):
    """A tire: tread in the middle, shoulders that step back to the sidewalls, and one sees through the hole."""
    hole = hole or r * .56
    s = wide * .2
    b = rod(middle, r, lo + s, lo + wide - s, "rubber", axis, ("rubber", "plain"), r * .85, "tread", whole=whole)
    b += rod(middle, r * .955, lo + s * .4, lo + wide - s * .4, "rubber", axis, ("rubber", "plain"), r * .8, whole=whole)
    return b + rod(middle, r * .9, lo, lo + wide, "rubber", axis, ("rubber", "tire"), hole, whole=whole)


def tires():
    b = []
    for k, (x, z) in enumerate(((8, 8), (8.5, 7.8), (7.7, 8.3))):
        b += tire((x, z), 6.9, k * 4.3 + .01, 4.28)
    return b


def cable_reel():
    b = rod((8, 8), 7.7, 0, 1.6, "old_wood", cap=("wood", "planks")) + rod((8, 8), 7.7, 14.4, 16, "old_wood", cap=("wood", "planks"))
    b += rod((8, 8), 6, 1.6, 14.4, "black", look="cable", ends=(False, False))
    return b + rod((8, 8), 1.7, 15.7, 15.98, "gunmetal", cap=("gunmetal", "hub"), ends=(False, True))


def gas_cylinders():
    b = []
    for x, z, c in ((4.2, 6.7, "blue"), (11.3, 7.3, "rust"), (7.7, 12.8, "green")):
        b += rod((x, z), 2.8, 0, 11.8, c, ends=(True, True)) + rod((x, z), 2.3, 11.8, 12.7, c) + rod((x, z), 1.5, 12.7, 13.5, c) + rod((x, z), .7, 13.5, 15, "brass")
        b += rod((x, z), 1.4, 14.6, 15.2, "steel") + rod((x, z), 2.95, 8.6, 9.3, "tan", hole=2.6)
    return b


def rubble(name, materials, count, tall):
    r, b = random.Random(name), []
    for i in range(count):
        w, h, d = r.uniform(1.6, 5), r.uniform(1, 3), r.uniform(1.6, 5)
        x, z = r.uniform(0.2, 15.8 - w), r.uniform(0.2, 15.8 - d)
        middle = 1 - (abs(x + w / 2 - 8) + abs(z + d / 2 - 8)) / 16
        y = r.uniform(0, max(0.05, middle * tall)) if i > count // 3 else 0.01 * i
        b.append(box([x, y, z], [x + w, y + h, z + d], r.choice(materials)))
    return b


def scrap():
    return rubble("scrap", ["rust", "steel", "gunmetal", "rust"], 16, 5) + [box([1, 1.4, 6], [15.4, 2.2, 6.9], "rust"), box([4, 3, 0.8], [4.9, 3.9, 15], "steel"), box([10, 2.4, 1.6], [10.8, 3.2, 14.6], "rust")]


def radiator():
    return [box([0.8, 2, 13.2], [15.2, 3, 14.6], "white"), box([0.8, 12.4, 13.2], [15.2, 13.4, 14.6], "white"), *[box([1 + 1.8 * i, 1.4, 12.6], [2.2 + 1.8 * i, 14, 15.2], "white") for i in range(8)],
            box([0.3, 2.1, 13.6], [0.9, 2.9, 14.4], "brass"), box([0.2, 0, 13.5], [1, 2.2, 14.3], "rust")]


def wooden_crate():
    b = [box([0.8, 0.6, 0.8], [15.2, 15.2, 15.2], "wood")]
    for y in (0.2, 13.6):
        b += [box([0.3, y, 0.3], [15.7, y + 2.2, 1], "old_wood"), box([0.3, y, 15], [15.7, y + 2.2, 15.7], "old_wood"), box([0.32, y + 0.02, 0.9], [1, y + 2.18, 15.1], "old_wood"), box([15, y + 0.02, 0.9], [15.68, y + 2.18, 15.1], "old_wood")]
    b += [box([x, 2.3, z], [x + 2, 13.7, z + 0.65], "old_wood") for x, z in grid((0.35, 13.65), (0.35, 15))]
    b += [box([0.2, 15.1, z], [15.8, 15.9, z + 3.4], "wood" if i % 2 else "old_wood") for i, z in enumerate((0.2, 4.3, 8.4, 12.4))]
    return b + [box([5, 5.6, 0.5], [11, 10, 0.85], "tan"), box([0.5, 0, 2], [15.5, 0.65, 4], "old_wood"), box([0.5, 0, 12], [15.5, 0.65, 14], "old_wood")]


def track():
    b = [box([0, 0.0, z], [16, 1.6, z + 3.4], "old_wood") for z in (0.6, 6.3, 12)]
    for x in (1.6, 12.2):
        b += [box([x - 0.6, 1.5, 0], [x + 2.8, 2, 16], "rust"), box([x + 0.6, 1.9, 0], [x + 1.6, 3.4, 16], "rust"), box([x + 0.1, 3.3, 0], [x + 2.1, 4.1, 16], "steel")]
        b += [box([x - 0.4, 1.9, z + 1.2], [x + 0.4, 2.5, z + 2.2], "gunmetal") for z in (0.6, 6.3, 12)]
    return b


def buffer_stop():
    return [box([0.6, 0, 4], [2.8, 11, 6.4], "rust"), box([13.2, 0, 4], [15.4, 11, 6.4], "rust"), box([0, 8, 2.4], [16, 12.6, 4.2], "old_wood"), box([2, 8.8, 1], [5.4, 11.8, 2.5], "gunmetal"),
            box([10.6, 8.8, 1], [14, 11.8, 2.5], "gunmetal"), box([0.8, 0, 6.3], [2.6, 5, 15], "rust"), box([13.4, 0, 6.3], [15.2, 5, 15], "rust"), box([2.7, 2, 9], [13.3, 4, 11], "rust"),
            box([6, 9, 2.1], [10, 11.6, 2.5], "red")]


def valve():
    b = rod((8, 8), 2.6, 9, 16, "rust", 2) + rod((8, 8), 3.3, 13, 14.4, "gunmetal", 2, ("gunmetal", "plain")) + rod((8, 8), .7, 4.2, 9.1, "steel", 2)
    b += rod((8, 8), 5, 4, 5.2, "red", 2, hole=4) + rod((8, 8), 1.3, 3.9, 5.3, "red", 2)
    return b + [box([7.4, 3.7, 4.2], [8.6, 12.3, 5], "red"), box([3.7, 7.4, 4.25], [12.3, 8.6, 4.95], "red")]


def bunk():
    b = [box([x, 0, z], [x + 1.2, 16, z + 1.2], "gunmetal") for x, z in grid((0.4, 14.4), (0.3, 14.5))]
    for y in (4, 13):
        b += [box([0.8, y, 0.6], [15.2, y + 0.8, 15.4], "gunmetal"), box([1.5, y + 0.8, 0.4], [14.5, y + 2.6, 15.6], "cloth")]
    return b


def beam(axis_y=True):
    return [box([3, 0, 2.4], [13, 16, 4.6], "gray"), box([3, 0, 11.4], [13, 16, 13.6], "gray"), box([7, 0, 4.5], [9, 16, 11.5], "gray"),
            *[box([x, y, z], [x + 1, y + 1, z + 0.5], "gunmetal") for x in (4.2, 10.8) for y in (2, 13) for z in (2, 13.5)]]


def log():
    return rod((8, 8), 7.2, 0, 16, "bark", look="bark", cap=("log_end", "rings"))


def ladder():
    return [box([1.6, 0, 13.4], [3, 16, 15], "warning"), box([13, 0, 13.4], [14.4, 16, 15], "warning"), *[box([2.9, y, 13.7], [13.1, y + 1, 14.7], "steel") for y in (1.5, 5.5, 9.5, 13.5)],
            box([1.9, 7, 14.9], [2.7, 8, 16], "gunmetal"), box([13.3, 7, 14.9], [14.1, 8, 16], "gunmetal")]


def sandbags():
    b = []
    for row in range(3):
        y, shift = row * 4.4, (row % 2) * 2.6
        for x in ((0.1, 5.3, 10.6) if not shift else (0.12, 2.7, 7.9, 13.1)):
            wide = min(15.9, x + (5.1 if x != 0.12 else 2.5)) - x
            b += [box([x, y, 3.4], [x + wide, y + 4.3, 12.6], "burlap"), box([x + 0.35, y + 0.5, 2.9], [x + wide - 0.35, y + 3.7, 13.1], "burlap")]
    return b


def turnstile():
    b = [box([0.5, 0, 1], [6, 1, 15], "gunmetal"), box([1, 1, 1.4], [5.5, 13, 14.6], "gray"), box([0.6, 13, 1], [5.9, 14.2, 15], "steel"), box([1.5, 14.2, 3], [5, 14.8, 7], "dark"), box([2, 14.7, 3.6], [4.5, 15, 6.2], "screen")]
    b += [box([5.4, 7.6, 6.4], [7.6, 11.6, 9.6], "gunmetal"), box([7.5, 9.4, 7.4], [15.6, 10.4, 8.4], "steel"), box([6, 10.8, 5.2], [7, 13.4, 6.2], "steel"), box([6, 4.6, 9.8], [7, 8, 10.8], "steel")]
    return b + [box([1.6, 3, 0.9], [4.9, 10, 1.5], "vent"), box([1.6, 3, 14.5], [4.9, 10, 15.1], "vent"), box([2.6, 11, 0.8], [3.9, 12.2, 1.5], "red")]


def bollard():
    b = rod((8, 8), 6, 0, 1.4, "gunmetal") + rod((8, 8), 3.7, 1.4, 9, "rust", ends=(False, False)) + rod((8, 8), 4.9, 8.8, 12, "rust") + rod((8, 8), 3.8, 12, 12.8, "gunmetal")
    b += [box([2, 9.7, 6.4], [14, 11.3, 9.6], "rust")] + [box([x, 1.3, z], [x + 1.2, 2, z + 1.2], "steel") for x, z in grid((3.4, 11.4), (3.4, 11.4))]
    return b + rod((8, 8), 4.2, 3, 4.2, "burlap", look="cable", hole=3.5) + rod((8, 8), 4.3, 4.6, 5.8, "burlap", look="cable", hole=3.5)


def bench():
    b = [box([x, 0, 4], [x + 1.2, 7, 5.2], "gunmetal") for x in (1.4, 13.4)] + [box([x, 0, 12.4], [x + 1.2, 15.4, 13.6], "gunmetal") for x in (1.4, 13.4)] + [box([x + 0.1, 6, 5], [x + 1.1, 7, 12.6], "gunmetal") for x in (1.4, 13.4)]
    b += [box([0.2, 7, z], [15.8, 8, z + 2.3], "wood" if i % 2 else "old_wood") for i, z in enumerate((3.4, 6.1, 8.8))]
    return b + [box([0.2, y, 11.6], [15.8, y + 2.2, 12.5], "old_wood") for y in (9.6, 12.8)]


def headstone():
    return [box([1.4, 0, 4], [14.6, 2, 13], "stone"), box([2.6, 1.9, 6], [13.4, 12.6, 10], "stone"), box([3.8, 12.5, 6.1], [12.2, 14.2, 9.9], "stone"), box([5.4, 14.1, 6.2], [10.6, 15.2, 9.8], "stone"),
            box([4.2, 7, 5.6], [11.8, 11.6, 6.1], "concrete"), *[box([5, y, 5.4], [11, y + 0.5, 5.7], "dark") for y in (8, 9.2, 10.4)]]


def mine_cart():
    b = [box([1.4, 4, 0.8], [14.6, 5, 15.2], "gunmetal"), box([1, 4.8, 0.4], [15, 13, 1.6], "rust"), box([1, 4.8, 14.4], [15, 13, 15.6], "rust"), box([1.02, 4.82, 1.5], [2.2, 13, 14.5], "rust"), box([13.8, 4.82, 1.5], [14.98, 13, 14.5], "rust")]
    b += [box([0.5, 12.4, 0], [15.5, 13.6, 1.1], "steel"), box([0.5, 12.4, 14.9], [15.5, 13.6, 16], "steel"), box([0.52, 12.42, 1], [1.4, 13.6, 15], "steel"), box([14.6, 12.42, 1], [15.48, 13.6, 15], "steel")]
    b += [e for x, z in grid((1.6, 12.8), (4, 12)) for e in rod((2.4, z), 2.2, x, x + 1.6, "dark", 0, ("steel", "hub"))] + [box([3, 2, z], [13, 2.9, z + 1], "steel") for z in (3.5, 11.5)]
    return b + [box([3, 9, 3], [8, 14.6, 8], "stone"), box([7.4, 8, 6], [13, 14, 12], "stone"), box([3.4, 8, 8.6], [8.6, 13.4, 13.4], "concrete"), box([2.2, 5, 1.6], [13.8, 10, 14.4], "stone")]


def wheel(x, z, flat=False, y=0.0):
    """A wheel five wide with its rim; a flat one has sunk. (x, z) is its corner."""
    r, middle = 5.5, (y + (4.5 if flat else 5.5), z + 5.5)
    there = (x + 2.5, middle[0], middle[1])
    b = tire(middle, r, x, 5, 0, 3.4, there)
    b += rod(middle, 3.4, x + .7, x + 4.3, "steel", 0, ("steel", "hub"), whole=there) + rod(middle, .8, x + .1, x + 4.9, "gunmetal", 0, whole=there)
    if flat:
        # what the ground pressed out of it; the rest is below the ground
        b.append(box([x - .4, y + .02, z + 1.6], [x + 5.4, y + 1.5, z + 9.4], "rubber"))
    return b


def stand(x, z):
    """Bricks where a wheel was."""
    return [box([x, 0, z + 2], [x + 5, 2.4, z + 9], "concrete"), box([x + .4, 2.4, z + 2.6], [x + 4.6, 4.8, z + 8.4], "concrete")]


def car(paint, trim, burnt):
    b = [box([3, 3, 3], [29, 6, 61], "dark"), box([2, 5, 1.6], [30, 11, 62.4], paint), box([2.5, 10.9, 2.2], [29.5, 13, 19], paint), box([2.5, 10.9, 49], [29.5, 13.2, 61.8], paint)]
    # wheel arches, bumpers, grille, lamps
    b += [box([1.6, 4, z], [30.4, 10.4, z + 1], "dark") for z in (6, 19, 44, 57)]
    b += [box([1.7, 3.6, 0.6], [30.3, 6.4, 2.4], trim), box([1.7, 3.6, 61.6], [30.3, 6.6, 63.4], trim), box([9, 6.8, 1.2], [23, 10, 2], "vent")]
    b += [box([x, 7, 1.1], [x + 5, 10, 2], "dark" if burnt or x > 10 else "glass") for x in (3, 24)] + [box([x, 7.6, 62], [x + 4.6, 10, 62.9], "red" if not burnt else "dark") for x in (3, 24.4)]
    # hood: a gap with the engine under it
    if burnt:
        b += [box([5, 13, 4], [27, 13.9, 6.4], "rust"), box([6, 13, 7], [26, 14.6, 16.6], "dark"), box([9, 14.5, 8], [18, 16, 14], "rust"), box([19.4, 14.5, 9], [24, 15.6, 13], "gunmetal")]
    else:
        b += [box([3.6, 13, 3.4], [28.4, 13.6, 18], paint), box([14.6, 13.5, 4], [17.4, 13.9, 17.6], trim)]
    b += [box([4, 13.1, 50.4], [28, 13.8, 60.6], paint)]
    # inside
    b += [box([4, 10.9, 19], [28, 11.6, 49], "black"), box([5, 11.5, 20], [27, 15, 22.6], "dark"), box([19.4, 14.4, 22.5], [24.4, 17.6, 23.3], "black")]
    for x in (6, 18):
        b += [box([x, 11.5, 27], [x + 8, 13.8, 34], "cloth" if not burnt else "gunmetal"), box([x + .3, 13.7, 32.4], [x + 7.7, 20.4, 34], "cloth" if not burnt else "gunmetal")]
    b += [box([6, 11.5, 39], [26, 13.6, 45], "cloth" if not burnt else "gunmetal"), box([6.3, 13.5, 44], [25.7, 19.4, 45.8], "cloth" if not burnt else "gunmetal")]
    # pillars, doors, roof
    for x in (3.4, 26.6):
        b += [box([x, 12.6, 18.6], [x + 2, 15.4, 21.4], paint), box([x + .05, 15.3, 20.4], [x + 1.95, 18.4, 22.8], paint), box([x + .1, 18.3, 22], [x + 1.9, 22.4, 24.4], paint)]
        b += [box([x, 12.6, 34.6], [x + 2, 22.4, 36.6], paint), box([x, 12.6, 46.6], [x + 2, 16, 49.6], paint), box([x + .05, 15.9, 45.4], [x + 1.95, 22.4, 47.8], paint)]
    b += [box([4, 22.3, 22.8], [28, 23.8, 47], paint), box([5, 23.7, 25], [27, 24.2, 45], paint)]
    # one side has lost a door, the other keeps its glass
    b += [box([26.9, 10.9, 21.4], [29.8, 13.6, 34.7], paint), box([26.9, 10.9, 36.5], [29.8, 13.6, 46.8], paint), box([2.2, 10.9, 36.5], [5.1, 13.6, 46.8], paint), box([29.6, 11.9, 31], [30.3, 12.7, 33.6], trim)]
    if not burnt:
        b += [box([27.3, 13.5, 36.5], [28, 22.4, 45.5], "glass"), box([5.4, 13, 20.8], [12, 15.6, 21.6], "glass"), box([5.4, 15.5, 21.6], [9, 18.4, 22.4], "glass"), box([6, 14, 47.2], [26, 18, 48], "glass")]
    b += wheel(1.4, 7.2, True) + (stand(25, 7.2) if burnt else wheel(25.4, 7.2)) + wheel(1.4, 45.2, burnt) + wheel(25.4, 45.2, True)
    return b


def pickup():
    paint, trim = "cream", "steel"
    b = [box([4, 4, 3], [28, 7, 77], "dark"), box([1.6, 6, 2], [30.4, 12.6, 44], paint), box([2, 12.5, 2.6], [30, 15, 20], paint), box([1.4, 4, 0.8], [30.6, 7.4, 2.8], trim), box([8, 7.6, 1.4], [24, 11.8, 2.3], "vent")]
    b += [box([x, 7.8, 1.3], [x + 5, 11.4, 2.3], m) for x, m in ((2.4, "glass"), (24.6, "dark"))] + [box([13.6, 14.9, 4], [18.4, 15.6, 18], paint)]
    # cab
    b += [box([3, 12.4, 20], [29, 13, 44], "black"), box([4, 12.9, 21], [28, 17, 23.6], "dark"), box([19.6, 16.4, 23.5], [25, 20, 24.3], "black"), box([4.4, 12.9, 33], [27.6, 15.6, 40.6], "cloth"), box([4.6, 15.5, 38.8], [27.4, 23.6, 40.7], "cloth")]
    for x in (2.6, 27.4):
        b += [box([x, 12.5, 19.6], [x + 2, 17.4, 22.2], paint), box([x + .05, 17.3, 21.2], [x + 1.95, 27.4, 23.8], paint), box([x, 12.5, 41.4], [x + 2, 27.4, 43.8], paint)]
    b += [box([3, 27.3, 21.6], [29, 29, 43.8], paint), box([4.4, 12.5, 42.4], [27.6, 18, 43.6], paint), box([4.5, 17.9, 42.7], [16, 27.4, 43.3], "glass"), box([28.2, 12.5, 22], [30.2, 17.6, 41.5], paint), box([29.9, 15.4, 37], [30.7, 16.3, 40], trim),
          box([28.6, 17.5, 23.6], [29.2, 27.4, 41.4], "glass")]
    # bed with rust and a spare wheel
    b += [box([2, 11.6, 44.4], [30, 13.4, 78], "rust"), box([1.2, 8, 44.2], [3.6, 20, 78.4], paint), box([28.4, 8, 44.2], [30.8, 20, 78.4], paint), box([3.5, 13, 44.3], [28.5, 19.6, 46], paint), box([1.3, 5, 77.4], [30.7, 8, 79], trim), box([3.5, 13, 76.6], [14, 19.4, 78.3], paint),
          box([1, 19.7, 44.1], [3.8, 20.6, 78.5], trim), box([28.2, 19.7, 44.1], [31, 20.6, 78.5], trim), box([8, 13.3, 52], [19, 17.4, 63], "rubber"), box([11, 17.3, 55], [16, 18, 60], "gunmetal"), box([20, 13.3, 66], [27, 18.6, 74], "wood")]
    return b + wheel(1, 7) + wheel(26, 7, True) + wheel(1, 57, True) + stand(26, 57)


def delivery():
    paint, trim = "white", "gunmetal"
    b = [box([4, 4, 3], [28, 7, 77], "dark"), box([1.6, 6, 3], [30.4, 17, 14], paint), box([1.4, 4, 1], [30.6, 8, 3.4], trim), box([8, 9, 2.2], [24, 14.4, 3.2], "vent"), box([2.4, 16.8, 4.6], [29.6, 18.6, 14], paint)]
    b += [box([x, 9, 2.1], [x + 5, 13.4, 3.2], m) for x, m in ((2.4, "dark"), (24.6, "glass"))]
    b += [box([3, 8, 14], [29, 9.4, 77], "gunmetal"), box([4, 9.3, 15], [28, 18, 18], "dark"), box([19.6, 17.4, 17.9], [25, 21, 18.7], "black")]
    for x in (5.4, 18):
        b += [box([x, 9.3, 22], [x + 8.6, 14, 29], "cloth"), box([x + .3, 13.9, 27.4], [x + 8.3, 24, 29.2], "cloth")]
    for x, far in ((1.4, False), (28.6, True)):
        b += [box([x, 6, 13.8], [x + 2, 18, 33], paint), box([x + .05, 17.9, 13.4], [x + 1.95, 36, 16.4], paint), box([x, 17.9, 30], [x + 2, 36, 33], paint), box([x, 6, 33 if far else 54], [x + 2, 36, 78], paint), box([x + .1, 24, 40 if far else 58], [x + 2.1 if far else x - .1 + 2, 27, 74], "blue")]
    b += [box([1.6, 35.8, 13.6], [30.4, 38, 78], paint), box([4, 37.9, 20], [28, 38.4, 74], paint), box([3.3, 18.5, 14.6], [28.7, 35.9, 15.2], "glass"), box([29.2, 17.9, 16.3], [29.8, 35.9, 30.1], "glass"), box([3.3, 9.3, 33], [28.7, 35.9, 34], "gunmetal")]
    # the load, and one back door that hangs
    b += [box([5, 9.3, 38], [15, 19, 48], "wood"), box([16, 9.3, 60], [27, 17, 72], "tan"), box([17, 16.9, 62], [25, 22, 70], "wood"), box([3.3, 7, 76.6], [15.8, 35.9, 78.3], paint), box([1.4, 4, 77.8], [30.6, 7.2, 79], trim), box([2, 20, 78], [4, 25, 78.9], "red")]
    return b + wheel(1, 8, True) + wheel(26, 8) + stand(1, 56) + wheel(26, 56, True)


def army_truck():
    paint, trim = "olive", "gunmetal"
    b = [box([10, 9, 4], [38, 13, 109], "dark"), box([6, 12, 3], [42, 22, 15], paint), box([10, 21.8, 4], [38, 24, 15], "olive_flat"), box([3, 8, 1.6], [45, 13, 4], trim), box([15, 13.4, 2.2], [33, 21, 3.2], "vent"),
         box([2.6, 14, 6], [9, 16, 24], paint), box([39, 14, 6], [45.4, 16, 24], paint)]
    b += [box([x, 15.8, 4.4], [x + 4.4, 20, 6.4], m) for x, m in ((4, "glass"), (39.6, "dark"))]
    # cab, its windows gone
    b += [box([4, 13, 15], [44, 15, 41], paint), box([4, 14.9, 38.6], [44, 38, 41], paint), box([6, 14.9, 15.4], [42, 23, 18.6], "dark"), box([28, 22, 18.5], [36, 27, 19.4], "black"), box([8, 14.9, 28], [40, 20, 36], "cloth"), box([8.2, 19.9, 34], [39.8, 30, 36.2], "cloth")]
    for x in (3.8, 41.8):
        b += [box([x, 14.8, 14.8], [x + 2.4, 25, 17.6], paint), box([x + .05, 24.9, 15], [x + 2.35, 38, 17.4], paint)]
    b += [box([3.9, 14.9, 17.4], [6, 25, 38.7], paint), box([42.2, 14.9, 28], [44.3, 25, 38.7], paint), box([4, 37.8, 14.8], [44, 40, 41], "olive_flat"), box([23, 24.9, 15.2], [25, 38, 17], paint), box([7, 25, 15.6], [16, 31, 16.2], "glass"), box([5.6, 24.6, 15.3], [42.4, 26, 17.2], paint)]
    # bed: boards, bows that held the canvas, a rag of it, a few crates
    b += [box([3, 20, 44], [45, 22.4, 110], "wood"), box([5, 13, 50], [43, 15, 53], trim), box([10, 12.9, 44], [14, 20.1, 109], trim), box([34, 12.9, 44], [38, 20.1, 109], trim)]
    b += [box([x, y, 44.4], [x + 1.6, y + 3.4, 109.4], "old_wood") for x in (3, 43.4) for y in (23, 28)] + [box([4.7, y, 44.2], [43.3, y + 3.4, 45.8], "old_wood") for y in (23, 28)]
    b += [box([x, 22.3, z], [x + 2, 33.6, z + 2.4], "timber") for x in (2.6, 43.4) for z in (46, 66, 86, 106)] + [box([4.6, 23, 108], [22, 26.4, 109.6], "old_wood")]
    b += [box([8, 22.3, 50], [20, 32, 62], "wood"), box([22, 22.3, 48], [40, 28, 60], "olive"), box([10, 22.3, 74], [22, 27, 82], "burlap"), box([26, 22.3, 90], [38, 33, 101], "wood")]
    b += wheel(3, 9, y=0) + wheel(40, 9, True) + wheel(3, 74) + wheel(40, 74) + wheel(3, 90, True) + [box([40, 0, 92], [45, 8.8, 99], "concrete")]
    return b + [box([8, 5, z], [40, 7.6, z + 3], "gunmetal") for z in (13, 78, 94)]


def forklift():
    paint = "warning"
    b = [box([5, 3, 17], [27, 9, 46], "dark"), box([4.4, 8, 18], [27.6, 14, 30], paint), box([4.4, 8, 30], [27.6, 18, 47], paint), box([6, 17.8, 33], [26, 19.4, 46], "gunmetal"), box([7, 9, 46.4], [25, 16, 47.4], "vent")]
    b += [box([9, 14, 29], [23, 16.6, 38], "cloth"), box([9.2, 16.5, 36], [22.8, 26, 38.2], "cloth"), box([15, 13.9, 21], [17, 22, 23], "gunmetal"), box([12.4, 21.6, 20.6], [19.6, 22.6, 26], "black")]
    b += [box([x, y, z], [x + 1.6, 36, z + 1.6], "gunmetal") for x in (4.8, 25.6) for y, z in ((14, 18.4), (18, 40))] + [box([4.4, 35.8, 18], [27.6, 37.2, 42], paint)]
    # mast and fork
    b += [box([x, 1, 12], [x + 2.6, 40, 16], "gunmetal") for x in (7, 22.4)] + [box([9.5, y, 12.6], [22.5, y + 2, 15], "steel") for y in (4, 20, 37)] + [box([15, 5.8, 13], [17, 37.2, 14.4], "brass")]
    b += [box([6.4, 1.6, 10], [25.6, 4, 12.1], "rust"), box([6.4, 8, 10], [25.6, 10, 12.1], "rust")] + [box([x, 0.4, 0.4], [x + 3, 1.6, 11.8], "rust") for x in (8.4, 20.6)] + [box([x + .1, 1.5, 9.6], [x + 2.9, 11, 11], "rust") for x in (8.4, 20.6)]
    for x in (3.4, 23.6):
        for r, z in ((5, 23.6), (3.8, 41)):
            there = (x + 2.5, r, z)
            b += tire((r, z), r, x, 5, 0, r * .6, there) + rod((r, z), r * .6, x + .5, x + 4.5, "steel", 0, ("steel", "hub"), whole=there)
    return b




def cut(element, cell):
    """The part of a painted box that lies in one block, with its share of the texture; None if there is none."""
    if "whole" in element:
        # round things are not cut: one block draws all of it
        if tuple(element["whole"]) != tuple(cell):
            return None
        move = lambda v: [round(v[a] - cell[a] * 16, 3) for a in range(3)]
        turn = element.get("rotation")
        return {**{k: v for k, v in element.items() if k != "whole"}, "from": move(element["from"]), "to": move(element["to"]), **({"rotation": {**turn, "origin": move(turn["origin"])}} if turn else {})}
    low = [max(element["from"][a], cell[a] * 16) for a in range(3)]
    high = [min(element["to"][a], cell[a] * 16 + 16) for a in range(3)]
    if any(high[a] - low[a] < 1e-3 for a in range(3)):
        return None
    share = lambda a, v: (v - element["from"][a]) / (element["to"][a] - element["from"][a])
    faces = {}
    # which way the texture runs on each side: (axis, turned around)
    for face, (axis, end), (u, uback), (v, vback) in (("north", (2, 0), (0, 1), (1, 1)), ("south", (2, 1), (0, 0), (1, 1)), ("west", (0, 0), (2, 0), (1, 1)), ("east", (0, 1), (2, 1), (1, 1)),
                                                      ("up", (1, 1), (0, 0), (2, 0)), ("down", (1, 0), (0, 0), (2, 1))):
        edge = (low, high)[end][axis]
        if abs(edge - element[("from", "to")[end]][axis]) > 1e-6:
            continue
        x0, y0, x1, y1 = element["faces"][face]["uv"]
        a, b = (1 - share(u, high[u]), 1 - share(u, low[u])) if uback else (share(u, low[u]), share(u, high[u]))
        c, d = (1 - share(v, high[v]), 1 - share(v, low[v])) if vback else (share(v, low[v]), share(v, high[v]))
        faces[face] = {"uv": [round(q, 4) for q in (x0 + (x1 - x0) * a, y0 + (y1 - y0) * c, x0 + (x1 - x0) * b, y0 + (y1 - y0) * d)], "texture": "#atlas"}
    if not faces:
        return None
    return {"from": [round(low[a] - cell[a] * 16, 3) for a in range(3)], "to": [round(high[a] - cell[a] * 16, 3) for a in range(3)], "faces": faces}


def wrecks():
    for name, elements in WRECKS.items():
        width, length, height, _ = VEHICLES[name]
        size = (width * 16, height * 16, length * 16)
        settle(elements)
        hits = [h for a, b in itertools.combinations(elements, 2) if (h := clash(a, b))]
        outside = [e for e in elements if "turn" not in e and min(e["from"][0], e["from"][2]) < -0.01 or any(e["to"][a] > size[a] + 0.01 for a in range(3))]
        if hits or outside:
            report.append(f"{name}: {len(hits)} same plane, {len(outside)} outside: {hits[:3]} {[(e['from'], e['to']) for e in outside[:3]]}")
        atlas, baked = bake(elements)
        textures[name] = atlas
        tex = {"atlas": m(name), "particle": m(name)}
        variants, there = {}, {part: (i, k, j) for part, i, j, k in cells(name)}
        for part in range(81):
            key = f"{name}_{part}" if part in there else f"{name}_none"
            if part in there:
                far = [c for e in baked if (c := cut(e, there[part])) and (min(c["from"]) < -16 or max(c["to"]) > 32)]
                if far:
                    report.append(f"{key}: too far from its block: {far[0]['from']} {far[0]['to']}")
                out[key] = {"textures": tex, "elements": [c for e in baked if (c := cut(e, there[part]))]}
            else:
                out[key] = {"textures": {"particle": m(name)}, "elements": []}
            for f, y in YAW.items():
                variants[f"facing={f},part={part}"] = {"model": m(key), **({"y": y} if y else {})}
        every = {(i, k, j) for i in range(width) for k in range(height) for j in range(length)} - set(there.values())
        lost = [c for c in every if any(cut(e, c) for e in baked)]
        if lost:
            report.append(f"{name}: drawn where MapBlocks.java has no part: {lost}")
        states[name] = {"variants": variants}
        # the item is the whole thing, small
        s = 16 / max(size)
        move = [8 - size[0] * s / 2, 0, 8 - size[2] * s / 2]
        out[f"{name}_item"] = {"parent": "minecraft:block/block", "textures": tex, "elements": [
            {"from": [round(e["from"][a] * s + move[a], 3) for a in range(3)], "to": [round(e["to"][a] * s + move[a], 3) for a in range(3)], "faces": e["faces"],
             **({"rotation": {**e["rotation"], "origin": [round(e["rotation"]["origin"][a] * s + move[a], 3) for a in range(3)]}} if "rotation" in e else {})} for e in baked]}
        items[name] = m(f"{name}_item")


def timber():
    return [box([2, 0, 2], [14, 16, 14], "timber"), box([1.7, 0, 4], [14.3, 16, 7.4], "timber"), box([1.72, 0, 9], [14.28, 16, 11.8], "timber"), box([4.6, 0, 1.7], [8, 16, 14.3], "timber")]


def lying_tire(x, y, z, k=0.0):
    """A tire on its side around (x, z)."""
    return tire((x, z), 6.7, y + .01, 3.85 + k)


def trash_bin():
    b = rod((8, 8), 4.1, .6, 12.6, "dark", ends=(False, True), cap=("bag", "open")) + rod((8, 8), 4.6, 0, .8, "gunmetal") + rod((8, 8), 4.8, 11.8, 13, "gunmetal", hole=4)
    b += [box([8 - .4, 1, z], [8 + .4, 11.6, z + .6], "green") for z in (3.4, 12)] + [box([x, 1, 7.6], [x + .6, 11.6, 8.4], "green") for x in (3.4, 12)] + [box([x, 1, z], [x + .8, 11.6, z + .8], "green") for x, z in grid((4.6, 10.6), (4.6, 10.6))]
    b += [box([x, 1, z], [x + .7, 11.6, z + .5], "green") for x, z in grid((5.9, 9.4), (3.6, 11.9))] + [box([x, 1, z], [x + .5, 11.6, z + .7], "green") for x, z in grid((3.6, 11.9), (5.9, 9.4))]
    b += [box([5.4, 12.5, 5.8], [8.4, 14, 8.6], "paper"), box([8, 12.5, 7.6], [10.6, 13.8, 10.4], "card")]
    return b + [box([x, 12.9, z], [x + .7, 15.5, z + .7], "gunmetal") for x, z in grid((4.6, 10.7), (4.6, 10.7))] + rod((8, 8), 4.7, 15.4, 16, "green")


def wheelie_bin():
    return [box([3, 1.6, 3.4], [13, 13.4, 13], "olive_flat"), box([3.6, 0.8, 4], [12.4, 1.7, 9.6], "olive_flat"), box([2.4, 13, 2.8], [13.6, 14.2, 13.6], "olive"), box([2.6, 14.1, 2.4], [13.4, 15.2, 13.2], "olive_flat"),
            box([3.4, 15.1, 3.4], [12.6, 15.7, 12.2], "olive"), box([2.5, 12.4, 13.5], [13.5, 13.4, 15], "olive_flat"), box([6, 6, 3], [10, 9, 3.5], "white"), box([4, 3, 3.1], [5, 12, 3.5], "olive"), box([11, 3, 3.1], [12, 12, 3.5], "olive"),
            *rod((1.9, 12.3), 1.9, 2.2, 3.8, "rubber", 0, ("rubber", "hub")), *rod((1.9, 12.3), 1.9, 12.2, 13.8, "rubber", 0, ("rubber", "hub")), box([3.7, 1.4, 11.8], [12.3, 2.4, 12.8], "gunmetal")]


def trash_bags():
    out = []
    for x, z, w, l, h in ((1, 1.4, 6.6, 6.2, 5), (8, 2.2, 6.8, 5.6, 4.4), (2.4, 8.2, 6, 6, 4.2), (8.8, 8.4, 6, 6.4, 5.6)):
        out += [box([x, .4, z], [x + w, h * .66, z + l], "bag"), box([x + .7, 0, z + .7], [x + w - .7, h * .9, z + l - .7], "bag"), box([x + w / 2 - 1.2, h * .88, z + l / 2 - 1.2], [x + w / 2 + 1.2, h, z + l / 2 + 1.2], "bag"),
                box([x + w / 2 - .5, h - .1, z + l / 2 - .5], [x + w / 2 + .5, h + 1.1, z + l / 2 + .5], "black")]
    return out


def litter():
    rng = random.Random(5)
    out = []
    for i in range(11):
        w, l = rng.uniform(1.2, 4), rng.uniform(1.2, 3.4)
        x, z = rng.uniform(.3, 15.6 - w), rng.uniform(.3, 15.6 - l)
        out.append(box([x, .02 + i * .03, z], [x + w, .12 + i * .035, z + l], rng.choice(["paper", "paper", "card", "white", "blue"])))
    return out + [box([4, 0, 10], [5.2, 1, 11.8], "red"), box([11.2, 0, 4.4], [13, .95, 5.5], "steel"), box([7.4, 0, 6.6], [8.4, 1.05, 9.4], "green")]


def cardboard():
    b = [box([1.2, 0, 2], [9.2, 6.4, 10], "card"), box([9.8, 0, 1.4], [14.8, 4.4, 7], "card"), box([8.4, 0, 9.2], [14.6, 5.4, 14.8], "card"), box([1.6, 6.4, 3], [7.8, 11.4, 9], "card"), box([1.4, 0, 10.6], [7.2, 3.6, 14.8], "card")]
    b += [box([4.6, 6.35, 1.95], [5.6, 6.5, 10.05], "tan"), box([4.2, 11.35, 2.95], [5.2, 11.5, 9.05], "tan"), box([11.2, 5.35, 9.15], [12.1, 5.5, 14.85], "tan")]
    # flaps of the open ones
    return b + [box([9.6, 4.3, 1.2], [10.2, 6.6, 7.2], "card"), box([14.5, 4.3, 1.3], [15, 6.1, 7.1], "card"), box([1.5, 11.3, 8.8], [7.9, 13.1, 9.3], "card"), box([10.2, 4.3, 1.8], [14.4, 4.5, 6.6], "black")]


def firewood():
    out, n = [], 0
    for row in range(4):
        for k in range(4 if row % 2 == 0 else 3):
            n += 1
            out += rod((2.2 + k * 3.87 + (1.93 if row % 2 else 0), 1.85 + row * 3.3), 1.85, 1.2 + n * 5 % 7 * .14, 14.8 - n * 3 % 7 * .14, "bark", 2, ("log_end", "rings"), look="bark")
    return out + [box([.1, 0, z], [.45 + .02 * z, 13.6, z + 1], "old_wood") for z in (3, 12)] + [box([15.6 - .02 * z, 0, z], [15.9, 13.6, z + 1], "old_wood") for z in (3, 12)]


def planks():
    out = [box([x, 0, 2.4], [x + 1.8, 1.6, 13.6], "timber") for x in (2, 12.2)]
    for row in range(5):
        for k in range(3):
            z, y, d = 2.2 + k * 3.95, 1.6 + row * 1.65, (row * 3 + k * 5) % 7 * .11
            out.append(box([d, y, z], [16 - (row * 5 + k * 3) % 7 * .11, y + 1.5, z + 3.7], "wood" if (row + k) % 3 else "old_wood"))
    return out + [box([.6, 9.85, 5], [15, 10.6, 8], "old_wood")]


def tire_pile():
    out = lying_tire(7.2, 0, 7.4) + lying_tire(8.7, 3.9, 8.9, .02)
    return out + lying_tire(6.9, 7.8, 8.2, .04)


def burn_barrel():
    b = rod((8, 8), 5.4, .3, 12.6, "burnt", cap=("black", "open"))
    b += rod((8, 8), 5.8, 0, .7, "rust", hole=5) + rod((8, 8), 5.75, 4.6, 5.4, "rust", hole=5) + rod((8, 8), 5.75, 9, 9.8, "rust", hole=5) + rod((8, 8), 5.6, 12.6, 14, "rust", hole=4.9)
    b += [box([x, y, 2.45], [x + 1.2, y + 1.4, 3], "black") for x in (7.4,) for y in (2, 6.8)] + [box([2.45, y, 7.4], [3, y + 1.4, 8.6], "black") for y in (2, 6.8)]
    return b + [box([5, 12.55, 5.2], [11, 13.5, 6.6], "burnt"), box([6, 12.55, 7.4], [11, 14.5, 9], "burnt"), box([5, 12.55, 9.8], [9, 13.3, 11.2], "timber")]


def shopping_cart():
    b = [e for x in (3.4, 11.6) for z in (2.3, 12.9) for e in rod((1, z), 1, x, x + 1, "rubber", 0, ("rubber", "hub"))] + [box([x, 1.8, 1.8], [x + .7, 2.6, 13.4], "steel") for x in (3.6, 11.7)] + [box([3.7, 1.9, z], [12.3, 2.5, z + .7], "steel") for z in (2, 7.4, 12.6)]
    for x in (3.2, 12.2):
        b += [box([x, y, 1], [x + .6, y + .45, 13.6], "steel") for y in (6, 8.4, 10.8, 13)] + [box([x + .05, 5.8, z], [x + .55, 13.4, z + .5], "steel") for z in (1.1, 4.2, 7.3, 10.4, 13)]
    b += [box([3.7, y, z], [12.3, y + .45, z + .5], "steel") for y in (6, 8.4, 10.8, 13) for z in (.9, 13.2)] + [box([3.7, 5.7, z], [12.3, 6.1, z + .5], "steel") for z in (3, 5, 7, 9, 11)] + [box([x, 2.5, 11.8], [x + .6, 6, 12.4], "steel") for x in (3.65, 11.8)]
    return b + [box([3, 13.9, 14.6], [13, 14.9, 15.6], "red"), box([3.3, 12.8, 13.6], [3.9, 14.4, 15], "steel"), box([12.1, 12.8, 13.6], [12.7, 14.4, 15], "steel"), box([4.4, 6.1, 3.2], [9, 9, 8], "card"), box([7, 6.1, 8.6], [11.6, 8.2, 12.6], "bag")]


def mattress():
    b = [box([.3, 0, 1.4], [15.7, 3.6, 14.6], "paper"), box([.1, 1.2, 1.2], [15.9, 1.7, 14.8], "tan"), box([.12, 2.7, 1.22], [15.88, 3.1, 14.78], "tan")]
    b += [box([x, 3.55, z], [x + .6, 3.8, z + .6], "tan") for x, z in grid((3, 7.7, 12.4), (3.6, 7.7, 11.8))]
    return b + [box([1, 3.5, 2.4], [4.8, 5, 9], "cloth"), box([7, 3.5, 3], [14.8, 4.2, 14], "burlap"), box([8, 3.55, 9.6], [12.6, 4.6, 13], "burlap")]


def jerry_cans():
    out = []
    for x, z, paint in ((1.4, 3.4, "olive"), (6.3, 4.2, "red"), (11, 3.2, "olive")):
        out += [box([x, 0, z], [x + 3.4, 7.2, z + 8.4], paint), box([x - .15, 1.8, z + 1.4], [x + 3.55, 5.6, z + 7], paint), box([x + .5, 7.1, z + .4], [x + 2.9, 8, z + 1.8], "gunmetal"), box([x + 1.2, 8, z + 2.6], [x + 2.2, 8.7, z + 7.4], paint),
                box([x + 1.25, 7.1, z + 2.6], [x + 2.15, 8.1, z + 3.4], paint), box([x + 1.25, 7.1, z + 6.6], [x + 2.15, 8.1, z + 7.4], paint)]
    return out


def cone():
    b = [box([3, 0, 3], [13, .9, 13], "black")]
    for i in range(11):
        b += rod((8, 8), 3.7 - i * .27, .9 + i, 1.9 + i + (.3 if i == 10 else 0), "white" if i in (3, 4, 7) else "cone", ends=(False, True), look="plain")
    return b


def washer():
    b = [box([1.2, .6, 1.8], [14.8, 14.4, 14.8], "white"), box([1.8, 0, 2.4], [14.2, .7, 14.2], "dark"), box([1, 14.3, 1.6], [15, 15, 15], "gray"), box([1.4, 11.6, 1.3], [14.6, 14, 1.9], "gray")]
    b += rod((8, 6.4), 4.4, 1.1, 1.9, "steel", 2, hole=3.2) + rod((8, 6.4), 3.3, 1.4, 1.85, "glass", 2, ("black", "open"))
    b += [box([2, 12.2, 1], [6, 13.4, 1.5], "white"), box([12, 12.4, 1], [13, 13.3, 1.5], "red")] + rod((10.3, 12.8), .8, .8, 1.5, "dark", 2)
    return b + [box([1.1, 1, 9], [1.4, 8, 14], "rust"), box([14.7, 1.4, 3], [14.95, 5, 8], "rust"), box([3, 3, 14.7], [13, 12, 15], "vent")]


def buckets():
    out = []
    for x, z, h, paint in ((3.7, 4.9, 5.6, "white"), (10.9, 5.3, 6.4, "steel"), (7, 10.6, 5, "blue"), (12.8, 11.2, 4.4, "white")):
        out += rod((x, z), 2.1, 0, h - .3, paint, cap=("cream" if paint != "steel" else "red", "plain")) + rod((x, z), 2.35, h - .8, h, "steel", hole=1.9)
        out.append(box([x - .7, 1, z - 2.25], [x + .7, h - 1.4, z - 2], "red" if paint == "white" else "white"))
    return out + [box([2, 0, 9.6], [3, .5, 14], "wood"), box([1.6, 0, 13.4], [3.4, .7, 15], "burlap")]


def brick_pallet():
    out = pallet()
    for row in range(4):
        for i in range(4):
            for k in range(2):
                if row == 3 and (i, k) in ((3, 0), (3, 1), (2, 0)):
                    continue
                x, z, y = .7 + i * 3.7, 1 + k * 7.1, 3.9 + row * 2.25
                a, b = ((x, z), (x + 3.4, z + 6.8)) if row % 2 == 0 else ((.8 + k * 7.3, .9 + i * 3.62), (.8 + k * 7.3 + 7, .9 + i * 3.62 + 3.35))
                out.append(box([a[0], y, a[1]], [b[0], y + 2.1, b[1]], "brick"))
    return out


def dumpster():
    paint = "green"
    b = [box([2, 2, 4], [46, 17, 28], paint), box([3, 1, 5], [45, 2.2, 27], "dark"), box([1.4, 16, 3.4], [46.6, 18, 28.6], "gunmetal"), box([3.4, 17.4, 5.2], [44.6, 18.4, 27], "black")]
    b += [box([x, 2.6, 3.3], [x + 1.6, 16.2, 28.7], "gunmetal") for x in (6, 17, 29.4, 40.4)] + [box([x, 7, 9], [x + 1.6, 11, 23], "gunmetal") for x in (1, 45.4)]
    b += [e for x in (4, 41) for z in (7.5, 24.5) for e in rod((1.5, z), 1.5, x, x + 3, "rubber", 0, ("rubber", "hub"), whole=(x + 1.5, 1, z))] + [box([20, 6, 3.2], [28, 12, 4.2], "white"), box([3, 3, 3.6], [15, 5, 4.4], "rust"), box([32, 4, 3.55], [39, 9, 4.4], "rust")]
    # one lid down, one thrown back, the bags that did not fit
    b += [box([24.4, 18, 4], [46, 19.2, 28], "bag"), box([26, 19.1, 6], [44, 19.8, 26], "bag"), box([2, 18, 27.2], [23.6, 23.8, 28.5], "bag"), box([4, 18, 8], [13, 22, 18], "bag"), box([5, 21.8, 9], [12, 23.4, 17], "bag"), box([13.6, 18, 12], [22, 21, 24], "bag"),
          box([8, 18, 19], [13, 21.4, 25.6], "card"), box([15, 18, 5.6], [22, 20, 11], "card")]
    return b


def wooden_barrel():
    b, steps = [], ((0, 2.4, 5.1), (2.4, 5, 5.7), (5, 10.6, 6.1), (10.6, 13.2, 5.7), (13.2, 15.2, 5.1))
    for lo, hi, r in steps:
        b += rod((8, 8), r, lo, hi, "wood", look="staves", cap=("old_wood", "plain"))
    b += [e for y, r in ((.9, 5.25), (3.6, 5.85), (11.2, 5.85), (13.6, 5.25)) for e in rod((8, 8), r, y, y + 1, "rust", hole=r - .5)]
    return b + rod((8, 8), 5.1, 15.2, 16, "wood", look="staves", hole=4.3) + rod((8, 8), 4.35, 15, 15.4, "old_wood", cap=("old_wood", "planks"), ends=(False, True))


def drum_pallet():
    out = pallet()
    for x, z, paint in ((4.1, 4.1, "blue"), (11.8, 4.2, "red"), (4.2, 11.8, "blue"), (11.9, 11.9, "warning")):
        out += drum(paint, 1, (x, z), 3.82, 3.5, 11.6)
    return out + [box([.6, 10.4, z], [15.4, 11, z + .15], "white") for z in (.42, 15.43)] + [box([x, 10.4, .6], [x + .15, 11, 15.4], "white") for x in (.42, 15.43)]


def power_pole(top=False, can=False):
    b = rod((8, 8), 2.7, 0, 16, "timber", look="bark", cap=("log_end", "rings"))
    if top:
        b += [box([0, 8, 6.4], [16, 10.4, 9.6], "old_wood"), box([4, 5, 5], [5.2, 9, 5.8], "steel"), box([10.8, 5, 5], [12, 9, 5.8], "steel")]
        for x in (.8, 6.9, 13):
            b += [box([x + .6, 10.3, 7.4], [x + 1.6, 12, 8.6], "gunmetal") if x != 6.9 else box([7.4, 15.9, 7.4], [8.6, 16, 8.6], "gunmetal"), box([x, 11.6, 7], [x + 2.2, 13.6, 9], "brick" if x != 6.9 else "timber")]
    if can:
        b += rod((8, 3), 2.8, 1.4, 12.6, "gray") + rod((8, 3), 3, 12.6, 13.6, "gunmetal") + rod((6.6, 3), .5, 13.6, 15.4, "brick", look="cable") + rod((9.4, 3), .5, 13.6, 15.4, "brick", look="cable") + [box([6.8, 3.4, .1], [9.2, 6, .6], "warning")] + rod((8, 3), 2.95, 2, 2.8, "rust", hole=2.6)
    return b


def wires(y):
    """Three wires from the north to the south."""
    return [box([x, y + d, 0], [x + .5, y + d + .5, 16], "black") for x, d in ((1.6, 0), (7.75, .3), (13.8, 0))]


def fallen_leaves():
    rng = random.Random(12)
    return [box([x := rng.uniform(0, 14.6), .02 + i * .012, z := rng.uniform(0, 14.6)], [x + rng.uniform(.7, 1.4), .1 + i * .013, z + rng.uniform(.7, 1.4)], rng.choice(["leaf", "leaf", "rust", "brass"])) for i in range(46)]


def tree_stump():
    b = rod((8, 8), 4.8, 0, 7.6, "bark", look="bark", cap=("log_end", "rings")) + rod((8, 8), 5.6, 0, 1.6, "bark", look="bark", ends=(False, True))
    return b + [box([1.2, 0, 6.6], [3.6, 2.4, 9], "bark"), box([12.2, 0, 7.6], [15, 1.8, 10], "bark"), box([7, 0, .8], [9.2, 2.2, 3.4], "bark"), box([9, 7.6, 6], [11, 9, 7], "log_end")]


def lamp_post():
    return rod((8, 8), 1.75, 0, 16, "gunmetal", look="plain")


def street_lamp(lit):
    """The top of a post, its arm to the north."""
    b = rod((8, 8), 1.75, 0, 9.4, "gunmetal") + [box([7, 8, 1], [9, 9.8, 9.2], "gunmetal"), box([4.4, 9, 0], [11.6, 11.2, 9], "gray"), box([5, 11.1, 1], [11, 11.9, 8], "gunmetal"), box([5.2, 8.3, .8], [10.8, 9.1, 7.6], "light" if lit else "tube_off", lit)]
    return b if lit else b + [box([5.1, 8.1, 3], [8, 8.6, 5], "black")]


def flood_light(lit):
    b = [box([6.6, 0, 7], [9.4, 4.4, 9.6], "gunmetal"), box([.6, 3.6, 7.4], [15.4, 5, 9], "gunmetal")]
    for x in (.8, 8.4):
        b += [box([x, 5, 5.4], [x + 6.8, 13, 9.6], "warning" if x < 1 else "gray"), box([x + .6, 5.6, 4.8], [x + 6.2, 12.4, 5.6], "light" if lit else "tube_off", lit), box([x + 1, 6, 9.4], [x + 5.8, 12, 10.8], "vent"), box([x - .1, 12.9, 4.4], [x + 6.9, 13.5, 9.7], "gunmetal")]
    return b


def wall_lamp(lit):
    b = [box([4.6, 3.6, 14.8], [11.4, 12.4, 16], "gunmetal"), box([5.4, 4.6, 11], [10.6, 11.4, 14.9], "light" if lit else "tube_off", lit), box([4.4, 11.6, 9.8], [11.6, 12.6, 15], "gunmetal")]
    return b + [box([x, 4, 10.4], [x + .5, 11.7, 11], "steel") for x in (5.4, 7.75, 10.1)] + [box([5, y, 10.3], [11, y + .5, 14.9], "steel") for y in (4, 7.6)]


def hanging_lamp(lit):
    return [box([7.6, 11, 7.6], [8.4, 16, 8.4], "black"), *rod((8, 8), 1.6, 10, 11.6, "gunmetal"), *[e for i in range(5) for e in rod((8, 8), 6 - i * .95, 6 + i * .8, 6.9 + i * .8, "green", look="plain", cap=("green", "plain"), ends=(False, True))],
            *rod((8, 8), 5.9, 6.05, 6.2, "white", ends=(True, False)), *rod((8, 8), 1.7, 4.4, 6.1, "light" if lit else "tube_off", glows=lit, ends=(True, False))]


def emergency_light(lit):
    return [box([4.4, 5, 14.6], [11.6, 11, 16], "gunmetal"), box([5, 5.6, 12], [11, 10.4, 14.7], "red", lit), box([4.8, 7.6, 11.6], [11.2, 8.4, 14.8], "steel"), box([7.6, 5.4, 11.65], [8.4, 10.6, 14.75], "steel")]


def floor_lamp(lit):
    return rod((8, 8), 3.6, 0, .8, "dark") + rod((8, 8), .45, .8, 11, "brass") + [e for i in range(4) for e in rod((8, 8), 4 - i * .4, 9.4 + i * 1.6, 11 + i * 1.6, "burlap", look="plain", cap=("light" if lit and i in (0, 3) else "burlap", "plain"), ends=(i == 0, True), glows=lit)]


def ibc_tote(fluid):
    """A plastic tank of a thousand liters in a cage on a pallet."""
    b = [box([.6, 0, z], [15.4, 1.4, z + 2.4], "gunmetal") for z in (.6, 6.8, 13)] + [box([.4, 1.3, .4], [15.6, 2.2, 15.6], "gunmetal")]
    b += [box([1.3, 2.1, 1.3], [14.7, 9 if fluid == "tote_fluid" else 6, 14.7], fluid), box([1.32, 5.9 if fluid != "tote_fluid" else 8.9, 1.32], [14.68, 14.2, 14.68], "tote"), *rod((8, 8), 2.6, 14.2, 15, "tote"), *rod((8, 8), 2, 15, 15.7, "red")]
    for side in (.5, 15):
        b += [box([v, 2, side], [v + .5, 14.9, side + .5], "steel") for v in (.5, 3.9, 7.75, 11.6, 15)] + [box([side, 2, v], [side + .5, 14.9, v + .5], "steel") for v in (3.9, 7.75, 11.6)]
        b += [box([.45, y, side - .05], [15.55, y + .5, side + .55], "steel") for y in (5, 8.2, 11.4, 14.4)] + [box([side - .05, y, .45], [side + .55, y + .5, 15.55], "steel") for y in (5, 8.2, 11.4, 14.4)]
    return b + [box([6.4, 2.4, .2], [9.6, 4.6, 1.4], "gunmetal"), box([7, 2.6, 0], [9, 4.4, .5], "red"), box([4.6, 9.4, .1], [11.4, 13.4, .6], "white")]


def armchair():
    return [box([1.4, 0, 1.8], [14.6, 1.6, 14.4], "dark"), box([1.2, 1.4, 1.4], [14.8, 6, 14.6], "sofa"), box([3.8, 5.8, 1.2], [12.2, 8, 11.4], "sofa"), box([1, 5.8, 1.6], [4, 10.6, 14.4], "sofa"), box([12, 5.8, 1.6], [15, 10.6, 14.4], "sofa"), box([2.4, 5.9, 11], [13.6, 16, 15], "sofa"), box([4.4, 8, 9.8], [11.6, 14.6, 11.4], "sofa"), box([8.6, 7.9, 3], [11.4, 8.3, 6], "burlap")]


def dining_table():
    return [box([x, 0, z], [x + 1.6, 11.6, z + 1.6], "timber") for x, z in grid((1, 13.4), (1, 13.4))] + [box([1.4, 9.8, 1.4], [14.6, 11.6, 14.6], "timber"), box([.1, 11.5, .1], [15.9, 12.8, 15.9], "wood"), box([3, 12.8, 4], [7, 13.1, 8], "white"), box([10, 12.8, 9], [11.8, 15, 10.8], "green"), box([9, 12.75, 3], [13, 12.95, 6], "paper")]


def wooden_chair():
    return [box([x, 0, z], [x + 1.2, 8 if z < 5 else 16, z + 1.2], "timber") for x, z in grid((3.2, 11.6), (3.2, 11.6))] + [box([3, 7.4, 3], [13, 8.6, 12.9], "wood")] + [box([4.2, y, 11.9], [11.8, y + 1.8, 12.6], "wood") for y in (10, 13.4)] + [box([4.3, 3, 3.5], [11.7, 3.7, 4.1], "timber")]


def coffee_table():
    return [box([x, 0, z], [x + 1.2, 6.4, z + 1.2], "timber") for x, z in grid((1, 13.8), (3, 11.8))] + [box([.2, 6.3, 2.2], [15.8, 7.4, 13.8], "wood"), box([1.4, 2.2, 3.4], [14.6, 2.9, 12.6], "old_wood"), box([3, 7.4, 4.6], [7, 7.8, 9], "paper"), box([3.6, 7.75, 5], [7.4, 8.1, 9.6], "red"), box([10.4, 7.4, 7], [12.4, 9.8, 9], "white"), box([5, 2.9, 5], [10, 4.4, 10], "card")]


def kitchen_counter(sink=False):
    b = [box([.2, 0, 4], [15.8, 1.6, 15.8], "dark"), box([.1, 1.5, 3], [15.9, 13.4, 15.9], "cream"), box([0, 13.3, 2], [16, 14.9, 16], "stone")]
    b += [box([x, 2.2, 2.5], [x + 7, 9.4, 3.2], "white") for x in (.7, 8.3)] + [box([x, 10, 2.5], [x + 7, 12.8, 3.2], "white") for x in (.7, 8.3)] + [box([x, y, 2], [x + 2.4, y + .5, 2.7], "gunmetal") for x in (3, 10.6) for y in (8.4, 11.2)]
    if sink:
        return b + [box([2.4, 14.6, 4], [13.6, 15.2, 13], "steel"), box([3.2, 14.8, 4.8], [12.8, 15.4, 12.2], "gunmetal"), box([7.4, 14.8, 13.4], [8.6, 16, 14.6], "steel"), box([7.5, 15.4, 9], [8.5, 15.98, 14], "steel")]
    return b + [box([2, 14.9, 6], [6, 15.5, 11], "wood"), box([10, 14.9, 9], [13, 16, 12], "tan")]


def stove():
    return [box([1.2, .8, 3], [14.8, 13.6, 15.8], "white"), box([1.6, 0, 3.6], [14.4, .9, 15], "dark"), box([1, 13.5, 2.6], [15, 14.6, 16], "gunmetal"), box([2.2, 2, 2.4], [13.8, 10, 3.2], "dark"), box([3.4, 3.4, 2.1], [12.6, 8, 2.6], "glass"), box([2.8, 9, 1.4], [13.2, 9.7, 2.2], "steel"),
            *[box([x, 11, 2.2], [x + 1.4, 12.4, 3.1], "black") for x in (2.4, 5, 9.6, 12.2)], *[e for x, z in grid((4.6, 11.4), (6.2, 12.2)) for e in rod((x, z), 2.2, 14.6, 15, "black", ends=(False, True))], *rod((11.4, 6.2), 1.7, 15, 15.9, "steel", cap=("steel", "open"))]


def television():
    return [box([.4, 0, 3], [15.6, 5.6, 15], "wood"), box([1.2, 1, 2.6], [7.6, 4.8, 3.2], "timber"), box([8.4, 1, 2.6], [14.8, 4.8, 3.2], "timber"), box([2, 5.6, 4], [14, 14.6, 13], "dark"), box([3, 5.8, 12.8], [13, 13, 14.8], "vent"), box([2.6, 6.6, 3.4], [11, 13.8, 4.2], "gunmetal"), box([3.2, 7.2, 3.1], [10.4, 13.2, 3.6], "black"), box([4, 9, 2.95], [6.4, 9.3, 3.3], "steel"),
            *[box([11.8, y, 3.4], [13.2, y + 1.2, 4.2], "steel") for y in (12, 10)], box([11.7, 6.8, 3.6], [13.4, 9, 4.2], "vent")]


def toilet():
    return [box([5.6, 0, 5], [10.4, 3.4, 13], "white"), box([4.4, 3.2, 3], [11.6, 6.6, 12.4], "white"), box([4, 6.5, 2.4], [12, 7.4, 12.4], "cream"), box([5.4, 7.3, 4], [10.6, 7.5, 9.6], "dark"), box([3.4, 7, 12], [12.6, 14, 15.8], "white"), box([3.1, 13.9, 11.7], [12.9, 15, 15.9], "cream"), box([4, 7.4, 11], [12, 13.6, 12], "cream"), box([10.6, 12, 11.4], [11.8, 12.6, 12.1], "steel")]


def washbasin():
    return [box([6.4, 0, 10], [9.6, 9, 14.6], "white"), box([2.6, 8.8, 6], [13.4, 12, 15.9], "white"), box([2.2, 11.9, 5.4], [13.8, 13, 16], "white"), box([3.8, 12.9, 6.6], [12.2, 13.1, 13], "gray"), box([7.4, 12.95, 13.6], [8.6, 14.6, 14.8], "steel"), box([7.5, 13.8, 10.6], [8.5, 14.5, 14], "steel"), box([5, 12.95, 13.8], [6, 13.8, 14.8], "steel"), box([10, 12.95, 13.8], [11, 13.8, 14.8], "steel"), box([5, 9.2, 5.8], [5.6, 12, 6.3], "rust")]


def filing_cabinet():
    return [box([2.4, 0, 2.8], [13.6, 15.6, 15.8], "gray"), box([2.2, 15.4, 2.5], [13.8, 16, 15.9], "gunmetal")] + [box([3, y, 2.2 if y != 8 else .8], [13, y + 4.4, 3], "gray") for y in (.6, 5.6, 10.6)] + [box([6.4, y + 2.6, 1.7], [9.6, y + 3.2, 2.4], "steel") for y in (.6, 5.6, 10.6)] + [box([6.6, y + .8, 1.95], [9.4, y + 1.9, 2.35], "paper") for y in (.6, 5.6, 10.6)]


def dresser():
    return [box([.4, .8, 4.6], [15.6, 12.8, 15.8], "timber"), box([.1, 12.7, 4.2], [15.9, 13.8, 16], "wood"), *[box([x, 0, z], [x + 1.4, 1, z + 1.4], "timber") for x, z in grid((.8, 13.8), (5, 14))], *[box([x, y, 4], [x + 6.8, y + 3, 4.8], "wood") for x, y in grid((.9, 8.3), (1.6, 5.2, 8.8))], *[box([x, y, 3.5], [x + 1, y + .6, 4.2], "brass") for x, y in grid((3.8, 11.2), (2.8, 6.4, 10))], box([3, 13.8, 8], [6, 15.8, 9], "gunmetal")]


def sofa():
    b = [box([1.6, 0, 2], [30.4, 1.6, 14.2], "dark"), box([1.3, 1.4, 1.5], [30.7, 5.6, 14.5], "sofa"), box([1, 5.4, 1.6], [4, 10.4, 14.4], "sofa"), box([28, 5.4, 1.6], [31, 10.4, 14.4], "sofa"), box([2, 5.5, 11.4], [30, 15.8, 15], "sofa")]
    return b + [box([4.1, 5.5, 1.2], [15.9, 7.9, 11.6], "sofa"), box([16.1, 5.5, 1.3], [27.9, 7.7, 11.6], "sofa"), box([4.4, 7.8, 10], [15.8, 14.8, 11.6], "sofa"), box([16.2, 7.8, 10.2], [27.6, 14.6, 11.6], "sofa"), box([6, 7.8, 3], [10, 8.2, 7], "tan"), box([20, 7.6, 2], [27, 9.6, 6], "burlap")]


def single_bed():
    b = [box([x, 0, z], [x + 1.2, 11 if z > 20 else 8, z + 1.2], "gunmetal") for x, z in grid((.4, 14.4), (.4, 30.4))] + [box([.5, 3.4, 1], [15.5, 4.4, 31], "gunmetal"), box([.8, 9.4, 30.5], [15.2, 10.4, 31.3], "gunmetal"), box([.8, 6.8, .5], [15.2, 7.6, 1.3], "gunmetal")]
    return b + [box([.8, 4.3, 1.6], [15.2, 7.4, 30.3], "paper"), box([.6, 5, 2], [15.4, 8, 19], "blanket"), box([.55, 7.2, 17], [15.45, 8.4, 20], "white"), box([2.6, 7.3, 23.6], [13.4, 9.2, 29.6], "white"), box([5, 7.9, 6], [11, 8.8, 11], "cloth")]


def bathtub():
    b = [box([1.6, 1, 1.6], [14.4, 3, 30.4], "white"), box([1.2, 2.8, 1.2], [3.2, 9, 30.8], "white"), box([12.8, 2.8, 1.2], [14.8, 9, 30.8], "white"), box([3.1, 2.8, 1.2], [12.9, 9, 3.2], "white"), box([3.1, 2.8, 28.8], [12.9, 9, 30.8], "white")]
    b += [box([1, 8.8, 1], [3.6, 9.8, 31], "cream"), box([12.4, 8.8, 1], [15, 9.8, 31], "cream"), box([3.5, 8.8, 1], [12.5, 9.8, 3.6], "cream"), box([3.5, 8.8, 28.4], [12.5, 9.8, 31], "cream"), box([3.1, 2.9, 3.1], [12.9, 3.6, 28.9], "rust")]
    return b + [box([x, 0, z], [x + 1.6, 1.2, z + 1.6], "gunmetal") for x, z in grid((2.4, 12), (3, 27))] + [box([7.4, 9.7, 29], [8.6, 12, 30.2], "steel"), box([7.5, 11.2, 26], [8.5, 11.9, 29.6], "steel")]


def fridge():
    return [box([1.4, .8, 4], [14.6, 29.4, 15.8], "white"), box([2, 0, 4.6], [14, .9, 15], "dark"), box([1.2, 1, 2.8], [14.8, 18.6, 4.2], "white"), box([1.2, 19, 2.8], [14.8, 29.6, 4.2], "cream"), box([12.6, 9, 2], [13.6, 17.6, 2.9], "steel"), box([12.6, 20, 2], [13.6, 25, 2.9], "steel"), box([1.1, 1, 3], [6, 5, 3.9], "rust"), box([3, 21, 2.5], [6.4, 25, 2.9], "paper"), box([7.4, 22.4, 2.55], [9.6, 24, 2.9], "red")]


def lockers():
    b = [box([.2, 0, 5.6], [15.8, 30.6, 15.8], "green"), box([0, 30.4, 5.2], [16, 31, 16], "gunmetal")]
    for x in (.6, 8.2):
        b += [box([x, 1.2, 5.1], [x + 7.2, 29.8, 5.8], "green")] + [box([x + 1.6, y, 4.85], [x + 5.6, y + .5, 5.3], "black") for y in (24, 25.4, 26.8, 4, 5.4)] + [box([x + 5.4, 14, 4.6], [x + 6.4, 16.6, 5.3], "steel"), box([x + 2, 20.6, 4.9], [x + 5, 22.2, 5.3], "white")]
    return b


def bookcase():
    b = [box([0, 0, 7.2], [1, 31, 16], "timber"), box([15, 0, 7.2], [16, 31, 16], "timber"), box([.9, 0, 15], [15.1, 30.9, 15.9], "old_wood")] + [box([.9, y, 7.4], [15.1, y + .9, 15.1], "timber") for y in (.6, 8, 15.4, 22.8, 30)]
    rng = random.Random(9)
    for y in (1.5, 8.9, 16.3, 23.7):
        x = 1.2
        while x < 13.6:
            t = rng.uniform(.8, 1.7)
            if rng.random() < .78:
                b.append(box([x, y, 8.6 + rng.random()], [x + t, y + rng.uniform(4, 5.9), 14], rng.choice(["red", "blue", "green", "tan", "cloth", "burlap"])))
            x += t + .06
    return b


def wardrobe():
    b = [box([1.4, 1, 5], [30.6, 29.6, 15.8], "timber"), box([1, 29.4, 4.2], [31, 31, 16], "wood"), box([1.8, 0, 5.4], [30.2, 1.1, 15.4], "old_wood"), box([2, 2, 4.4], [15.7, 28.6, 5.2], "wood"), box([16.3, 2, 4.4], [30, 28.6, 5.2], "wood")]
    return b + [box([x, y, 4.1], [x + 10, y + h, 4.6], "timber") for x in (3.8, 18.2) for y, h in ((4, 9), (16, 10.4))] + [box([x, 13.8, 3.6], [x + .8, 16.4, 4.5], "brass") for x in (14, 17.2)]


def tanker():
    """A road tanker: the army truck's cab in white with a tank of fuel behind it."""
    b = []
    for e in army_truck():
        if e["from"][2] < 41.5 and e["to"][2] < 43 and e["from"][1] < 41:
            b.append(box(e["from"], e["to"], {"olive": "cream", "olive_flat": "cream"}.get(e["material"], e["material"])))
    b += [box([10, 9, 40], [38, 13, 141], "dark"), box([8, 13, 47], [40, 17, 140], "gunmetal")]
    # the tank, drawn block by block along its length, with hoops, a stripe and rust on some of it
    middle, r = (24, 29.2), 18.4
    for j in range(2, 9):
        lo, hi = max(47, j * 16), min(141, j * 16 + 16)
        there = (24, 20, (lo + hi) / 2)
        b += rod(middle, r, lo, hi, "rust" if j == 7 else "white", 2, ("white", "plain"), look="plain", ends=(j == 2, j == 8), whole=there)
        b += rod(middle, r + .35, lo + 6, lo + 8, "steel", 2, hole=r - .5, whole=there)
    b += [box([5.2, 27.6, z], [5.8, 30.8, z + 20], "red") for z in (56, 82)] + [box([42.2, 27.6, z], [42.8, 30.8, z + 20], "red") for z in (56, 82)]
    for z in (68, 106):
        b += rod((24, z), 5, 45.6, 47.9, "gunmetal", 1, ("gunmetal", "hub"), whole=(24, 40, z))
    b += [box([16.6, 45.4, 50], [17.6, 46.4, 138], "steel"), box([30.4, 45.4, 50], [31.4, 46.4, 138], "steel")]
    b += [box([18, 20, 140.4], [30, 26, 142], "gunmetal"), box([20, 30, 140.5], [28, 38, 141.8], "warning"), box([4, 8, 139], [44, 11.4, 142], "gunmetal"), box([6, 16, 141], [9, 41, 142], "steel"), box([12, 16, 141], [15, 41, 142], "steel")] + [box([8.9, y, 141.2], [12.1, y + 1, 141.8], "steel") for y in (18, 23, 28, 33, 38)]
    return b + wheel(3, 88) + wheel(40, 88, True) + wheel(3, 104) + wheel(40, 104) + wheel(3, 122, True) + wheel(40, 122) + [box([8, 5, z], [40, 7.6, z + 3], "gunmetal") for z in (92, 108, 126)]


PROPS = {
    "red_drum": drum("red"), "yellow_drum": drum("warning"), "green_drum": drum("olive"), "wooden_barrel": wooden_barrel(), "drum_pallet": drum_pallet(), "power_pole": power_pole(), "power_pole_top": power_pole(True),
    "power_pole_transformer": power_pole(False, True), "power_line": wires(11.6), "low_power_line": wires(3.6), "fallen_leaves": fallen_leaves(), "tree_stump": tree_stump(),
    "lamp_post": lamp_post(), **{b + n: f(not b) for n, f in (("street_lamp", street_lamp), ("flood_light", flood_light), ("wall_lamp", wall_lamp), ("hanging_lamp", hanging_lamp), ("emergency_light", emergency_light), ("floor_lamp", floor_lamp)) for b in ("", "broken_")},
    "ibc_tote": ibc_tote("tote_fluid"), "dirty_ibc_tote": ibc_tote("tote_dirt"), "armchair": armchair(), "dining_table": dining_table(), "wooden_chair": wooden_chair(), "coffee_table": coffee_table(), "kitchen_counter": kitchen_counter(),
    "kitchen_sink": kitchen_counter(True), "stove": stove(), "television": television(), "toilet": toilet(), "washbasin": washbasin(), "filing_cabinet": filing_cabinet(), "dresser": dresser(),
    "trash_bin": trash_bin(), "wheelie_bin": wheelie_bin(), "trash_bags": trash_bags(), "litter": litter(), "cardboard_boxes": cardboard(), "firewood_pile": firewood(), "plank_stack": planks(), "old_tire": lying_tire(8, 0, 8),
    "tire_pile": tire_pile(), "burn_barrel": burn_barrel(), "shopping_cart": shopping_cart(), "mattress": mattress(), "jerry_cans": jerry_cans(), "traffic_cone": cone(), "washing_machine": washer(), "paint_buckets": buckets(),
    "brick_pallet": brick_pallet(),
    "pallet": pallet(), "pallet_stack": pallet_stack(), "blue_drum": drum("blue"), "rusted_drum": drum("rust"), "fallen_drum": fallen_drum(), "metal_shelf": shelf(), "workbench": workbench(),
    "lathe": lathe(), "press": press(), "control_panel": control_panel(), "electrical_cabinet": electrical_cabinet(), "conveyor": conveyor(), "office_desk": desk(), "office_chair": chair(),
    "work_light": work_light(), "tube_light": tube_light(True), "broken_tube_light": tube_light(False), "exit_sign": sign("exit"), "warning_sign": warning_sign(), "concrete_barrier": concrete_barrier(),
    "cinder_blocks": cinder_blocks(), "tire_stack": tires(), "cable_reel": cable_reel(), "gas_cylinders": gas_cylinders(), "concrete_rubble": rubble("concrete", ["concrete", "concrete", "rust"], 26, 7),
    "brick_rubble": rubble("brick", ["brick", "brick", "concrete"], 30, 6), "metal_scrap": scrap(), "radiator": radiator(), "wooden_crate": wooden_crate(), "buffer_stop": buffer_stop(),
    "valve": valve(), "bunk_bed": bunk(), "steel_ladder": ladder(),
    "sandbags": sandbags(), "turnstile": turnstile(), "bollard": bollard(), "park_bench": bench(), "headstone": headstone(), "mine_cart": mine_cart(),
}
WRECKS = {"burnt_car": car("burnt", "rust", True), "abandoned_car": car("blue", "steel", False), "pickup_wreck": pickup(), "van_wreck": delivery(), "truck_wreck": army_truck(), "forklift_wreck": forklift(), "dumpster": dumpster(), "tanker_wreck": tanker(), "sofa": sofa(), "single_bed": single_bed(), "bathtub": bathtub(), "fridge": fridge(), "lockers": lockers(), "bookcase": bookcase(), "wardrobe": wardrobe()}
AXIS = {"steel_beam": beam(), "dead_log": log(), "timber_beam": timber()}


def square(low, high, body):
    return high - low > 8 or body == "bark"


def pipe_parts(low, high, body, collar):
    """The middle, and an arm to the north. Pipes are round. The air duct is square, and so are branches: a map has thousands of them."""
    if square(low, high, body):
        middle = [box([low - 0.05, low - 0.05, low - 0.05], [high + 0.05, high + 0.05, high + 0.05], body)]
        return middle, [box([low, low, 0], [high, high, low], body)] + ([] if not collar else [box([low - .7, low - .7, 0], [high + .7, high + .7, 1.3], collar)])
    r = (high - low) / 2
    # where pipes meet: a round joint seen from every side
    middle = [e for axis in range(3) for e in rod((8, 8), r + .02 * axis, 8 - r * .82, 8 + r * .82, body, axis, look="plain")]
    arm = rod((8, 8), r, 0, 8, body, 2, look="plain", ends=(True, False))
    if collar:
        arm += rod((8, 8), r + .7, 0, 1.3, collar, 2, look="plain")
    return middle, arm


CONNECTED = {"rusted_pipe": (5, 11, "rust", "gunmetal"), "painted_pipe": (5, 11, "green", "gunmetal"), "thin_pipe": (6.6, 9.4, "steel", "brass"), "air_duct": (2, 14, "steel", "gray"), "dead_branch": (6, 10, "bark", None)}


def railing():
    return [box([0, 14.6, 0.4], [16, 15.8, 1.6], "warning"), box([0, 8, 0.6], [16, 8.8, 1.4], "warning"), box([0, 0, 0.5], [16, 2, 0.9], "warning"),
            box([0.2, 0, 0.45], [1.3, 14.7, 1.55], "warning"), box([14.7, 0, 0.45], [15.8, 14.7, 1.55], "warning")]


def flat(elements, texture, extra=None):
    """A model that uses whole 64 x 64 textures instead of an atlas."""
    return {"textures": {"all": texture, "particle": texture, **(extra or {})}, "elements": elements}


def uv(face, f, t):
    if face in ("up", "down"):
        return [f[0], f[2], t[0], t[2]]
    a = 0 if face in ("north", "south") else 2
    return [f[a], 16 - t[1], t[a], 16 - f[1]]


def slabby(f, t, skip=(), textures=None):
    faces = {}
    for face, axis, side in (("north", 2, 0), ("south", 2, 1), ("west", 0, 0), ("east", 0, 1), ("down", 1, 0), ("up", 1, 1)):
        if face in skip:
            continue
        faces[face] = {"uv": uv(face, f, t), "texture": (textures or {}).get(face, "#all")}
        if (f, t)[side][axis] == side * 16:
            faces[face]["cullface"] = face
    return {"from": f, "to": t, "faces": faces}


out = {}  # model name -> json
states = {}
items = {}
textures = {}
report = []


def settle(elements):
    """Where two faces lie in one plane, the later box gives way by a hair, so that they do not flicker."""
    for _ in range(60):
        moved = False
        for a, b in itertools.combinations(elements, 2):
            for axis, (side, way) in itertools.product(range(3), (("from", 1), ("to", -1))):
                if flush(a, b, axis, side) and abs(a[side][axis] - b[side][axis]) < 1e-6 and all(min(a["to"][o], b["to"][o]) - max(a["from"][o], b["from"][o]) > 1e-6 for o in range(3) if o != axis):
                    b[side][axis] = round(b[side][axis] + way * 0.02, 4)
                    moved = True
        if not moved:
            return


def boxes(name, parts):
    """Several models that share one painted atlas."""
    for elements in parts.values():
        settle(elements)
    every = [e for part in parts.values() for e in part]
    atlas, baked = bake(every)
    textures[name] = atlas
    at = 0
    for part, elements in parts.items():
        hits = [h for a, b in itertools.combinations(elements, 2) if (h := clash(a, b))]
        outside = [e for e in elements if min(e["from"]) < -0.01 or max(e["to"]) > 16.01]
        if hits or outside:
            report.append(f"{part}: {len(hits)} same plane, {len(outside)} outside: {hits[:3]}")
        out[part] = {"parent": "minecraft:block/block", "textures": {"atlas": m(name), "particle": m(name)}, "elements": baked[at:at + len(elements)]}
        at += len(elements)


def build():
    for name, (variants, maker) in surfaces.CUBES.items():
        models = []
        for v in range(variants):
            key = name if v == 0 else f"{name}_{v}"
            image = maker(f"{name}{v}").image()
            textures[key] = image if name in ("pine_needles", "bush", "hedge", "autumn_leaves", "green_leaves") else image.convert("RGB")
            out[key] = {"parent": "minecraft:block/cube_all", "textures": {"all": m(key)}}
            models.append({"model": m(key), "weight": 3 if v == 0 else 1} if variants > 1 else {"model": m(key)})
        states[name] = {"variants": {"": models}}
        items[name] = m(name)
    # slabs and stairs of some of them
    for base in SLABS:
        tex = {k: m(base) for k in ("bottom", "top", "side")}
        out[f"{base}_slab"] = {"parent": "minecraft:block/slab", "textures": tex}
        out[f"{base}_slab_top"] = {"parent": "minecraft:block/slab_top", "textures": tex}
        states[f"{base}_slab"] = {"variants": {"type=bottom": {"model": m(f"{base}_slab")}, "type=top": {"model": m(f"{base}_slab_top")}, "type=double": {"model": m(base)}}}
        items[f"{base}_slab"] = m(f"{base}_slab")
    for base in STAIRS:
        tex = {k: m(base) for k in ("bottom", "top", "side")}
        for suffix, parent in (("", "stairs"), ("_inner", "inner_stairs"), ("_outer", "outer_stairs")):
            out[f"{base}_stairs{suffix}"] = {"parent": f"minecraft:block/{parent}", "textures": tex}
        states[f"{base}_stairs"] = {"variants": stairs(f"{base}_stairs", True)}
        items[f"{base}_stairs"] = m(f"{base}_stairs")
    for name, elements in PROPS.items():
        boxes(name, {name: elements})
        states[name] = {"variants": {f"facing={f}": {"model": m(name), **({"y": y} if y else {})} for f, y in YAW.items()}}
        items[name] = m(name)
    for name, elements in AXIS.items():
        boxes(name, {name: elements})
        states[name] = {"variants": {"axis=y": {"model": m(name)}, "axis=z": {"model": m(name), "x": 90}, "axis=x": {"model": m(name), "x": 90, "y": 90}}}
        items[name] = m(name)
    boxes("railway_track", {"railway_track": track()})
    states["railway_track"] = {"variants": {"axis=z": {"model": m("railway_track")}, "axis=x": {"model": m("railway_track"), "y": 90}}}
    items["railway_track"] = m("railway_track")
    for name, (low, high, body, collar) in CONNECTED.items():
        middle, arm = pipe_parts(low, high, body, collar)
        whole = middle + arm + ([box([low, low, high], [high, high, 16], body)] if square(low, high, body) else rod((8, 8), (high - low) / 2, 8, 16, body, 2, look="plain", ends=(False, True)))
        boxes(name, {name: middle, f"{name}_arm": arm, f"{name}_item": whole})
        turns = {"north": {}, "east": {"y": 90}, "south": {"y": 180}, "west": {"y": 270}, "up": {"x": 270}, "down": {"x": 90}}
        states[name] = {"multipart": [{"apply": {"model": m(name)}}] + [{"apply": {"model": m(f"{name}_arm"), **t}, "when": {d: "true"}} for d, t in turns.items()]}
        items[name] = m(f"{name}_item")
    boxes("railing", {"railing": railing()})
    states["railing"] = {"multipart": [{"apply": {"model": m("railing"), **({"y": y} if y else {})}, "when": {d: "true"}} for d, y in YAW.items()]}
    items["railing"] = m("railing")
    catwalks()
    planes()
    rings()
    doors()
    plants()
    wrecks()


def rings():
    """Walls of round tanks and towers. A block of one knows its place in the northern quarter; facing turns the quarter."""
    for name, (n, thick, side, end) in rounds.RINGS.items():
        tex = {"side": m(side), "end": m(end), "particle": m(side)}
        there = {part: (i, j) for i, j in rounds.ring_cells(n, thick) for part, facing in [rounds.turned(i, j)] if facing == "north"}
        variants = {}
        for part in range(90):
            key = f"{name}_{part}" if part in there else f"{name}_none"
            out[key] = {"ambientocclusion": False, "textures": tex, "elements": rounds.ring_model(n, thick, *there[part])} if part in there else {"textures": {"particle": m(side)}, "elements": []}
            for f, y in YAW.items():
                variants[f"facing={f},part={part}"] = {"model": m(key), **({"y": y} if y else {})}
        states[name] = {"variants": variants}
        out[f"{name}_item"] = {"parent": "minecraft:block/block", "textures": tex, "elements": rounds.ring_item(n, thick)}
        items[name] = m(f"{name}_item")


def stairs(name, lock):
    variants = {}
    angle = {"east": 0, "south": 90, "west": 180, "north": 270}
    for facing, base in angle.items():
        for half in ("bottom", "top"):
            for shape in ("straight", "inner_left", "inner_right", "outer_left", "outer_right"):
                y = base
                if half == "bottom" and shape.endswith("left"):
                    y -= 90
                if half == "top" and shape.endswith("right"):
                    y += 90
                kind = "" if shape == "straight" else "_" + shape.split("_")[0]
                v = {"model": m(name + kind)}
                if half == "top":
                    v["x"] = 180
                if y % 360:
                    v["y"] = y % 360
                if lock and ("x" in v or "y" in v):
                    v["uvlock"] = True
                variants[f"facing={facing},half={half},shape={shape}"] = v
    return variants


def catwalks():
    textures["grating"] = surfaces.lattice("grating")
    frame = {"edge": m("steel_plate")}
    bars = [slabby([0, 14, z], [16, 16, z + 0.8], textures=dict.fromkeys(("north", "south", "east", "west", "up", "down"), "#edge")) for z in (0, 15.2)]
    bars += [slabby([x, 14.05, 0.8], [x + 0.8, 15.95, 15.2], textures=dict.fromkeys(("north", "south", "east", "west", "up", "down"), "#edge")) for x in (0, 15.2)]
    out["catwalk"] = {"parent": "minecraft:block/block", **flat([slabby([0, 15.5, 0], [16, 15.6, 16], ("north", "south", "east", "west"))] + bars, m("grating"), frame)}
    states["catwalk"] = {"variants": {"": {"model": m("catwalk")}}}
    items["catwalk"] = m("catwalk")
    # goes up to the north, open between the steps
    steps = []
    for i in range(4):
        steps.append(slabby([1, 3 + 4 * i, 12 - 4 * i], [15, 4 + 4 * i, 16 - 4 * i]))
        for x in (0, 15):
            steps.append(slabby([x, max(0, 4 * i - 2.5), 12 - 4 * i], [x + 1, 4.4 + 4 * i if i < 3 else 16, 16 - 4 * i], textures=dict.fromkeys(("north", "south", "east", "west", "up", "down"), "#edge")))
    out["catwalk_stairs"] = {"parent": "minecraft:block/block", **flat(steps, m("diamond_plate"), frame)}
    states["catwalk_stairs"] = {"variants": {f"facing={f}": {"model": m("catwalk_stairs"), **({"y": y} if y else {})} for f, y in YAW.items()}}
    items["catwalk_stairs"] = m("catwalk_stairs")


PLANES = {"industrial_window": ("window", 1.0), "broken_industrial_window": ("broken_window", 1.0), "chain_link_fence": ("chain_link", 0.0), "barbed_wire": ("barbed_wire", 0.0), "razor_wire": ("razor", 0.0), "torn_chain_link_fence": ("torn_chain", 0.0), "concrete_fence": ("concrete_panel", 3.0),
          "sheet_metal_fence": ("sheet", 1.0), "board_fence": ("boards", 1.6)}


def planes():
    """Fences and windows: an arm to each side that has a neighbor. The arm to the north shows the north half of the texture."""
    for name, (kind, thick) in PLANES.items():
        textures[name] = surfaces.lattice(kind)
        a, b = 8 - thick / 2, 8 + thick / 2
        side = {"west": {"uv": [0, 0, 8, 16], "texture": "#all"}, "east": {"uv": [8, 0, 0, 16], "texture": "#all"}}
        arm = [{"from": [a, 0, 0], "to": [b, 16, 8], "faces": side}]
        far = [{"from": [a, 0, 8], "to": [b, 16, 16], "faces": {"west": {"uv": [8, 0, 16, 16], "texture": "#all"}, "east": {"uv": [16, 0, 8, 16], "texture": "#all"}}}]
        extra = {"edge": m("steel_plate")}
        if thick:
            for e in arm + far:
                for face in ("up", "down"):
                    e["faces"][face] = {"uv": [0, 0, 1, 8], "texture": "#edge" if thick <= 1 else "#all", "cullface": face}
                if thick > 1:
                    # what one sees where the fence ends
                    for face in ("north", "south"):
                        e["faces"][face] = {"uv": [0, 0, thick, 16], "texture": "#all"}
        post = [slabby([7.4, 0, 7.4], [8.6, 16, 8.6], textures=dict.fromkeys(("north", "south", "east", "west", "up", "down"), "#edge"))]
        for part, elements in ((f"{name}_near", arm), (f"{name}_far", far), (f"{name}_post", post)):
            out[part] = {"ambientocclusion": False, **flat(elements, m(name), extra)}
        states[name] = {"multipart": [{"apply": {"model": m(f"{name}_near")}, "when": {"north": "true"}}, {"apply": {"model": m(f"{name}_far")}, "when": {"south": "true"}},
                                      {"apply": {"model": m(f"{name}_near"), "y": 270}, "when": {"west": "true"}}, {"apply": {"model": m(f"{name}_far"), "y": 270}, "when": {"east": "true"}}]}
        corner = [{"OR": [{"north": "false", "south": "false", "east": "false", "west": "false"}, *({a: "true", b: "true"} for a in ("north", "south") for b in ("east", "west"))]}]
        states[name]["multipart"].append({"apply": {"model": m(f"{name}_post")}, "when": corner[0]})
        out[f"{name}_item"] = {"parent": "minecraft:item/generated", "textures": {"layer0": m(name)}}
        items[name] = m(f"{name}_item")
    # the same mesh on a round post
    boxes("chain_link_post", {"chain_link_post": rod((8, 8), 1.4, 0, 16, "steel", look="plain") + rod((8, 8), 1.75, 1.4, 2.2, "gunmetal") + rod((8, 8), 1.75, 13.4, 14.2, "gunmetal")})
    states["chain_link_post"] = {"multipart": [{"apply": {"model": m("chain_link_post")}}, *(p for p in states["chain_link_fence"]["multipart"] if "OR" not in p["when"])]}
    items["chain_link_post"] = m("chain_link_post")


def door_boxes(paint, window):
    """A leaf at the west side of the block, facing east as vanilla's do; hinge at the north."""
    low = [box([0, 0, 0], [3, 16, 16], paint), box([-0.0 + 0.0, 0, 0], [3, 16, 16], paint)][:1]
    top = [box([0, 0, 0], [3, 16, 16], paint)] if not window else [box([0, 0, 0], [3, 6, 16], paint), box([0, 13, 0], [3, 16, 16], paint), box([0, 5.9, 0], [3, 13.1, 4], paint), box([0, 5.9, 12], [3, 13.1, 16], paint), box([1, 5.9, 3.9], [2, 13.1, 12.1], "dark")]
    return low, top


def doors():
    for name, paint in (("steel_door", "gray"), ("office_door", "old_wood")):
        low, top = door_boxes(paint, name == "office_door")
        low = [box([0.3, 0, 0], [2.7, 16, 16], paint), *[box([0, y, z], [3, y + h, z + w], "gunmetal" if name == "steel_door" else paint) for y, h, z, w in ((0, 1.6, 0, 16), (1.6, 14.4, 0, 1.4), (1.6, 14.4, 14.6, 1.4))],
               box([0.1, 4, 4], [2.9, 9, 12], "vent" if name == "steel_door" else "wood"), box([-0.0, 13, 12], [3, 14, 14], "steel")]
        top = [*[box([0, y, z], [3, y + h, z + w], "gunmetal" if name == "steel_door" else paint) for y, h, z, w in ((14.4, 1.6, 0, 16), (0, 14.4, 0, 1.4), (0, 14.4, 14.6, 1.4))],
               box([0.3, 0, 1.3], [2.7, 4, 14.7], paint), box([0.3, 11, 1.3], [2.7, 14.5, 14.7], paint), box([0.3, 3.9, 1.3], [2.7, 11.1, 4], paint), box([0.3, 3.9, 12], [2.7, 11.1, 14.7], paint), box([1.2, 3.9, 3.9], [1.8, 11.1, 12.1], "dark")]
        low[-1] = box([0.02, 12.6, 12.6], [2.98, 13.6, 14.4], "steel")
        mirror = lambda es: [box([e["from"][0], e["from"][1], 16 - e["to"][2]], [e["to"][0], e["to"][1], 16 - e["from"][2]], e["material"]) for e in es]
        boxes(name, {f"{name}_bottom_left": low, f"{name}_top_left": top, f"{name}_bottom_right": mirror(low), f"{name}_top_right": mirror(top)})
        variants = {}
        base = {"east": 0, "south": 90, "west": 180, "north": 270}
        for facing, y in base.items():
            for half, part in (("lower", "bottom"), ("upper", "top")):
                for hinge in ("left", "right"):
                    for is_open in (False, True):
                        # an open leaf is the other one, turned
                        turn = y + (0 if not is_open else 90 if hinge == "left" else 270)
                        leaf = hinge if not is_open else ("right" if hinge == "left" else "left")
                        v = {"model": m(f"{name}_{part}_{leaf}")}
                        if turn % 360:
                            v["y"] = turn % 360
                        variants[f"facing={facing},half={half},hinge={hinge},open={str(is_open).lower()}"] = v
        states[name] = {"variants": variants}
        whole = [box([e["from"][0] * 0.5 + 7, e["from"][1] / 2 + dy, e["from"][2] / 2 + 4], [e["to"][0] * 0.5 + 7, e["to"][1] / 2 + dy, e["to"][2] / 2 + 4], e["material"]) for es, dy in ((low, 0), (top, 8)) for e in es]
        boxes(f"{name}_item", {f"{name}_item": whole})
        items[name] = m(f"{name}_item")
    # a wall of slats that rolls up into a box above it
    slats = [box([0, y, 7.0], [16, y + 1.7, 8.6], "gray") for y in (0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0)] + [box([0, 0.2, 7.5], [16, 15.9, 8.1], "gunmetal")]
    roll = [box([0, 9, 4], [16, 16, 11], "gunmetal"), box([0, 8.2, 7], [16, 9.1, 8.6], "gray"), box([0, 10, 3.6], [16, 15, 4.1], "gray")]
    boxes("rolling_door", {"rolling_door": slats, "rolling_door_rolled": roll, "rolling_door_open": [box([0, 15.9, 7.7], [0.1, 16, 7.8], "gunmetal")]})
    states["rolling_door"] = {"variants": {f"facing={f},open={o},top={t}": {"model": m("rolling_door" if o == "false" else "rolling_door_rolled" if t == "true" else "rolling_door_open"), **({"y": y} if y else {})}
                                           for f, y in YAW.items() for o in ("true", "false") for t in ("true", "false")}}
    items["rolling_door"] = m("rolling_door")


def plants():
    for name, maker in surfaces.PLANTS.items():
        textures[name] = maker(name)
        out[name] = {"parent": "minecraft:block/cross", "textures": {"cross": m(name)}}
        out[f"{name}_item"] = {"parent": "minecraft:item/generated", "textures": {"layer0": m(name)}}
        states[name] = {"variants": {"": {"model": m(name)}}}
        items[name] = m(f"{name}_item")
    textures["ivy"] = surfaces.ivy("ivy")
    out["ivy"] = {"ambientocclusion": False, "textures": {"all": m("ivy"), "particle": m("ivy")},
                  "elements": [{"from": [0, 0, 0.5], "to": [16, 16, 0.5], "faces": {"north": {"uv": [16, 0, 0, 16], "texture": "#all"}, "south": {"uv": [0, 0, 16, 16], "texture": "#all"}}}]}
    out["ivy_item"] = {"parent": "minecraft:item/generated", "textures": {"layer0": m("ivy")}}
    states["ivy"] = {"multipart": [{"apply": {"model": m("ivy"), **({"y": y} if y else {})}, "when": {d: "true"}} for d, y in YAW.items()] + [{"apply": {"model": m("ivy"), "x": 270}, "when": {"up": "true"}}]}
    items["ivy"] = m("ivy_item")


SLABS = ["stained_concrete", "factory_brick", "corrugated_metal", "rusted_corrugated_metal", "steel_plate", "roof_felt", "roof_tiles", "weathered_planks", "town_stone", "cliff_rock", "cobbled_street", "asphalt", "cracked_asphalt", "dead_turf", "packed_dirt"]
STAIRS = ["stained_concrete", "factory_brick", "corrugated_metal", "rusted_corrugated_metal", "roof_tiles", "weathered_planks", "town_stone", "cliff_rock"]
NAMES = {"ibc_tote": "Fluid Tote", "dirty_ibc_tote": "Dirty Fluid Tote", "tanker_wreck": "Fuel Tanker", "railway_track": "Railway Track", "fallen_drum": "Fallen Drum", "tube_light": "Tube Light"}


def main():
    build()
    java = set(re.findall(r'"([a-z_0-9]+)"', JAVA.read_text(encoding="utf-8"))) if JAVA.exists() else set()
    print(f"{len(states)} blocks, {len(out)} models, {len(textures)} textures")
    for line in report:
        print("  ", line)
    missing, extra = sorted(set(states) - java), sorted(java - set(states))
    if java and (missing or extra):
        print("   not in MapBlocks.java:", missing, "only there:", extra)
    if "--check" not in sys.argv:
        for name, image in textures.items():
            image.save(ASSETS / f"textures/block/{name}.png")
        for name, model in out.items():
            write(ASSETS / f"models/block/{name}.json", model)
        for name, state in states.items():
            write(ASSETS / f"blockstates/{name}.json", state)
            write(ASSETS / f"items/{name}.json", {"model": {"type": "minecraft:model", "model": items[name]}})
            pool = {"rolls": 1, "entries": [{"type": "minecraft:item", "name": f"ot:{name}"}], "conditions": [{"condition": "minecraft:survives_explosion"}]}
            if name.endswith("_door") and name != "rolling_door":
                pool["entries"][0]["conditions"] = [{"condition": "minecraft:block_state_property", "block": f"ot:{name}", "properties": {"half": "lower"}}]
            if name in VEHICLES:
                pool["conditions"].append({"condition": "minecraft:block_state_property", "block": f"ot:{name}", "properties": {"part": "0"}})
            if name in rounds.RINGS:
                pool["conditions"].append({"condition": "minecraft:block_state_property", "block": f"ot:{name}", "properties": {"facing": "north", "part": str(rounds.RINGS[name][0] * 10 - 10)}})
            write(DATA / f"ot/loot_table/blocks/{name}.json", {"type": "minecraft:block", "pools": [pool]})
        soft = {"packed_dirt", "dead_turf", "ballast", "shingle", "mud"}
        axe = {n for n in states if any(k in n for k in ("wood", "pallet", "office", "dead_log", "dead_branch", "cable_reel", "crate", "planks", "timber", "plank"))} | {"bunk_bed", "park_bench", "dining_table", "coffee_table", "kitchen_counter", "kitchen_sink", "television", "dresser", "bookcase", "wardrobe"}
        plant = set(surfaces.PLANTS) | {"ivy", "pine_needles", "sandbags", "bush", "hedge", "autumn_leaves", "green_leaves", "fallen_leaves"}
        tag = lambda path, names: write(DATA / f"minecraft/tags/block/{path}.json", {"values": [f"ot:{n}" for n in sorted(names)]})
        tag("mineable/shovel", soft)
        tag("mineable/axe", axe)
        tag("mineable/pickaxe", set(states) - soft - axe - plant | {"raid_terminal"})
        tag("slabs", {n for n in states if n.endswith("_slab")})
        tag("stairs", {n for n in states if n.endswith("_stairs") and n != "catwalk_stairs"})
        tag("climbable", {"steel_ladder"})
        tag("doors", {"steel_door", "office_door"})
        lang = ASSETS / "lang/en_us.json"
        words = json.loads(lang.read_text(encoding="utf-8"))
        words.update({f"block.ot.{n}": NAMES.get(n, n.replace("_", " ").title()) for n in states})
        lang.write_text(json.dumps(dict(sorted(words.items())), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 1 if report or (java and (missing or extra)) else 0


if __name__ == "__main__":
    sys.exit(main())
