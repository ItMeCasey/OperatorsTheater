"""The factory's blocks and plants: textures, models, blockstates, item definitions, loot tables, tags and names.

python scripts/factory.py            writes the assets
python scripts/factory.py --check    only looks for faces in the same plane

What each block does is in FactoryBlocks.java; both lists must hold the same names, which this script checks.
"""
import itertools
import json
import random
import re
import sys

import surfaces
from models import ASSETS, ROOT, bake, box, clash, write

DATA = ASSETS.parent.parent / "data"
JAVA = ROOT / "version-26.3/src/main/java/com/itmecasey/ot/FactoryBlocks.java"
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


def drum(paint):
    b = [box([2.4, 0.3, 2.4], [13.6, 15.2, 13.6], paint)]
    b += [box([1.9, y, 1.9], [14.1, y + 0.8, 14.1], hoop) for y, hoop in ((0, "gunmetal"), (5, paint), (10, paint), (14.9, "gunmetal"))]
    b += [box([3, 15.2, 3], [13, 15.5, 13], paint), box([4.2, 15.4, 4.2], [6, 16, 6], "gunmetal"), box([10.4, 15.4, 10.2], [11.6, 15.8, 11.4], "gunmetal"),
          box([5, 6.6, 2.1], [11, 9.2, 2.5], "tan")]
    return b


def fallen_drum():
    # the same drum on its side, lying along x
    return [box([e["from"][1], e["from"][0] - 1.9, e["from"][2]], [e["to"][1], e["to"][0] - 1.9, e["to"][2]], e["material"]) for e in drum("rust")]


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


def tires():
    b = []
    for k in range(3):
        y, o = k * 4.3, (0, 0.5, -0.3)[k]
        b += [box([1.6 + o, y, 1.6], [14.4 + o, y + 4, 4.8], "rubber"), box([1.6 + o, y, 11.2], [14.4 + o, y + 4, 14.4], "rubber"), box([1.65 + o, y + 0.05, 4.7], [4.8 + o, y + 3.95, 11.3], "rubber"),
              box([11.2 + o, y + 0.05, 4.7], [14.35 + o, y + 3.95, 11.3], "rubber"), box([1.2 + o, y + 1.2, 1.2], [14.8 + o, y + 2.8, 1.9], "black"), box([1.2 + o, y + 1.2, 14.1], [14.8 + o, y + 2.8, 14.8], "black"),
              box([1.25 + o, y + 1.25, 1.8], [1.9 + o, y + 2.75, 14.2], "black"), box([14.1 + o, y + 1.25, 1.8], [14.75 + o, y + 2.75, 14.2], "black")]
    return b


def cable_reel():
    return [box([0.4, 0, 0.4], [15.6, 1.6, 15.6], "old_wood"), box([0.4, 14.4, 0.4], [15.6, 16, 15.6], "old_wood"), box([4.6, 1.5, 4.6], [11.4, 14.5, 11.4], "wood"),
            *[box([2.6 + (i % 2) * 0.3, 1.7 + i * 1.4, 2.6 + (i % 2) * 0.3], [13.4 - (i % 2) * 0.3, 3 + i * 1.4, 13.4 - (i % 2) * 0.3], "black") for i in range(7)],
            box([6.4, 15.9, 6.4], [9.6, 16, 9.6], "black"), *[box([x, 1.5, z], [x + 0.8, 14.5, z + 0.8], "rust") for x, z in grid((1.2, 14), (1.2, 14))]]


def gas_cylinders():
    b = []
    for x, z, c in ((1.4, 4, "blue"), (8.6, 4.6, "rust"), (5, 10, "green")):
        b += [box([x, 0, z], [x + 5.4, 12.4, z + 5.4], c), box([x + 0.7, 12.3, z + 0.7], [x + 4.7, 13.6, z + 4.7], c), box([x + 1.9, 13.5, z + 1.9], [x + 3.5, 15.2, z + 3.5], "brass"),
              box([x + 1.2, 14.6, z + 2.3], [x + 4.2, 15.1, z + 3.1], "steel"), box([x - 0.2, 8.6, z - 0.2], [x + 5.6, 9.4, z + 5.6], "tan")]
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
    return [box([5.6, 5.6, 9], [10.4, 10.4, 16], "rust"), box([5, 5, 13], [11, 11, 14.4], "gunmetal"), box([7.3, 7.3, 4], [8.7, 8.7, 9.1], "steel"), box([3, 11.6, 4], [13, 13, 5.2], "red"), box([3, 3, 4], [13, 4.4, 5.2], "red"),
            box([3.05, 4.3, 4.05], [4.4, 11.7, 5.15], "red"), box([11.6, 4.3, 4.05], [12.95, 11.7, 5.15], "red"), box([7.4, 4.3, 4.2], [8.6, 11.7, 5], "red"), box([4.3, 7.4, 4.25], [11.7, 8.6, 4.95], "red")]


def bunk():
    b = [box([x, 0, z], [x + 1.2, 16, z + 1.2], "gunmetal") for x, z in grid((0.4, 14.4), (0.3, 14.5))]
    for y in (4, 13):
        b += [box([0.8, y, 0.6], [15.2, y + 0.8, 15.4], "gunmetal"), box([1.5, y + 0.8, 0.4], [14.5, y + 2.6, 15.6], "cloth")]
    return b


def beam(axis_y=True):
    return [box([3, 0, 2.4], [13, 16, 4.6], "gray"), box([3, 0, 11.4], [13, 16, 13.6], "gray"), box([7, 0, 4.5], [9, 16, 11.5], "gray"),
            *[box([x, y, z], [x + 1, y + 1, z + 0.5], "gunmetal") for x in (4.2, 10.8) for y in (2, 13) for z in (2, 13.5)]]


def log():
    return [box([1, 0, 1], [15, 16, 15], "bark"), box([0.4, 0, 4], [15.6, 16, 7], "bark"), box([0.45, 0, 9], [15.55, 16, 12], "bark"), box([4.5, 0, 0.4], [7, 16, 15.6], "bark"), box([10, 0, 0.45], [12, 16, 15.55], "bark")]


def ladder():
    return [box([1.6, 0, 13.4], [3, 16, 15], "warning"), box([13, 0, 13.4], [14.4, 16, 15], "warning"), *[box([2.9, y, 13.7], [13.1, y + 1, 14.7], "steel") for y in (1.5, 5.5, 9.5, 13.5)],
            box([1.9, 7, 14.9], [2.7, 8, 16], "gunmetal"), box([13.3, 7, 14.9], [14.1, 8, 16], "gunmetal")]


PROPS = {
    "pallet": pallet(), "pallet_stack": pallet_stack(), "blue_drum": drum("blue"), "rusted_drum": drum("rust"), "fallen_drum": fallen_drum(), "metal_shelf": shelf(), "workbench": workbench(),
    "lathe": lathe(), "press": press(), "control_panel": control_panel(), "electrical_cabinet": electrical_cabinet(), "conveyor": conveyor(), "office_desk": desk(), "office_chair": chair(),
    "work_light": work_light(), "tube_light": tube_light(True), "broken_tube_light": tube_light(False), "exit_sign": sign("exit"), "warning_sign": warning_sign(), "concrete_barrier": concrete_barrier(),
    "cinder_blocks": cinder_blocks(), "tire_stack": tires(), "cable_reel": cable_reel(), "gas_cylinders": gas_cylinders(), "concrete_rubble": rubble("concrete", ["concrete", "concrete", "rust"], 26, 7),
    "brick_rubble": rubble("brick", ["brick", "brick", "concrete"], 30, 6), "metal_scrap": scrap(), "radiator": radiator(), "wooden_crate": wooden_crate(), "buffer_stop": buffer_stop(),
    "valve": valve(), "bunk_bed": bunk(), "steel_ladder": ladder(),
}
AXIS = {"steel_beam": beam(), "dead_log": log()}


def pipe_parts(low, high, body, collar):
    """The middle, and an arm to the north."""
    c = 0.7
    middle = [box([low - 0.05, low - 0.05, low - 0.05], [high + 0.05, high + 0.05, high + 0.05], body)]
    arm = [box([low, low, 0], [high, high, low], body)]
    if collar:
        arm.append(box([low - c, low - c, 0], [high + c, high + c, 1.3], collar))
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
                if abs(a[side][axis] - b[side][axis]) < 1e-6 and all(min(a["to"][o], b["to"][o]) - max(a["from"][o], b["from"][o]) > 1e-6 for o in range(3) if o != axis):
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
            textures[key] = maker(f"{name}{v}").image().convert("RGB")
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
        whole = middle + arm + [box([low, low, high], [high, high, 16], body)]
        boxes(name, {name: middle, f"{name}_arm": arm, f"{name}_item": whole})
        turns = {"north": {}, "east": {"y": 90}, "south": {"y": 180}, "west": {"y": 270}, "up": {"x": 270}, "down": {"x": 90}}
        states[name] = {"multipart": [{"apply": {"model": m(name)}}] + [{"apply": {"model": m(f"{name}_arm"), **t}, "when": {d: "true"}} for d, t in turns.items()]}
        items[name] = m(f"{name}_item")
    boxes("railing", {"railing": railing()})
    states["railing"] = {"multipart": [{"apply": {"model": m("railing"), **({"y": y} if y else {})}, "when": {d: "true"}} for d, y in YAW.items()]}
    items["railing"] = m("railing")
    catwalks()
    planes()
    doors()
    plants()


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


PLANES = {"industrial_window": ("window", 1.0), "broken_industrial_window": ("broken_window", 1.0), "chain_link_fence": ("chain_link", 0.0), "barbed_wire": ("barbed_wire", 0.0)}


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
                    e["faces"][face] = {"uv": [0, 0, 1, 8], "texture": "#edge", "cullface": face}
        post = [slabby([7.4, 0, 7.4], [8.6, 16, 8.6], textures=dict.fromkeys(("north", "south", "east", "west", "up", "down"), "#edge"))]
        for part, elements in ((f"{name}_near", arm), (f"{name}_far", far), (f"{name}_post", post)):
            out[part] = {"ambientocclusion": False, **flat(elements, m(name), extra)}
        states[name] = {"multipart": [{"apply": {"model": m(f"{name}_near")}, "when": {"north": "true"}}, {"apply": {"model": m(f"{name}_far")}, "when": {"south": "true"}},
                                      {"apply": {"model": m(f"{name}_near"), "y": 270}, "when": {"west": "true"}}, {"apply": {"model": m(f"{name}_far"), "y": 270}, "when": {"east": "true"}}]}
        corner = [{"OR": [{"north": "false", "south": "false", "east": "false", "west": "false"}, *({a: "true", b: "true"} for a in ("north", "south") for b in ("east", "west"))]}]
        states[name]["multipart"].append({"apply": {"model": m(f"{name}_post")}, "when": corner[0]})
        out[f"{name}_item"] = {"parent": "minecraft:item/generated", "textures": {"layer0": m(name)}}
        items[name] = m(f"{name}_item")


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


SLABS = ["stained_concrete", "factory_brick", "corrugated_metal", "rusted_corrugated_metal", "steel_plate", "roof_felt"]
STAIRS = ["stained_concrete", "factory_brick", "corrugated_metal", "rusted_corrugated_metal"]
NAMES = {"railway_track": "Railway Track", "fallen_drum": "Fallen Drum", "tube_light": "Tube Light"}


def main():
    build()
    java = set(re.findall(r'"([a-z_]+)"', JAVA.read_text(encoding="utf-8"))) if JAVA.exists() else set()
    print(f"{len(states)} blocks, {len(out)} models, {len(textures)} textures")
    for line in report:
        print("  ", line)
    missing, extra = sorted(set(states) - java), sorted(java - set(states))
    if java and (missing or extra):
        print("   not in FactoryBlocks.java:", missing, "only there:", extra)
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
            write(DATA / f"ot/loot_table/blocks/{name}.json", {"type": "minecraft:block", "pools": [pool]})
        soft = {"packed_dirt", "dead_turf", "ballast"}
        axe = {n for n in states if any(k in n for k in ("wood", "pallet", "office", "dead_log", "dead_branch", "cable_reel", "crate"))} | {"bunk_bed"}
        plant = set(surfaces.PLANTS) | {"ivy"}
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
