"""Paints a vehicle as one thing: camouflage, dust, rust, soot and worn edges run on from part to part, because every pixel is colored by where it lies on the vehicle."""
import hashlib
import math
import pickle
import random
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

import models
from models import FACES, MATERIALS

PPU = 2.5  # pixels per unit; vehicles are large, and all block pictures together should stay within 4096 x 4096
DIRT, RUST, DARK_RUST, SOOT, METAL = (np.array(c, float) for c in ((112, 97, 74), (104, 64, 44), (68, 47, 38), (27, 25, 24), (128, 130, 128)))
PAINTED = {"olive", "olive_flat", "tan", "blue", "cream", "white", "green", "gray", "red", "warning", "burnt", "steel", "gunmetal", "rust", "vent", "dark"}
CAMO = {"olive", "olive_flat", "tan"}
HERE = Path(__file__).resolve().parent
CELL, PAD = .5, 10
DIGITS = {"0": (7, 5, 5, 5, 7), "1": (2, 6, 2, 2, 7), "2": (7, 1, 7, 4, 7), "3": (7, 1, 7, 1, 7), "4": (5, 5, 7, 1, 1), "5": (7, 4, 7, 1, 7), "6": (7, 4, 7, 5, 7), "7": (7, 1, 2, 2, 2), "8": (7, 5, 7, 5, 7), "9": (7, 5, 7, 1, 7), "-": (0, 0, 7, 0, 0)}
# for each face: which axis and end it lies on, then the axis its picture runs along and whether backward, across and down
SHAPE = {"north": (2, 0, 0, True, 1, True), "south": (2, 1, 0, False, 1, True), "west": (0, 0, 2, False, 1, True), "east": (0, 1, 2, True, 1, True), "up": (1, 1, 0, False, 2, False), "down": (1, 0, 0, False, 2, True)}


def turned(turn):
    if not turn:
        return np.eye(3), np.zeros(3)
    axis, angle, origin = turn
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]), np.array(origin, float)


class Noise:
    def __init__(self, seed):
        self.grid = np.random.default_rng(seed).random((40, 40, 40))

    def __call__(self, p, size, octaves=2):
        """0 to 1, mostly around a half."""
        out, total = 0, 0
        for k in range(octaves):
            at = np.moveaxis(p / (size / 2 ** k) + 17.3 * k + 80, -1, 0)
            out = out + ndimage.map_coordinates(self.grid, at, order=1, mode="grid-wrap") * .5 ** k
            total += .5 ** k
        return out / total


def smooth(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mix(color, other, amount):
    return color + (other - color) * np.asarray(amount)[..., None]


def face_size(e, face):
    return tuple(max(1, math.ceil((e["to"][i] - e["from"][i]) * PPU - 1e-6)) for i in FACES[face])


def mark(text, w, h, rng):
    """Stenciled digits; nothing around them."""
    image = np.zeros((h, w, 4), np.uint8)
    one = max(1, min(w // (len(text) * 4 - 1), h // 5))
    left, top = (w - one * (len(text) * 4 - 1)) // 2, (h - one * 5) // 2
    for k, c in enumerate(text):
        for y, row in enumerate(DIGITS[c]):
            for x in range(3):
                if row >> (2 - x) & 1:
                    for a in range(one):
                        for b in range(one):
                            if rng.random() < .95:
                                v = 176 + rng.randint(-14, 10)
                                image[top + y * one + b, left + (k * 4 + x) * one + a] = (v, v - 3, v - 14, 255)
    return image


def paint(elements, seed=1, camo=None, dirt=14, rust=.3, burns=(), seams=0, dust=.35):
    """(picture, elements with their places in it). Faces nobody can see are left out. {@code burns} are (x, y, z, radius)."""
    noise = Noise(seed)
    frames = [turned(e.get("turn")) for e in elements]
    solid = [i for i, e in enumerate(elements) if "only" not in e and isinstance(e["material"], str) and e["material"] != "glass"]
    low, high = (np.array([elements[i][k] for i in solid], float) for k in ("from", "to"))
    rot, org = np.array([frames[i][0] for i in solid]), np.array([frames[i][1] for i in solid])

    ends = np.array([[[(lo, hi)[k >> d & 1][d] for d in range(3)] for k in range(8)] for lo, hi in zip(low, high)])
    ends = np.einsum("bij,bkj->bki", rot, ends - org[:, None]) + org[:, None]
    least, most = ends.min(1), ends.max(1)
    number = {i: k for k, i in enumerate(solid)}

    def within(p, skip=-1):
        """Whether each point is inside some solid part."""
        close = ((least < p.max(0) + .01) & (most > p.min(0) - .01)).all(1)
        if skip >= 0:
            close[skip] = False
        if not close.any():
            return np.zeros(len(p), bool)
        a, o = rot[close], org[close]
        q = np.einsum("bji,bnj->bni", a, p[None] - o[:, None]) + o[:, None]
        return ((q > low[close][:, None] - 1e-4) & (q < high[close][:, None] + 1e-4)).all(-1).any(0)

    # how much of the surroundings is filled tells corners from edges
    size = np.ceil((np.max([e["to"] for e in elements], 0) + 2 * PAD) / CELL).astype(int)
    full = np.zeros(size, bool)
    for (a, o), lo, hi in zip(zip(rot, org), low, high):
        corners = np.array([[(lo, hi)[k >> d & 1][d] for d in range(3)] for k in range(8)])
        corners = (corners - o) @ a.T + o
        first, last = (np.floor((corners.min(0) + PAD) / CELL).astype(int).clip(0), np.ceil((corners.max(0) + PAD) / CELL).astype(int))
        last = np.minimum(last, size)
        if (last <= first).any():
            continue
        p = np.stack(np.meshgrid(*[(np.arange(f, l) + .5) * CELL - PAD for f, l in zip(first, last)], indexing="ij"), -1)
        q = (p - o) @ a + o
        full[tuple(slice(f, l) for f, l in zip(first, last))] |= ((q >= lo) & (q <= hi)).all(-1)
    near, wide = (ndimage.gaussian_filter(full.astype(np.float32), s) for s in (2.2, 7))
    look = lambda field, p: ndimage.map_coordinates(field, np.moveaxis((p + PAD) / CELL - .5, -1, 0), order=1, mode="nearest")

    pictures, places = [], {}
    for i, e in enumerate(elements):
        a, o = frames[i]
        lo, hi, material = np.array(e["from"], float), np.array(e["to"], float), e["material"]
        name = material if isinstance(material, str) else material[1]
        for face in e.get("only", FACES):
            axis, end, u, uback, v, vback = SHAPE[face]
            w, h = face_size(e, face)
            s, t = (np.arange(w) + .5) / w, (np.arange(h) + .5) / h
            p = np.zeros((h, w, 3))
            p[..., axis] = (lo, hi)[end][axis]
            p[..., u] = lo[u] + (hi[u] - lo[u]) * ((1 - s) if uback else s)[None, :]
            p[..., v] = lo[v] + (hi[v] - lo[v]) * ((1 - t) if vback else t)[:, None]
            n = np.zeros(3)
            n[axis] = 1 if end else -1
            p, n = (p - o) @ a.T + o, a @ n
            if "only" not in e:
                pick = p[np.ix_(np.unique(np.linspace(0, h - 1, 7).astype(int)), np.unique(np.linspace(0, w - 1, 7).astype(int)))].reshape(-1, 3)
                if (pick[:, 1] + n[1] * .03 < 0.02).all() and n[1] < -.9 or within(pick + n * .04, number.get(i, -1)).all():
                    continue
            rng = random.Random(f"{material}{w}x{h}")
            if isinstance(material, tuple) and material[0] == "mark":
                key = len(pictures)
                pictures.append(mark(material[1], w, h, rng))
                places[i, face] = key
                continue
            if name == "rubber" and isinstance(material, tuple):
                key = (material, w, h)
                if key not in places:
                    c = np.asarray(models.patch(material, w, h, rng)).astype(float)
                    grit = np.random.default_rng(w * h).random((h, w))
                    c[..., :3] = mix(c[..., :3], DIRT, .16 + .2 * (grit > .72))
                    places[key] = len(pictures)
                    pictures.append(c.clip(0, 255).astype(np.uint8))
                places[i, face] = places[key]
                continue
            r = np.random.default_rng(i * 7 + axis * 2 + end)
            grain = r.normal(0, 1, (h, w))
            if isinstance(material, tuple) or name not in PAINTED | {"glass"} or name == "vent":
                picture = np.asarray(models.patch(material, w, h, rng)).astype(float)
                color, alpha = picture[..., :3].copy(), picture[..., 3]
            else:
                color, alpha = np.ones((h, w, 3)) * MATERIALS[name][0], np.full((h, w), 255.0)
            if name == "red":
                color = color * (.76, .9, .95)
            small = noise(p, 5)
            if name in CAMO and camo:
                field, other = noise(p + 31, 26), noise(p * 1.03 + 97, 22)
                base = MATERIALS[name][0]
                shift = color - base
                color = np.ones((h, w, 3)) * camo[0]
                color[field > .55] = camo[1]
                color[other > .6] = camo[2 % len(camo)]
                color = color + shift * .8
            if name == "glass":
                # the sky in it, dust along the rim and a few cracks
                along = (p[..., 0] + p[..., 1] + p[..., 2] * .6)
                color = np.ones((h, w, 3)) * (52, 62, 65) + (np.clip((p[..., 1:2] - 10) * 1.1, 0, 26))
                color = color + ((np.sin(along * .42 + seed) > .72) * 22.0)[..., None]
                rim = np.minimum(np.minimum(s, 1 - s)[None, :] * w, np.minimum(t, 1 - t)[:, None] * h)
                color = mix(color, DIRT, (.5 if hi[1] - lo[1] > 4 else 0) * smooth(-rim, -4, 0) + .35 * smooth(small, .5, .8))
                if w > 12 and h > 12:
                    x0, y0 = r.random() * w, r.random() * h
                    yy, xx = np.mgrid[:h, :w]
                    angle, far = np.arctan2(yy - y0, xx - x0), np.hypot(yy - y0, xx - x0)
                    rays = np.sort(r.uniform(-math.pi, math.pi, 8))
                    away = np.abs((angle[..., None] - rays + math.pi) % (2 * math.pi) - math.pi).min(-1) * far
                    color[(away < .6) & (far < max(w, h) * .7)] = (168, 178, 176)
                    color[np.abs(far - min(w, h) * .22) < .5] = (150, 160, 160)
            else:
                # faded paint, big and small, and light from above
                color = color + ((noise(p + 7, 40, 1) - .5) * 26 + (small - .5) * 22 + grain * 2.6 + n[1] * 7)[..., None]
            painted = name in PAINTED and name != "dark"
            thin = "only" not in e and np.sort(hi - lo)[0] < 1.3
            here = look(near, p)
            if painted and "only" not in e:
                if seams and not thin and min(w, h) > 24:
                    # plates end on the same lines all over, with a row of bolts beside each
                    for ax in range(3):
                        if abs(n[ax]) > .5:
                            continue
                        q = (p[..., ax] + 3.1 * ax) % seams
                        color[q < .26] *= .62
                        color[(q >= .26) & (q < .52)] += 13
                        cross = p[..., [b for b in range(3) if b != ax and abs(n[b]) < .5][0]] if any(b != ax and abs(n[b]) < .5 for b in range(3)) else p[..., ax]
                        color[(np.abs(q - 1.3) < .26) & (cross % 3 < .5)] *= .72
                # bare metal where edges rub, and rust that starts there
                edge = smooth(-here, -.42, -.27) * (.35 if thin else 1)
                chip = edge * (small + grain * .1 > .5)
                color = mix(color, METAL * .86, chip * .55)
                color = color + (edge * 11)[..., None]
            if painted and name not in ("rust", "burnt"):
                spot = noise(p + 211, 7, 3) + (0 if thin else .1) * smooth(-here, -.4, -.25) + (noise(p + 500, 34, 1) - .5) * .3
                hold = .85 - rust * .3
                color = mix(color, DARK_RUST, .75 * smooth(spot, hold - .035, hold))
                color = mix(color, RUST + grain[..., None] * 7, .8 * smooth(spot, hold, hold + .04))
                if abs(n[1]) < .5 and h > 8:
                    # water carries it down
                    run = noise(np.stack([p[..., 0], p[..., 1] * .06, p[..., 2]], -1) + 5, 1.7, 1)
                    color = mix(color, DARK_RUST, .5 * rust * smooth(run, .66, .86) * smooth(noise(p + 60, 18, 1), .35, .65))
            # dirt from the wheels, dust on what faces up, shade in corners
            up = dirt * (.55 + noise(p + 150, 9))
            color = mix(color, DIRT + ((small - .5) * 34)[..., None], .82 * smooth(up - p[..., 1], -dirt * .25, dirt * .8) * (.55 + .45 * (small > .45)))
            if n[1] > .3 and name != "glass":
                color = mix(color, DIRT, dust * (.25 + smooth(noise(p + 300, 15), .42, .7) + .4 * smooth(here, .55, .7)))
            for x, y, z, far in burns:
                d = np.sqrt((((p - (x, y, z)) / far) ** 2).sum(-1)) + (noise(p + 400, 8) - .5) * .8
                color = mix(color, RUST * .8 + 14, .75 * smooth(-d, -1.15, -.85))
                color = mix(color, SOOT + grain[..., None] * 3, .93 * smooth(-d, -.95, -.6))
            if isinstance(material, tuple) and material[2] == "dome":
                # the game lights a step from above; a cast shape has none
                color = color * .74
            shut = np.clip(.62 * smooth(look(near, p + n * 1.1), .3, .75) + .5 * smooth(look(wide, p + n * 3), .32, .8) + .28 * smooth(-n[1] - np.zeros((h, w)), .3, 1), 0, .72)
            color = color * (1 - shut)[..., None]
            places[i, face] = len(pictures)
            pictures.append(np.dstack([color.clip(0, 255), alpha]).astype(np.uint8))

    # rows of pictures, tallest first; each keeps a rim of its own colors, or its neighbors show along the edges
    order = sorted(range(len(pictures)), key=lambda k: (-pictures[k].shape[0], -pictures[k].shape[1]))
    # narrow and tall: the game lays pictures of one width side by side without gaps, and all blocks together then fit into 4096 x 4096
    across = max(512, 2 ** math.ceil(math.log2(max(q.shape[1] for q in pictures) + 4)))
    spots, x, y, row = {}, 0, 0, 0
    for k in order:
        h, w = pictures[k].shape[:2]
        gap = 2 if (pictures[k][..., 3] == 0).any() else 1
        if x + w + 2 * gap > across:
            x, y, row = 0, y + row, 0
        spots[k] = (x + gap, y + gap)
        x, row = x + w + 2 * gap, max(row, h + 2 * gap)
    down = math.ceil((y + row) / 64) * 64
    atlas = np.zeros((down, across, 4), np.uint8)
    for k, (x, y) in spots.items():
        h, w = pictures[k].shape[:2]
        if (pictures[k][..., 3] == 0).any():
            atlas[y:y + h, x:x + w] = pictures[k]
        else:
            atlas[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(pictures[k], ((1, 1), (1, 1), (0, 0)), "edge")
    out = []
    for i, e in enumerate(elements):
        faces = {}
        for face in FACES:
            if (i, face) in places:
                k = places[i, face]
                (x, y), (h, w) = spots[k], pictures[k].shape[:2]
                faces[face] = {"uv": [x * 16 / across, y * 16 / down, (x + w) * 16 / across, (y + h) * 16 / down], "texture": "#atlas"}
        if not faces:
            continue
        element = {"from": [round(q, 3) for q in e["from"]], "to": [round(q, 3) for q in e["to"]], "faces": faces}
        if "turn" in e:
            axis, angle, origin = e["turn"]
            element["rotation"] = {"origin": [round(q, 3) for q in origin], "axis": axis, "angle": angle}
        if "whole" in e:
            element["whole"] = e["whole"]
        out.append(element)
    return Image.fromarray(atlas, "RGBA"), out


def painted(name, elements, style):
    """paint(), or what it gave the last time for the same parts and the same way of painting."""
    key = hashlib.sha256(repr((elements, sorted(style.items()))).encode() + b"".join((HERE / f).read_bytes() for f in ("weather.py", "models.py"))).hexdigest()[:20]
    kept = HERE.parent / "build/painted" / f"{name}-{key}.pickle"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    out = paint(elements, **style)
    kept.parent.mkdir(parents=True, exist_ok=True)
    for old in kept.parent.glob(f"{name}-*.pickle"):
        old.unlink()
    kept.write_bytes(pickle.dumps(out))
    return out


def preview(atlas, elements, yaw, pitch, scale=5, size=(760, 560), back=(150, 156, 160)):
    """A quick look without the game."""
    tex = np.asarray(atlas)
    cy, sy, cp, sp = (f(math.radians(q)) for q in (yaw, pitch) for f in (math.cos, math.sin))
    view = np.array([[cy, 0, sy], [-sy * sp, cp, cy * sp], [-sy * cp, -sp, cy * cp]])
    lo, hi = np.min([e["from"] for e in elements], 0), np.max([e["to"] for e in elements], 0)
    middle = (lo + hi) / 2
    W, H = size
    image, depth = np.ones((H, W, 3)) * back, np.full((H, W), 1e9)
    light = {0: .68, 1: 1, 2: .84}
    for e in elements:
        r = e.get("rotation")
        a, o = turned((r["axis"], r["angle"], r["origin"]) if r else None)
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        for face, q in e["faces"].items():
            axis, end, u, uback, v, vback = SHAPE[face]
            n = np.zeros(3)
            n[axis] = 1 if end else -1
            n = a @ n
            if (view @ n)[2] >= -1e-6:
                continue
            c = np.zeros((3, 3))
            c[:, axis] = (f, t)[end][axis]
            for k, (s_, t_) in enumerate(((0, 0), (1, 0), (0, 1))):
                c[k, u] = (t[u] if bool(s_) != uback else f[u])
                c[k, v] = t[v] if bool(t_) != vback else f[v]
            c = ((c - o) @ a.T + o - middle) @ view.T
            x, y = W / 2 + c[:, 0] * -scale, H / 2 - c[:, 1] * scale
            du, dv = np.array([x[1] - x[0], y[1] - y[0]]), np.array([x[2] - x[0], y[2] - y[0]])
            det = du[0] * dv[1] - du[1] * dv[0]
            if abs(det) < 1e-6:
                continue
            xs, ys = [x[0], x[1], x[2], x[1] + x[2] - x[0]], [y[0], y[1], y[2], y[1] + y[2] - y[0]]
            x0, x1, y0, y1 = max(0, int(min(xs))), min(W, int(max(xs)) + 2), max(0, int(min(ys))), min(H, int(max(ys)) + 2)
            if x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5 - x[0], np.arange(y0, y1) + .5 - y[0])
            s = (gx * dv[1] - gy * dv[0]) / det
            m = (gy * du[0] - gx * du[1]) / det
            z = c[0, 2] + s * (c[1, 2] - c[0, 2]) + m * (c[2, 2] - c[0, 2])
            U0, V0, U1, V1 = q["uv"]
            tx = ((U0 + (U1 - U0) * s) / 16 * tex.shape[1]).astype(int).clip(0, tex.shape[1] - 1)
            ty = ((V0 + (V1 - V0) * m) / 16 * tex.shape[0]).astype(int).clip(0, tex.shape[0] - 1)
            texel = tex[ty, tx]
            ok = (s >= 0) & (s < 1) & (m >= 0) & (m < 1) & (z < depth[y0:y1, x0:x1]) & (texel[..., 3] > 100)
            shine = light[0] * n[0] ** 2 + (1 if n[1] > 0 else .5) * n[1] ** 2 + light[2] * n[2] ** 2
            image[y0:y1, x0:x1][ok] = texel[ok][:, :3] * shine
            depth[y0:y1, x0:x1][ok] = z[ok]
    return Image.fromarray(image.clip(0, 255).astype(np.uint8))
