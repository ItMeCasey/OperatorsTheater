"""Draws each map from above for the map a player opens in a raid: assets/ot/textures/gui/map/<map>.png, one pixel a block.

Reads the finished map files, so run it after a map is rebuilt. Metro has a picture for each of its floors.
"""
import gzip
import struct
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "version-26.3/src/main/resources"
BLOCKS = RESOURCES / "assets/ot/textures/block"
OUT = RESOURCES / "assets/ot/textures/gui/map"
# the height each floor is seen from, downward
# underground floors: the lowest and highest block looked at
FLOORS = {"metro": {"metro": None, "metro_hall": (53, 58), "metro_tracks": (39, 44)}}
VANILLA = {"water": (52, 84, 112), "lava": (180, 90, 30), "stone": (112, 112, 112), "dirt": (108, 82, 58), "grass_block": (92, 116, 62), "sand": (188, 174, 128), "gravel": (118, 112, 108),
           "oak_leaves": (60, 92, 44), "spruce_leaves": (48, 76, 52), "birch_leaves": (86, 112, 60), "oak_log": (98, 78, 48), "spruce_log": (66, 48, 30), "snow": (220, 224, 228), "coarse_dirt": (100, 76, 54),
           "iron_bars": (130, 132, 134), "glass": (150, 180, 190), "cobblestone": (108, 108, 108), "andesite": (128, 130, 128), "clay": (148, 154, 166)}
colors = {}


def color(name):
    if name not in colors:
        short = name.split(":")[1]
        file = BLOCKS / f"{short}.png"
        if name.startswith("ot:") and not file.exists():
            for end in ("_slab", "_stairs", "_wall"):
                if short.endswith(end):
                    file = BLOCKS / f"{short[:-len(end)]}.png"
        if name.startswith("ot:") and file.exists():
            pixels = np.asarray(Image.open(file).convert("RGBA"), float)
            solid = pixels[pixels[..., 3] > 127]
            colors[name] = tuple(int(v) for v in solid[:, :3].mean(0)) if len(solid) else (110, 110, 110)
        else:
            colors[name] = next((c for part, c in VANILLA.items() if short == part), next((c for part, c in VANILLA.items() if part in short), (112, 110, 104)))
    return colors[name]


def read(data, at, kind):
    if kind in (1, 2, 3, 4, 5, 6):
        fmt = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}[kind]
        return struct.unpack_from(fmt, data, at)[0], at + struct.calcsize(fmt)
    if kind == 8:
        n = struct.unpack_from(">H", data, at)[0]
        return data[at + 2:at + 2 + n].decode("utf-8"), at + 2 + n
    if kind in (7, 11, 12):
        n = struct.unpack_from(">i", data, at)[0]
        size = {7: 1, 11: 4, 12: 8}[kind]
        return np.frombuffer(data, {7: ">i1", 11: ">i4", 12: ">i8"}[kind], n, at + 4), at + 4 + n * size
    if kind == 9:
        inner, n = data[at], struct.unpack_from(">i", data, at + 1)[0]
        at, out = at + 5, []
        for _ in range(n):
            value, at = read(data, at, inner)
            out.append(value)
        return out, at
    out = {}
    while data[at]:
        inner = data[at]
        name, at = read(data, at + 1, 8)
        out[name], at = read(data, at, inner)
    return out, at + 1


def chunk(data):
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    _, at = read(data, 1, 8)
    return read(data, at, data[0])[0]


def cells(section):
    """The palette index of every block of a section, by y, z and x."""
    count = len(section["blocks"]["palette"])
    if count == 1:
        return np.zeros((16, 16, 16), int)
    bits = max(4, (count - 1).bit_length())
    per = 64 // bits
    longs = section["blocks"]["data"].astype(np.int64).view(np.uint64)
    return ((longs[:, None] >> (np.arange(per, dtype=np.uint64) * np.uint64(bits))) & np.uint64((1 << bits) - 1)).reshape(-1)[:4096].astype(int).reshape(16, 16, 16)


def draw(name, path):
    with zipfile.ZipFile(path) as z:
        _, wide, long = struct.unpack(">iii", z.read("map"))
        floors = FLOORS.get(name, {name: None})
        pictures = {n: (np.zeros((long * 16, wide * 16, 3), np.uint8), np.full((long * 16, wide * 16), -10_000)) for n in floors}
        chunks = {int(key): chunk(z.read(key))["sections"] for key in z.namelist() if key != "map"}
        base = 16 * min(s["y"] for sections in chunks.values() for s in sections)
        whole = np.zeros((384, long * 16, wide * 16), bool)
        if name in FLOORS:
            for key, sections in chunks.items():
                cz, cx = divmod(key, wide)
                for section in sections:
                    solid = np.array([not p["id"].endswith(("air", "_line", "camo_net", "_light", "_pipe", "_lamp")) for p in section["blocks"]["palette"]])
                    y = section["y"] * 16 - base
                    whole[y:y + 16, cz * 16:cz * 16 + 16, cx * 16:cx * 16 + 16] = solid[cells(section)]
        for key, sections in chunks.items():
            cz, cx = divmod(key, wide)
            for section in sorted(sections, key=lambda s: s["y"]):
                palette = [p["id"] for p in section["blocks"]["palette"]]
                cube = cells(section)
                shown = np.array([not p.endswith(("air", "_line", "camo_net")) for p in palette])
                paint = np.array([color(p) if s else (0, 0, 0) for p, s in zip(palette, shown)], np.uint8)
                for n, cut in floors.items():
                    rgb, high = pictures[n]
                    area = (slice(cz * 16, cz * 16 + 16), slice(cx * 16, cx * 16 + 16))
                    for y in range(16):
                        height = section["y"] * 16 + y
                        there = shown[cube[y]]
                        if cut:
                            # only what one can stand on: with air above it inside the floor; walls stay dark
                            if not cut[0] <= height < cut[1]:
                                continue
                            above = whole[height + 1 - base] if 0 <= height + 1 - base < len(whole) else np.zeros_like(there)
                            there = there & ~above[area]
                        rgb[area][there] = paint[cube[y]][there]
                        high[area][there] = height
    for n, (rgb, high) in pictures.items():
        # lit from the north west, so that walls and hills stand out
        slope = np.clip((high - np.roll(high, 1, 0)) + (high - np.roll(high, 1, 1)), -4, 4)
        out = np.clip(rgb * (1 + slope[..., None] * 0.09), 0, 255).astype(np.uint8)
        out[high == -10_000] = (16, 18, 16)
        OUT.mkdir(parents=True, exist_ok=True)
        Image.fromarray(out).save(OUT / f"{n}.png")
        print(n, f"{wide * 16}x{long * 16}")


for file in sorted((RESOURCES / "data/ot/raid_map").glob("*.zip")):
    draw(file.stem, file)
