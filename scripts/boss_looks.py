"""Draws the bosses, each unlike anybody else: textures/entity/<name>/1.png (64 x 256) and the boxes that stand off their bodies,
boss_parts/<name>.json. Below the skin the texture is for those boxes.

Usage: python scripts/boss_looks.py   (run after enemy_looks.py, which draws everybody else)
"""
import json
import random

from PIL import Image

from enemy_looks import ASSETS, BOXES, Skin, face, person, dark

# colors
YELLOW, OILSKIN = (228, 178, 36), (206, 156, 30)
GOLD, BLACK, WHITE, RED = (214, 170, 62), (26, 25, 28), (222, 218, 210), (164, 36, 32)


class Boss:
    def __init__(self, seed, **look):
        base = person(seed, **look)
        self.image = Image.new("RGBA", (64, 256))
        self.image.paste(base, (0, 0))
        self.skin = Skin(seed + 7)
        self.skin.image = self.image
        self.rng = random.Random(seed + 9)
        self.parts = []
        self.u, self.v, self.shelf = 0, 64, 0

    def paint(self, part, side, x, y, w, h, color, rough=.05):
        """A patch on one side of the body itself."""
        for a in range(w):
            for b in range(h):
                self.skin.dot(part, side, x + a, y + b, color, rough)

    def clear(self, part, sides=("front", "back", "right", "left", "top")):
        for side in sides:
            u, v, w, h = face(part, side)
            self.image.paste((0, 0, 0, 0), (u, v, u + w, v + h))

    def box(self, bone, at, size, color, marks=None, rough=.07):
        """A box on a bone, from its corner {@code at}: x to the wearer's left, y down, z backward. marks(side, x, y, w, h) may give a
        texel another color, or False to leave it open."""
        w, h, d = size
        width, height = 2 * (w + d), d + h
        if self.u + width > 64:
            self.u, self.v, self.shelf = 0, self.v + self.shelf, 0
        assert self.v + height <= 256, "no room left on the texture"
        u, v = self.u, self.v
        self.u, self.shelf = u + width, max(self.shelf, height)
        sides = {"top": (u + d, v, w, d, 1.08), "bottom": (u + d + w, v, w, d, .7), "right": (u, v + d, d, h, .86), "front": (u + d, v + d, w, h, 1),
                 "left": (u + d + w, v + d, d, h, .86), "back": (u + 2 * d + w, v + d, w, h, .9)}
        for side, (x0, y0, fw, fh, shade) in sides.items():
            for y in range(fh):
                for x in range(fw):
                    c = marks(side, x, y, fw, fh) if marks else None
                    if c is False:
                        continue
                    k = shade * (1 + self.rng.uniform(-rough, rough))
                    self.image.putpixel((x0 + x, y0 + y), (*(max(0, min(255, round(v_ * k))) for v_ in (c or color)), 255))
        self.parts.append({"bone": bone, "at": list(at), "size": list(size), "uv": [u, v]})


def band(row, color):
    return lambda side, x, y, w, h: color if y == row and side not in ("top", "bottom") else None


def hem(color):
    return lambda side, x, y, w, h: color if y == h - 1 and side not in ("top", "bottom") else None


def brim(b, color, wide, y=-7, crown=4, crown_color=None, ribbon=None):
    b.box("head", (-wide, y, -wide), (2 * wide, 1, 2 * wide), color)
    b.box("head", (-4.5, y - crown, -4.5), (9, crown, 9), crown_color or color, band(crown - 1, ribbon) if ribbon else None)


def peaked_cap(b, color, ribbon, badge=GOLD):
    b.box("head", (-4.5, -9.5, -4.5), (9, 2, 9), color)
    b.box("head", (-4.5, -7.5, -4.5), (9, 1, 9), ribbon)
    b.box("head", (-4, -7, -6.5), (8, 1, 2), BLACK)
    b.box("head", (-1, -9.5, -5), (2, 2, 1), badge)


def coat_tails(b, color, long=8, edge=None):
    for leg, x in (("right_leg", -2.6), ("left_leg", -2.4)):
        b.box(leg, (x, -.5, -2.6), (5, long, 5), color, hem(edge or dark(color, .65)))


def foreman():
    b = Boss(31, skin=(186, 134, 100), hair=(160, 158, 152), beard=.9, coat=(70, 74, 80), shirt=(70, 74, 80), trousers=(56, 52, 48), boots=(46, 36, 28), open_coat=False, gloves=(150, 116, 70))
    hat = (242, 190, 28)
    b.box("head", (-4.5, -11, -4.5), (9, 4, 9), hat)
    b.box("head", (-5.5, -7.5, -6), (11, 1, 11), hat)
    b.box("head", (-1, -12, -4.5), (2, 1, 9), dark(hat, .85))
    b.box("head", (-4.5, -5.5, -4.6), (9, 2, 1), (60, 52, 44), lambda s, x, y, w, h: (110, 190, 196) if s == "front" and x in (1, 2, 6, 7) else None)
    b.box("head", (-3.5, -1.5, -5), (7, 4, 1), (150, 146, 140))
    apron = (116, 74, 40)
    b.box("body", (-4.5, 3, -3.2), (9, 16, 1), apron, lambda s, x, y, w, h: (84, 54, 30) if s == "front" and (y in (0, 8) or x in (0, w - 1)) else (58, 44, 34) if s == "front" and y in (10, 11) and 2 <= x <= 6 else None)
    for x in (-4, 3):
        b.box("body", (x, -.3, -2.6), (1, 4, 1), (84, 54, 30))
    for part in ("right_sleeve", "left_sleeve"):
        for side in ("front", "back", "right", "left"):
            b.paint(part, side, 0, 6, 4, 2, (232, 112, 24))
            b.paint(part, side, 0, 7, 4, 1, (232, 232, 220))
    return b


def marlowe(seed, **look):
    """All three in dock oilskins, so that they are known for one family."""
    b = Boss(seed, coat=YELLOW, shirt=(52, 60, 70), trousers=(44, 50, 60), boots=(34, 38, 34), open_coat=False, **look)
    for part in ("jacket",):
        for y in (2, 5, 8):
            b.paint(part, "front", 3, y, 2, 1, BLACK)
        b.paint(part, "front", 0, 9, 8, 1, dark(OILSKIN, .7))
    coat_tails(b, YELLOW, 7, dark(OILSKIN, .6))
    return b


def jack():
    ginger = (188, 84, 32)
    b = marlowe(41, skin=(200, 150, 118), hair=ginger, beard=.9)
    b.box("head", (-4.5, -9.5, -4.5), (9, 3, 9), RED, band(2, (110, 24, 22)))
    b.box("head", (-4, -2, -5), (8, 5, 1), ginger)
    b.box("head", (-3, 3, -4.8), (6, 2, 1), dark(ginger, .9))
    for arm, x in (("right_arm", -3.6), ("left_arm", -1.4)):
        b.box(arm, (x, -2.8, -2.6), (5, 3, 5), OILSKIN)
    return b


def ruth():
    auburn = (170, 56, 30)
    b = marlowe(42, skin=(224, 184, 156), hair=auburn, beard=0)
    woman(b, auburn)
    brim(b, YELLOW, 6, y=-7.5, crown=3, ribbon=dark(OILSKIN, .6))
    b.box("head", (-4.5, -6.5, 4), (9, 6, 2), YELLOW)
    # hair over her shoulders
    for x in (-5.3, 3.3):
        b.box("head", (x, -4, -3.2), (2, 10, 2), auburn, rough=.16)
    return b


def dean():
    b = marlowe(43, skin=(214, 170, 140), hair=(196, 150, 80), beard=0)
    # the hood up, over everything but his face
    b.box("head", (-4.6, -9, -4.6), (9, 1, 10), OILSKIN)
    b.box("head", (-5, -8.5, -4.2), (1, 9, 9), YELLOW)
    b.box("head", (4, -8.5, -4.2), (1, 9, 9), YELLOW)
    b.box("head", (-4, -8.5, 4), (8, 9, 1), YELLOW)
    b.box("head", (-4, -3, -4.8), (8, 3, 1), (40, 46, 56))
    b.box("head", (-4.4, -5.6, -4.7), (4, 2, 1), BLACK, lambda s, x, y, w, h: (210, 60, 50) if s == "front" and x in (1, 2) else None)
    return b


def woman(b, hair):
    """A woman's face: no stubble or shadows, fine brows, lashes, red lips, and hair framing it."""
    skin = b.image.getpixel((11, 15))[:3]
    b.paint("head", "front", 0, 2, 8, 6, skin, .02)
    for x in (0, 7):
        b.paint("head", "front", x, 2, 1, 6, hair, .12)
    b.paint("head", "front", 1, 2, 1, 1, hair)
    b.paint("head", "front", 6, 2, 1, 1, hair)
    for x in (1, 2, 5, 6):
        b.paint("head", "front", x, 3, 1, 1, dark(hair, .6))
    b.paint("head", "front", 1, 4, 1, 1, WHITE, 0)
    b.paint("head", "front", 2, 4, 1, 1, (56, 96, 80), 0)
    b.paint("head", "front", 5, 4, 1, 1, (56, 96, 80), 0)
    b.paint("head", "front", 6, 4, 1, 1, WHITE, 0)
    b.paint("head", "front", 3, 6, 2, 1, (178, 30, 40), 0)
    for x in (1, 6):
        b.paint("head", "front", x, 5, 1, 1, (216, 140, 130), 0)


def widow():
    black, hair = (20, 18, 24), (38, 24, 20)
    b = Boss(47, skin=(232, 206, 192), hair=hair, beard=0, coat=black, shirt=black, trousers=black, boots=(14, 14, 16), open_coat=False, gloves=(16, 14, 18))
    woman(b, hair)
    b.paint("jacket", "front", 2, 0, 4, 1, WHITE)
    b.paint("jacket", "front", 3, 1, 2, 1, (150, 26, 36))
    b.paint("jacket", "front", 0, 8, 8, 1, (90, 18, 30))
    # a long dress, wider toward the ground
    lace = lambda s, x, y, w, h: (84, 76, 92) if y == h - 1 and x % 2 == 0 else None
    b.box("body", (-4.5, 10, -2.8), (9, 6, 6), black, band(0, (90, 18, 30)))
    b.box("body", (-5.5, 16, -4), (11, 8, 8), black, lace)
    # a broad hat, and a veil of net from its edge
    brim(b, black, 7, y=-7.5, crown=3, ribbon=(150, 26, 36))
    b.box("head", (-4.5, -6.5, -5), (9, 2, 0), black, lambda s, x, y, w, h: False if (x + y) % 2 else (58, 52, 66))
    b.box("head", (-4.5, -6, 4), (9, 13, 1), hair, rough=.18)
    for x in (-5, 4):
        b.box("head", (x, -5, -3), (1, 10, 3), hair, rough=.18)
    return b


def sexton():
    robe, beard = (74, 56, 42), (188, 184, 176)
    b = Boss(46, skin=(196, 164, 144), hair=beard, beard=.9, coat=robe, shirt=(40, 34, 30), trousers=(44, 38, 34), boots=(36, 28, 22), open_coat=False, gloves=(58, 46, 36))
    b.paint("jacket", "front", 0, 7, 8, 1, (166, 138, 90))
    brim(b, (38, 30, 24), 7, y=-7.5, crown=4, ribbon=(120, 100, 70))
    b.box("head", (-3.5, -1.5, -5), (7, 7, 1), beard, rough=.14)
    b.box("head", (-2.5, 5.5, -4.8), (5, 3, 1), beard, rough=.14)
    coat_tails(b, robe, 10)
    # his lantern, and the rope over his shoulder
    b.box("body", (3.5, 9, -4.5), (3, 4, 3), (40, 36, 30), lambda s, x, y, w, h: (255, 204, 92) if s not in ("top", "bottom") and 0 < y < 3 and x == 1 else None)
    b.box("body", (4.5, 8, -3.5), (1, 1, 1), (40, 36, 30))
    for i in range(4):
        b.box("body", (-4 + 2 * i, i * 2.5, -2.8), (2, 3, 1), (166, 138, 90))
    return b


def powderman():
    orange, soot = (224, 96, 26), (24, 20, 18)
    b = Boss(48, skin=(120, 82, 58), hair=soot, beard=.7, coat=orange, shirt=(64, 56, 48), trousers=(78, 70, 56), boots=(50, 40, 30), open_coat=False, gloves=(54, 44, 36))
    for part in ("right_pants", "left_pants"):
        b.paint(part, "front", 0, 4, 4, 2, orange)
    # soot across his face, goggles pushed up, wild hair
    for x, y in ((0, 5), (1, 6), (6, 5), (7, 6), (7, 2), (2, 1)):
        b.paint("head", "front", x, y, 1, 1, soot)
    b.box("head", (-4.5, -7.5, -5), (9, 2, 1), (70, 56, 40), lambda s, x, y, w, h: (250, 190, 60) if s == "front" and x in (1, 2, 6, 7) else None)
    for x, y, z, w, h in ((-4, -11, -3, 3, 3), (0, -10, -1, 4, 2), (-2, -10, 1, 3, 2), (1, -12, -3, 2, 4), (-5, -8, 1, 1, 4), (4, -7, -2, 1, 3)):
        b.box("head", (x, y, z), (w, h, 3), soot, rough=.3)
    # sticks of dynamite across his chest, with their fuses
    for x in (-4, -2, 0, 2):
        b.box("body", (x, 3, -3.6), (2, 6, 2), (188, 40, 34), band(3, (60, 44, 30)))
        b.box("body", (x + .5, 1.5, -3), (1, 2, 1), (210, 200, 160), lambda s, x_, y, w, h: (255, 150, 30) if y == 0 else None)
    b.box("body", (-4.5, 9, -2.6), (9, 2, 5), (72, 52, 34))
    b.box("body", (-3.5, 2, 2), (7, 9, 4), (108, 84, 52), lambda s, x, y, w, h: (188, 40, 34) if s == "top" and (x + y) % 2 else None)
    return b


def varga():
    coat, red = (84, 94, 112), (158, 30, 34)
    b = Boss(44, skin=(198, 148, 116), hair=(206, 204, 198), beard=0, coat=coat, shirt=(200, 196, 186), trousers=(52, 58, 72), boots=(18, 16, 18), open_coat=False, gloves=(214, 210, 202))
    for y in (2, 4, 6, 8):
        for x in (2, 5):
            b.paint("jacket", "front", x, y, 1, 1, GOLD)
    b.paint("jacket", "front", 0, 2, 2, 1, red)
    b.paint("jacket", "front", 0, 3, 2, 1, GOLD)
    b.paint("jacket", "front", 0, 10, 8, 1, (150, 120, 52))
    for part in ("right_pants", "left_pants"):
        b.paint(part, "right" if part == "right_pants" else "left", 1, 0, 2, 9, red)
    peaked_cap(b, coat, red)
    b.box("head", (-3.5, -2.8, -4.8), (7, 1, 1), (222, 220, 214))
    for arm, x in (("right_arm", -4.2), ("left_arm", -1.8)):
        b.box(arm, (x, -3, -3), (6, 1, 6), GOLD)
        for z in (-3, -1, 1):
            b.box(arm, (x if arm == "right_arm" else x + 5, -2, z), (1, 2, 1), GOLD)
    coat_tails(b, coat, 9, red)
    # the sash over his chest
    for i in range(5):
        b.box("body", (-4 + 1.6 * i, i * 2, -2.7), (2, 2, 1), red)
    return b


def conductor():
    navy = (30, 40, 78)
    b = Boss(49, skin=(218, 190, 176), hair=(150, 148, 144), beard=0, coat=navy, shirt=WHITE, trousers=(24, 30, 56), boots=(14, 14, 16), open_coat=False, gloves=(232, 230, 224))
    for y in (2, 4, 6, 8):
        b.paint("jacket", "front", 2, y, 1, 1, GOLD)
        b.paint("jacket", "front", 5, y, 1, 1, GOLD)
    b.paint("jacket", "front", 3, 0, 2, 2, WHITE)
    b.paint("jacket", "front", 3, 2, 2, 2, (150, 26, 30))
    for part in ("right_sleeve", "left_sleeve"):
        for side in ("front", "back", "right", "left"):
            b.paint(part, side, 0, 7, 4, 1, GOLD)
    peaked_cap(b, navy, (176, 32, 34))
    # the green lens over one eye, and his mustache
    b.box("head", (-3.5, -5, -5.5), (3, 3, 2), BLACK, lambda s, x, y, w, h: (96, 255, 128) if s == "front" and x == 1 and y == 1 else None)
    b.box("head", (-3, -2.5, -4.7), (6, 1, 1), (140, 138, 134))
    coat_tails(b, navy, 9, GOLD)
    # the ticket bag on its strap, and the punch at his belt
    b.box("body", (2.5, 9, -4.2), (4, 5, 2), (112, 74, 40), lambda s, x, y, w, h: GOLD if s == "front" and y == 1 and x in (1, 2) else None)
    for i in range(5):
        b.box("body", (-4 + 1.6 * i, i * 2, -2.7), (2, 2, 1), (112, 74, 40))
    b.box("body", (-5, 10, -3.5), (2, 4, 1), (184, 188, 194))
    return b


# the snipers: no side, only a suit of rags to lie unseen in, each in the colors they picked
GHILLIE = [((62, 74, 40), (44, 52, 28), (104, 94, 56)), ((146, 122, 72), (112, 92, 52), (176, 154, 96)), ((92, 92, 88), (64, 66, 64), (126, 118, 102))]


def hunter(which):
    base, deep, light = GHILLIE[which]
    b = Boss(61 + which, skin=(188, 148, 118), hair=deep, beard=0, coat=base, shirt=deep, trousers=base, boots=(40, 34, 26), open_coat=False, gloves=deep)
    # paint across the face
    for x, y in ((0, 3), (1, 3), (2, 4), (5, 5), (6, 5), (7, 4), (0, 6), (3, 5)):
        b.paint("head", "front", x, y, 1, 1, deep)
    for part in ("jacket", "right_sleeve", "left_sleeve", "right_pants", "left_pants"):
        for side in ("front", "back", "right", "left"):
            u, v, w, h = face(part, side)
            for y in range(h):
                for x in range(w):
                    if b.rng.random() < .35:
                        b.skin.dot(part, side, x, y, light if b.rng.random() < .5 else deep, .1)
    # strips hang ragged: every other texel of their lower ends is missing
    rags = lambda side, x, y, w, h: False if y == h - 1 and x % 2 else (light if (x * 3 + y) % 4 == 0 else deep if (x + y * 2) % 5 == 0 else None)
    b.box("head", (-4.8, -9.5, -4.8), (10, 2, 10), base, rags)
    b.box("head", (-5.4, -8, -4), (1, 10, 9), base, rags)
    b.box("head", (4.4, -8, -4), (1, 10, 9), base, rags)
    b.box("head", (-5, -8, 4.2), (10, 14, 1), base, rags)
    b.box("body", (-5.5, -.5, 2.2), (11, 16, 1), deep, rags)
    for arm, x in (("right_arm", -4), ("left_arm", -1.8)):
        b.box(arm, (x, -3, -3), (6, 4, 6), base, rags)
    for leg, x in (("right_leg", -2.6), ("left_leg", -2.4)):
        b.box(leg, (x, 1, -2.5), (5, 6, 5), base, rags)
    return b


BOSSES = {f.__name__: f for f in (foreman, jack, ruth, dean, widow, sexton, powderman, varga, conductor)}

if __name__ == "__main__":
    for name, make in BOSSES.items():
        boss = make()
        boss.image.save(ASSETS / f"textures/entity/{name}/1.png")
        out = ASSETS / f"boss_parts/{name}.json"
        out.parent.mkdir(exist_ok=True)
        # the women have the narrow arms
        out.write_text(json.dumps({"slim": name in ("widow", "ruth"), "boxes": boss.parts}) + "\n", encoding="utf-8", newline="\n")
        print(name, len(boss.parts), "boxes, texture used to row", boss.v + boss.shelf)
    out = ASSETS / "textures/entity/hunter"
    out.mkdir(parents=True, exist_ok=True)
    for which in range(len(GHILLIE)):
        boss = hunter(which)
        boss.image.save(out / f"{which + 1}.png")
    (ASSETS / "boss_parts/hunter.json").write_text(json.dumps({"slim": False, "boxes": boss.parts}) + "\n", encoding="utf-8", newline="\n")
