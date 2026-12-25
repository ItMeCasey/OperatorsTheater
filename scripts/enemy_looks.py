"""Draws the people on the maps, textures/entity/<name>/1.png and up, and their spawn eggs: six Strays in whatever clothes they still have, four Wardens in uniform, and four Crows in gray with a painted crow.

The bosses are drawn by boss_looks.py, which has to run after this.

Usage: python scripts/enemy_looks.py [--picture]   (the picture shows all of them from the front and the back, build/enemies.png)
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "version-26.3/src/main/resources/assets/ot"
# where a box starts on the texture and its size: width, height, depth
BOXES = {"head": (0, 0, 8, 8, 8), "hat": (32, 0, 8, 8, 8), "body": (16, 16, 8, 12, 4), "jacket": (16, 32, 8, 12, 4), "right_arm": (40, 16, 4, 12, 4), "right_sleeve": (40, 32, 4, 12, 4),
         "left_arm": (32, 48, 4, 12, 4), "left_sleeve": (48, 48, 4, 12, 4), "right_leg": (0, 16, 4, 12, 4), "right_pants": (0, 32, 4, 12, 4), "left_leg": (16, 48, 4, 12, 4), "left_pants": (0, 48, 4, 12, 4)}
SHADE = {"front": 1, "back": .92, "right": .86, "left": .86, "top": 1.06, "bottom": .7}


def face(part, side):
    u, v, w, h, d = BOXES[part]
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h), "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}[side]


class Skin:
    def __init__(self, seed):
        self.image = Image.new("RGBA", (64, 64))
        self.rng = random.Random(seed)

    def dot(self, part, side, x, y, color, rough=.05):
        u, v, w, h = face(part, side)
        if 0 <= x < w and 0 <= y < h:
            k = SHADE[side] * (1 + self.rng.uniform(-rough, rough))
            self.image.putpixel((u + x, v + y), (*(max(0, min(255, round(c * k))) for c in color), 255))

    def cloth(self, part, color, y0=0, y1=99, sides=("front", "back", "right", "left"), rough=.06, dirt=.0):
        """Cloth between two heights, darker toward the bottom and the seams, with folds and dirt."""
        for side in sides:
            _, _, w, h = face(part, side)
            for y in range(y0, min(y1, h)):
                for x in range(w):
                    k = 1 - .16 * y / h - (.07 if x in (0, w - 1) else 0) - (.08 if (x * 3 + y * 5 + len(part)) % 11 == 0 else 0)
                    c = [v * k for v in color]
                    if self.rng.random() < dirt:
                        c = [a * .7 + b * .3 for a, b in zip(c, (52, 42, 30))]
                    self.dot(part, side, x, y, c, rough)

    def caps(self, part, top=None, bottom=None):
        for side, color in (("top", top), ("bottom", bottom)):
            if color:
                _, _, w, h = face(part, side)
                for y in range(h):
                    for x in range(w):
                        self.dot(part, side, x, y, color)

    def row(self, part, y, color, sides=("front", "back", "right", "left")):
        for side in sides:
            for x in range(face(part, side)[2]):
                self.dot(part, side, x, y, color)


def dark(color, k):
    return tuple(c * k for c in color)


def person(seed, skin, hair, beard, coat, shirt, trousers, boots, hat=None, hat_kind="", open_coat=True, plaid=None, stripes=None, scarf=None, patches=(), gloves=None, belt=(58, 44, 30), hem=2):
    s = Skin(seed)
    # head: skin, hair at the sides and back, a tired face
    s.cloth("head", skin, rough=.03)
    s.caps("head", hair, dark(skin, .8))
    for side in ("right", "left", "back"):
        w = face("head", side)[2]
        for y in range(8):
            for x in range(w):
                near_face = (x if side == "left" else w - 1 - x) if side != "back" else 9
                if side == "back" and y < 6 or y < 2 or y < 5 and near_face > 2:
                    s.dot("head", side, x, y, hair, .12)
    for x in range(8):
        s.dot("head", "front", x, 0, hair, .1)
        if x in (0, 7) or s.rng.random() < .35:
            s.dot("head", "front", x, 1, hair, .1)
    for x in (1, 2, 5, 6):
        s.dot("head", "front", x, 3, dark(hair, .8))
        # eyes, with shadows under them
        s.dot("head", "front", x, 4, (222, 218, 208) if x in (1, 6) else (58, 66, 62), .02)
        s.dot("head", "front", x, 5, dark(skin, .8))
    for x in (3, 4):
        s.dot("head", "front", x, 5, dark(skin, .9))
    if beard:
        for y, xs in ((5, (0, 7)), (6, range(8)), (7, range(8))):
            for x in xs:
                s.dot("head", "front", x, y, [a * beard + b * (1 - beard) for a, b in zip(hair, skin)], .1)
        for side in ("right", "left"):
            for y in (5, 6, 7):
                for x in range(4):
                    s.dot("head", side, 7 - x if side == "right" else x, y, [a * beard + b * (1 - beard) for a, b in zip(hair, skin)], .1)
    for x in (3, 4):
        s.dot("head", "front", x, 6, (128, 82, 72))
    # clothes
    def coat_on(part, y0=0, y1=99):
        s.cloth(part, coat, y0, y1, dirt=.05)
        for side in ("front", "back", "right", "left"):
            _, _, w, h = face(part, side)
            for y in range(y0, min(h, y1)):
                for x in range(w):
                    if plaid and (x % 4 == 1 or y % 4 == 2):
                        s.dot(part, side, x, y, dark(plaid, 1 if x % 4 == 1 and y % 4 == 2 else .8))
    s.cloth("body", shirt, rough=.05)
    coat_on("jacket", 0, 12)
    for y in range(12):
        half = open_coat and (1 if y < 3 else 0)
        for x in (3, 4):
            if open_coat and y < 10:
                u, v, *_ = face("jacket", "front")
                s.image.putpixel((u + x, v + y), (0, 0, 0, 0))
            elif x == 3:
                s.dot("jacket", "front", x, y, (120, 116, 104) if y % 3 == 1 else dark(coat, .7))
        if half:
            for x in (2, 5):
                s.dot("jacket", "front", x, y, dark(coat, 1.22))
    for x in (0, 1, 6, 7):
        # pockets
        s.dot("jacket", "front", x, 7, dark(coat, .68))
    s.row("body", 11, belt)
    s.row("jacket", 11, dark(coat, .72))
    s.caps("body", coat, dark(trousers, .7))
    s.caps("jacket", dark(coat, 1.05))
    for arm, sleeve in (("right_arm", "right_sleeve"), ("left_arm", "left_sleeve")):
        s.cloth(arm, coat, 0, 10)
        s.cloth(arm, gloves or skin, 10, 12, rough=.03)
        s.caps(arm, coat, gloves or dark(skin, .85))
        coat_on(sleeve, 0, 10)
        s.row(sleeve, 9, dark(coat, .7))
        s.caps(sleeve, dark(coat, 1.05))
        if stripes:
            for y in range(9):
                for x in (1, 3):
                    s.dot(sleeve, "right" if "right" in arm else "left", x, y, stripes)
    for leg, pants in (("right_leg", "right_pants"), ("left_leg", "left_pants")):
        s.cloth(leg, trousers, 0, 9, dirt=.08)
        s.cloth(leg, boots, 9, 12, rough=.08)
        s.row(leg, 11, dark(boots, .55))
        s.caps(leg, trousers, dark(boots, .5))
        s.cloth(pants, boots, 9 - hem // 2, 11, rough=.08)
        s.dot(pants, "front", 1, 8, dark(boots, 1.5)); s.dot(pants, "front", 2, 9, dark(boots, 1.5))
        if stripes:
            for y in range(8):
                s.dot(leg, "right" if "right" in leg else "left", 2, y, stripes)
    for part, side, x, y, w, h, color in patches:
        for a in range(w):
            for b in range(h):
                s.dot(part, side, x + a, y + b, color, .08)
    if scarf:
        for y in (0, 1):
            s.row("jacket", y, dark(scarf, 1 - .15 * y))
        for y in range(2, 6):
            s.dot("jacket", "front", 5, y, scarf, .1)
        s.row("hat", 7, scarf)
    if hat:
        low = {"beanie": 3, "ushanka": 3, "cap": 2, "hood": 8}[hat_kind]
        for side in ("front", "back", "right", "left"):
            w = face("hat", side)[2]
            for y in range(8):
                for x in range(w):
                    edge = (x if side == "left" else w - 1 - x) if side in ("right", "left") else 9
                    on = y < low
                    if hat_kind == "ushanka" and side != "front":
                        on = y < 6 and (side == "back" or edge > 1)
                    if hat_kind == "hood" and side == "front":
                        on = y == 0 or x in (0, 7)
                    if hat_kind == "hood" and side == "front" and y == 7:
                        on = True
                    if on:
                        color = dark(hat, 1.18 if hat_kind == "beanie" and y == low - 1 else .82 if hat_kind == "beanie" and x % 2 else 1)
                        if hat_kind == "ushanka" and (y >= 2 or side != "front" and y > 2):
                            color = (112, 98, 78)
                        if hat_kind == "cap" and side == "front" and y == low - 1:
                            color = dark(hat, .55)
                        s.dot("hat", side, x, y, color, .08)
        s.caps("hat", dark(hat, .95))
    return s.image


PEOPLE = [
    dict(seed=1, skin=(198, 158, 128), hair=(74, 58, 42), beard=.55, coat=(104, 78, 50), shirt=(142, 136, 118), trousers=(70, 78, 92), boots=(48, 38, 30), hat=(78, 84, 62), hat_kind="beanie",
         patches=[("jacket", "front", 0, 8, 2, 2, (86, 92, 70)), ("left_leg", "front", 1, 5, 2, 2, (92, 84, 66))]),
    dict(seed=2, skin=(206, 168, 140), hair=(118, 108, 98), beard=.7, coat=(76, 82, 66), shirt=(110, 52, 44), trousers=(84, 74, 58), boots=(40, 36, 32), hat=(72, 60, 48), hat_kind="ushanka", open_coat=False),
    dict(seed=3, skin=(188, 146, 116), hair=(44, 36, 30), beard=.25, coat=(40, 52, 78), shirt=(168, 162, 150), trousers=(40, 50, 74), boots=(142, 138, 128), stripes=(196, 192, 182), hat=(52, 52, 54), hat_kind="cap"),
    dict(seed=4, skin=(202, 160, 132), hair=(132, 92, 54), beard=.6, coat=(126, 48, 40), plaid=(44, 38, 36), shirt=(96, 94, 88), trousers=(62, 66, 72), boots=(84, 62, 40), gloves=(66, 58, 48)),
    dict(seed=5, skin=(194, 154, 126), hair=(52, 44, 38), beard=.35, coat=(92, 92, 88), shirt=(70, 74, 60), trousers=(92, 78, 54), boots=(52, 46, 40), hat=(84, 84, 80), hat_kind="hood", scarf=(134, 104, 58),
         patches=[("right_leg", "front", 1, 4, 2, 3, (58, 62, 70))]),
    dict(seed=6, skin=(210, 172, 146), hair=(150, 144, 134), beard=0, coat=(70, 88, 90), shirt=(186, 172, 140), trousers=(54, 50, 46), boots=(60, 44, 32), hat=(122, 62, 46), hat_kind="beanie", scarf=(92, 96, 72),
         patches=[("jacket", "back", 2, 6, 3, 3, (106, 90, 62))]),
]


def flat(image, back=False):
    """The person as seen from the front or the back."""
    out = Image.new("RGBA", (16, 32))
    side = "back" if back else "front"
    left, right = ("left", "right") if not back else ("right", "left")
    for parts, at in ((("head", "hat"), (4, 0)), (("body", "jacket"), (4, 8)), ((f"{right}_arm", f"{right}_sleeve"), (0, 8)), ((f"{left}_arm", f"{left}_sleeve"), (12, 8)), ((f"{right}_leg", f"{right}_pants"), (4, 20)), ((f"{left}_leg", f"{left}_pants"), (8, 20))):
        for part in parts:
            u, v, w, h = face(part, side)
            piece = image.crop((u, v, u + w, v + h))
            out.paste(piece, at, piece)
    return out


# Operator's Armory's woodland pattern, so that the uniform matches the helmet and the vest
WOODLAND = ((98, 104, 62), (44, 52, 34), (112, 84, 62))


def soldier(seed, skin, hair, beard, boots=(38, 34, 30), camo=WOODLAND, band=(168, 34, 30), crow=None):
    """The same uniform for all: jacket and trousers with camouflage, a belt and boots, with a band around the left arm or a crow painted on the back and the sleeves."""
    image = person(seed, skin, hair, beard, camo[0], (72, 76, 56), camo[0], boots, open_coat=False)
    s = Skin(seed + 100)
    s.image = image

    def cloth(part, y0, y1):
        for side in ("front", "back", "right", "left", "top"):
            _, _, w, h = face(part, side)
            # patches of about two pixels that run into each other
            spots = {(x, y): s.rng.random() for x in range(-1, w // 2 + 2) for y in range(-1, h // 2 + 2)}
            for y in range(y0, min(h, y1)):
                for x in range(w):
                    v = (spots[(x + (y // 2) % 2) // 2, y // 2] + .5 * spots[x // 2, (y + 1) // 2]) / 1.5
                    color = camo[1] if v < .33 else camo[2] if v > .66 else camo[0]
                    s.dot(part, side, x, y, dark(color, 1 - .14 * y / h - (.08 if x in (0, w - 1) else 0)), .05)
    for part in ("body", "jacket"):
        cloth(part, 0, 12)
        s.row(part, 11, (46, 42, 34))
    for arm, sleeve in (("right_arm", "right_sleeve"), ("left_arm", "left_sleeve")):
        cloth(arm, 0, 10)
        cloth(sleeve, 0, 10)
        s.row(sleeve, 9, dark(camo[1], 1.05))
    for leg in ("right_leg", "left_leg"):
        cloth(leg, 0, 9)
    for y in range(11):
        s.dot("jacket", "front", 4, y, dark(camo[1], .8))
    for x in (1, 2, 5, 6):
        s.dot("jacket", "front", x, 3, dark(camo[1], .9))
        s.dot("jacket", "front", x, 6, dark(camo[1], .75))
    # the buckle, and the collar around the neck
    s.dot("jacket", "front", 3, 11, (150, 140, 104)); s.dot("jacket", "front", 4, 11, (150, 140, 104))
    s.row("jacket", 0, dark(camo[0], .8))
    if band:
        for y in (3, 4, 5):
            s.row("left_sleeve", y, dark(band, 1 - .08 * (y - 3)))
    if crow:
        # the shemagh, pulled up over nose and mouth, with its woven squares and a fold
        for side in ("front", "back", "right", "left"):
            for y in range(6 if side == "front" else 5, 8):
                for x in range(8):
                    thread = (x + y) % 3 == 0
                    s.dot("hat", side, x, y, dark((96, 98, 102) if thread else (46, 47, 51), .82 if y == 6 else 1), .05)
        for part, side, y0, drawn in (("jacket", "back", 2, BIRD), ("right_sleeve", "right", 2, BADGE), ("left_sleeve", "left", 2, BADGE)):
            for y, row in enumerate(drawn):
                for x, mark in enumerate(row):
                    if mark == "#":
                        s.dot(part, side, x, y0 + y, crow, .02)
    return s.image


BIRD = ("#......#", "##.##.##", "########", ".######.", "...##...", "..#..#..")
BADGE = ("#..#", "####", ".##.", ".#..")
SOLDIERS = [dict(seed=11, skin=(200, 160, 132), hair=(66, 52, 40), beard=.3), dict(seed=12, skin=(208, 170, 144), hair=(120, 96, 66), beard=0),
            dict(seed=13, skin=(190, 150, 122), hair=(40, 34, 30), beard=.6), dict(seed=14, skin=(204, 166, 140), hair=(128, 122, 112), beard=.45)]


# Armory's gray with a little life in it
GRAY = ((112, 117, 124), (92, 97, 104), (124, 128, 133))
BLACK = ((30, 31, 34), (24, 25, 27), (37, 38, 42))
RUST = ((96, 72, 48), (82, 60, 40), (108, 84, 56))
COVERALLS = ((60, 74, 90), (52, 64, 78), (68, 84, 102))
CROWS = [dict(seed=21, skin=(214, 172, 142), hair=(150, 108, 60), beard=.5), dict(seed=22, skin=(120, 82, 58), hair=(26, 22, 20), beard=.3), dict(seed=23, skin=(176, 128, 94), hair=(44, 34, 28), beard=.7),
         dict(seed=24, skin=(206, 160, 130), hair=(96, 90, 84), beard=.6)]


def egg(base=(104, 96, 76), spot=(126, 62, 46)):
    shape = ["................", "......####......", ".....######.....", "....########....", "....########....", "...##########...", "...##########...", "..############..", "..############..", "..############..", "..############..", "..############..",
             "...##########...", "...##########...", "....########....", "......####......"]
    image, rng = Image.new("RGBA", (16, 16)), random.Random(4)
    spots = {(6, 4), (7, 4), (6, 5), (10, 7), (11, 7), (10, 8), (4, 9), (5, 9), (5, 10), (8, 11), (9, 11), (9, 12), (12, 11)}
    for y, line in enumerate(shape):
        for x, c in enumerate(line):
            if c == "#":
                rim = x == 0 or x == 15 or line[x - 1] == "." or line[x + 1] == "." or shape[max(0, y - 1)][x] == "." or y == 15 or shape[y + 1][x] == "."
                k = (.6 if rim else 1.12 if x < 7 and y < 8 else 1 - .02 * y) * rng.uniform(.96, 1.04)
                image.putpixel((x, y), (*(min(255, round(v * k)) for v in (spot if (x, y) in spots else base)), 255))
    return image


GROUPS = {"stray": ([person(**p) for p in PEOPLE], egg()), "warden": ([soldier(**p) for p in SOLDIERS], egg((78, 86, 54), (168, 34, 30))),
          "crow": ([soldier(**p, camo=GRAY, band=None, crow=(28, 28, 32)) for p in CROWS], egg((106, 110, 114), (28, 29, 31))),
          "black_guard": ([soldier(**p, camo=BLACK, band=None, boots=(16, 16, 18)) for p in CROWS], egg((28, 29, 31), (58, 61, 66))),
          "hunter": ([], egg((58, 66, 40), (138, 122, 80))),
          "foreman": ([], egg((90, 70, 48), (192, 138, 42))),
          "foreman_guard": ([soldier(**p, camo=COVERALLS, band=None) for p in CROWS[2:]], egg((60, 74, 90), (192, 138, 42))),
          "jack": ([], egg((42, 36, 32), (192, 138, 42))),
          "ruth": ([], egg((42, 36, 32), (192, 138, 42))),
          "dean": ([], egg((42, 36, 32), (192, 138, 42))),
          "varga": ([], egg((42, 36, 32), (192, 138, 42))),
          "varga_guard": ([soldier(seed=45, skin=(176, 128, 94), hair=(44, 34, 28), beard=0.4, camo=WOODLAND, band=None), soldier(seed=55, skin=(176, 128, 94), hair=(44, 34, 28), beard=0.4, camo=WOODLAND, band=None)], egg((42, 36, 32), (192, 138, 42))),
          "sexton": ([], egg((42, 36, 32), (192, 138, 42))),
          "widow": ([], egg((42, 36, 32), (192, 138, 42))),
          "powderman": ([], egg((42, 36, 32), (192, 138, 42))),
          "conductor": ([], egg((42, 36, 32), (192, 138, 42)))}


def text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    (ASSETS / "textures/item").mkdir(parents=True, exist_ok=True)
    for name, (people, spawn) in GROUPS.items():
        out = ASSETS / f"textures/entity/{name}"
        out.mkdir(parents=True, exist_ok=True)
        for i, image in enumerate(people, 1):
            image.save(out / f"{i}.png")
        spawn.save(ASSETS / f"textures/item/{name}_spawn_egg.png")
        text(ASSETS / f"models/item/{name}_spawn_egg.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"ot:item/{name}_spawn_egg"}})
        text(ASSETS / f"items/{name}_spawn_egg.json", {"model": {"type": "minecraft:model", "model": f"ot:item/{name}_spawn_egg"}})
    if "--picture" in sys.argv:
        everybody = [image for people, _ in GROUPS.values() for image in people]
        sheet = Image.new("RGBA", (len(everybody) * 20 + 24, 72), (120, 124, 120, 255))
        for i, image in enumerate(everybody):
            for j in (0, 1):
                one = flat(image, bool(j))
                sheet.paste(one, (2 + i * 20, 2 + j * 35), one)
        for j, (_, spawn) in enumerate(GROUPS.values()):
            sheet.paste(spawn, (len(everybody) * 20 + 4, 4 + j * 20), spawn)
        (ROOT / "build").mkdir(exist_ok=True)
        sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(ROOT / "build/enemies.png")
