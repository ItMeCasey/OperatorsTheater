"""Block models: boxes with material names, baked into one painted atlas per object, plus blockstates and item definitions.

python scripts/models.py            writes the assets
python scripts/models.py --check    only looks for faces in the same plane (z-fighting)

The toolkit follows Arc Driller's scripts/detail_models.py; the look is Operator's Armory's: muted steel, olive and polymer, no glow bands.
"""
import itertools
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "version-26.3/src/main/resources/assets/ot"
PPU = 4  # texture pixels per model unit
FACES = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}

# base color, grain, edge style, rivets
MATERIALS = {
    "olive": ((82, 88, 62), 5, "bevel", True),
    "olive_flat": ((76, 82, 58), 4, None, False),
    "steel": ((112, 116, 118), 5, "bevel", True),
    "gunmetal": ((56, 59, 63), 4, "bevel", False),
    "dark": ((36, 38, 40), 3, "bevel", False),
    "black": ((20, 21, 22), 2, "soft", False),
    "vent": ((62, 66, 60), 4, "bevel", False),
    "key": ((92, 94, 90), 4, "bevel", False),
    "tan": ((158, 140, 104), 5, "soft", False),
    "brass": ((176, 138, 66), 6, "bevel", False),
    "red": ((168, 52, 40), 6, "soft", False),
    "screen": ((22, 40, 34), 1, None, False),
    "lamp": ((120, 210, 130), 6, "soft", False),
    "wood": ((134, 106, 74), 9, "soft", False),
    "old_wood": ((104, 88, 70), 9, "soft", False),
    "rust": ((124, 72, 44), 10, "bevel", False),
    "blue": ((68, 92, 110), 6, "bevel", True),
    "green": ((84, 106, 92), 5, "bevel", True),
    "gray": ((122, 126, 122), 5, "bevel", True),
    "rubber": ((34, 34, 35), 4, "soft", False),
    "copper": ((150, 92, 62), 6, "soft", False),
    "white": ((196, 194, 182), 5, "bevel", False),
    "cloth": ((74, 78, 82), 6, "soft", False),
    "concrete": ((134, 131, 124), 8, "soft", False),
    "brick": ((132, 78, 60), 10, "soft", False),
    "light": ((255, 240, 204), 2, "soft", False),
    "tube_off": ((150, 150, 142), 5, "soft", False),
    "exit": ((60, 150, 96), 4, None, False),
    "warning": ((206, 168, 60), 5, "soft", False),
    "burnt": ((68, 56, 48), 12, "bevel", False),
    "glass": ((92, 108, 106), 6, "soft", False),
    "cream": ((156, 148, 124), 7, "bevel", False),
    "bag": ((40, 42, 46), 5, "bevel", False),
    "card": ((150, 116, 78), 6, "bevel", False),
    "paper": ((176, 172, 158), 9, None, False),
    "cone": ((186, 88, 44), 6, "soft", False),
    "log_end": ((158, 126, 88), 9, "bevel", False),
    "tote": ((188, 192, 184), 4, "soft", False),
    "tote_fluid": ((142, 168, 178), 4, "soft", False),
    "tote_dirt": ((132, 104, 58), 6, "soft", False),
    "sofa": ((104, 70, 58), 7, "soft", False),
    "blanket": ((76, 88, 74), 7, "soft", False),
    "leaf": ((142, 98, 46), 12, None, False),
    "burlap": ((140, 124, 90), 9, "soft", False),
    "stone": ((132, 128, 118), 8, "soft", False),
    "timber": ((96, 76, 58), 9, "soft", False),
    "bark": ((92, 78, 66), 9, None, False),
}


def box(start, end, material, glows=False):
    return {"from": start, "to": end, "material": material, "glows": glows}


def shade(color, amount):
    return tuple(max(0, min(255, int(c + amount))) for c in color[:3])


def screen(d, w, h):
    """A map: contour lines, a river, a grid and three marks."""
    line, dim, mark = (96, 190, 140, 255), (40, 82, 66, 255), (232, 178, 88, 255)
    for x in range(5, w, 7):
        d.line([x, 1, x, h - 2], fill=dim)
    for y in range(4, h, 7):
        d.line([1, y, w - 2, y], fill=dim)
    for r in (3, 6, 9):
        d.ellipse([w * 0.3 - r * 1.3, h * 0.45 - r, w * 0.3 + r * 1.3, h * 0.45 + r], outline=line)
    d.line([(w * 0.62, 1), (w * 0.56, h * 0.3), (w * 0.7, h * 0.6), (w * 0.62, h - 2)], fill=(86, 150, 176, 255))
    d.rectangle([w * 0.74, h * 0.2, w * 0.9, h * 0.42], outline=line)
    for x, y in ((0.3, 0.45), (0.82, 0.31), (0.8, 0.78)):
        d.rectangle([w * x - 1, h * y - 1, w * x, h * y], fill=mark)


def side_patch(material, width, height, rng):
    """One of the 16 sides of a round thing. No edges where it meets its neighbors, only along the rims."""
    _, paint, look, across = material
    base, grain = MATERIALS[paint][:2]
    image = Image.new("RGBA", (width, height))
    long, wide = (width, height) if across else (height, width)
    for s in range(long):
        tone = 0
        if look not in ("hole", "flat") and long > 3:
            tone = {0: 14, 1: 20, long - 2: -14, long - 1: -24}.get(s, 0) if look != "tread" else 0
        if look == "hoops" and long > 20 and s % (long // 3) in (0, 1, 2) and s > 3:
            tone = (26, 8, -24)[s % (long // 3)]
        for t in range(wide):
            c = shade(base, tone + rng.randint(-grain, grain) - (22 if look == "hole" else 0))
            if look == "tread":
                # two rows of slanted lugs and a groove between them
                middle = abs(s - (long - 1) / 2)
                c = shade(c, -20 if middle < 1 or (t + int(middle)) % max(3, wide // 2) == 0 else 10 if middle < long / 2 - 1.5 else 0)
            if look in ("staves", "bark") and t in (0, wide // 2):
                c = shade(c, -20)
            if look == "cable" and s % 3 == 0:
                c = shade(c, 22)
            image.putpixel((s, t) if across else (t, s), c + (255,))
    return image


def disc_patch(material, width, height, rng):
    """The end of a round thing: a 16-sided disc, nothing around it and nothing in its hole."""
    _, paint, look, hole = material
    base, grain = MATERIALS[paint][:2]
    image = Image.new("RGBA", (width, height))
    normals = [(math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(16)]
    for y in range(height):
        for x in range(width):
            px, pz = (x + .5) * 2 / width - 1, (y + .5) * 2 / height - 1
            d = max(px * a + pz * b for a, b in normals)
            if d > 1.0 or d < hole:
                continue
            # light from the upper left
            light = -(px + pz) * (0 if look == "dome" else 10)
            tone, coat = 0, base
            edge = 2.4 / max(width, 3)
            if look == "tire":
                q = (d - hole) / max(1e-6, 1 - hole)
                tone = 16 if .16 < q < .24 else -14 if q < .1 or .44 < q < .5 else 9 if q > .86 else 3
                around = math.degrees(math.atan2(pz, px)) % 180
                if .58 < q < .76 and 60 < around < 118 and int(around / 6) % 3:
                    tone = 40
            elif look == "hub":
                tone = 16 if d > .86 else -18 if d > .74 else 6
                if .42 < d < .66 and (math.degrees(math.atan2(pz, px)) % 45) < 22:
                    tone, light = -46, 0
                if d < .26:
                    tone = 24 if d < .18 else -20
            elif look == "lid":
                tone = 24 if d > 1 - edge else -24 if d > 1 - 2.6 * edge else 4
                for a, b, q in ((-.48, -.3, .17), (.5, .4, .1)):
                    n = math.hypot(px - a, pz - b)
                    if n < q:
                        tone, coat = (18 if n < q * .6 else -26), MATERIALS["gunmetal"][0]
            elif look == "rings":
                tone = -26 if d > .9 else 14 * math.sin(d * max(width, 8) * .8) - 8 * (abs(px * .8 - pz) < .04)
            elif look == "planks":
                tone = -30 if int((x + .5) * 6 / width) != int((x + 1.5) * 6 / width) else int((x + .5) * 6 / width) * 7 % 12
                tone = -24 if d > 1 - edge else tone
            elif look == "open":
                tone = 20 if d > 1 - edge * 1.6 else -52 + 20 * d
            elif d > 1 - edge and look != "dome":
                tone = 12
            image.putpixel((x, y), shade(coat, tone + light + rng.randint(-grain, grain)) + (255,))
    return image


def patch(material, width, height, rng):
    if isinstance(material, tuple):
        return (side_patch if material[0] == "side" else disc_patch)(material, width, height, rng)
    base, grain, edge, rivets = MATERIALS[material]
    image = Image.new("RGBA", (width, height))
    for y in range(height):
        for x in range(width):
            image.putpixel((x, y), shade(base, rng.randint(-grain, grain)) + (255,))
    d = ImageDraw.Draw(image)
    if material == "screen" and width > 20 and height > 14:
        screen(d, width, height)
    if material == "vent" and height > 7 and width > 8:
        for y in range(3, height - 3, 4):
            d.rectangle([3, y, width - 4, y + 1], fill=(20, 21, 20, 255))
            d.line([3, y + 2, width - 4, y + 2], fill=shade(base, 30) + (255,))
    if material in ("wood", "old_wood", "bark", "timber"):
        for y in range(height) if width >= height else range(width):
            tone = rng.randint(-12, 12)
            for x in range(max(width, height)):
                at = (x, y) if width >= height else (y, x)
                if at[0] < width and at[1] < height:
                    image.putpixel(at, shade(image.getpixel(at), tone) + (255,))
    if material == "exit" and width > 20 and height > 8:
        for i in range(4):
            left = 4 + i * (width - 8) // 4
            d.rectangle([left, 3, left + (width - 8) // 4 - 2, height - 4], outline=(226, 240, 226, 255))
    if material == "warning" and width > 24 and height > 24:
        d.polygon([(width // 2, 5), (5, height - 8), (width - 6, height - 8)], outline=(30, 28, 24, 255))
        d.rectangle([width // 2 - 1, height // 2 - 4, width // 2, height // 2 + 4], fill=(30, 28, 24, 255))
        d.rectangle([width // 2 - 1, height // 2 + 7, width // 2, height // 2 + 8], fill=(30, 28, 24, 255))
    if edge and width > 2 and height > 2:
        s = 1.0 if edge == "bevel" else 0.5
        d.line([1, 1, width - 2, 1], fill=shade(base, 34 * s) + (255,))
        d.line([1, 1, 1, height - 2], fill=shade(base, 22 * s) + (255,))
        d.line([1, height - 2, width - 2, height - 2], fill=shade(base, -22 * s) + (255,))
        d.line([width - 2, 1, width - 2, height - 2], fill=shade(base, -16 * s) + (255,))
        d.rectangle([0, 0, width - 1, height - 1], outline=shade(base, -36 * s) + (255,))
    if rivets and width >= 16 and height >= 16:
        for x in (4, width - 6):
            for y in (4, height - 6):
                d.rectangle([x, y, x + 1, y + 1], fill=shade(base, -30) + (255,))
                d.point((x, y), fill=shade(base, 50) + (255,))
    if material in ("olive", "olive_flat", "steel", "blue", "green", "gray"):
        for _ in range(width * height // 150):
            x, y = rng.randint(1, max(1, width - 2)), rng.randint(1, max(1, height - 2))
            if x < width and y < height:
                image.putpixel((x, y), shade(base, 30 if rng.random() < 0.6 else -22) + (255,))
    return image


def face_size(e, face):
    return tuple(max(1, math.ceil((e["to"][i] - e["from"][i]) * PPU - 1e-6)) for i in FACES[face])


def bake(elements):
    keys = sorted({(e["material"], *face_size(e, f)) for e in elements for f in e.get("only", FACES)}, key=lambda k: (-k[2], -k[1], str(k[0])))
    # nothing beside a disc, or its corners show it
    gap = lambda key: 4 if key[0][0] == "disc" else 0
    size = 64
    while True:
        spots, x, y, row = {}, 0, 0, 0
        for key in keys:
            if x + key[1] + 2 * gap(key) > size:
                x, y, row = 0, y + row, 0
            spots[key] = (x + gap(key), y + gap(key))
            x, row = x + key[1] + 2 * gap(key), max(row, key[2] + 2 * gap(key))
        if y + row <= size and max(k[1] + 2 * gap(k) for k in keys) <= size:
            break
        size *= 2
    atlas = Image.new("RGBA", (size, size))
    for (material, w, h), spot in spots.items():
        atlas.paste(patch(material, w, h, random.Random(f"{material}{w}x{h}")), spot)
    out = []
    for e in elements:
        faces = {}
        for f in e.get("only", FACES):
            w, h = face_size(e, f)
            x, y = spots[(e["material"], w, h)]
            faces[f] = {"uv": [v * 16 / size for v in (x, y, x + w, y + h)], "texture": "#atlas"}
        element = {"from": [round(v, 3) for v in e["from"]], "to": [round(v, 3) for v in e["to"]], "faces": faces}
        if e["glows"]:
            element["light_emission"] = 15
        if "turn" in e:
            axis, angle, origin = e["turn"]
            element["rotation"] = {"origin": [round(v, 3) for v in origin], "axis": axis, "angle": angle}
        if "whole" in e:
            element["whole"] = e["whole"]
        out.append(element)
    return atlas, out


def terminal():
    """A field command terminal: a steel cabinet with a keyboard shelf, a hooded map screen and a radio with a whip antenna. North is the front."""
    b = [
        # feet and plinth
        *[box([x, 0, z], [x + 2.4, 0.9, z + 2.4], "dark") for x in (0.8, 12.8) for z in (3.2, 12.8)],
        box([1.25, 0.7, 3.5], [14.75, 1.5, 14.9], "black"),
        # cabinet with a frame around two drawers
        box([1.4, 1.4, 4.2], [14.6, 8.2, 14.6], "olive"),
        *[box([x, 1.3, 3.8], [x + 1.2, 8.3, 5], "steel") for x in (1.1, 13.7)],
        box([2.2, 1.5, 3.9], [13.8, 2.1, 4.4], "steel"),
        box([2.2, 7.5, 3.9], [13.8, 8.1, 4.4], "steel"),
        box([2.6, 2.4, 3.8], [9.6, 4.7, 4.3], "olive_flat"),
        box([2.6, 5, 3.8], [9.6, 7.2, 4.3], "olive_flat"),
        box([4.9, 3.6, 3.3], [7.3, 4, 3.85], "gunmetal"),
        box([4.9, 6.1, 3.3], [7.3, 6.5, 3.85], "gunmetal"),
        box([10.1, 2.4, 3.85], [13.4, 7.2, 4.3], "vent"),
        # sides: carry handles and vents
        *[box([x0, 5.4, 7], [x1, 6, 11.6], "gunmetal") for x0, x1 in ((0.5, 1), (15, 15.5))],
        *[box([x0, 5.3, z], [x1, 6.1, z + 0.6], "steel") for x0, x1 in ((0.45, 1.5), (14.5, 15.55)) for z in (6.8, 11.2)],
        *[box([x0, 2.2, 6.4], [x1, 4.6, 12.2], "vent") for x0, x1 in ((1.2, 1.6), (14.4, 14.8))],
        # shelf and keyboard
        box([0.8, 8.2, 1], [15.2, 9, 15], "steel"),
        box([0.6, 8.05, 0.8], [15.4, 8.45, 1.6], "gunmetal"),
        *[box([x, 6.6, 1.9], [x + 0.8, 8.25, 4.25], "gunmetal") for x in (2.4, 12.8)],
        box([2.2, 9, 1.7], [10.6, 9.45, 5], "dark"),
        *[box([2.55 + 0.78 * i, 9.4, 2.05 + 0.72 * j], [3.1 + 0.78 * i, 9.75, 2.55 + 0.72 * j], "key") for i in range(10) for j in range(3)],
        box([4.4, 9.4, 4.3], [8.4, 9.75, 4.75], "key"),
        # folded paper map and pencil on the shelf
        box([11.2, 9, 1.9], [14.4, 9.12, 4.8], "tan"),
        box([12.3, 9.1, 2.3], [14.1, 9.22, 4.4], "tan"),
        box([11.5, 9.1, 2.2], [11.75, 9.35, 4.4], "red"),
        # screen housing with a hood
        box([1.6, 9, 7], [14.4, 15.4, 13], "olive"),
        box([2.2, 9.5, 6.75], [11.4, 14.7, 7.1], "black"),
        box([2.7, 10, 6.6], [10.9, 14.2, 6.9], "screen", True),
        box([2.1, 9.3, 6.2], [2.7, 14.8, 7.05], "gunmetal"),
        box([10.9, 9.3, 6.2], [11.5, 14.8, 7.05], "gunmetal"),
        box([2.65, 9.35, 6.25], [10.95, 9.95, 7], "gunmetal"),
        box([1.9, 14.7, 5.4], [11.7, 15.2, 7.2], "gunmetal"),
        box([1.5, 15.3, 6.9], [14.5, 15.7, 13.2], "steel"),
        # radio beside the screen: speaker, dials, lamp
        box([11.8, 9.5, 6.7], [14.1, 14.8, 7.05], "dark"),
        box([12.05, 12.6, 6.55], [13.85, 14.5, 6.85], "vent"),
        *[box([12.15 + 0.95 * i, 11.2, 6.2], [12.85 + 0.95 * i, 11.9, 6.75], "steel") for i in range(2)],
        *[box([12.4 + 0.95 * i, 11.55, 6.05], [12.6 + 0.95 * i, 11.95, 6.3], "red") for i in range(2)],
        box([12.2, 9.9, 6.4], [12.8, 10.5, 6.75], "lamp", True),
        box([13.1, 9.9, 6.45], [13.8, 10.5, 6.75], "brass"),
        # back: cooling and cables
        box([3, 9.8, 12.9], [13, 14.4, 13.5], "vent"),
        box([2.6, 2.2, 14.5], [13.4, 7.4, 15], "vent"),
        *[box([x, 7, 13.4], [x + 0.6, 10.6, 14], "black") for x in (4.2, 5.4)],
        box([3.9, 8.9, 13.3], [6.3, 9.7, 14.2], "gunmetal"),
        # antenna, folded down along the top so that it stays inside the block
        box([12.9, 15.6, 11.6], [14.1, 16, 12.8], "dark"),
        box([13.3, 15.65, 7.4], [13.7, 15.95, 11.7], "black"),
        box([13.2, 15.62, 7], [13.8, 15.98, 7.5], "brass"),
    ]
    return b


PLANES = {(0, "from"): "west", (0, "to"): "east", (1, "from"): "down", (1, "to"): "up", (2, "from"): "north", (2, "to"): "south"}


def flush(a, b, axis, side):
    """Whether both show a face there that could lie in one plane. Turned parts only ever share the planes of their own thing."""
    face = PLANES[axis, side]
    return "turn" not in a and "turn" not in b and all(face in e.get("only", FACES) for e in (a, b))


def clash(a, b):
    for axis in range(3):
        for side in ("from", "to"):
            if flush(a, b, axis, side) and abs(a[side][axis] - b[side][axis]) < 1e-6 and all(
                    min(a["to"][o], b["to"][o]) - max(a["from"][o], b["from"][o]) > 1e-6 for o in range(3) if o != axis):
                return f"{'xyz'[axis]} {side} {a[side][axis]}: {a['material']} {a['from']} and {b['material']} {b['from']}"
    return None


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def main():
    elements = terminal()
    hits = [hit for a, b in itertools.combinations(elements, 2) if (hit := clash(a, b))]
    outside = [e for e in elements if min(e["from"]) < 0 or max(e["to"]) > 16]
    print(f"raid_terminal: {len(elements)} boxes, {len(hits)} faces in the same plane, {len(outside)} outside the block")
    for hit in hits[:20]:
        print("  ", hit)
    if "--check" not in sys.argv:
        atlas, baked = bake(elements)
        texture = ASSETS / "textures/block/raid_terminal.png"
        texture.parent.mkdir(parents=True, exist_ok=True)
        atlas.save(texture)
        write(ASSETS / "models/block/raid_terminal.json", {"parent": "minecraft:block/block", "textures": {"atlas": "ot:block/raid_terminal", "particle": "ot:block/raid_terminal"}, "elements": baked,
              "display": {"gui": {"rotation": [30, 225, 0], "scale": [0.625, 0.625, 0.625]}}})
        write(ASSETS / "blockstates/raid_terminal.json", {"variants": {f"facing={f}": {"model": "ot:block/raid_terminal", **({"y": y} if y else {})}
              for f, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}})
        write(ASSETS / "items/raid_terminal.json", {"model": {"type": "minecraft:model", "model": "ot:block/raid_terminal"}})
        data = ASSETS.parent.parent / "data"
        write(data / "ot/loot_table/blocks/raid_terminal.json", {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": "ot:raid_terminal"}],
              "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
        write(data / "minecraft/tags/block/mineable/pickaxe.json", {"values": ["ot:raid_terminal"]})
    return 1 if hits or outside else 0


if __name__ == "__main__":
    sys.exit(main())
