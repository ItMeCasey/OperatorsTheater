"""Core mesh builders, winding/UV validators, and NeoForge 26.3 OBJ exporter."""

import json
import math
import os
import numpy as np

UV_MIN = 0.004
UV_MAX = 0.996


def clamp_uv(u, v):
    return (
        max(UV_MIN, min(UV_MAX, float(u))),
        max(UV_MIN, min(UV_MAX, float(v))),
    )


class MeshPart:
    def __init__(self, name, material):
        self.name = name
        self.material = material
        self.verts = []
        self.uvs = []
        self.norms = []
        self.faces = []

    def add_v(self, p):
        self.verts.append([float(p[0]), float(p[1]), float(p[2])])
        return len(self.verts) - 1

    def add_uv(self, u, v):
        cu, cv = clamp_uv(u, v)
        self.uvs.append([cu, cv])
        return len(self.uvs) - 1

    def add_n(self, n):
        v = np.asarray(n, dtype=np.float64)
        l = float(np.linalg.norm(v))
        if l > 1e-12:
            v = v / l
        else:
            v = np.array([0.0, 1.0, 0.0])
        self.norms.append([float(v[0]), float(v[1]), float(v[2])])
        return len(self.norms) - 1

    def add_tri(self, a, b, c):
        self.faces.append((a, b, c))

    def add_quad(self, a, b, c, d):
        self.faces.append((a, b, c))
        self.faces.append((a, c, d))

    def signed_volume(self):
        if not self.faces:
            return 0.0
        vs = np.asarray(self.verts, dtype=np.float64)
        idx = np.array([[f[0][0], f[1][0], f[2][0]] for f in self.faces], dtype=np.int32)
        p0 = vs[idx[:, 0]]
        p1 = vs[idx[:, 1]]
        p2 = vs[idx[:, 2]]
        return float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2))) / 6.0)

    def ensure_positive_volume(self):
        if self.signed_volume() < 0.0:
            self.faces = [(a, c, b) for (a, b, c) in self.faces]
            self.norms = [[-nx, -ny, -nz] for (nx, ny, nz) in self.norms]

    def recompute_smooth_normals(self):
        vs = np.asarray(self.verts, dtype=np.float64)
        acc = np.zeros_like(vs)
        for f in self.faces:
            i0, i1, i2 = f[0][0], f[1][0], f[2][0]
            fn = np.cross(vs[i1] - vs[i0], vs[i2] - vs[i0])
            acc[i0] += fn
            acc[i1] += fn
            acc[i2] += fn
        lens = np.linalg.norm(acc, axis=1, keepdims=True)
        norms = np.where(lens > 1e-12, acc / np.maximum(lens, 1e-12), np.array([0.0, 1.0, 0.0]))
        self.norms = norms.tolist()
        self.faces = [((a[0], a[1], a[0]), (b[0], b[1], b[0]), (c[0], c[1], c[0])) for (a, b, c) in self.faces]

    def recompute_flat_normals(self):
        vs = np.asarray(self.verts, dtype=np.float64)
        self.norms = []
        new_faces = []
        for f in self.faces:
            i0, i1, i2 = f[0][0], f[1][0], f[2][0]
            fn = np.cross(vs[i1] - vs[i0], vs[i2] - vs[i0])
            ni = self.add_n(fn)
            new_faces.append(((f[0][0], f[0][1], ni), (f[1][0], f[1][1], ni), (f[2][0], f[2][1], ni)))
        self.faces = new_faces

    def transform(self, fn):
        self.verts = [list(fn(v)) for v in self.verts]
        self.recompute_smooth_normals()
        self.ensure_positive_volume()
        return self

    def rotate_y(self, angle_rad, pivot=(0.5, 0.0, 0.5)):
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        px, py, pz = pivot
        new_v = []
        for x, y, z in self.verts:
            dx, dz = x - px, z - pz
            new_v.append([px + dx * c + dz * s, y, pz - dx * s + dz * c])
        self.verts = new_v
        new_n = []
        for nx, ny, nz in self.norms:
            new_n.append([nx * c + nz * s, ny, -nx * s + nz * c])
        self.norms = new_n
        return self

    def rotate_x(self, angle_rad, pivot=(0.5, 0.5, 0.5)):
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        px, py, pz = pivot
        new_v = []
        for x, y, z in self.verts:
            dy, dz = y - py, z - pz
            new_v.append([x, py + dy * c - dz * s, pz + dy * s + dz * c])
        self.verts = new_v
        new_n = []
        for nx, ny, nz in self.norms:
            new_n.append([nx, ny * c - nz * s, ny * s + nz * c])
        self.norms = new_n
        return self

    def rotate_z(self, angle_rad, pivot=(0.5, 0.5, 0.5)):
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        px, py, pz = pivot
        new_v = []
        for x, y, z in self.verts:
            dx, dy = x - px, y - py
            new_v.append([px + dx * c - dy * s, py + dx * s + dy * c, z])
        self.verts = new_v
        new_n = []
        for nx, ny, nz in self.norms:
            new_n.append([nx * c - ny * s, nx * s + ny * c, nz])
        self.norms = new_n
        return self

    def translate(self, dx, dy, dz):
        self.verts = [[v[0] + dx, v[1] + dy, v[2] + dz] for v in self.verts]
        return self


def rounded_rect_profile(w, h, r, segs=3):
    r = min(r, w * 0.48, h * 0.48)
    hw, hh = w * 0.5 - r, h * 0.5 - r
    corners = [
        (hw, hh, 0.0, math.pi * 0.5),
        (-hw, hh, math.pi * 0.5, math.pi),
        (-hw, -hh, math.pi, math.pi * 1.5),
        (hw, -hh, math.pi * 1.5, math.tau),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(segs):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def circle_profile(rx, ry=None, n=16):
    if ry is None:
        ry = rx
    return [(rx * math.cos(math.tau * i / n), ry * math.sin(math.tau * i / n)) for i in range(n)]


def cubic_bezier_2d(p0, p1, p2, p3, steps=12):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def make_swept(name, material, frames, profile_pts, cap_ends=True, smooth_profile=False, closed_path=False):
    part = MeshPart(name, material)
    npf = len(profile_pts)
    nfr = len(frames)

    arc = [0.0]
    for i in range(1, nfr):
        arc.append(arc[-1] + float(np.linalg.norm(np.asarray(frames[i][0]) - np.asarray(frames[i - 1][0]))))
    parc = [0.0]
    for j in range(1, npf + 1):
        p0 = np.asarray(profile_pts[j - 1])
        p1 = np.asarray(profile_pts[j % npf])
        parc.append(parc[-1] + float(np.linalg.norm(p1 - p0)))
    total_p = max(parc[-1], 1e-6)
    total_a = max(arc[-1], 1e-6)

    ring_vi, ring_ti, ring_ni = [], [], []
    for i, (c, r, u) in enumerate(frames):
        c = np.asarray(c, dtype=np.float64)
        r = np.asarray(r, dtype=np.float64)
        u = np.asarray(u, dtype=np.float64)
        vs_i, ts_i, ns_i = [], [], []
        for j, (px, py) in enumerate(profile_pts):
            pt = c + r * px + u * py
            vs_i.append(part.add_v(pt))
            uu = UV_MIN + (arc[i] / total_a) * (UV_MAX - UV_MIN) * 0.96
            vv = UV_MIN + (parc[j] / total_p) * (UV_MAX - UV_MIN) * 0.96
            ts_i.append(part.add_uv(uu, vv))
            if smooth_profile:
                ns_i.append(part.add_n(r * px + u * py))
            else:
                ns_i.append(-1)
        ring_vi.append(vs_i)
        ring_ti.append(ts_i)
        ring_ni.append(ns_i)

    seg_count = nfr if closed_path else nfr - 1
    for i in range(seg_count):
        i2 = (i + 1) % nfr
        for j in range(npf):
            j2 = (j + 1) % npf
            v00, v10, v11, v01 = ring_vi[i][j], ring_vi[i2][j], ring_vi[i2][j2], ring_vi[i][j2]
            t00, t10, t11, t01 = ring_ti[i][j], ring_ti[i2][j], ring_ti[i2][j2], ring_ti[i][j2]
            if smooth_profile:
                n00, n10, n11, n01 = ring_ni[i][j], ring_ni[i2][j], ring_ni[i2][j2], ring_ni[i][j2]
            else:
                p00 = np.asarray(part.verts[v00])
                p10 = np.asarray(part.verts[v10])
                p11 = np.asarray(part.verts[v11])
                ni = part.add_n(np.cross(p10 - p00, p11 - p00))
                n00 = n10 = n11 = n01 = ni
            part.add_quad((v00, t00, n00), (v10, t10, n10), (v11, t11, n11), (v01, t01, n01))

    if cap_ends and not closed_path:
        max_px = max(1e-4, max(abs(p[0]) for p in profile_pts))
        max_py = max(1e-4, max(abs(p[1]) for p in profile_pts))
        c0 = np.asarray(frames[0][0], dtype=np.float64)
        c1 = np.asarray(frames[1][0], dtype=np.float64)
        ns = part.add_n(-(c1 - c0))
        cvs = part.add_v(c0)
        cts = part.add_uv(0.5, 0.5)
        for j in range(npf):
            j2 = (j + 1) % npf
            vt0 = part.add_uv(0.5 + 0.4 * profile_pts[j][0] / max_px, 0.5 + 0.4 * profile_pts[j][1] / max_py)
            vt1 = part.add_uv(0.5 + 0.4 * profile_pts[j2][0] / max_px, 0.5 + 0.4 * profile_pts[j2][1] / max_py)
            part.add_tri((cvs, cts, ns), (ring_vi[0][j2], vt1, ns), (ring_vi[0][j], vt0, ns))

        ce = np.asarray(frames[-1][0], dtype=np.float64)
        cp = np.asarray(frames[-2][0], dtype=np.float64)
        ne = part.add_n(ce - cp)
        cve = part.add_v(ce)
        cte = part.add_uv(0.5, 0.5)
        for j in range(npf):
            j2 = (j + 1) % npf
            vt0 = part.add_uv(0.5 + 0.4 * profile_pts[j][0] / max_px, 0.5 + 0.4 * profile_pts[j][1] / max_py)
            vt1 = part.add_uv(0.5 + 0.4 * profile_pts[j2][0] / max_px, 0.5 + 0.4 * profile_pts[j2][1] / max_py)
            part.add_tri((cve, cte, ne), (ring_vi[-1][j], vt0, ne), (ring_vi[-1][j2], vt1, ne))

    part.ensure_positive_volume()
    return part


def make_beveled_box(name, material, x0, y0, z0, x1, y1, z1, bevel=0.012, segs=2, smooth=False):
    """Sleek chamfered/beveled axis-aligned box spanning [x0..x1, y0..y1, z0..z1]."""
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    dz = abs(z1 - z0)
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    cz = (z0 + z1) * 0.5
    b = min(bevel, dx * 0.35, dy * 0.35, dz * 0.35)
    if b < 1e-4:
        return make_box(name, material, x0, y0, z0, x1, y1, z1)

    prof = rounded_rect_profile(dx, dy, b, segs=segs)
    if dz > b * 2.2:
        zs = [z0, z0 + b * 0.45, z0 + b, z1 - b, z1 - b * 0.45, z1]
        scales = [
            ((dx - 2 * b) / dx, (dy - 2 * b) / dy),
            ((dx - 0.6 * b) / dx, (dy - 0.6 * b) / dy),
            (1.0, 1.0),
            (1.0, 1.0),
            ((dx - 0.6 * b) / dx, (dy - 0.6 * b) / dy),
            ((dx - 2 * b) / dx, (dy - 2 * b) / dy),
        ]
    else:
        zs = [z0, z1]
        scales = [(1.0, 1.0), (1.0, 1.0)]

    part = MeshPart(name, material)
    npf = len(prof)
    ring_vi = []
    for k, (z, (sx, sy)) in enumerate(zip(zs, scales)):
        vs = []
        for px, py in prof:
            vs.append(part.add_v((cx + px * sx, cy + py * sy, z)))
        ring_vi.append(vs)

    # Side quads with planar/box UVs (outward CCW guaranteed via centroid check)
    box_center = np.array([cx, cy, cz], dtype=np.float64)
    for k in range(len(zs) - 1):
        for j in range(npf):
            j2 = (j + 1) % npf
            v00, v10, v11, v01 = ring_vi[k][j], ring_vi[k + 1][j], ring_vi[k + 1][j2], ring_vi[k][j2]
            p00 = np.asarray(part.verts[v00], dtype=np.float64)
            p10 = np.asarray(part.verts[v10], dtype=np.float64)
            p11 = np.asarray(part.verts[v11], dtype=np.float64)
            p01 = np.asarray(part.verts[v01], dtype=np.float64)
            quad_vs = [v00, v01, v11, v10]
            fn = np.cross(p01 - p00, p11 - p00)
            face_c = (p00 + p01 + p11 + p10) * 0.25
            if float(np.dot(fn, face_c - box_center)) < 0.0:
                quad_vs = [v00, v10, v11, v01]
                fn = -fn
            af = np.abs(fn)
            pts = [part.verts[v] for v in quad_vs]
            if af[0] >= af[1] and af[0] >= af[2]:
                uvs = [part.add_uv((p[2] - z0) / max(dz, 1e-4), (p[1] - y0) / max(dy, 1e-4)) for p in pts]
            elif af[1] >= af[0] and af[1] >= af[2]:
                uvs = [part.add_uv((p[0] - x0) / max(dx, 1e-4), (p[2] - z0) / max(dz, 1e-4)) for p in pts]
            else:
                uvs = [part.add_uv((p[0] - x0) / max(dx, 1e-4), (p[1] - y0) / max(dy, 1e-4)) for p in pts]
            ni = part.add_n(fn)
            part.add_quad((quad_vs[0], uvs[0], ni), (quad_vs[1], uvs[1], ni), (quad_vs[2], uvs[2], ni), (quad_vs[3], uvs[3], ni))

    # Front (-Z) cap
    n_front = part.add_n((0, 0, -1))
    cvf = part.add_v((cx, cy, z0))
    ctf = part.add_uv(0.5, 0.5)
    for j in range(npf):
        j2 = (j + 1) % npf
        p0, p1 = np.asarray(part.verts[ring_vi[0][j]]), np.asarray(part.verts[ring_vi[0][j2]])
        t0 = part.add_uv((p0[0] - x0) / max(dx, 1e-4), (p0[1] - y0) / max(dy, 1e-4))
        t1 = part.add_uv((p1[0] - x0) / max(dx, 1e-4), (p1[1] - y0) / max(dy, 1e-4))
        c_vec = np.asarray(part.verts[cvf])
        if np.dot(np.cross(p1 - c_vec, p0 - c_vec), np.array([0.0, 0.0, -1.0])) >= 0.0:
            part.add_tri((cvf, ctf, n_front), (ring_vi[0][j2], t1, n_front), (ring_vi[0][j], t0, n_front))
        else:
            part.add_tri((cvf, ctf, n_front), (ring_vi[0][j], t0, n_front), (ring_vi[0][j2], t1, n_front))

    # Back (+Z) cap
    n_back = part.add_n((0, 0, 1))
    cvb = part.add_v((cx, cy, z1))
    ctb = part.add_uv(0.5, 0.5)
    for j in range(npf):
        j2 = (j + 1) % npf
        p0, p1 = np.asarray(part.verts[ring_vi[-1][j]]), np.asarray(part.verts[ring_vi[-1][j2]])
        t0 = part.add_uv((p0[0] - x0) / max(dx, 1e-4), (p0[1] - y0) / max(dy, 1e-4))
        t1 = part.add_uv((p1[0] - x0) / max(dx, 1e-4), (p1[1] - y0) / max(dy, 1e-4))
        c_vec = np.asarray(part.verts[cvb])
        if np.dot(np.cross(p0 - c_vec, p1 - c_vec), np.array([0.0, 0.0, 1.0])) >= 0.0:
            part.add_tri((cvb, ctb, n_back), (ring_vi[-1][j], t0, n_back), (ring_vi[-1][j2], t1, n_back))
        else:
            part.add_tri((cvb, ctb, n_back), (ring_vi[-1][j2], t1, n_back), (ring_vi[-1][j], t0, n_back))

    if smooth:
        part.recompute_smooth_normals()
    part.ensure_positive_volume()
    return part


def make_box(name, material, x0, y0, z0, x1, y1, z1, full_uv=True):
    """Crisp axis-aligned box with clean per-face UVs in [0.004, 0.996]."""
    part = MeshPart(name, material)
    faces = [
        # (corners CCW outward, normal)
        (((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)), (0, 0, -1)),  # north (-Z)
        (((x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)), (0, 0, 1)),   # south (+Z)
        (((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)), (1, 0, 0)),   # east (+X)
        (((x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)), (-1, 0, 0)),  # west (-X)
        (((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)), (0, 1, 0)),   # up (+Y)
        (((x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)), (0, -1, 0)),  # down (-Y)
    ]
    uvs_q = [(UV_MIN, UV_MIN), (UV_MAX, UV_MIN), (UV_MAX, UV_MAX), (UV_MIN, UV_MAX)]
    for pts, nrm in faces:
        ni = part.add_n(nrm)
        verts = []
        for p, (u, v) in zip(pts, uvs_q):
            vi = part.add_v(p)
            ti = part.add_uv(u, v)
            verts.append((vi, ti, ni))
        part.add_quad(verts[0], verts[1], verts[2], verts[3])
    part.ensure_positive_volume()
    return part


def make_face_plate(name, material, x0, y0, z0, x1, y1, z1, front_face="north"):
    """Thin beveled plate where front_face gets clean upright [0..1] graphic UVs."""
    part = make_box(name, material, x0, y0, z0, x1, y1, z1)
    # Fix upright UVs for north (-Z) or south (+Z) faces:
    # With flip_v=true in NeoForge, v=0 is bottom, v=1 is top in OBJ -> matches PIL image top=0
    # So flip v -> 1 - v in OBJ so top of image is at y1!
    for i, uv in enumerate(part.uvs):
        part.uvs[i] = [uv[0], clamp_uv(uv[0], 1.0 - uv[1])[1]]
    return part


def make_lathe(name, material, profile_rz, n_seg=24, center=(0.5, 0.0, 0.5),
               smooth=True, cap_bottom=True, cap_top=True):
    """Revolve [(r, y), ...] around Y axis at center=(cx, cy, cz)."""
    part = MeshPart(name, material)
    cx, cy, cz = center
    m = len(profile_rz)
    arc = [0.0]
    for j in range(1, m):
        dr = profile_rz[j][0] - profile_rz[j - 1][0]
        dy = profile_rz[j][1] - profile_rz[j - 1][1]
        arc.append(arc[-1] + math.hypot(dr, dy))
    total_arc = max(arc[-1], 1e-6)

    ring_vi, ring_ti = [], []
    for j, (r, y) in enumerate(profile_rz):
        vs_j, ts_j = [], []
        for i in range(n_seg + 1):
            theta = math.tau * (i / n_seg)
            x = cx + r * math.cos(theta)
            z = cz + r * math.sin(theta)
            vs_j.append(part.add_v((x, cy + y, z)))
            u = UV_MIN + (i / n_seg) * (UV_MAX - UV_MIN)
            v = UV_MIN + (arc[j] / total_arc) * (UV_MAX - UV_MIN)
            ts_j.append(part.add_uv(u, v))
        ring_vi.append(vs_j)
        ring_ti.append(ts_j)

    for j in range(m - 1):
        for i in range(n_seg):
            v00, v10, v11, v01 = ring_vi[j][i], ring_vi[j][i + 1], ring_vi[j + 1][i + 1], ring_vi[j + 1][i]
            t00, t10, t11, t01 = ring_ti[j][i], ring_ti[j][i + 1], ring_ti[j + 1][i + 1], ring_ti[j + 1][i]
            part.add_quad((v00, t00, v00), (v01, t01, v01), (v11, t11, v11), (v10, t10, v10))

    if cap_bottom and profile_rz[0][0] > 1e-4:
        cb = part.add_v((cx, cy + profile_rz[0][1], cz))
        tb = part.add_uv(0.5, 0.5)
        for i in range(n_seg):
            part.add_tri((cb, tb, cb), (ring_vi[0][i], ring_ti[0][i], ring_vi[0][i]),
                         (ring_vi[0][i + 1], ring_ti[0][i + 1], ring_vi[0][i + 1]))
    if cap_top and profile_rz[-1][0] > 1e-4:
        ct = part.add_v((cx, cy + profile_rz[-1][1], cz))
        tt = part.add_uv(0.5, 0.5)
        for i in range(n_seg):
            part.add_tri((ct, tt, ct), (ring_vi[-1][i + 1], ring_ti[-1][i + 1], ring_vi[-1][i + 1]),
                         (ring_vi[-1][i], ring_ti[-1][i], ring_vi[-1][i]))

    if smooth:
        part.recompute_smooth_normals()
        for j in range(m):
            v0 = ring_vi[j][0]
            v1 = ring_vi[j][n_seg]
            n_avg = np.asarray(part.norms[v0]) + np.asarray(part.norms[v1])
            l = float(np.linalg.norm(n_avg))
            if l > 1e-12:
                n_avg = (n_avg / l).tolist()
                part.norms[v0] = n_avg
                part.norms[v1] = n_avg
    else:
        part.recompute_flat_normals()

    part.ensure_positive_volume()
    return part


def make_tube(name, material, p0, p1, r0, r1=None, n_seg=14, cap_ends=True, smooth=True):
    """Smooth capped cylinder/cone segment from 3D point p0 to p1."""
    if r1 is None:
        r1 = r0
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    d = b - a
    length = float(np.linalg.norm(d))
    if length < 1e-6:
        d = np.array([0.0, 1.0, 0.0])
    else:
        d = d / length
    ref = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(d, ref)
    u /= max(float(np.linalg.norm(u)), 1e-12)
    v = np.cross(d, u)
    v /= max(float(np.linalg.norm(v)), 1e-12)

    part = MeshPart(name, material)
    ring0, ring1 = [], []
    uv0, uv1 = [], []
    for i in range(n_seg):
        th = math.tau * i / n_seg
        dir_r = u * math.cos(th) + v * math.sin(th)
        ring0.append(part.add_v(a + dir_r * r0))
        ring1.append(part.add_v(b + dir_r * r1))
        uu = UV_MIN + (i / n_seg) * (UV_MAX - UV_MIN)
        uv0.append(part.add_uv(uu, UV_MIN))
        uv1.append(part.add_uv(uu, UV_MAX))

    for i in range(n_seg):
        i2 = (i + 1) % n_seg
        part.add_quad((ring0[i], uv0[i], ring0[i]), (ring1[i], uv1[i], ring1[i]),
                      (ring1[i2], uv1[i2], ring1[i2]), (ring0[i2], uv0[i2], ring0[i2]))

    if cap_ends:
        ca = part.add_v(a)
        cb = part.add_v(b)
        ta = part.add_uv(0.5, 0.5)
        for i in range(n_seg):
            i2 = (i + 1) % n_seg
            part.add_tri((ca, ta, ca), (ring0[i2], uv0[i2], ring0[i2]), (ring0[i], uv0[i], ring0[i]))
            part.add_tri((cb, ta, cb), (ring1[i], uv1[i], ring1[i]), (ring1[i2], uv1[i2], ring1[i2]))

    if smooth:
        part.recompute_smooth_normals()
    else:
        part.recompute_flat_normals()
    part.ensure_positive_volume()
    return part


def make_polyline_tube(name, material, pts, r, n_seg=12, cap_ends=True):
    """Build a continuous swept circular tube along 3D polyline pts."""
    pts = [np.asarray(p, dtype=np.float64) for p in pts]
    frames = []
    prev_r = None
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        lt = float(np.linalg.norm(t))
        t = t / lt if lt > 1e-12 else np.array([0.0, 1.0, 0.0])
        if prev_r is None:
            ref = np.array([0.0, 1.0, 0.0]) if abs(t[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
            rv = np.cross(t, ref)
        else:
            rv = prev_r - t * np.dot(prev_r, t)
            if np.linalg.norm(rv) < 1e-6:
                ref = np.array([0.0, 1.0, 0.0]) if abs(t[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
                rv = np.cross(t, ref)
        rv /= max(float(np.linalg.norm(rv)), 1e-12)
        uv = np.cross(t, rv)
        uv /= max(float(np.linalg.norm(uv)), 1e-12)
        prev_r = rv
        frames.append((pts[i], rv, uv))
    return make_swept(name, material, frames, circle_profile(r, r, n_seg), cap_ends=cap_ends, smooth_profile=True)


def make_torus(name, material, center, major_r, minor_r, n_major=24, n_minor=12, axis="y",
               flatten_y=1.0, tread_amp=0.0):
    """Smooth closed torus (tires, valve wheels, rings)."""
    cx, cy, cz = center
    part = MeshPart(name, material)
    ring_vi, ring_ti = [], []
    for i in range(n_major):
        th = math.tau * i / n_major
        cth, sth = math.cos(th), math.sin(th)
        vs_i, ts_i = [], []
        for j in range(n_minor):
            ph = math.tau * j / n_minor
            cph, sph = math.cos(ph), math.sin(ph)
            mr = minor_r
            if tread_amp != 0.0 and cph > 0.2:
                mr += tread_amp * math.sin(th * 24.0) * (cph - 0.2)
            R = major_r + mr * cph
            z_off = mr * sph * flatten_y
            if axis == "y":
                p = (cx + R * cth, cy + z_off, cz + R * sth)
            elif axis == "z":
                p = (cx + R * cth, cy + R * sth, cz + z_off)
            else:
                p = (cx + z_off, cy + R * cth, cz + R * sth)
            vs_i.append(part.add_v(p))
            ts_i.append(part.add_uv(UV_MIN + (i / n_major) * (UV_MAX - UV_MIN),
                                    UV_MIN + (j / n_minor) * (UV_MAX - UV_MIN)))
        ring_vi.append(vs_i)
        ring_ti.append(ts_i)

    for i in range(n_major):
        i2 = (i + 1) % n_major
        for j in range(n_minor):
            j2 = (j + 1) % n_minor
            v00, v10, v11, v01 = ring_vi[i][j], ring_vi[i2][j], ring_vi[i2][j2], ring_vi[i][j2]
            t00, t10, t11, t01 = ring_ti[i][j], ring_ti[i2][j], ring_ti[i2][j2], ring_ti[i][j2]
            part.add_quad((v00, t00, v00), (v10, t10, v10), (v11, t11, v11), (v01, t01, v01))

    part.recompute_smooth_normals()
    part.ensure_positive_volume()
    return part


def make_sphere(name, material, center, rx, ry=None, rz=None, n_lat=10, n_lon=16, deform_fn=None):
    """Smooth ellipsoid / organic blob (trash bags, lamp bulbs, knots)."""
    if ry is None:
        ry = rx
    if rz is None:
        rz = rx
    cx, cy, cz = center
    part = MeshPart(name, material)
    rings = []
    uvs = []
    for i in range(n_lat + 1):
        phi = math.pi * (i / n_lat)
        sp, cp = math.sin(phi), math.cos(phi)
        r_v, r_t = [], []
        for j in range(n_lon):
            th = math.tau * (j / n_lon)
            dx = sp * math.cos(th)
            dy = -cp
            dz = sp * math.sin(th)
            s = 1.0
            if deform_fn is not None:
                s = deform_fn(dx, dy, dz)
            p = (cx + dx * rx * s, cy + dy * ry * s, cz + dz * rz * s)
            r_v.append(part.add_v(p))
            r_t.append(part.add_uv(UV_MIN + (j / n_lon) * (UV_MAX - UV_MIN),
                                   UV_MIN + (i / n_lat) * (UV_MAX - UV_MIN)))
        rings.append(r_v)
        uvs.append(r_t)

    for i in range(n_lat):
        for j in range(n_lon):
            j2 = (j + 1) % n_lon
            v00, v10, v11, v01 = rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]
            t00, t10, t11, t01 = uvs[i][j], uvs[i][j2], uvs[i + 1][j2], uvs[i + 1][j]
            if i == 0:
                part.add_tri((v00, t00, v00), (v11, t11, v11), (v01, t01, v01))
            elif i == n_lat - 1:
                part.add_tri((v00, t00, v00), (v10, t10, v10), (v11, t11, v11))
            else:
                part.add_quad((v00, t00, v00), (v10, t10, v10), (v11, t11, v11), (v01, t01, v01))

    part.recompute_smooth_normals()
    part.ensure_positive_volume()
    return part


def _ensure_poly_ccw(poly):
    """Return polygon vertices ordered CCW (positive signed 2D area)."""
    area = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    return list(poly) if area >= 0.0 else list(reversed(poly))


def make_prism_x(name, material, poly_yz, x0, x1):
    """Extrude a 2D polygon [(y, z), ...] along X from x0 to x1 (outward CCW guaranteed)."""
    part = MeshPart(name, material)
    poly_yz = _ensure_poly_ccw(poly_yz)
    n = len(poly_yz)
    ys = [p[0] for p in poly_yz]
    zs = [p[1] for p in poly_yz]
    yc = sum(ys) / n
    zc = sum(zs) / n
    ymin, ymax = min(ys), max(ys)
    zmin, zmax = min(zs), max(zs)
    dy = max(ymax - ymin, 1e-4)
    dz = max(zmax - zmin, 1e-4)

    r0 = [part.add_v((x0, y, z)) for (y, z) in poly_yz]
    r1 = [part.add_v((x1, y, z)) for (y, z) in poly_yz]

    # Sides (poly_yz CCW: tangent (dy,dz), outward normal (+dz, -dy) in YZ)
    for i in range(n):
        i2 = (i + 1) % n
        p0 = np.asarray(part.verts[r0[i]])
        p1 = np.asarray(part.verts[r1[i]])
        p2 = np.asarray(part.verts[r1[i2]])
        fn = np.cross(p2 - p0, p1 - p0)
        ni = part.add_n(fn)
        t0 = part.add_uv(UV_MIN, UV_MIN + (i / n) * (UV_MAX - UV_MIN))
        t1 = part.add_uv(UV_MIN, UV_MIN + ((i + 1) / n) * (UV_MAX - UV_MIN))
        t2 = part.add_uv(UV_MAX, UV_MIN + ((i + 1) / n) * (UV_MAX - UV_MIN))
        t3 = part.add_uv(UV_MAX, UV_MIN + (i / n) * (UV_MAX - UV_MIN))
        part.add_quad((r0[i], t0, ni), (r0[i2], t1, ni), (r1[i2], t2, ni), (r1[i], t3, ni))

    # Caps
    n0 = part.add_n((-1, 0, 0))
    c0 = part.add_v((x0, yc, zc))
    tc0 = part.add_uv((zc - zmin) / dz, (yc - ymin) / dy)
    for i in range(n):
        i2 = (i + 1) % n
        ta = part.add_uv((poly_yz[i][1] - zmin) / dz, (poly_yz[i][0] - ymin) / dy)
        tb = part.add_uv((poly_yz[i2][1] - zmin) / dz, (poly_yz[i2][0] - ymin) / dy)
        part.add_tri((c0, tc0, n0), (r0[i2], tb, n0), (r0[i], ta, n0))

    n1 = part.add_n((1, 0, 0))
    c1 = part.add_v((x1, yc, zc))
    tc1 = part.add_uv((zc - zmin) / dz, (yc - ymin) / dy)
    for i in range(n):
        i2 = (i + 1) % n
        ta = part.add_uv((poly_yz[i][1] - zmin) / dz, (poly_yz[i][0] - ymin) / dy)
        tb = part.add_uv((poly_yz[i2][1] - zmin) / dz, (poly_yz[i2][0] - ymin) / dy)
        part.add_tri((c1, tc1, n1), (r1[i], ta, n1), (r1[i2], tb, n1))

    part.ensure_positive_volume()
    return part


def make_prism_z(name, material, poly_xy, z0, z1):
    """Extrude a 2D polygon [(x, y), ...] along Z from z0 to z1 (outward CCW guaranteed)."""
    part = MeshPart(name, material)
    poly_xy = _ensure_poly_ccw(poly_xy)
    n = len(poly_xy)
    xs = [p[0] for p in poly_xy]
    ys = [p[1] for p in poly_xy]
    xc = sum(xs) / n
    yc = sum(ys) / n
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    dx = max(xmax - xmin, 1e-4)
    dy = max(ymax - ymin, 1e-4)

    r0 = [part.add_v((x, y, z0)) for (x, y) in poly_xy]
    r1 = [part.add_v((x, y, z1)) for (x, y) in poly_xy]

    for i in range(n):
        i2 = (i + 1) % n
        p0 = np.asarray(part.verts[r0[i]])
        p1 = np.asarray(part.verts[r0[i2]])
        p2 = np.asarray(part.verts[r1[i2]])
        fn = np.cross(p1 - p0, p2 - p0)
        ni = part.add_n(fn)
        t0 = part.add_uv(UV_MIN, UV_MIN)
        t1 = part.add_uv(UV_MAX, UV_MIN)
        t2 = part.add_uv(UV_MAX, UV_MAX)
        t3 = part.add_uv(UV_MIN, UV_MAX)
        part.add_quad((r0[i], t0, ni), (r0[i2], t1, ni), (r1[i2], t2, ni), (r1[i], t3, ni))

    # Front (-Z) cap with upright UVs (1-v)
    n0 = part.add_n((0, 0, -1))
    c0 = part.add_v((xc, yc, z0))
    tc0 = part.add_uv((xc - xmin) / dx, 1.0 - (yc - ymin) / dy)
    for i in range(n):
        i2 = (i + 1) % n
        ta = part.add_uv((poly_xy[i][0] - xmin) / dx, 1.0 - (poly_xy[i][1] - ymin) / dy)
        tb = part.add_uv((poly_xy[i2][0] - xmin) / dx, 1.0 - (poly_xy[i2][1] - ymin) / dy)
        part.add_tri((c0, tc0, n0), (r0[i2], tb, n0), (r0[i], ta, n0))

    n1 = part.add_n((0, 0, 1))
    c1 = part.add_v((xc, yc, z1))
    tc1 = part.add_uv((xc - xmin) / dx, 1.0 - (yc - ymin) / dy)
    for i in range(n):
        i2 = (i + 1) % n
        ta = part.add_uv((poly_xy[i][0] - xmin) / dx, 1.0 - (poly_xy[i][1] - ymin) / dy)
        tb = part.add_uv((poly_xy[i2][0] - xmin) / dx, 1.0 - (poly_xy[i2][1] - ymin) / dy)
        part.add_tri((c1, tc1, n1), (r1[i], ta, n1), (r1[i2], tb, n1))

    part.ensure_positive_volume()
    return part


def make_hollow_ring(name, material, center, r_in, r_out, h, n_seg=24, smooth=True):
    """Hollow vertical annular ring centered at center=(cx, y0, cz), height h."""
    cx, y0, cz = center
    y1 = y0 + h
    prof = [
        (r_in, 0.0),
        (r_out, 0.0),
        (r_out, h),
        (r_in, h),
        (r_in, 0.0),
    ]
    return make_lathe(name, material, prof, n_seg=n_seg, center=(cx, y0, cz),
                      smooth=smooth, cap_bottom=False, cap_top=False)


def export_prop(name, parts, materials_dict, ot_assets_dir):
    """
    Export prop to:
      <ot_assets_dir>/models/block/prop_obj/<name>.obj
      <ot_assets_dir>/models/block/prop_obj/<name>.mtl
      <ot_assets_dir>/models/block/<name>.json
    materials_dict maps mtl_name -> dict(tex_file, kd, ks, ns, ke=None)
    """
    obj_dir = os.path.join(ot_assets_dir, "models", "block", "prop_obj")
    os.makedirs(obj_dir, exist_ok=True)
    obj_path = os.path.join(obj_dir, f"{name}.obj")
    mtl_path = os.path.join(obj_dir, f"{name}.mtl")
    json_path = os.path.join(ot_assets_dir, "models", "block", f"{name}.json")

    used_mats = []
    seen = set()
    for p in parts:
        if p.material not in seen:
            seen.add(p.material)
            used_mats.append(p.material)

    with open(mtl_path, "w", encoding="utf-8") as mf:
        mf.write(f"# OperatorsTheater OBJ material library for {name}\n\n")
        for mname in used_mats:
            props = materials_dict[mname]
            kd = props["kd"]
            ks = props["ks"]
            ns = props["ns"]
            mf.write(f"newmtl {mname}\n")
            mf.write("Ka 0.150 0.150 0.150\n")
            mf.write(f"Kd {kd[0]:.3f} {kd[1]:.3f} {kd[2]:.3f}\n")
            mf.write(f"Ks {ks[0]:.3f} {ks[1]:.3f} {ks[2]:.3f}\n")
            mf.write(f"Ns {ns:.1f}\n")
            if "ke" in props and props["ke"] is not None:
                ke = props["ke"]
                mf.write(f"Ke {ke[0]:.3f} {ke[1]:.3f} {ke[2]:.3f}\n")
            mf.write("d 1.0\n")
            mf.write("illum 2\n")
            mf.write(f"map_Kd #{mname}\n\n")

    v_off = t_off = n_off = 1
    total_verts = total_tris = 0
    uv_lo = [1e9, 1e9]
    uv_hi = [-1e9, -1e9]
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    neg_vols = []

    with open(obj_path, "w", encoding="utf-8") as of:
        of.write(f"# OperatorsTheater OBJ prop: {name}\n")
        of.write(f"mtllib {name}.mtl\n\n")
        for p in parts:
            sv = p.signed_volume()
            if sv <= 0.0:
                neg_vols.append((p.name, sv))
            of.write(f"o {p.name}\n")
            of.write(f"usemtl {p.material}\n")
            for v in p.verts:
                of.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
                for k in range(3):
                    bmin[k] = min(bmin[k], v[k])
                    bmax[k] = max(bmax[k], v[k])
            for uv in p.uvs:
                of.write(f"vt {uv[0]:.6f} {uv[1]:.6f}\n")
                uv_lo[0] = min(uv_lo[0], uv[0])
                uv_lo[1] = min(uv_lo[1], uv[1])
                uv_hi[0] = max(uv_hi[0], uv[0])
                uv_hi[1] = max(uv_hi[1], uv[1])
            for n in p.norms:
                of.write(f"vn {n[0]:.6f} {n[1]:.6f} {n[2]:.6f}\n")
            for f in p.faces:
                s = " ".join(f"{a[0] + v_off}/{a[1] + t_off}/{a[2] + n_off}" for a in f)
                of.write(f"f {s}\n")
            v_off += len(p.verts)
            t_off += len(p.uvs)
            n_off += len(p.norms)
            total_verts += len(p.verts)
            total_tris += len(p.faces)
            of.write("\n")

    # Explicit textures map with particle key
    particle_mat = used_mats[0]
    tex_map = {"particle": f"ot:block/prop_obj/{materials_dict[particle_mat]['tex']}"}
    for mname in used_mats:
        tex_map[mname] = f"ot:block/prop_obj/{materials_dict[mname]['tex']}"

    model_json = {
        "loader": "neoforge:obj",
        "model": f"ot:models/block/prop_obj/{name}.obj",
        "flip_v": True,
        "automatic_culling": False,
        "shade_quads": True,
        "textures": tex_map,
    }
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(model_json, jf, indent=2)
        jf.write("\n")

    return {
        "name": name,
        "verts": total_verts,
        "tris": total_tris,
        "submeshes": len(parts),
        "uv_min": uv_lo,
        "uv_max": uv_hi,
        "bbox_min": bmin,
        "bbox_max": bmax,
        "negative_volume_parts": neg_vols,
    }
