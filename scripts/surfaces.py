"""64 x 64 textures that tile, for the maps' walls, floors, ground and plants. Everything is seeded by name: the same bytes every run."""
import random
import zlib

import numpy as np
from PIL import Image, ImageDraw

N = 64


def rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()))


def noise(r, cells):
    """Smooth noise from -1 to 1 that wraps around."""
    grid = r.uniform(-1, 1, (cells, cells))
    at = np.arange(N) * cells / N
    i = at.astype(int)
    f = at - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    top = grid[i][:, i] * (1 - f) + grid[i][:, j] * f
    low = grid[j][:, i] * (1 - f) + grid[j][:, j] * f
    return top * (1 - f)[:, None] + low * f[:, None]


def fbm(r, cells=(4, 8, 16, 32)):
    total = sum(noise(r, c) / (k + 1) for k, c in enumerate(cells))
    return total / np.abs(total).max()


class Surface:
    def __init__(self, name, color, grain=5, blotch=8):
        self.r = rng(name)
        self.py = random.Random(name)
        base = np.ones((N, N, 3)) * np.array(color, float)
        self.a = base + self.r.normal(0, grain, (N, N))[..., None] + (fbm(self.r) * blotch)[..., None]
        self.alpha = np.full((N, N), 255.0)

    def add(self, mask, amount):
        self.a += (mask * amount)[..., None]
        return self

    def blend(self, mask, color):
        mask = np.clip(mask, 0, 1)[..., None]
        self.a = self.a * (1 - mask) + (np.array(color, float) + self.r.normal(0, 4, (N, N))[..., None]) * mask
        return self

    def stains(self, color, start=0.35, cells=(3, 6, 12, 24), strength=0.8):
        return self.blend((fbm(self.r, cells) - start) * 3 * strength, color)

    def streaks(self, color, count=7, strength=0.6):
        """Runs of rust or dirt down a wall; they wrap so that walls of any height work."""
        m = np.zeros((N, N))
        for _ in range(count):
            x, top, long = self.py.randrange(N), self.py.randrange(N), self.py.randint(14, 44)
            for y in range(long):
                m[(top + y) % N, x] = max(m[(top + y) % N, x], 1 - y / long)
                m[(top + y) % N, (x + 1) % N] = max(m[(top + y) % N, (x + 1) % N], 0.6 - y / long)
        return self.blend(m * strength, color)

    def crack(self, count=2, long=46, dark=-46):
        for _ in range(count):
            x, y = self.py.randrange(N), self.py.randrange(N)
            dx, dy = self.py.choice([(1, 0), (0, 1), (-1, 0), (0, -1)])
            for _ in range(long):
                self.a[y % N, x % N] += dark
                self.a[(y + 1) % N, (x + 1) % N] += 14
                if self.py.random() < 0.35:
                    x += self.py.choice((-1, 1)) if dx == 0 else 0
                    y += self.py.choice((-1, 1)) if dy == 0 else 0
                x += dx
                y += dy
                if self.py.random() < 0.06:
                    dx, dy = self.py.choice([(dy, dx), (-dy, -dx)])
        return self

    def grid(self, w, h, offset=0, joint=(60, 58, 55), light=14, vary=9):
        """Bricks or tiles w x h with a joint of one texel."""
        for row in range(N // h):
            shift = (row % 2) * offset
            for col in range(N // w):
                tone = self.py.uniform(-vary, vary)
                for y in range(row * h, row * h + h):
                    for x0 in range(col * w, col * w + w):
                        x = (x0 + shift) % N
                        if y == row * h + h - 1 or x0 == col * w + w - 1:
                            self.a[y, x] = np.array(joint) + self.py.uniform(-6, 6)
                        else:
                            self.a[y, x] += tone + (light if y == row * h or x0 == col * w else 0) - (light if y == row * h + h - 2 or x0 == col * w + w - 2 else 0)
        return self

    def holes(self, count, color, size=(1, 3)):
        for _ in range(count):
            x, y, s = self.py.randrange(N), self.py.randrange(N), self.py.randint(*size)
            for i in range(s):
                for j in range(s):
                    self.a[(y + j) % N, (x + i) % N] = np.array(color) + self.py.uniform(-5, 5)
            for i in range(s):
                self.a[(y + s) % N, (x + i) % N] += 18
        return self

    def ribs(self, pitch=8):
        x = np.arange(N) % pitch
        wave = np.select([x == 0, x == 1, x == 2, x == 5, x == 6, x == 7], [6, 24, 12, -16, -30, -14], 0)
        self.a += np.tile(wave, (N, 1))[..., None]
        return self

    def image(self):
        out = np.dstack([np.clip(self.a, 0, 255), np.clip(self.alpha, 0, 255)]).astype(np.uint8)
        return Image.fromarray(out, "RGBA")


CONCRETE, RUST, DIRT, MOSS = (132, 130, 124), (122, 66, 36), (84, 74, 62), (76, 88, 48)


def concrete(n):
    return Surface(n, CONCRETE, 5, 9).holes(9, (92, 90, 86), (1, 2)).stains((112, 108, 100), 0.2)


def brick(n, color=(128, 74, 58)):
    return Surface(n, color, 7, 7).grid(16, 8, 8, (112, 104, 94), 10, 16).stains((92, 56, 46), 0.35)


def corrugated(n, color, rust=0.55, streaks=4):
    s = Surface(n, color, 3, 5).ribs()
    s.stains(RUST, rust, strength=0.35 if rust > 0 else 0.6).streaks(RUST, streaks)
    for x in range(4, N, 16):
        s.a[2:4, x:x + 2] = (60, 58, 56)
    return s


def conex(n, color):
    """The wall of a shipping container: deep square ribs from top to bottom."""
    s = Surface(n, color, 3, 5)
    x = np.arange(N) % 16
    s.a += np.select([x < 6, x == 6, x == 7, x < 14, x == 14], [8, -26, -34, -14, 22], 14)[None, :, None]
    return s.stains(RUST, .62, strength=.6).streaks(RUST, 5, .55).streaks(DIRT, 4, .3)


def conex_door(n, color):
    """One leaf of its doors: two bars that lock at both ends."""
    s = Surface(n, color, 3, 5).stains(RUST, .66, strength=.6)
    s.a[:, [0, 63]] -= 44
    s.a[:, 1] += 16
    for at in (18, 42):
        s.a[:, at:at + 4] = np.array((132, 134, 132), float) + np.array([12, 4, -8, -40])[None, :, None]
        for y in (10, 50):
            s.a[y:y + 5, at - 3:at + 7] = np.array((88, 90, 90), float) + np.linspace(14, -24, 5)[:, None, None]
    s.a[30:33, 22:36] = (120, 122, 120)
    s.a[33, 22:36] = (58, 58, 58)
    return s.streaks(RUST, 4, .6)


def asphalt(n):
    return Surface(n, (62, 62, 64), 9, 7).holes(60, (88, 87, 86), (1, 1)).holes(30, (44, 44, 46), (1, 1))


def tiles(n, color):
    return Surface(n, color, 3, 4).grid(16, 16, 0, (104, 100, 92), 7, 5).stains((150, 138, 112), 0.35, strength=0.5)


def plate(n, color):
    s = Surface(n, color, 5, 8)
    s.a[[0, 32]] -= 34
    s.a[[1, 33]] += 16
    s.a[:, 0] -= 30
    s.a[:, 1] += 14
    for y in (4, 27, 36, 59):
        for x in range(5, N, 11):
            s.a[y:y + 2, x:x + 2] += 24
            s.a[y + 2, x:x + 2] -= 30
    return s


def treads(n):
    s = Surface(n, (108, 110, 110), 4, 6)
    for y in range(0, N, 8):
        for x in range(0, N, 8):
            flip = (x + y) // 8 % 2
            for k in range(5):
                px, py = (x + 1 + k, y + 5 - k) if flip else (x + 1 + k, y + 1 + k)
                s.a[py % N, px % N] += 34
                s.a[(py + 1) % N, px % N] -= 26
    return s.stains(RUST, 0.45).stains((70, 68, 64), 0.4)


def wood(n, color=(126, 100, 70), planks=16):
    s = Surface(n, color, 4, 4)
    lines = np.repeat(s.r.normal(0, 8, (N, 1)), N, axis=1)
    s.a += lines[..., None]
    s.a[::planks] -= 40
    s.a[1::planks] += 14
    return s.stains((92, 80, 66), 0.35)


def turf(n):
    s = Surface(n, (112, 102, 66), 9, 12).stains((90, 84, 50), 0.15)
    for _ in range(260):
        x, y, c = s.py.randrange(N), s.py.randrange(N), s.py.choice([(140, 128, 84), (96, 92, 54), (78, 72, 44), (122, 116, 70)])
        for k in range(s.py.randint(2, 4)):
            s.a[(y - k) % N, (x + (k // 2) * s.py.choice((-1, 1))) % N] = c
    return s


def ballast(n):
    s = Surface(n, (74, 70, 66), 5, 5)
    for _ in range(190):
        x, y, w, h = s.py.randrange(N), s.py.randrange(N), s.py.randint(3, 6), s.py.randint(3, 5)
        tone = s.py.uniform(78, 138)
        for i in range(w):
            for j in range(h):
                if (i in (0, w - 1)) and (j in (0, h - 1)):
                    continue
                s.a[(y + j) % N, (x + i) % N] = np.array((tone, tone * .97, tone * .92)) + (16 if j == 0 else -22 if j == h - 1 else 0)
    return s


def rock(n, color=(112, 108, 102)):
    """Layers that lie almost flat, with ledges that catch the light."""
    s = Surface(n, color, 6, 14)
    wave = np.round(noise(s.r, 4) * 3).astype(int)
    y = (np.arange(N)[:, None] + wave) % N
    for at in sorted(s.py.sample(range(0, N, 4), 7)):
        s.a[y == at] -= 34
        s.a[y == (at + 1) % N] += 20
    return s.stains((92, 86, 78), 0.3, strength=0.5).crack(3, 26, -34)


def cut_stone(n):
    """Limestone as the saws left it: smooth, with the marks of the drills."""
    s = Surface(n, (170, 158, 132), 4, 9)
    for x in range(4, N, 16):
        s.a[:, x] -= 24
        s.a[:, x + 1] += 12
    return s.stains((146, 128, 98), 0.25, strength=0.5).streaks((126, 104, 76), 4, 0.4)


def cobbles(n, base, low, high, sizes=(6, 10)):
    """Round stones in sand or mortar."""
    s = Surface(n, base, 5, 5)
    for gy in range(0, N, 8):
        for gx in range(0, N, 8):
            w, h = s.py.randint(*sizes) - 1, s.py.randint(*sizes) - 2
            w, h = min(w, 8), min(h, 7)
            x, y, tone = gx + (gy // 8 % 2) * 4 + s.py.randint(0, 1), gy + s.py.randint(0, 1), s.py.uniform(low, high)
            for i in range(w):
                for j in range(h):
                    if i in (0, w - 1) and j in (0, h - 1):
                        continue
                    s.a[(y + j) % N, (x + i) % N] = np.array((tone, tone * .97, tone * .9)) + (14 if j == 0 else -20 if j == h - 1 else 0) + s.py.uniform(-4, 4)
    return s


def roof_tiles(n):
    s = Surface(n, (134, 78, 56), 6, 10)
    for row in range(8):
        for x in range(N):
            c = (x + row % 2 * 4) % 8
            s.a[row * 8:row * 8 + 8, x] += (-26, -4, 10, 16, 12, 4, -8, -18)[c]
        s.a[row * 8 + 7] -= 30
        s.a[row * 8] += 12
    return s.stains((88, 62, 52), 0.3, strength=0.6).stains(MOSS, 0.6, strength=0.6)


def hull(n):
    s = plate(n, (116, 56, 46))
    return s.stains((92, 48, 32), 0.2).streaks((146, 96, 62), 5, 0.5)


def needles(n):
    """Twigs with needles, and holes between them."""
    s = Surface(n, (58, 70, 44), 7, 12)
    s.alpha[:] = 0
    for _ in range(480):
        x, y, d, tone = s.py.randrange(N), s.py.randrange(N), s.py.choice((-1, 1)), s.py.uniform(-16, 22)
        for k in range(s.py.randint(4, 8)):
            at = (y + k // 2) % N, (x + k * d) % N
            s.alpha[at] = 255
            s.a[at] = np.array((60, 74, 46)) + tone - k * 2
    return s


def leaves(n, colors, holes=.24):
    """Small leaves in clumps; {@code holes} of it can be seen through."""
    s = Surface(n, colors[0], 6, 10)
    s.a *= .55
    for _ in range(300):
        x, y, tone = s.py.randrange(N), s.py.randrange(N), s.py.uniform(-14, 16)
        c = np.array(s.py.choice(colors), float) + tone
        for a, b, k in ((0, 0, 8), (1, 0, 0), (0, 1, 0), (1, 1, -12), (2, 1, -20), (1, 2, -20)):
            s.a[(y + b) % N, (x + a) % N] = c + k
    if holes:
        field = fbm(s.r, (8, 16, 32))
        s.alpha[field > np.quantile(field, 1 - holes)] = 0
    return s


CUBES = {
    "bush": (2, lambda n: leaves(n, [(78, 86, 46), (66, 74, 40), (96, 98, 54)])),
    "hedge": (2, lambda n: leaves(n, [(62, 74, 42), (54, 66, 38), (74, 84, 48)], .07)),
    "autumn_leaves": (3, lambda n: leaves(n, [(150, 108, 48), (132, 88, 42), (120, 104, 52), (146, 82, 40)], .3)),
    "green_leaves": (2, lambda n: leaves(n, [(84, 92, 48), (72, 82, 42), (104, 100, 52)], .3)),
    # name: (variants, maker)
    "stained_concrete": (3, concrete),
    "cracked_concrete": (2, lambda n: concrete(n).crack(3).holes(5, (100, 96, 90), (2, 4))),
    "mossy_concrete": (2, lambda n: concrete(n).stains(MOSS, 0.12).crack(1)),
    "oily_concrete": (2, lambda n: concrete(n).stains((66, 63, 60), 0.0, strength=0.3)),
    "factory_brick": (3, brick),
    "cracked_factory_brick": (2, lambda n: brick(n).crack(3, 40).holes(12, (74, 50, 42), (2, 5))),
    "painted_brick": (2, lambda n: brick(n, (104, 118, 98)).stains((122, 84, 70), 0.5, strength=0.45).streaks(DIRT, 3, 0.4)),
    "whitewashed_brick": (2, lambda n: brick(n, (176, 172, 158)).stains((136, 96, 80), 0.5, strength=0.5).streaks(DIRT, 5, 0.4)),
    "wall_tiles": (2, lambda n: tiles(n, (184, 184, 172)).streaks(DIRT, 4, 0.35)),
    "floor_tiles": (2, lambda n: tiles(n, (130, 122, 108)).stains(DIRT, 0.25).crack(1)),
    "cracked_floor_tiles": (2, lambda n: tiles(n, (130, 122, 108)).stains(DIRT, 0.1).crack(4).holes(14, (88, 82, 74), (2, 6))),
    "asphalt": (3, asphalt),
    "cracked_asphalt": (2, lambda n: asphalt(n).crack(4, 60, -30).stains((92, 88, 74), 0.5)),
    "packed_dirt": (3, lambda n: Surface(n, (104, 88, 68), 8, 12).holes(26, (128, 116, 98), (1, 3)).holes(22, (80, 66, 50), (1, 2))),
    "dead_turf": (3, turf),
    "ballast": (3, ballast),
    "corrugated_metal": (2, lambda n: corrugated(n, (134, 140, 140))),
    "blue_corrugated_metal": (2, lambda n: corrugated(n, (76, 98, 112), 0.4, 6)),
    "rusted_corrugated_metal": (2, lambda n: corrugated(n, (128, 104, 88), -0.05, 10)),
    "red_conex": (2, lambda n: conex(n, (136, 62, 48))),
    "red_conex_door": (1, lambda n: conex_door(n, (136, 62, 48))),
    "blue_conex": (2, lambda n: conex(n, (56, 88, 118))),
    "blue_conex_door": (1, lambda n: conex_door(n, (56, 88, 118))),
    "green_conex": (2, lambda n: conex(n, (72, 98, 76))),
    "green_conex_door": (1, lambda n: conex_door(n, (72, 98, 76))),
    "gray_conex": (2, lambda n: conex(n, (142, 144, 138))),
    "gray_conex_door": (1, lambda n: conex_door(n, (142, 144, 138))),
    "steel_plate": (2, lambda n: plate(n, (104, 108, 108)).streaks(RUST, 4)),
    "rusted_plate": (2, lambda n: plate(n, (122, 82, 58)).stains((92, 50, 30), 0.1).stains((104, 104, 102), 0.55)),
    "diamond_plate": (2, treads),
    "roof_felt": (2, lambda n: Surface(n, (58, 56, 54), 6, 8).holes(50, (76, 74, 70), (1, 1)).crack(1, 60, -16).stains((82, 80, 70), 0.45)),
    "office_plaster": (2, lambda n: Surface(n, (176, 166, 140), 3, 7).stains((150, 132, 100), 0.35).crack(1, 30, -28).streaks(DIRT, 3, 0.3)),
    "ceiling_panel": (2, lambda n: tiles(n, (176, 174, 164)).stains((136, 112, 78), 0.45).holes(60, (140, 138, 130), (1, 1))),
    "cliff_rock": (3, rock),
    "mossy_cliff_rock": (2, lambda n: rock(n).stains(MOSS, 0.05).stains((96, 88, 58), 0.45)),
    "cut_stone": (3, cut_stone),
    "scorched_earth": (3, lambda n: Surface(n, (50, 44, 38), 8, 14).stains((28, 26, 25), 0.05).stains((92, 82, 62), 0.55).holes(26, (112, 104, 94), (1, 2))),
    "tent_canvas": (2, lambda n: Surface(n, (92, 96, 68), 4, 6).streaks((66, 66, 48), 5, 0.4).stains((112, 108, 80), 0.4)),
    "shingle": (3, lambda n: cobbles(n, (112, 104, 92), 96, 156)),
    "mud": (2, lambda n: Surface(n, (78, 66, 52), 5, 12).stains((58, 50, 42), 0.1).holes(16, (62, 54, 44), (1, 3))),
    "cobbled_street": (3, lambda n: cobbles(n, (66, 63, 58), 88, 126, (8, 10))),
    "town_stone": (2, lambda n: Surface(n, (138, 128, 110), 6, 10).grid(32, 16, 16, (94, 88, 78), 8, 14).stains((108, 100, 84), 0.3, strength=0.6)),
    "ochre_plaster": (2, lambda n: Surface(n, (178, 146, 92), 4, 8).stains((146, 116, 76), 0.3).crack(1, 34, -30).streaks(DIRT, 4, 0.35)),
    "rose_plaster": (2, lambda n: Surface(n, (164, 120, 102), 4, 8).stains((134, 100, 86), 0.3).crack(1, 34, -30).streaks(DIRT, 4, 0.35)),
    "roof_tiles": (2, roof_tiles),
    "weathered_planks": (2, lambda n: wood(n, (122, 114, 102), 16).stains((88, 82, 74), 0.3)),
    "hull_plate": (2, hull),
    "metro_tiles": (2, lambda n: Surface(n, (190, 186, 168), 3, 4).grid(16, 8, 8, (128, 122, 108), 8, 6).streaks(DIRT, 5, 0.4)),
    "green_metro_tiles": (2, lambda n: Surface(n, (72, 104, 90), 3, 5).grid(16, 8, 8, (56, 66, 58), 10, 8).streaks(DIRT, 3, 0.3)),
    "platform_edge": (2, lambda n: Surface(n, (186, 156, 74), 5, 8).grid(8, 8, 0, (130, 108, 58), 12, 6).stains(DIRT, 0.25)),
    "pine_needles": (2, needles),
    "wood_floor": (2, lambda n: wood(n, (112, 84, 58), 8).stains((74, 60, 46), 0.3)),
    # Modern downtown architectural & streetscape palette
    "granite_paver": (2, lambda n: Surface(n, (166, 164, 156), 3, 5).grid(16, 16, 8, (124, 122, 116), 6, 6).stains((150, 148, 140), 0.55, strength=0.25)),
    "limestone_curb": (2, lambda n: Surface(n, (196, 192, 182), 3, 4).grid(32, 16, 0, (154, 150, 142), 5, 4)),
    "dark_asphalt": (3, lambda n: Surface(n, (50, 52, 56), 4, 5).holes(28, (38, 40, 44), (1, 1)).stains((62, 64, 68), 0.45, strength=0.3)),
    "lane_stripe": (1, lambda n: Surface(n, (224, 222, 212), 2, 3)),
    "yellow_stripe": (1, lambda n: Surface(n, (212, 174, 66), 2, 3)),
    "curtain_glass_teal": (2, lambda n: _curtain_glass(n, (76, 124, 138), (118, 168, 180), (42, 50, 56))),
    "curtain_glass_blue": (2, lambda n: _curtain_glass(n, (66, 98, 136), (114, 148, 186), (38, 44, 52))),
    "curtain_glass_smoke": (2, lambda n: _curtain_glass(n, (54, 60, 66), (92, 102, 112), (30, 34, 38))),
    "architectural_white": (2, lambda n: Surface(n, (214, 212, 206), 2, 4).grid(32, 32, 0, (176, 174, 168), 4, 3)),
    "limestone_panel": (2, lambda n: Surface(n, (198, 184, 156), 3, 5).grid(32, 16, 16, (158, 146, 122), 4, 5)),
    "sandstone_panel": (2, lambda n: Surface(n, (182, 160, 128), 3, 5).grid(32, 16, 16, (142, 124, 98), 4, 5)),
    "charcoal_cladding": (2, lambda n: Surface(n, (56, 60, 66), 2, 4).grid(32, 16, 0, (36, 38, 44), 4, 3)),
    "slate_panel": (2, lambda n: Surface(n, (104, 116, 128), 2, 4).grid(32, 16, 0, (74, 84, 96), 4, 4)),
    "timber_slats": (2, lambda n: _timber_slats(n)),
    "roof_gravel": (2, lambda n: Surface(n, (134, 136, 138), 6, 7).grid(32, 32, 0, (106, 108, 112), 2, 3).holes(34, (112, 114, 116), (1, 1))),
    "accent_teal": (1, lambda n: Surface(n, (54, 126, 128), 2, 3).grid(32, 32, 0, (38, 92, 96), 3, 2)),
    "accent_navy": (1, lambda n: Surface(n, (44, 64, 96), 2, 3).grid(32, 32, 0, (30, 46, 70), 3, 2)),
    "accent_amber": (1, lambda n: Surface(n, (198, 142, 56), 2, 3).grid(32, 32, 0, (154, 108, 40), 3, 2)),
    "accent_coral": (1, lambda n: Surface(n, (176, 92, 74), 2, 3).grid(32, 32, 0, (138, 68, 54), 3, 2)),
    "ornamental_grass": (2, lambda n: Surface(n, (66, 110, 56), 6, 9).holes(24, (50, 86, 44), (1, 2)).holes(16, (86, 128, 66), (1, 2))),
    "lush_leaves": (2, lambda n: leaves(n, [(54, 104, 48), (44, 88, 40), (72, 124, 58), (82, 132, 64)], .22)),
    "maple_leaves": (2, lambda n: leaves(n, [(186, 110, 44), (164, 84, 38), (206, 138, 52), (176, 96, 42)], .22)),
    "lush_hedge": (2, lambda n: leaves(n, [(46, 86, 42), (38, 72, 34), (60, 102, 50)], .06)),
}


def _curtain_glass(n, base, highlight, mullion):
    """Architectural curtain-wall glass panel with crisp anodized mullions and diagonal sky reflection."""
    s = Surface(n, base, 2, 4)
    yy, xx = np.mgrid[:N, :N]
    # Subtle sky reflection band diagonally across each pane
    diag = ((xx + yy) % 32).astype(float)
    sheen = np.clip(1.0 - np.abs(diag - 10.0) / 7.0, 0.0, 1.0) * 0.42
    s.blend(sheen, highlight)
    # Horizontal & vertical mullions creating a sleek 2x2 architectural curtain wall grid
    for k in (0, 31, 32, 63):
        s.a[k, :] = mullion
        s.a[:, k] = mullion
    # Subtle secondary horizontal transom at quarter height
    s.a[16, :] = np.array(mullion) * 0.8 + np.array(base) * 0.2
    s.a[48, :] = np.array(mullion) * 0.8 + np.array(base) * 0.2
    # Crisp glass inner edge highlight
    for k in (1, 33):
        s.a[k, 1:63] = np.minimum(255, s.a[k, 1:63] + 18)
    return s


def _timber_slats(n):
    """Modern vertical architectural cedar/oak wood slats with dark shadow reveals."""
    s = Surface(n, (148, 104, 68), 3, 6)
    for x in range(N):
        slot = x % 8
        if slot == 0:
            s.a[:, x] = (54, 38, 26)
        elif slot == 1:
            s.a[:, x] += 14
        elif slot == 7:
            s.a[:, x] -= 14
        else:
            # Fine vertical grain variation per slat
            slat_id = x // 8
            s.a[:, x] += ((slat_id * 17) % 13) - 6
    return s


def blank():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))


def blade(d, r, x, height, colors, lean=8, width=2):
    """One stem from the ground, bent to a side."""
    side, bend = r.choice((-1, 1)), r.uniform(0.2, 1) * lean
    for y in range(height):
        t = y / height
        px = round(x + side * bend * t * t)
        w = width if t < 0.6 else 1
        c = r.choice(colors)
        d.rectangle([px, 63 - y, px + w - 1, 63 - y], fill=c + (255,))
    return round(x + side * bend), 63 - height


def grass(name, count, heights, colors, heads=None):
    r, im = random.Random(name), blank()
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = blade(d, r, r.randint(8, 54), r.randint(*heights), colors)
        if heads and r.random() < 0.6:
            d.rectangle([x - 1, y - 4, x + 1, y + 1], fill=r.choice(heads) + (255,))
    return im


def twigs(name, colors, count, long, leaves=None, thorns=False):
    r, im = random.Random(name), blank()
    d = ImageDraw.Draw(im)

    def grow(x, y, angle, left, width):
        while left > 0:
            nx, ny = x + np.cos(angle) * 2, y - np.sin(angle) * 2
            d.line([x, y, nx, ny], fill=r.choice(colors) + (255,), width=width)
            if thorns and r.random() < 0.35:
                d.point((nx + r.choice((-2, 2)), ny - 1), fill=(150, 130, 100, 255))
            if leaves and r.random() < 0.3:
                d.rectangle([nx - 1, ny - 1, nx + 1, ny + 1], fill=r.choice(leaves) + (255,))
            x, y, left = nx, ny, left - 2
            angle += r.uniform(-0.25, 0.25)
            if r.random() < 0.16 and left > 6:
                grow(x, y, angle + r.choice((-0.8, 0.8)), left * 0.6, 1)
            if not (2 < x < 61 and y > 2):
                break
    for _ in range(count):
        grow(r.uniform(26, 38), 63, r.uniform(0.7, 2.4), r.uniform(*long), 2)
    return im


def ivy(name):
    r, im = random.Random(name), blank()
    d = ImageDraw.Draw(im)
    for _ in range(7):
        x = r.uniform(4, 60)
        for y in range(64):
            x += r.uniform(-0.7, 0.7)
            d.point((x % 64, y), fill=(74, 62, 42, 255))
            if r.random() < 0.5:
                c = r.choice([(70, 84, 42), (56, 70, 36), (92, 98, 50), (112, 94, 50)])
                lx, ly = (x + r.choice((-4, -2, 1, 3))) % 62, y - 1
                d.rectangle([lx, ly, lx + 2, ly + 2], fill=c + (255,))
                d.point((lx + 1, ly + 3), fill=c + (255,))
                d.point((lx, ly), fill=tuple(v + 18 for v in c) + (255,))
    return im


PLANTS = {
    "nettles": lambda n: twigs(n, [(72, 84, 44), (84, 94, 50)], 13, (30, 52), [(82, 98, 48), (68, 84, 42), (94, 104, 58)]),
    "thistles": lambda n: grass(n, 26, (28, 56), [(94, 102, 62), (112, 110, 72), (82, 90, 54)], [(122, 84, 112), (138, 102, 124)]),
    "ferns": lambda n: twigs(n, [(74, 88, 48), (88, 98, 54)], 14, (26, 42), [(84, 102, 52), (72, 92, 46), (100, 108, 60)]),
    "dead_grass": lambda n: grass(n, 46, (14, 36), [(150, 134, 88), (128, 112, 70), (166, 150, 104)]),
    "tall_dead_grass": lambda n: grass(n, 40, (34, 60), [(150, 134, 88), (120, 106, 66), (170, 154, 108)], [(134, 104, 66), (116, 90, 58)]),
    "weeds": lambda n: grass(n, 38, (10, 30), [(88, 100, 50), (74, 84, 42), (108, 112, 60)], [(150, 146, 96), (92, 104, 52)]),
    "brambles": lambda n: twigs(n, [(92, 66, 50), (74, 54, 42), (106, 76, 58)], 11, (44, 80), [(72, 82, 44), (96, 78, 44)], True),
    "reeds": lambda n: grass(n, 34, (40, 62), [(112, 116, 66), (96, 100, 56), (138, 128, 82)], [(96, 66, 44), (80, 54, 38)]),
    "dry_fern": lambda n: twigs(n, [(116, 92, 56), (98, 80, 48)], 12, (24, 40), [(130, 104, 62), (112, 98, 56), (92, 88, 48)]),
    "bare_shrub": lambda n: twigs(n, [(104, 88, 70), (84, 70, 56), (120, 104, 84)], 9, (40, 66)),
}


def lattice(kind):
    """Textures with holes: 64 x 64, drawn flat."""
    im = blank()
    d = ImageDraw.Draw(im)
    r = random.Random(kind)
    if kind in ("concrete_panel", "sheet", "boards"):
        name = {"concrete_panel": "stained_concrete", "sheet": "rusted_corrugated_metal", "boards": "weathered_planks"}[kind]
        a = np.array(CUBES[name][1](f"fence {kind}").image().convert("RGBA"))
        if kind == "concrete_panel":
            # precast slabs lying on each other between two posts
            for y in range(0, 64, 16):
                a[y, :, :3] = a[y, :, :3] * .55
                a[y + 1, :, :3] = np.minimum(255, a[y + 1, :, :3] * 1.14)
        elif kind == "boards":
            a = np.array(Image.fromarray(a).transpose(Image.Transpose.ROTATE_90))
            for x in range(0, 64, 11):
                a[:, x, 3] = 0
                a[:r.randint(0, 5), x:x + 11, 3] = 0
            a[[14, 50], :, :3] = a[[14, 50], :, :3] // 2
        return Image.fromarray(a)
    if kind == "razor":
        for k in range(5):
            cx = 6 + k * 13
            for t in range(120):
                at = t / 120 * 2 * np.pi
                x, y = int(cx + 9 * np.cos(at)), int(36 + 20 * np.sin(at))
                v = r.randint(128, 172)
                im.putpixel((x % 64, y), (v, v, v, 255))
                if t % 12 == 0:
                    for d_ in (-1, 1):
                        im.putpixel(((x + d_) % 64, min(63, max(0, y + d_))), (190, 190, 188, 255))
        return im
    if kind == "torn_chain":
        im = lattice("chain_link")
        a = np.array(im)
        yy, xx = np.mgrid[:64, :64]
        hole = ((xx - 34) / 19) ** 2 + ((yy - 42) / 24) ** 2 + np.random.default_rng(4).normal(0, .1, (64, 64)) < 1
        a[hole] = 0
        return Image.fromarray(a)
    if kind == "chain_link":
        for y in range(64):
            for x in range(64):
                if (x + y) % 8 == 0 or (x - y) % 8 == 0:
                    v = r.randint(112, 150)
                    im.putpixel((x, y), ((v, v, v) if r.random() > 0.12 else (120, 76, 48)) + (255,))
        d.rectangle([0, 0, 63, 1], fill=(120, 122, 122, 255))
    elif kind == "grating":
        for i in range(0, 64, 4):
            v = r.randint(84, 108)
            d.line([i, 0, i, 63], fill=(v, v, v - 4, 255))
        for i in range(0, 64, 16):
            d.rectangle([0, i, 63, i + 1], fill=(78, 78, 76, 255))
        px = im.load()
        for _ in range(500):
            x, y = r.randrange(64), r.randrange(64)
            if px[x, y][3]:
                px[x, y] = (118, 72, 44, 255)
    elif kind == "barbed_wire":
        for y0, phase in ((14, 0), (32, 9), (50, 4)):
            for x in range(64):
                y = y0 + round(2.2 * np.sin((x + phase) * np.pi / 16))
                d.point((x, y), fill=(128, 118, 108, 255))
                if (x + phase) % 11 == 0:
                    for k in (-2, -1, 1, 2):
                        d.point((x + k // 2, y + k), fill=(156, 146, 134, 255))
                        d.point((x - k // 2, y + k), fill=(110, 80, 58, 255))
    elif kind in ("window", "broken_window"):
        r = random.Random(kind)
        for px in range(4):
            for py in range(4):
                x, y = px * 16, py * 16
                missing = kind == "broken_window" and r.random() < 0.62
                if missing:
                    # splinters left in the corners of the frame
                    for _ in range(2):
                        cx, cy = r.choice([(x + 2, y + 2), (x + 14, y + 2), (x + 2, y + 14), (x + 14, y + 14)])
                        ex, ey = cx + (r.randint(3, 6) if cx < x + 8 else -r.randint(3, 6)), cy + (r.randint(3, 6) if cy < y + 8 else -r.randint(3, 6))
                        d.polygon([(cx, cy), (ex, cy), (cx, ey)], fill=(148, 164, 158, 255))
                else:
                    tone = r.randint(-10, 10)
                    d.rectangle([x, y, x + 15, y + 15], fill=(122 + tone, 138 + tone, 130 + tone, 150 if kind == "window" else 255))
                    d.line([x + 4, y + 11, x + 9, y + 5], fill=(178, 190, 182, 190 if kind == "window" else 255))
                    d.rectangle([x + 2, y + 12, x + 14, y + 14], fill=(110, 104, 84, 190 if kind == "window" else 255))
        for i in range(0, 64, 16):
            for a, c in ((i, (88, 84, 78)), (i + 15, (54, 52, 50))):
                d.line([a, 0, a, 63], fill=c + (255,))
                d.line([0, a, 63, a], fill=c + (255,))
        px = im.load()
        for _ in range(90):
            x, y = r.randrange(64), r.randrange(64)
            if x % 16 in (0, 15) or y % 16 in (0, 15):
                px[x, y] = (116, 70, 42, 255)
    return im
