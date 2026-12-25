"""Builds a raid map as a grid of block states, checks it, and writes it in the mod's map format (see MapFile and MapChunks)."""
import gzip
import io
import math
import re
import struct
import zipfile
from collections import deque
from pathlib import Path

import numpy as np

AIR = "air"
JAVA = Path(__file__).resolve().parent.parent / "version-26.3/src/main/java/com/itmecasey/ot/MapBlocks.java"


def vehicles():
    """name -> (width, length, height, boxes), as in MapBlocks.java."""
    out = {}
    for name, w, l, h, boxes in re.findall(r'vehicle\("(\w+)", (\d+), (\d+), (\d+), new double\[\]\[\] \{(.*)\}\);', JAVA.read_text(encoding="utf-8")):
        out[name] = (int(w), int(l), int(h), [[float(v) for v in b.split(",")] for b in re.findall(r"\{([^{}]*)\}", boxes)])
    return out


def cells(name):
    """The parts of a vehicle that are there: (part, right, back, up)."""
    w, l, h, boxes = VEHICLES[name]
    for part in range(w * l * h):
        i, j, k = part % w, part // w % l, part // (w * l)
        if any(b[0] < i * 16 + 16 and b[3] > i * 16 and b[1] < k * 16 + 16 and b[4] > k * 16 and b[2] < j * 16 + 16 and b[5] > j * 16 for b in boxes):
            yield part, i, j, k


VEHICLES = vehicles()
DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
PANES = ("industrial_window", "broken_industrial_window", "chain_link_fence", "barbed_wire", "torn_chain_link_fence", "chain_link_post", "razor_wire", "concrete_fence", "sheet_metal_fence", "board_fence")
TUBES = ("rusted_pipe", "painted_pipe", "thin_pipe", "air_duct", "dead_branch")
PLANTS = ("nettles", "thistles", "ferns", "fallen_leaves", "dead_grass", "tall_dead_grass", "weeds", "brambles", "bare_shrub", "reeds", "dry_fern")
CLUTTER = ("trash_bin", "wheelie_bin", "trash_bags", "litter", "cardboard_boxes", "firewood_pile", "plank_stack", "old_tire", "tire_pile", "burn_barrel", "shopping_cart", "mattress", "jerry_cans", "traffic_cone",
           "washing_machine", "paint_buckets", "brick_pallet", "ibc_tote", "dirty_ibc_tote", "armchair", "dining_table", "wooden_chair", "coffee_table", "kitchen_counter", "kitchen_sink", "stove", "television", "toilet",
           "washbasin", "filing_cabinet", "dresser", "floor_lamp", "broken_floor_lamp")
LAMPS = ("tube_light", "street_lamp", "flood_light", "wall_lamp", "hanging_lamp", "emergency_light", "floor_lamp")
HUNG = tuple(b + n for n in ("wall_lamp", "hanging_lamp", "emergency_light") for b in ("", "broken_"))
# things without a full side, which fences and windows do not hold on to
GREEN = ("bush", "hedge", "autumn_leaves", "green_leaves", "pine_needles")
WIRES = ("power_line", "low_power_line")
GEAR = ("tank_trap", "ammo_crates", "artillery_shells", "shell_casings", "field_radio")
OPEN = GEAR + ("camo_net",) + PLANTS + HUNG + GREEN + WIRES + ("red_drum", "yellow_drum", "green_drum", "wooden_barrel", "drum_pallet", "power_pole", "power_pole_top", "power_pole_transformer", "tree_stump") + ("ivy", "lamp_post", "street_lamp", "broken_street_lamp", "flood_light", "broken_flood_light", "railing", "catwalk", "steel_ladder", "pallet", "railway_track", "tube_light", "broken_tube_light", "exit_sign", "warning_sign", "valve", "thin_pipe",
                 *CLUTTER, "concrete_rubble", "brick_rubble", "metal_scrap", "steel_beam", "work_light", "office_chair", "office_desk", "blue_drum", "rusted_drum", "fallen_drum", "tire_stack", "radiator",
                 "lathe", "press", "control_panel", "conveyor", "workbench", "metal_shelf", "electrical_cabinet", "gas_cylinders", "cinder_blocks", "concrete_barrier", "cable_reel", "buffer_stop",
                 "steel_door", "office_door", "locked_door", "rolling_door", "catwalk_stairs", "bunk_bed", *VEHICLES, "lever", "dead_branch", "dead_log", "timber_beam", "sandbags", "turnstile", "bollard", "park_bench", "headstone", "mine_cart", "pine_needles", "water", "air_duct", "rusted_pipe", "painted_pipe")
# what a player walks through
PASS = PLANTS + HUNG + WIRES + ("shell_casings", "camo_net",) + ("razor_wire",) + ("ivy", "litter", "tube_light", "broken_tube_light", "exit_sign", "warning_sign", "valve", "steel_door", "office_door", "locked_door", "rolling_door", "barbed_wire", "lever", "steel_ladder")
LOW = ("trash_bags", "old_tire", "mattress", "paint_buckets", "pallet", "railway_track", "concrete_rubble", "brick_rubble", "metal_scrap")


def state(name, **props):
    return name + ("[" + ",".join(f"{k}={str(v).lower()}" for k, v in sorted(props.items())) + "]" if props else "")


def split(s):
    name, _, rest = s.partition("[")
    return name, dict(p.split("=") for p in rest.rstrip("]").split(",")) if rest else {}


class World:
    def __init__(self, width, length, low, high, seed, biome="ot:raid", tile=0):
        """With {@code tile} the field of patches is made for a square that wide and repeated."""
        self.biome = biome
        self.w, self.l, self.low, self.h = width, length, low, high - low
        self.states, self.ids = [AIR], {AIR: 0}
        self.a = np.zeros((width, self.h, length), np.uint16)
        self.r = np.random.default_rng(seed)
        width, length = (tile, tile) if tile else (width, length)
        # patches a few blocks wide with ragged edges: where walls crack and moss grows
        coarse = self.r.random((width // 5 + 2, self.h // 5 + 2, length // 5 + 2))
        field = coarse
        for axis, n in enumerate((width, self.h, length)):
            at = np.arange(n) / 5
            i, f = at.astype(int), at - at.astype(int)
            shape = [1, 1, 1]
            shape[axis] = n
            field = np.take(field, i, axis) * (1 - f.reshape(shape)) + np.take(field, i + 1, axis) * f.reshape(shape)
        field = field + self.r.random(field.shape) * 0.22
        order = np.argsort(field, axis=None)
        rank = np.empty(field.size, np.float32)
        rank[order] = np.linspace(0, 1, field.size, dtype=np.float32)
        self.patch = rank.reshape(field.shape)
        if tile:
            self.patch = np.tile(self.patch, (-(-self.w // tile), 1, -(-self.l // tile)))[:self.w, :, :self.l]

    def id(self, s):
        if s not in self.ids:
            self.ids[s] = len(self.states)
            self.states.append(s)
        return self.ids[s]

    def inside(self, x, y, z):
        return 0 <= x < self.w and 0 <= y - self.low < self.h and 0 <= z < self.l

    def get(self, x, y, z):
        return self.states[self.a[x, y - self.low, z]] if self.inside(x, y, z) else AIR

    def name(self, x, y, z):
        return self.get(x, y, z).partition("[")[0]

    def set(self, x, y, z, s, over=True):
        if self.inside(x, y, z) and (over or self.a[x, y - self.low, z] == 0):
            self.a[x, y - self.low, z] = self.id(s)
            return True
        return False

    def free(self, x, y, z):
        return self.inside(x, y, z) and self.a[x, y - self.low, z] == 0

    def fill(self, x0, y0, z0, x1, y1, z1, what):
        """Both corners are filled. {@code what} is a state or a list of (state, share); the first takes what is left."""
        x0, x1, z0, z1 = max(0, min(x0, x1)), min(self.w - 1, max(x0, x1)), max(0, min(z0, z1)), min(self.l - 1, max(z0, z1))
        y0, y1 = max(self.low, min(y0, y1)) - self.low, min(self.low + self.h - 1, max(y0, y1)) - self.low
        if x0 > x1 or y0 > y1 or z0 > z1:
            return
        at = np.s_[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1]
        if isinstance(what, str):
            self.a[at] = self.id(what)
            return
        patch = self.patch[at]
        out = np.full(patch.shape, self.id(what[0][0]), np.uint16)
        # shares are taken from both ends in turn, so that different kinds of damage are in different places
        low, high = 0.0, 1.0
        for i, (s, share) in enumerate(what[1:]):
            if i % 2 == 0:
                out[(patch >= low) & (patch < low + share)] = self.id(s)
                low += share
            else:
                out[(patch < high) & (patch >= high - share)] = self.id(s)
                high -= share
        self.a[at] = out

    def paint(self, where, what):
        """Like fill, for every block where the array says so."""
        if isinstance(what, str):
            self.a[where] = self.id(what)
            return
        patch = self.patch[where]
        out = np.full(patch.shape, self.id(what[0][0]), np.uint16)
        low, high = 0.0, 1.0
        for i, (s, share) in enumerate(what[1:]):
            if i % 2 == 0:
                out[(patch >= low) & (patch < low + share)] = self.id(s)
                low += share
            else:
                out[(patch < high) & (patch >= high - share)] = self.id(s)
                high -= share
        self.a[where] = out

    def heights(self):
        return np.arange(self.low, self.low + self.h)[None, :, None]

    def land(self, height, rock, skin, depth=3):
        """Fills every column up to and with {@code height}, the last blocks with the skin."""
        y, h = self.heights(), height[:, None, :]
        self.paint((y <= h - depth) & np.ones_like(self.a, bool), rock)
        self.paint((y <= h) & (y > h - depth), skin)

    def flood(self, where, top):
        """Water in every free block of the marked columns up to and with {@code top}."""
        self.a[(self.a == 0) & (self.heights() <= top) & where[:, None, :]] = self.id("water[level=0]")

    def noise(self, size):
        """Smooth hills from 0 to 1, about {@code size} blocks wide, one number for each column."""
        n = (self.w // size + 2, self.l // size + 2)
        grid = self.r.random(n)
        for axis, length in ((0, self.w), (1, self.l)):
            at = np.arange(length) / size
            i, f = at.astype(int), at - at.astype(int)
            f = f * f * (3 - 2 * f)
            f = f[:, None] if axis == 0 else f[None]
            grid = np.take(grid, i, axis) * (1 - f) + np.take(grid, i + 1, axis) * f
        return grid

    def walls(self, x0, y0, z0, x1, y1, z1, what):
        self.fill(x0, y0, z0, x1, y1, z0, what)
        self.fill(x0, y0, z1, x1, y1, z1, what)
        self.fill(x0, y0, z0, x0, y1, z1, what)
        self.fill(x1, y0, z0, x1, y1, z1, what)

    def clear(self, x0, y0, z0, x1, y1, z1):
        self.fill(x0, y0, z0, x1, y1, z1, AIR)

    def door(self, x, y, z, facing, name="steel_door", hinge="left", is_open=False):
        for half, dy in (("lower", 0), ("upper", 1)):
            self.set(x, y + dy, z, state(name, facing=facing, half=half, hinge=hinge, open=is_open, powered=False))

    def gate(self, x0, y0, z0, x1, y1, z1, facing, is_open=False):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                for y in range(y0, y1 + 1):
                    self.set(x, y, z, state("rolling_door", facing=facing, open=is_open, top=y == y1))

    def vehicle(self, name, x, y, z, facing):
        """A wreck with its lowest corner at (x, z). Does nothing, and says so, where something is in the way."""
        w, l, _, _ = VEHICLES[name]
        fx, fz = DIRS[facing]
        # to the right of the front, and to the back
        rx, rz, bx, bz = -fz, fx, -fx, -fz
        at = [(part, rx * i + bx * j, k, rz * i + bz * j) for part, i, j, k in cells(name)]
        x0, z0 = x - min(a[1] for a in at), z - min(a[3] for a in at)
        if not all(self.free(x0 + a, y + k, z0 + b) or self.name(x0 + a, y + k, z0 + b) in PLANTS for _, a, k, b in at):
            return False
        for part, a, k, b in at:
            self.set(x0 + a, y + k, z0 + b, state(name, facing=facing, part=part))
        return True

    def remove(self, x, y, z):
        """Takes a thing away; of a vehicle or a large piece of furniture all that belongs to it."""
        name, props = split(self.get(x, y, z))
        if name not in VEHICLES:
            return self.set(x, y, z, AIR)
        w, l, _, _ = VEHICLES[name]
        fx, fz = DIRS[props["facing"]]
        rx, rz, bx, bz = -fz, fx, -fx, -fz
        here = int(props["part"])
        i, j, k = here % w, here // w % l, here // (w * l)
        x0, y0, z0 = x - rx * i - bx * j, y - k, z - rz * i - bz * j
        for part, i, j, k in cells(name):
            self.set(x0 + rx * i + bx * j, y0 + k, z0 + rz * i + bz * j, AIR)

    def flight(self, x, y, z, way, steps, wide=2, kind="stained_concrete_stairs", under="stained_concrete"):
        """Stairs that start at (x, y, z) and go up {@code way}; they widen to the right of it. Makes room above."""
        dx, dz = DIRS[way]
        rx, rz = -dz, dx
        for i in range(steps):
            for k in range(wide):
                px, pz = x + dx * i + rx * k, z + dz * i + rz * k
                s = state(kind, facing=way) if kind == "catwalk_stairs" else state(kind, facing=way, half="bottom", shape="straight", waterlogged=False)
                self.set(px, y + i, pz, s)
                for up in range(1, 4):
                    self.set(px, y + i + up, pz, AIR)
                if under:
                    for down in range(y, y + i):
                        self.set(px, down, pz, under)

    def connect(self):
        """What blocks do when a player places them: fences, windows, pipes and branches take hold of what is beside them."""
        kind = np.array([s.partition("[")[0] for s in self.states])
        for i, name in enumerate(list(kind)):
            if name not in PANES and name not in TUBES:
                continue
            for x, y, z in np.argwhere(self.a == i):
                props = {}
                for side, (dx, dz) in DIRS.items():
                    nx, nz = x + dx, z + dz
                    other = self.states[self.a[nx, y, nz]].partition("[")[0] if 0 <= nx < self.w and 0 <= nz < self.l else name
                    if name in PANES:
                        props[side] = other in PANES or other != AIR and other not in OPEN and not other.endswith(("_slab", "_stairs"))
                    else:
                        props[side] = other == name
                if name in PANES:
                    props["waterlogged"] = False
                else:
                    for side, dy in (("up", 1), ("down", -1)):
                        other = self.states[self.a[x, y + dy, z]].partition("[")[0] if 0 <= y + dy < self.h else AIR
                        props[side] = other == name or name == "dead_branch" and other == "dead_log"
                    if name == "dead_branch":
                        for side, (dx, dz) in DIRS.items():
                            if 0 <= x + dx < self.w and 0 <= z + dz < self.l:
                                props[side] |= self.states[self.a[x + dx, y, z + dz]].startswith("dead_log")
                    held = split(self.states[i])[1]
                    for side, v in held.items():
                        props[side] |= v == "true"
                self.a[x, y, z] = self.id(state(name, **props))

    # ---------------------------------------------------------------- checks

    def solid(self):
        """For every block how much of it stands in the way: 0 nothing, 1 something to step on, 2 all of it; and what can be climbed or swum in."""
        high, soft = [], []
        for s in self.states:
            name, props = split(s)
            free = s == AIR or name in PASS or name in ("railing", "water")
            low = name in LOW or name.endswith("_stairs") or name.endswith("_slab") and props.get("type") == "bottom"
            high.append(0 if free else 1 if low else 2)
            soft.append(1 if name in ("steel_ladder", "ivy") else 2 if name == "water" else 3 if name == "railing" else 0)
        return np.array(high, np.uint8)[self.a], np.array(soft, np.uint8)[self.a]

    def changed(self):
        del self._solid

    def reach(self, start, shut=(), bold=False, back=False, trace=None):
        """
        Every place a player can walk, jump, climb, swim or drop to from {@code start}. {@code shut} are boxes nobody passes. The bold also
        climb over railings and drop 22 blocks instead of 3. With {@code back} also gives the places there is no way back from.
        """
        if not hasattr(self, "_solid"):
            self._solid = self.solid()
        high, soft = self._solid
        if shut:
            high = high.copy()
            for (x0, y0, z0), (x1, y1, z1) in shut:
                high[x0:x1 + 1, y0 - self.low:y1 - self.low + 1, z0:z1 + 1] = 9
        X, Y, Z = self.w, self.h, self.l
        # one layer of solid below and nothing above, so that no index leaves the map
        H = np.pad(high, ((0, 0), (1, 4), (0, 0)))
        H[:, 0] = 2
        T = np.pad(soft, ((0, 0), (1, 4), (0, 0))).tobytes()
        shape = Y + 5
        H = H.tobytes()
        up, right = Z, shape * Z
        rails = {}
        if not bold:
            for i, s in enumerate(self.states):
                name, props = split(s)
                if name == "railing":
                    for x, y, z in np.argwhere(self.a == i):
                        rails[int(x * right + (y + 1) * up + z)] = {k for k, v in props.items() if v == "true"}

        def index(p):
            return p[0] * right + (p[1] - self.low + 1) * up + p[2]

        def stands(i):
            return H[i] < 2 and H[i + up] == 0 and (H[i] or H[i - up] or T[i] in (1, 2))
        far = 22 if bold else 3
        first = index(start)
        came = {first: -1}
        todo = deque([first])
        edges = {} if back else None
        while todo:
            i = todo.popleft()
            x, rest = divmod(i, right)
            z = rest % Z
            to = []
            wet = T[i] == 2
            for side, d, inside in (("north", -1, z > 0), ("south", 1, z < Z - 1), ("east", right, x < X - 1), ("west", -right, x > 0)):
                if not inside:
                    continue
                n = i + d
                if rails and (side in rails.get(i, ()) or OPPOSITE[side] in rails.get(n, ())):
                    continue
                if wet and T[n] == 2 and H[n] == 0:
                    to.append(n)
                if H[i + 2 * up] == 0 and H[n + up] < 2 and H[n] and stands(n + up):
                    to.append(n + up)
                if H[n + up] == 0 and H[n] < 2:
                    k = n
                    for down in range(200):
                        if H[k] >= 2:
                            break
                        if T[k] == 2 or down <= far and stands(k):
                            to.append(k)
                            break
                        k -= up
            if T[i] in (1, 2):
                if H[i + up] == 0 and H[i + 2 * up] == 0 or wet and T[i + up] == 2:
                    to.append(i + up)
            if T[i - up] in (1, 2) and H[i - up] == 0:
                to.append(i - up)
            for n in to:
                if n not in came:
                    came[n] = i
                    todo.append(n)
            if back:
                for n in to:
                    edges.setdefault(n, []).append(i)

        def place(i):
            x, rest = divmod(i, right)
            y, z = divmod(rest, Z)
            return x, y - 1 + self.low, z
        if trace is not None:
            i, out = index(trace), []
            while i in came and i != -1:
                out.append(place(i))
                i = came[i]
            return out[::-1]
        seen = {place(i) for i in came}
        if not back:
            return seen
        home, todo = {first}, deque([first])
        while todo:
            for n in edges.get(todo.popleft(), ()):
                if n not in home:
                    home.add(n)
                    todo.append(n)
        return seen, {place(i) for i in came if i not in home}

    def way(self, a, b, shut):
        """A few steps of the shortest way, to find a hole in a divide."""
        steps = self.reach(a, shut, bold=True, trace=b)
        return steps[::max(1, len(steps) // 14)]

    def leaks(self):
        """Water that would run off as soon as something next to it changes."""
        names = [s.partition("[")[0] for s in self.states]
        loose = np.isin(self.a, [i for i, n in enumerate(names) if n == AIR or n in PLANTS or n == "ivy"])
        still = np.isin(self.a, [i for i, s in enumerate(self.states) if s == "water[level=0]"])
        fall = np.isin(self.a, [i for i, s in enumerate(self.states) if s == "water[level=8]"])
        bad = np.zeros_like(still)
        bad[:, 1:] |= still[:, 1:] & loose[:, :-1]
        bad[1:] |= still[1:] & loose[:-1]
        bad[:-1] |= still[:-1] & loose[1:]
        bad[:, :, 1:] |= still[:, :, 1:] & loose[:, :, :-1]
        bad[:, :, :-1] |= still[:, :, :-1] & loose[:, :, 1:]
        # the scenery outside repeats the outermost chunk
        bad[0] |= still[0] & loose[15]
        bad[-1] |= still[-1] & loose[-16]
        bad[:, :, 0] |= still[:, :, 0] & loose[:, :, 15]
        bad[:, :, -1] |= still[:, :, -1] & loose[:, :, -16]
        bad[:, :-1] |= fall[:, :-1] & ~(still | fall)[:, 1:]
        at = np.argwhere(bad)
        return [f"{len(at)} blocks of water leak, such as {[(int(x), int(y) + self.low, int(z)) for x, y, z in at[::max(1, len(at) // 6)][:7]]}"] if len(at) else []

    # ---------------------------------------------------------------- output

    def save(self, path, hole=0):
        """With a {@code hole} only what lies in a rim that many chunks wide."""
        assert self.w % 16 == 0 and self.l % 16 == 0 and self.low % 16 == 0 and self.h % 16 == 0
        cw, cl = self.w // 16, self.l // 16
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            def entry(name, data):
                info = zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, data)
            entry("map", struct.pack(">iii", 1, cw, cl))
            for cz in range(cl):
                for cx in range(cw):
                    if hole and hole <= cx < cw - hole and hole <= cz < cl - hole:
                        continue
                    sections = []
                    for s in range(self.h // 16):
                        block = self.a[cx * 16:cx * 16 + 16, s * 16:s * 16 + 16, cz * 16:cz * 16 + 16]
                        if block.any():
                            sections.append({"y": ("int", self.low // 16 + s), "blocks": self.palette(block), "biomes": {"palette": [self.biome]}})
                    if sections:
                        entry(str(cz * cw + cx), nbt({"sections": sections, "block_entities": [], "entities": []}))

    def palette(self, block):
        flat = block.transpose(1, 2, 0).reshape(-1)  # y, z, x
        used, index = np.unique(flat, return_inverse=True)
        palette = []
        for i in used:
            name, props = split(self.states[i])
            entry = {"id": name if ":" in name else ("minecraft:" if name in VANILLA else "ot:") + name}
            if props:
                entry["properties"] = props
            palette.append(entry)
        out = {"palette": palette}
        if len(used) > 1:
            bits = max(4, math.ceil(math.log2(len(used))))
            per = 64 // bits
            index = np.concatenate([index, np.zeros(-len(index) % per, index.dtype)]).reshape(-1, per).astype(np.uint64)
            out["data"] = np.bitwise_or.reduce(index << (np.arange(per, dtype=np.uint64) * np.uint64(bits)), axis=1)
        return out


VANILLA = {"air", "lever", "coarse_dirt", "water", "stone"}


def nbt(root):
    out = io.BytesIO()

    def text(s):
        b = s.encode()
        out.write(struct.pack(">H", len(b)) + b)

    def kind(v):
        return 10 if isinstance(v, dict) else 9 if isinstance(v, list) else 8 if isinstance(v, str) else 12 if isinstance(v, np.ndarray) else 3

    def value(v):
        if isinstance(v, dict):
            for k, e in v.items():
                out.write(bytes([kind(e)]))
                text(k)
                value(e)
            out.write(b"\0")
        elif isinstance(v, list):
            out.write(struct.pack(">bi", kind(v[0]) if v else 0, len(v)))
            for e in v:
                value(e)
        elif isinstance(v, str):
            text(v)
        elif isinstance(v, np.ndarray):
            out.write(struct.pack(">i", len(v)) + v.astype(">u8").tobytes())
        else:
            out.write(struct.pack(">i", v[1]))
    out.write(b"\x0a\0\0")
    value(root)
    return gzip.compress(out.getvalue(), 9, mtime=0)
