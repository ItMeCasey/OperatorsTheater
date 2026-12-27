"""Shared procedural texture palette for OperatorsTheater OBJ props."""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _fbm_rows(h, w, seed=0):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    for freq, amp in [(2, 0.45), (5, 0.28), (11, 0.16), (23, 0.08), (47, 0.03)]:
        arr = rng.random((h, freq), dtype=np.float32)
        xs = np.linspace(0, freq - 1, w, dtype=np.float32)
        x0 = np.floor(xs).astype(int)
        x1 = np.minimum(x0 + 1, freq - 1)
        t = (xs - x0)[None, :]
        t = t * t * (3.0 - 2.0 * t)
        out += amp * ((1.0 - t) * arr[:, x0] + t * arr[:, x1])
    return out


def _save_rgb(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(path)


def _solid_noise(path, base_rgb, spread=12, size=128, seed=1, pebble=False, brushed=False):
    rng = np.random.default_rng(seed)
    if brushed:
        streak = _fbm_rows(size, size, seed=seed)
        row_s = rng.normal(0.0, 0.06, (size, 1)).astype(np.float32)
        fine = rng.normal(0.0, 0.04, (size, size)).astype(np.float32)
        val = np.clip(0.5 + (streak - 0.5) * 0.48 + row_s + fine * 0.3, 0.0, 1.0)
    elif pebble:
        g = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
        img = Image.fromarray(np.clip(128 + g * 50, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.85))
        val = np.clip(0.55 * (np.asarray(img, dtype=np.float32) / 255.0) + 0.45 * _fbm_rows(size, size, seed + 5), 0.0, 1.0)
    else:
        c = _fbm_rows(size, size, seed=seed)
        n = rng.normal(0.0, 0.05, (size, size)).astype(np.float32)
        val = np.clip(0.5 + (c - 0.5) * 0.55 + n, 0.0, 1.0)
    base = np.array(base_rgb, dtype=np.float32)
    rgb = base[None, None, :] + (val[:, :, None] - 0.5) * spread * 2.0
    _save_rgb(rgb, path)


def _wood(path, c_dark, c_light, size=256, seed=7):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    rng = np.random.default_rng(seed)
    warp = 0.025 * np.sin(x * math.tau * 1.5 + 0.5) + 0.012 * np.sin(x * math.tau * 4.0 + y * 5.0)
    rings = np.power(np.sin((y * 16.0 + warp * 10.0) * math.pi) * 0.5 + 0.5, 0.7)
    fine = _fbm_rows(size, size, seed=seed)
    micro = rng.normal(0.0, 0.02, (size, size)).astype(np.float32)
    tone = np.clip(0.60 * rings + 0.40 * fine + micro, 0.0, 1.0)
    d = np.array(c_dark, dtype=np.float32)
    l = np.array(c_light, dtype=np.float32)
    _save_rgb(d[None, None, :] * (1.0 - tone[:, :, None]) + l[None, None, :] * tone[:, :, None], path)


def _heartwood(path, size=256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    dx = x - 0.5
    dy = y - 0.5
    r = np.hypot(dx, dy) * 2.0
    ang = np.arctan2(dy, dx)
    # Smooth isotropic noise (no horizontal scanline jitter!)
    n_low = _tileable_fbm(size, size, [(4, 4, 0.55), (8, 8, 0.30), (16, 16, 0.15)], seed=71)
    n_fine = _tileable_fbm(size, size, [(16, 16, 0.50), (32, 32, 0.35), (64, 64, 0.15)], seed=72)
    wobble = 0.055 * (n_low - 0.5) + 0.018 * np.sin(ang * 3.0 + 0.7) + 0.010 * np.cos(ang * 7.0 - 0.4)
    rr = np.clip(r + wobble, 0.0, 1.5)
    # Natural alternating earlywood/latewood growth rings
    ring_phase = (rr * 10.5) % 1.0
    latewood = np.exp(-((ring_phase - 0.14) / 0.11) ** 2)
    heart_darken = np.clip(1.0 - np.exp(-r * 2.2), 0.0, 1.0)
    # Subtle radial drying checks (hairline cracks)
    cracks = np.zeros_like(r)
    for ca, cw in ((0.42, 0.016), (2.35, 0.012), (-1.45, 0.011)):
        da = np.abs(np.arctan2(np.sin(ang - ca), np.cos(ang - ca)))
        cracks = np.maximum(cracks, np.clip(1.0 - da / cw, 0.0, 1.0) * np.clip((r - 0.15) * 1.3, 0.0, 1.0))
    earlywood = np.array([188, 152, 108], dtype=np.float32)
    latewood_col = np.array([116, 82, 52], dtype=np.float32)
    pith_col = np.array([96, 68, 42], dtype=np.float32)
    rgb = earlywood[None, None, :] * (1.0 - 0.72 * latewood[:, :, None]) + latewood_col[None, None, :] * (0.72 * latewood[:, :, None])
    rgb *= (0.88 + 0.16 * heart_darken[:, :, None]) * (0.90 + 0.20 * n_fine[:, :, None])
    pith_mask = np.clip(1.0 - r / 0.14, 0.0, 1.0)[:, :, None]
    rgb = rgb * (1.0 - 0.40 * pith_mask) + pith_col[None, None, :] * (0.40 * pith_mask)
    rgb = rgb * (1.0 - 0.65 * cracks[:, :, None]) + np.array([40, 28, 20], dtype=np.float32) * (0.65 * cracks[:, :, None])
    # Outer dark bark rim matching _bark palette
    bark_mask = np.clip((r + 0.03 * (n_low - 0.5) - 0.90) / 0.04, 0.0, 1.0)[:, :, None]
    rgb = rgb * (1.0 - bark_mask) + np.array([58, 46, 36], dtype=np.float32) * bark_mask
    _save_rgb(rgb, path)


def _tileable_fbm(h, w, octaves, seed):
    """Tileable multi-octave value noise with independent X/Y base frequencies."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp_sum = 0.0
    for fx, fy, amp in octaves:
        grid = rng.random((fy, fx), dtype=np.float32)
        ys = (np.arange(h, dtype=np.float32) / h) * fy
        xs = (np.arange(w, dtype=np.float32) / w) * fx
        y0 = np.floor(ys).astype(np.int32) % fy
        x0 = np.floor(xs).astype(np.int32) % fx
        y1 = (y0 + 1) % fy
        x1 = (x0 + 1) % fx
        ty = ys - np.floor(ys)
        tx = xs - np.floor(xs)
        sy = ty * ty * (3.0 - 2.0 * ty)
        sx = tx * tx * (3.0 - 2.0 * tx)
        v00 = grid[y0[:, None], x0[None, :]]
        v10 = grid[y0[:, None], x1[None, :]]
        v01 = grid[y1[:, None], x0[None, :]]
        v11 = grid[y1[:, None], x1[None, :]]
        val = (v00 * (1.0 - sx[None, :]) + v10 * sx[None, :]) * (1.0 - sy[:, None]) + \
              (v01 * (1.0 - sx[None, :]) + v11 * sx[None, :]) * sy[:, None]
        acc += val * amp
        amp_sum += amp
    return acc / max(amp_sum, 1e-6)


def _bark(path, size=256):
    """Realistic furrowed oak/pine bark with braided vertical ridges & narrow dark cracks (zero sine stripes or blobs)."""
    rng = np.random.default_rng(77)
    # Domain-warp X slightly using isotropic noise so vertical ridges weave organically
    warp = _tileable_fbm(size, size, [(4, 4, 0.55), (8, 8, 0.30), (16, 16, 0.15)], seed=74) - 0.5
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    xw = (xx + warp * 0.045) % 1.0

    # Sample vertical ridge plates via warped coordinates (continuous up & down trunk!)
    def sample_vert_noise(u, v, fx, fy, seed):
        r = np.random.default_rng(seed)
        g = r.random((fy, fx), dtype=np.float32)
        ux = u * fx
        vy = v * fy
        x0 = np.floor(ux).astype(np.int32) % fx
        y0 = np.floor(vy).astype(np.int32) % fy
        x1 = (x0 + 1) % fx
        y1 = (y0 + 1) % fy
        tx = ux - np.floor(ux)
        ty = vy - np.floor(vy)
        sx = tx * tx * (3.0 - 2.0 * tx)
        sy = ty * ty * (3.0 - 2.0 * ty)
        return ((g[y0, x0] * (1.0 - sx) + g[y0, x1] * sx) * (1.0 - sy) +
                (g[y1, x0] * (1.0 - sx) + g[y1, x1] * sx) * sy)

    # Ridged multifractal vertical bark plates (abs(2*n - 1) creates crisp narrow valleys between broad ridges!)
    r1 = np.abs(2.0 * sample_vert_noise(xw, yy, 24, 3, 91) - 1.0)
    r2 = np.abs(2.0 * sample_vert_noise(xw, yy, 48, 6, 92) - 1.0)
    r3 = np.abs(2.0 * sample_vert_noise(xw, yy, 96, 12, 93) - 1.0)
    ridged = 0.56 * r1 + 0.30 * r2 + 0.14 * r3
    # Crisp dark narrow crevices ONLY along the ridge valleys
    fissure = np.clip((0.26 - ridged) / 0.26, 0.0, 1.0) ** 1.25
    # Fine vertical wood-bark fibers on top of plates
    fiber = _tileable_fbm(size, size, [(96, 8, 0.55), (128, 24, 0.45)], seed=94)
    # Subtle broad weathering & tonal variation across trunk
    weather = _tileable_fbm(size, size, [(6, 6, 0.60), (12, 12, 0.40)], seed=95)
    # Subtle horizontal plate breaks (short thin cracks between bark scales)
    hcrack_n = _tileable_fbm(size, size, [(14, 24, 0.65), (28, 48, 0.35)], seed=96)
    hcrack = np.clip((0.21 - hcrack_n) / 0.12, 0.0, 1.0) * 0.35 * (1.0 - fissure)

    height = np.clip(0.58 * ridged + 0.30 * fiber + 0.12 * weather - 0.55 * fissure - hcrack, 0.0, 1.0)
    grain = rng.normal(0.0, 0.022, (size, size)).astype(np.float32)
    t = np.clip(height + grain, 0.0, 1.0)

    # Natural weathered grey-brown oak bark palette
    c_crevice = np.array([34, 26, 20], dtype=np.float32)
    c_mid = np.array([78, 63, 50], dtype=np.float32)
    c_ridge = np.array([122, 102, 82], dtype=np.float32)
    lo = np.clip(t * 2.0, 0.0, 1.0)[:, :, None]
    hi = np.clip((t - 0.5) * 2.0, 0.0, 1.0)[:, :, None]
    rgb = c_crevice[None, None, :] * (1.0 - lo) + c_mid[None, None, :] * lo
    rgb = rgb * (1.0 - hi) + c_ridge[None, None, :] * hi

    # Very subtle moss/lichen dusting on high outer ridges
    lichen = np.clip((weather - 0.72) / 0.22, 0.0, 1.0) * np.clip((t - 0.55) / 0.30, 0.0, 1.0)
    rgb = rgb * (1.0 - 0.22 * lichen[:, :, None]) + np.array([92, 98, 78], dtype=np.float32) * (0.22 * lichen[:, :, None])
    _save_rgb(rgb, path)


def _hazard_stripes(path, size=256, yellow=(228, 178, 34), black=(32, 34, 38), stripe_w=32):
    img = Image.new("RGB", (size, size), yellow)
    draw = ImageDraw.Draw(img)
    for x in range(-size, size * 2, stripe_w * 2):
        draw.polygon([(x, 0), (x + stripe_w, 0), (x + stripe_w - size, size), (x - size, size)], fill=black)
    arr = np.asarray(img, dtype=np.float32)
    noise = np.random.default_rng(88).normal(0.0, 5.0, (size, size, 1)).astype(np.float32)
    _save_rgb(arr + noise, path)


def _warning_sign_tex(path, size=256):
    img = Image.new("RGB", (size, size), (230, 182, 36))
    draw = ImageDraw.Draw(img)
    pad = 16
    pts = [(size // 2, pad), (size - pad, size - pad - 8), (pad, size - pad - 8)]
    draw.polygon(pts, fill=(236, 190, 38), outline=(28, 28, 30), width=16)
    # Exclamation mark
    draw.rounded_rectangle([size // 2 - 14, 78, size // 2 + 14, 168], radius=8, fill=(24, 24, 26))
    draw.ellipse([size // 2 - 15, 182, size // 2 + 15, 212], fill=(24, 24, 26))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _exit_sign_tex(path, size=256):
    img = Image.new("RGB", (size, 128), (22, 118, 62))
    draw = ImageDraw.Draw(img)
    draw.rectangle([4, 4, size - 5, 123], outline=(232, 242, 236), width=6)
    try:
        font = ImageFont.truetype("arialbd.ttf", 64)
    except Exception:
        font = ImageFont.load_default()
    draw.text((size // 2, 64), "EXIT", fill=(240, 255, 244), font=font, anchor="mm")
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _control_panel_face(path, size=256):
    img = Image.new("RGB", (size, size), (48, 54, 60))
    draw = ImageDraw.Draw(img)
    draw.rectangle([6, 6, size - 7, size - 7], outline=(84, 92, 100), width=4)
    # Two circular analog gauges
    for gx in (76, 180):
        draw.ellipse([gx - 38, 28, gx + 38, 104], fill=(224, 228, 218), outline=(24, 28, 32), width=6)
        draw.line([gx, 66, gx + 20, 44], fill=(200, 44, 40), width=4)
        draw.ellipse([gx - 5, 61, gx + 5, 71], fill=(32, 34, 38))
    # Indicator LEDs
    leds = [(44, (64, 228, 100)), (84, (236, 186, 48)), (124, (226, 62, 54)), (164, (64, 228, 100)), (204, (68, 178, 240))]
    for lx, col in leds:
        draw.ellipse([lx - 10, 126, lx + 10, 146], fill=col, outline=(22, 24, 28), width=3)
    # Toggle switches & dials
    for sx in (54, 106, 158, 210):
        draw.rounded_rectangle([sx - 16, 172, sx + 16, 224], radius=5, fill=(32, 36, 40), outline=(92, 98, 106), width=2)
        draw.ellipse([sx - 8, 186, sx + 8, 202], fill=(176, 182, 190))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _crt_screen_tex(path, size=256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    scan = 0.88 + 0.12 * np.sin(y * math.tau * 64.0)
    vign = 1.0 - 0.65 * np.clip(((x - 0.5) * 1.9) ** 2 + ((y - 0.5) * 1.9) ** 2, 0.0, 1.0)
    base = np.array([34, 58, 62], dtype=np.float32)[None, None, :] * (scan * vign)[:, :, None]
    noise = np.random.default_rng(123).normal(0.0, 14.0, (size, size, 1)).astype(np.float32)
    _save_rgb(base + noise, path)


def _brick_wall_tex(path, size=256):
    img = Image.new("RGB", (size, size), (146, 142, 134))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(51)
    bw, bh = 64, 32
    for row in range(size // bh):
        off = (bw // 2) if (row % 2) else 0
        for col in range(-1, size // bw + 2):
            x0 = col * bw + off + 3
            y0 = row * bh + 3
            x1 = x0 + bw - 6
            y1 = y0 + bh - 6
            dr = int(rng.integers(-18, 18))
            col_b = (min(255, max(0, 152 + dr)), min(255, max(0, 74 + dr // 2)), min(255, max(0, 56 + dr // 2)))
            draw.rectangle([x0, y0, x1, y1], fill=col_b)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _washing_drum_glass(path, size=256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    r = np.hypot(x - 0.5, y - 0.5) * 2.0
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    # Dark interior stainless drum tint
    rgb[:, :, 0] = 36 + 24 * np.clip(1.0 - r, 0, 1)
    rgb[:, :, 1] = 48 + 30 * np.clip(1.0 - r, 0, 1)
    rgb[:, :, 2] = 62 + 38 * np.clip(1.0 - r, 0, 1)
    # Specular reflection streak
    hi = np.exp(-((x + y - 0.72) ** 2) / 0.008) * (r < 0.88)
    rgb += hi[:, :, None] * np.array([150, 165, 180], dtype=np.float32)
    _save_rgb(rgb, path)


def _headstone_face(path, size=256):
    _solid_noise(path, (132, 134, 130), spread=18, size=size, seed=211, pebble=True)
    img = Image.open(path)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([20, 22, size - 20, size - 22], radius=16, outline=(88, 90, 86), width=5)
    # Simple carved lines
    for y, w in [(84, 96), (118, 128), (150, 84)]:
        draw.line([size // 2 - w // 2, y, size // 2 + w // 2, y], fill=(78, 80, 76), width=5)
    img.save(path)


def _radio_face(path, size=256):
    img = Image.new("RGB", (size, size), (68, 76, 56))
    draw = ImageDraw.Draw(img)
    # Speaker grille slots
    for y in range(28, 132, 12):
        draw.rounded_rectangle([24, y, 164, y + 6], radius=3, fill=(28, 32, 26))
    # Frequency dial
    draw.rectangle([180, 28, 232, 128], fill=(214, 210, 186), outline=(34, 38, 30), width=4)
    draw.line([186, 78, 226, 78], fill=(204, 48, 38), width=4)
    # Knobs & ports
    for kx in (52, 112, 172, 214):
        draw.ellipse([kx - 16, 164, kx + 16, 196], fill=(32, 34, 32), outline=(120, 126, 112), width=3)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _cardboard_tape(path, size=256):
    _solid_noise(path, (166, 132, 92), spread=14, size=size, seed=312)
    img = Image.open(path)
    draw = ImageDraw.Draw(img)
    draw.rectangle([size // 2 - 18, 0, size // 2 + 18, size], fill=(196, 176, 138))
    img.save(path)


def _ammo_stencil(path, size=256):
    _solid_noise(path, (82, 94, 62), spread=10, size=size, seed=321)
    img = Image.open(path)
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 20, size - 16, size - 20], outline=(62, 72, 46), width=4)
    try:
        font = ImageFont.truetype("arialbd.ttf", 34)
    except Exception:
        font = ImageFont.load_default()
    draw.text((size // 2, size // 2 - 16), "AMMO", fill=(214, 196, 128), font=font, anchor="mm")
    draw.text((size // 2, size // 2 + 24), "7.62mm", fill=(214, 196, 128), font=font, anchor="mm")
    img.save(path)


def _trash_bag_tex(path, size=256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    fold = 0.5 + 0.5 * np.sin(x * math.tau * 7.0 + np.sin(y * math.tau * 4.0) * 1.4)
    fold2 = 0.5 + 0.5 * np.cos(y * math.tau * 9.0 + x * 6.0)
    v = np.clip(0.55 * fold + 0.45 * fold2, 0.0, 1.0)
    c0 = np.array([18, 20, 24], dtype=np.float32)
    c1 = np.array([48, 52, 58], dtype=np.float32)
    _save_rgb(c0[None, None, :] * (1.0 - v[:, :, None]) + c1[None, None, :] * v[:, :, None], path)


def _tire_tread(path, size=256):
    img = Image.new("RGB", (size, size), (32, 34, 36))
    draw = ImageDraw.Draw(img)
    for x in range(0, size, 24):
        draw.line([x, 0, x + 16, size // 2], fill=(16, 17, 19), width=7)
        draw.line([x + 16, size // 2, x, size], fill=(16, 17, 19), width=7)
    arr = np.asarray(img, dtype=np.float32)
    n = np.random.default_rng(415).normal(0.0, 4.0, (size, size, 1)).astype(np.float32)
    _save_rgb(arr + n, path)


def _emissive_glow(path, core_rgb, edge_rgb, size=128):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    r = np.clip(np.hypot(x - 0.5, y - 0.5) * 1.7, 0.0, 1.0)
    c = np.array(core_rgb, dtype=np.float32)
    e = np.array(edge_rgb, dtype=np.float32)
    _save_rgb(c[None, None, :] * (1.0 - r[:, :, None]) + e[None, None, :] * r[:, :, None], path)


# Shared material library: mtl_name -> dict(tex, kd, ks, ns, ke=None)
MATERIALS = {
    "steel": dict(tex="prop_steel", kd=(0.68, 0.71, 0.76), ks=(0.76, 0.79, 0.84), ns=72.0),
    "steel_dark": dict(tex="prop_steel_dark", kd=(0.34, 0.37, 0.42), ks=(0.56, 0.59, 0.64), ns=52.0),
    "chrome": dict(tex="prop_chrome", kd=(0.88, 0.90, 0.94), ks=(0.98, 0.98, 1.00), ns=110.0),
    "iron": dict(tex="prop_iron", kd=(0.22, 0.24, 0.27), ks=(0.45, 0.47, 0.52), ns=40.0),
    "galvanized": dict(tex="prop_galvanized", kd=(0.62, 0.65, 0.67), ks=(0.52, 0.54, 0.56), ns=48.0),
    "brass": dict(tex="prop_brass", kd=(0.88, 0.72, 0.38), ks=(0.88, 0.74, 0.44), ns=68.0),
    "copper": dict(tex="prop_copper", kd=(0.78, 0.46, 0.30), ks=(0.82, 0.54, 0.36), ns=64.0),
    "rubber": dict(tex="prop_rubber", kd=(0.14, 0.15, 0.16), ks=(0.08, 0.08, 0.08), ns=12.0),
    "tire": dict(tex="prop_tire", kd=(0.16, 0.17, 0.18), ks=(0.08, 0.08, 0.09), ns=10.0),
    "trash_bag": dict(tex="prop_trash_bag", kd=(0.16, 0.17, 0.20), ks=(0.48, 0.50, 0.55), ns=46.0),
    "concrete": dict(tex="prop_concrete", kd=(0.70, 0.70, 0.68), ks=(0.06, 0.06, 0.06), ns=8.0),
    "concrete_dark": dict(tex="prop_concrete_dark", kd=(0.46, 0.47, 0.46), ks=(0.06, 0.06, 0.06), ns=8.0),
    "granite": dict(tex="prop_granite", kd=(0.54, 0.55, 0.54), ks=(0.14, 0.14, 0.14), ns=18.0),
    "headstone_face": dict(tex="prop_headstone_face", kd=(0.58, 0.59, 0.58), ks=(0.14, 0.14, 0.14), ns=18.0),
    "brick": dict(tex="prop_brick", kd=(0.72, 0.42, 0.34), ks=(0.05, 0.05, 0.05), ns=8.0),
    "hazard": dict(tex="prop_hazard", kd=(0.88, 0.74, 0.22), ks=(0.24, 0.24, 0.22), ns=24.0),
    "yellow": dict(tex="prop_yellow", kd=(0.90, 0.72, 0.16), ks=(0.44, 0.42, 0.30), ns=44.0),
    "orange": dict(tex="prop_orange", kd=(0.92, 0.38, 0.12), ks=(0.36, 0.30, 0.26), ns=38.0),
    "red": dict(tex="prop_red", kd=(0.78, 0.20, 0.18), ks=(0.46, 0.36, 0.36), ns=48.0),
    "blue": dict(tex="prop_blue", kd=(0.18, 0.40, 0.68), ks=(0.44, 0.48, 0.54), ns=48.0),
    "green": dict(tex="prop_green", kd=(0.20, 0.46, 0.28), ks=(0.40, 0.44, 0.42), ns=44.0),
    "olive": dict(tex="prop_olive", kd=(0.36, 0.42, 0.28), ks=(0.22, 0.24, 0.20), ns=24.0),
    "rust": dict(tex="prop_rust", kd=(0.46, 0.28, 0.18), ks=(0.18, 0.14, 0.12), ns=16.0),
    "soot": dict(tex="prop_soot", kd=(0.14, 0.13, 0.12), ks=(0.06, 0.06, 0.06), ns=8.0),
    "white": dict(tex="prop_white", kd=(0.92, 0.92, 0.90), ks=(0.42, 0.42, 0.42), ns=46.0),
    "porcelain": dict(tex="prop_porcelain", kd=(0.94, 0.95, 0.96), ks=(0.82, 0.84, 0.86), ns=92.0),
    "wood": dict(tex="prop_wood", kd=(0.74, 0.56, 0.38), ks=(0.18, 0.15, 0.12), ns=22.0),
    "wood_dark": dict(tex="prop_wood_dark", kd=(0.48, 0.34, 0.22), ks=(0.18, 0.14, 0.10), ns=24.0),
    "pallet_wood": dict(tex="prop_pallet_wood", kd=(0.72, 0.60, 0.44), ks=(0.08, 0.07, 0.06), ns=10.0),
    "bark": dict(tex="prop_bark", kd=(0.38, 0.30, 0.22), ks=(0.04, 0.04, 0.04), ns=6.0),
    "heartwood": dict(tex="prop_heartwood", kd=(0.74, 0.58, 0.40), ks=(0.08, 0.07, 0.06), ns=12.0),
    "cardboard": dict(tex="prop_cardboard", kd=(0.70, 0.56, 0.38), ks=(0.05, 0.05, 0.05), ns=6.0),
    "ammo_stencil": dict(tex="prop_ammo_stencil", kd=(0.40, 0.46, 0.30), ks=(0.22, 0.24, 0.20), ns=22.0),
    "fabric_slate": dict(tex="prop_fabric_slate", kd=(0.34, 0.38, 0.44), ks=(0.06, 0.06, 0.08), ns=8.0),
    "fabric_olive": dict(tex="prop_fabric_olive", kd=(0.40, 0.44, 0.32), ks=(0.05, 0.05, 0.05), ns=6.0),
    "pillow": dict(tex="prop_pillow", kd=(0.82, 0.80, 0.74), ks=(0.06, 0.06, 0.06), ns=8.0),
    "ibc_tank": dict(tex="prop_ibc_tank", kd=(0.84, 0.85, 0.80), ks=(0.38, 0.38, 0.36), ns=34.0),
    "cable": dict(tex="prop_cable", kd=(0.14, 0.15, 0.18), ks=(0.24, 0.24, 0.26), ns=26.0),
    "belt": dict(tex="prop_belt", kd=(0.18, 0.20, 0.22), ks=(0.12, 0.12, 0.12), ns=16.0),
    "glass_dark": dict(tex="prop_glass_dark", kd=(0.18, 0.22, 0.26), ks=(0.84, 0.88, 0.92), ns=96.0),
    "drum_glass": dict(tex="prop_drum_glass", kd=(0.28, 0.36, 0.44), ks=(0.88, 0.92, 0.96), ns=100.0),
    "crt_screen": dict(tex="prop_crt_screen", kd=(0.28, 0.38, 0.40), ks=(0.76, 0.82, 0.84), ns=84.0),
    "glow_warm": dict(tex="prop_glow_warm", kd=(1.0, 0.94, 0.74), ks=(0.2, 0.2, 0.2), ns=20.0, ke=(0.95, 0.84, 0.52)),
    "glow_cool": dict(tex="prop_glow_cool", kd=(0.92, 0.98, 1.0), ks=(0.2, 0.2, 0.2), ns=20.0, ke=(0.82, 0.94, 1.0)),
    "glow_red": dict(tex="prop_glow_red", kd=(1.0, 0.28, 0.24), ks=(0.2, 0.2, 0.2), ns=20.0, ke=(0.95, 0.22, 0.18)),
    "ember": dict(tex="prop_ember", kd=(0.95, 0.44, 0.14), ks=(0.1, 0.1, 0.1), ns=10.0, ke=(0.95, 0.36, 0.08)),
    "warning_sign": dict(tex="prop_warning_sign", kd=(0.92, 0.76, 0.22), ks=(0.24, 0.24, 0.22), ns=24.0),
    "exit_sign": dict(tex="prop_exit_sign", kd=(0.20, 0.62, 0.34), ks=(0.20, 0.24, 0.22), ns=22.0, ke=(0.14, 0.48, 0.24)),
    "panel_face": dict(tex="prop_panel_face", kd=(0.38, 0.42, 0.46), ks=(0.40, 0.42, 0.44), ns=38.0),
    "radio_face": dict(tex="prop_radio_face", kd=(0.34, 0.38, 0.28), ks=(0.24, 0.26, 0.22), ns=24.0),
    "bin_green": dict(tex="prop_bin_green", kd=(0.20, 0.36, 0.26), ks=(0.32, 0.36, 0.34), ns=36.0),
    "bin_lid": dict(tex="prop_bin_lid", kd=(0.18, 0.20, 0.22), ks=(0.30, 0.32, 0.34), ns=34.0),
    # --- Tier 2-6 extended palette ---
    "teal": dict(tex="prop_teal", kd=(0.16, 0.56, 0.58), ks=(0.44, 0.48, 0.50), ns=48.0),
    "amber": dict(tex="prop_amber", kd=(0.88, 0.56, 0.16), ks=(0.40, 0.36, 0.28), ns=42.0),
    "coral": dict(tex="prop_coral", kd=(0.84, 0.36, 0.30), ks=(0.36, 0.32, 0.30), ns=40.0),
    "navy": dict(tex="prop_navy", kd=(0.14, 0.22, 0.38), ks=(0.42, 0.46, 0.52), ns=48.0),
    "cream": dict(tex="prop_cream", kd=(0.90, 0.86, 0.78), ks=(0.18, 0.18, 0.16), ns=18.0),
    "tan": dict(tex="prop_tan", kd=(0.76, 0.64, 0.48), ks=(0.10, 0.10, 0.08), ns=12.0),
    "leather_brown": dict(tex="prop_leather_brown", kd=(0.42, 0.24, 0.14), ks=(0.34, 0.26, 0.20), ns=32.0),
    "leather_dark": dict(tex="prop_leather_dark", kd=(0.24, 0.16, 0.12), ks=(0.36, 0.30, 0.26), ns=36.0),
    "ceramic_white": dict(tex="prop_ceramic_white", kd=(0.94, 0.93, 0.90), ks=(0.72, 0.72, 0.72), ns=78.0),
    "ceramic_sage": dict(tex="prop_ceramic_sage", kd=(0.56, 0.66, 0.58), ks=(0.68, 0.72, 0.68), ns=72.0),
    "terracotta": dict(tex="prop_terracotta", kd=(0.72, 0.38, 0.26), ks=(0.08, 0.06, 0.06), ns=10.0),
    "soil": dict(tex="prop_soil", kd=(0.26, 0.19, 0.13), ks=(0.03, 0.03, 0.03), ns=4.0),
    "foliage_dark": dict(tex="prop_foliage_dark", kd=(0.16, 0.34, 0.18), ks=(0.12, 0.16, 0.12), ns=14.0),
    "foliage_mid": dict(tex="prop_foliage_mid", kd=(0.24, 0.48, 0.22), ks=(0.16, 0.22, 0.14), ns=18.0),
    "foliage_bright": dict(tex="prop_foliage_bright", kd=(0.36, 0.60, 0.26), ks=(0.18, 0.24, 0.14), ns=20.0),
    "glass_clear": dict(tex="prop_glass_clear", kd=(0.66, 0.78, 0.84), ks=(0.92, 0.95, 0.98), ns=110.0),
    "glass_tint": dict(tex="prop_glass_tint", kd=(0.28, 0.44, 0.52), ks=(0.88, 0.92, 0.96), ns=100.0),
    "oak_warm": dict(tex="prop_oak_warm", kd=(0.76, 0.56, 0.34), ks=(0.20, 0.16, 0.12), ns=26.0),
    "walnut": dict(tex="prop_walnut", kd=(0.36, 0.22, 0.14), ks=(0.26, 0.20, 0.14), ns=34.0),
    "marble": dict(tex="prop_marble", kd=(0.88, 0.87, 0.84), ks=(0.64, 0.64, 0.62), ns=72.0),
    "fabric_charcoal": dict(tex="prop_fabric_charcoal", kd=(0.24, 0.26, 0.30), ks=(0.06, 0.06, 0.08), ns=8.0),
    "fabric_navy": dict(tex="prop_fabric_navy", kd=(0.18, 0.24, 0.38), ks=(0.06, 0.06, 0.08), ns=8.0),
    "fabric_teal": dict(tex="prop_fabric_teal", kd=(0.20, 0.46, 0.48), ks=(0.06, 0.08, 0.08), ns=8.0),
    "fabric_mustard": dict(tex="prop_fabric_mustard", kd=(0.78, 0.58, 0.20), ks=(0.06, 0.06, 0.06), ns=8.0),
    "fabric_coral": dict(tex="prop_fabric_coral", kd=(0.76, 0.36, 0.30), ks=(0.06, 0.06, 0.06), ns=8.0),
    "mesh_black": dict(tex="prop_mesh_black", kd=(0.16, 0.18, 0.20), ks=(0.14, 0.15, 0.16), ns=16.0),
    "sandbag": dict(tex="prop_sandbag", kd=(0.66, 0.58, 0.44), ks=(0.04, 0.04, 0.04), ns=6.0),
    "solar_cell": dict(tex="prop_solar_cell", kd=(0.14, 0.22, 0.42), ks=(0.86, 0.90, 0.96), ns=96.0),
    "glow_green": dict(tex="prop_glow_green", kd=(0.26, 0.96, 0.44), ks=(0.2, 0.2, 0.2), ns=20.0, ke=(0.18, 0.88, 0.36)),
    "glow_amber": dict(tex="prop_glow_amber", kd=(1.0, 0.72, 0.18), ks=(0.2, 0.2, 0.2), ns=20.0, ke=(0.95, 0.60, 0.10)),
    "screen_atm": dict(tex="prop_screen_atm", kd=(0.30, 0.68, 0.88), ks=(0.76, 0.84, 0.92), ns=80.0, ke=(0.18, 0.44, 0.62)),
    "screen_metro": dict(tex="prop_screen_metro", kd=(0.24, 0.64, 0.72), ks=(0.72, 0.80, 0.88), ns=76.0, ke=(0.14, 0.36, 0.44)),
    "screen_vending": dict(tex="prop_screen_vending", kd=(0.86, 0.88, 0.90), ks=(0.64, 0.68, 0.72), ns=68.0, ke=(0.40, 0.44, 0.48)),
    "metro_map": dict(tex="prop_metro_map", kd=(0.92, 0.92, 0.90), ks=(0.56, 0.58, 0.60), ns=60.0, ke=(0.42, 0.44, 0.46)),
    "whiteboard": dict(tex="prop_whiteboard", kd=(0.94, 0.95, 0.96), ks=(0.64, 0.66, 0.68), ns=72.0),
    "book_spines": dict(tex="prop_book_spines", kd=(0.56, 0.40, 0.32), ks=(0.12, 0.10, 0.10), ns=16.0),
    "server_front": dict(tex="prop_server_front", kd=(0.16, 0.18, 0.22), ks=(0.42, 0.46, 0.50), ns=48.0),
    "water_blue": dict(tex="prop_water_blue", kd=(0.38, 0.68, 0.90), ks=(0.90, 0.94, 0.98), ns=108.0),
    "bus_sign": dict(tex="prop_bus_sign", kd=(0.22, 0.44, 0.76), ks=(0.36, 0.40, 0.44), ns=40.0),
    "crosswalk_face": dict(tex="prop_crosswalk_face", kd=(0.18, 0.20, 0.22), ks=(0.34, 0.36, 0.38), ns=38.0),
    # --- Tier 7 sleek modern palette ---
    "aluminum_anodized": dict(tex="prop_aluminum_anodized", kd=(0.82, 0.84, 0.87), ks=(0.86, 0.89, 0.92), ns=90.0),
    "charcoal_matte": dict(tex="prop_charcoal_matte", kd=(0.16, 0.17, 0.19), ks=(0.14, 0.15, 0.16), ns=16.0),
    "white_matte": dict(tex="prop_white_matte", kd=(0.93, 0.94, 0.95), ks=(0.22, 0.22, 0.24), ns=22.0),
    "glow_cyan": dict(tex="prop_glow_cyan", kd=(0.24, 0.90, 1.0), ks=(0.2, 0.2, 0.2), ns=20.0, ke=(0.16, 0.78, 0.96)),
    "screen_ev_ui": dict(tex="prop_screen_ev_ui", kd=(0.20, 0.62, 0.78), ks=(0.80, 0.88, 0.94), ns=88.0, ke=(0.12, 0.48, 0.64)),
    "screen_arrival_led": dict(tex="prop_screen_arrival_led", kd=(0.14, 0.16, 0.18), ks=(0.70, 0.74, 0.78), ns=72.0, ke=(0.32, 0.28, 0.14)),
    "screen_cafe_menu": dict(tex="prop_screen_cafe_menu", kd=(0.14, 0.15, 0.16), ks=(0.12, 0.12, 0.14), ns=14.0),
    "screen_laptop_ui": dict(tex="prop_screen_laptop_ui", kd=(0.76, 0.86, 0.94), ks=(0.82, 0.88, 0.94), ns=92.0, ke=(0.42, 0.56, 0.70)),
    "screen_lcd_ui": dict(tex="prop_screen_lcd_ui", kd=(0.22, 0.34, 0.44), ks=(0.82, 0.88, 0.94), ns=90.0, ke=(0.16, 0.28, 0.38)),
    "screen_printer_ui": dict(tex="prop_screen_printer_ui", kd=(0.36, 0.64, 0.78), ks=(0.76, 0.82, 0.88), ns=82.0, ke=(0.18, 0.38, 0.52)),
    "screen_tactical_map": dict(tex="prop_screen_tactical_map", kd=(0.14, 0.34, 0.42), ks=(0.76, 0.86, 0.92), ns=88.0, ke=(0.12, 0.42, 0.52)),
    "cooler_interior": dict(tex="prop_cooler_interior", kd=(0.74, 0.86, 0.92), ks=(0.86, 0.92, 0.96), ns=96.0, ke=(0.26, 0.36, 0.44)),
    "banner_modern": dict(tex="prop_banner_modern", kd=(0.18, 0.26, 0.38), ks=(0.14, 0.16, 0.18), ns=14.0),
    "pelican_od": dict(tex="prop_pelican_od", kd=(0.24, 0.27, 0.22), ks=(0.18, 0.19, 0.17), ns=18.0),
    "drone_case_face": dict(tex="prop_drone_case_face", kd=(0.22, 0.24, 0.27), ks=(0.22, 0.23, 0.25), ns=22.0),
    "fabric_light_gray": dict(tex="prop_fabric_light_gray", kd=(0.72, 0.74, 0.77), ks=(0.06, 0.06, 0.07), ns=8.0),
    "keyboard_modern": dict(tex="prop_keyboard_modern", kd=(0.68, 0.71, 0.75), ks=(0.48, 0.50, 0.54), ns=52.0),
}


def generate_all_textures(tex_dir):
    os.makedirs(tex_dir, exist_ok=True)
    p = lambda n: os.path.join(tex_dir, f"{n}.png")
    _solid_noise(p("prop_steel"), (168, 174, 182), spread=14, size=256, seed=1, brushed=True)
    _solid_noise(p("prop_steel_dark"), (68, 74, 82), spread=12, size=256, seed=2, brushed=True)
    _solid_noise(p("prop_chrome"), (218, 224, 232), spread=8, size=128, seed=3, brushed=True)
    _solid_noise(p("prop_iron"), (38, 42, 48), spread=12, size=256, seed=4, pebble=True)
    _solid_noise(p("prop_galvanized"), (152, 158, 162), spread=18, size=256, seed=5, pebble=True)
    _solid_noise(p("prop_brass"), (204, 168, 86), spread=18, size=128, seed=6, brushed=True)
    _solid_noise(p("prop_copper"), (188, 112, 72), spread=18, size=128, seed=7, brushed=True)
    _solid_noise(p("prop_rubber"), (30, 32, 36), spread=7, size=128, seed=8)
    _tire_tread(p("prop_tire"))
    _trash_bag_tex(p("prop_trash_bag"))
    _solid_noise(p("prop_concrete"), (168, 168, 162), spread=18, size=256, seed=9, pebble=True)
    _solid_noise(p("prop_concrete_dark"), (108, 110, 108), spread=16, size=256, seed=10, pebble=True)
    _solid_noise(p("prop_granite"), (128, 130, 128), spread=22, size=256, seed=11, pebble=True)
    _headstone_face(p("prop_headstone_face"))
    _brick_wall_tex(p("prop_brick"))
    _hazard_stripes(p("prop_hazard"))
    _solid_noise(p("prop_yellow"), (224, 178, 36), spread=14, size=128, seed=12, brushed=True)
    _solid_noise(p("prop_orange"), (224, 92, 28), spread=12, size=128, seed=13)
    _solid_noise(p("prop_red"), (184, 42, 38), spread=12, size=128, seed=14)
    _solid_noise(p("prop_blue"), (38, 88, 152), spread=14, size=256, seed=15, brushed=True)
    _solid_noise(p("prop_green"), (44, 108, 62), spread=14, size=256, seed=16, brushed=True)
    _solid_noise(p("prop_olive"), (84, 96, 64), spread=12, size=256, seed=17)
    _solid_noise(p("prop_rust"), (116, 68, 42), spread=26, size=256, seed=18, pebble=True)
    _solid_noise(p("prop_soot"), (34, 31, 29), spread=12, size=256, seed=19, pebble=True)
    _solid_noise(p("prop_white"), (230, 232, 228), spread=6, size=128, seed=20)
    _solid_noise(p("prop_porcelain"), (238, 240, 242), spread=4, size=128, seed=21)
    _wood(p("prop_wood"), (108, 72, 42), (178, 128, 78), size=256, seed=22)
    _wood(p("prop_wood_dark"), (68, 44, 26), (124, 86, 52), size=256, seed=23)
    _wood(p("prop_pallet_wood"), (126, 98, 68), (186, 154, 114), size=256, seed=24)
    _bark(p("prop_bark"))
    _heartwood(p("prop_heartwood"))
    _cardboard_tape(p("prop_cardboard"))
    _ammo_stencil(p("prop_ammo_stencil"))
    _solid_noise(p("prop_fabric_slate"), (76, 86, 102), spread=12, size=128, seed=25, pebble=True)
    _solid_noise(p("prop_fabric_olive"), (92, 104, 72), spread=12, size=128, seed=26, pebble=True)
    _solid_noise(p("prop_pillow"), (214, 210, 198), spread=8, size=128, seed=27)
    _solid_noise(p("prop_ibc_tank"), (212, 214, 200), spread=16, size=256, seed=28, pebble=True)
    _solid_noise(p("prop_cable"), (32, 34, 40), spread=10, size=128, seed=29, brushed=True)
    _solid_noise(p("prop_belt"), (42, 46, 50), spread=10, size=128, seed=30, brushed=True)
    _solid_noise(p("prop_glass_dark"), (36, 46, 56), spread=14, size=128, seed=31)
    _washing_drum_glass(p("prop_drum_glass"))
    _crt_screen_tex(p("prop_crt_screen"))
    _emissive_glow(p("prop_glow_warm"), (255, 246, 204), (242, 204, 104))
    _emissive_glow(p("prop_glow_cool"), (246, 252, 255), (186, 224, 246))
    _emissive_glow(p("prop_glow_red"), (255, 118, 96), (204, 34, 28))
    _emissive_glow(p("prop_ember"), (255, 178, 54), (168, 44, 14))
    _warning_sign_tex(p("prop_warning_sign"))
    _exit_sign_tex(p("prop_exit_sign"))
    _control_panel_face(p("prop_panel_face"))
    _radio_face(p("prop_radio_face"))
    _solid_noise(p("prop_bin_green"), (48, 86, 62), spread=10, size=256, seed=32)
    _solid_noise(p("prop_bin_lid"), (40, 44, 48), spread=8, size=128, seed=33)
    # --- Tier 2-6 extended textures ---
    _solid_noise(p("prop_teal"), (38, 138, 144), spread=12, size=128, seed=101, brushed=True)
    _solid_noise(p("prop_amber"), (224, 142, 40), spread=12, size=128, seed=102, brushed=True)
    _solid_noise(p("prop_coral"), (214, 92, 76), spread=12, size=128, seed=103)
    _solid_noise(p("prop_navy"), (36, 56, 98), spread=12, size=128, seed=104, brushed=True)
    _solid_noise(p("prop_cream"), (228, 218, 198), spread=8, size=128, seed=105)
    _solid_noise(p("prop_tan"), (194, 164, 122), spread=14, size=128, seed=106, pebble=True)
    _solid_noise(p("prop_leather_brown"), (108, 62, 36), spread=14, size=128, seed=107, pebble=True)
    _solid_noise(p("prop_leather_dark"), (62, 40, 30), spread=12, size=128, seed=108, pebble=True)
    _solid_noise(p("prop_ceramic_white"), (238, 236, 228), spread=6, size=128, seed=109)
    _solid_noise(p("prop_ceramic_sage"), (142, 168, 148), spread=10, size=128, seed=110)
    _solid_noise(p("prop_terracotta"), (184, 96, 66), spread=16, size=128, seed=111, pebble=True)
    _solid_noise(p("prop_soil"), (66, 48, 34), spread=16, size=128, seed=112, pebble=True)
    _solid_noise(p("prop_foliage_dark"), (38, 86, 44), spread=16, size=128, seed=113, pebble=True)
    _solid_noise(p("prop_foliage_mid"), (58, 122, 54), spread=18, size=128, seed=114, pebble=True)
    _solid_noise(p("prop_foliage_bright"), (92, 154, 66), spread=18, size=128, seed=115, pebble=True)
    _solid_noise(p("prop_glass_clear"), (168, 198, 214), spread=12, size=128, seed=116)
    _solid_noise(p("prop_glass_tint"), (72, 112, 134), spread=14, size=128, seed=117)
    _wood(p("prop_oak_warm"), (136, 94, 52), (208, 156, 96), size=256, seed=118)
    _wood(p("prop_walnut"), (54, 34, 22), (108, 68, 42), size=256, seed=119)
    _marble_tex(p("prop_marble"))
    _solid_noise(p("prop_fabric_charcoal"), (58, 64, 74), spread=12, size=128, seed=120, pebble=True)
    _solid_noise(p("prop_fabric_navy"), (44, 62, 98), spread=12, size=128, seed=121, pebble=True)
    _solid_noise(p("prop_fabric_teal"), (50, 116, 122), spread=12, size=128, seed=122, pebble=True)
    _solid_noise(p("prop_fabric_mustard"), (198, 148, 52), spread=12, size=128, seed=123, pebble=True)
    _solid_noise(p("prop_fabric_coral"), (192, 92, 76), spread=12, size=128, seed=124, pebble=True)
    _mesh_tex(p("prop_mesh_black"))
    _solid_noise(p("prop_sandbag"), (168, 148, 112), spread=18, size=128, seed=125, pebble=True)
    _solar_tex(p("prop_solar_cell"))
    _emissive_glow(p("prop_glow_green"), (132, 255, 168), (34, 178, 72))
    _emissive_glow(p("prop_glow_amber"), (255, 222, 116), (224, 134, 24))
    _screen_atm_tex(p("prop_screen_atm"))
    _screen_metro_tex(p("prop_screen_metro"))
    _vending_front_tex(p("prop_screen_vending"))
    _metro_map_tex(p("prop_metro_map"))
    _whiteboard_tex(p("prop_whiteboard"))
    _book_spines_tex(p("prop_book_spines"))
    _server_front_tex(p("prop_server_front"))
    _solid_noise(p("prop_water_blue"), (96, 174, 232), spread=16, size=128, seed=126)
    _bus_sign_tex(p("prop_bus_sign"))
    _crosswalk_face_tex(p("prop_crosswalk_face"))
    # --- Tier 7 sleek modern textures ---
    _solid_noise(p("prop_aluminum_anodized"), (204, 210, 218), spread=8, size=256, seed=201, brushed=True)
    _solid_noise(p("prop_charcoal_matte"), (38, 41, 46), spread=5, size=256, seed=202)
    _solid_noise(p("prop_white_matte"), (236, 238, 241), spread=4, size=128, seed=203)
    _emissive_glow(p("prop_glow_cyan"), (152, 248, 255), (26, 168, 214))
    _screen_ev_ui_tex(p("prop_screen_ev_ui"))
    _screen_arrival_led_tex(p("prop_screen_arrival_led"))
    _screen_cafe_menu_tex(p("prop_screen_cafe_menu"))
    _screen_laptop_ui_tex(p("prop_screen_laptop_ui"))
    _screen_lcd_ui_tex(p("prop_screen_lcd_ui"))
    _screen_printer_ui_tex(p("prop_screen_printer_ui"))
    _screen_tactical_map_tex(p("prop_screen_tactical_map"))
    _cooler_interior_tex(p("prop_cooler_interior"))
    _banner_modern_tex(p("prop_banner_modern"))
    _solid_noise(p("prop_pelican_od"), (62, 69, 55), spread=8, size=256, seed=204, pebble=True)
    _drone_case_face_tex(p("prop_drone_case_face"))
    _solid_noise(p("prop_fabric_light_gray"), (182, 186, 192), spread=12, size=128, seed=205, pebble=True)
    _keyboard_modern_tex(p("prop_keyboard_modern"))


def _marble_tex(path, size=256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    vein = np.abs(np.sin((x * 3.0 + y * 2.0 + _fbm_rows(size, size, seed=130) * 1.4) * math.pi))
    v = np.clip(vein ** 0.35, 0.0, 1.0)
    c0 = np.array([156, 158, 162], dtype=np.float32)
    c1 = np.array([232, 230, 224], dtype=np.float32)
    _save_rgb(c0[None, None, :] * (1.0 - v[:, :, None]) + c1[None, None, :] * v[:, :, None], path)


def _mesh_tex(path, size=128):
    img = Image.new("RGB", (size, size), (28, 30, 34))
    draw = ImageDraw.Draw(img)
    for i in range(0, size, 8):
        draw.line([i, 0, i, size], fill=(56, 60, 66), width=2)
        draw.line([0, i, size, i], fill=(56, 60, 66), width=2)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _solar_tex(path, size=256):
    img = Image.new("RGB", (size, size), (24, 42, 86))
    draw = ImageDraw.Draw(img)
    for x in range(0, size, 32):
        draw.line([x, 0, x, size], fill=(176, 194, 214), width=3)
    for y in range(0, size, 64):
        draw.line([0, y, size, y], fill=(176, 194, 214), width=4)
    arr = np.asarray(img, dtype=np.float32)
    n = np.random.default_rng(141).normal(0.0, 4.0, (size, size, 1)).astype(np.float32)
    _save_rgb(arr + n, path)


def _screen_atm_tex(path, size=128):
    img = Image.new("RGB", (size, size), (24, 96, 148))
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, size - 9, 28], fill=(14, 58, 96))
    for i, y in enumerate([44, 68, 92]):
        draw.rounded_rectangle([12, y, 56, y + 16], radius=4, fill=(84, 186, 224))
        draw.rounded_rectangle([72, y, 116, y + 16], radius=4, fill=(84, 186, 224))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_metro_tex(path, size=128):
    img = Image.new("RGB", (size, size), (18, 66, 84))
    draw = ImageDraw.Draw(img)
    draw.rectangle([6, 6, size - 7, 26], fill=(230, 178, 42))
    draw.rounded_rectangle([12, 36, size - 13, 62], radius=4, fill=(44, 146, 168))
    draw.rounded_rectangle([12, 72, size - 13, 96], radius=4, fill=(44, 146, 168))
    draw.rounded_rectangle([12, 104, 62, 118], radius=3, fill=(64, 198, 112))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _vending_front_tex(path, size=256):
    img = Image.new("RGB", (size, size), (226, 232, 238))
    draw = ImageDraw.Draw(img)
    cols = [(204, 52, 48), (44, 118, 188), (58, 168, 86), (232, 166, 38), (146, 78, 164), (218, 94, 42)]
    for row in range(4):
        y0 = 18 + row * 56
        draw.rectangle([8, y0 + 38, size - 9, y0 + 44], fill=(92, 98, 106))
        for col in range(5):
            x0 = 18 + col * 45
            c = cols[(row * 5 + col) % len(cols)]
            draw.rounded_rectangle([x0, y0 + 6, x0 + 32, y0 + 37], radius=5, fill=c, outline=(48, 52, 58), width=2)
            draw.rectangle([x0 + 4, y0 + 14, x0 + 28, y0 + 22], fill=(242, 244, 246))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _metro_map_tex(path, size=256):
    img = Image.new("RGB", (size, size), (234, 232, 224))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, size, 32], fill=(26, 48, 86))
    draw.line([(20, 190), (96, 120), (168, 120), (234, 56)], fill=(208, 48, 44), width=10)
    draw.line([(24, 70), (108, 152), (168, 152), (236, 200)], fill=(34, 118, 196), width=10)
    draw.line([(128, 40), (128, 226)], fill=(42, 158, 82), width=10)
    draw.line([(36, 148), (224, 96)], fill=(232, 166, 32), width=8)
    for sx, sy in [(96, 120), (128, 120), (168, 120), (128, 152), (168, 152), (128, 190)]:
        draw.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(250, 250, 250), outline=(28, 32, 38), width=4)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _whiteboard_tex(path, size=256):
    img = Image.new("RGB", (size, size), (242, 244, 246))
    draw = ImageDraw.Draw(img)
    draw.line([24, 48, 140, 48], fill=(38, 82, 162), width=6)
    draw.line([24, 76, 196, 76], fill=(56, 62, 68), width=4)
    draw.line([24, 102, 168, 102], fill=(56, 62, 68), width=4)
    draw.rectangle([24, 134, 96, 186], outline=(196, 48, 42), width=4)
    draw.rectangle([126, 134, 214, 186], outline=(42, 138, 78), width=4)
    draw.line([96, 160, 126, 160], fill=(42, 46, 52), width=4)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _book_spines_tex(path, size=256):
    img = Image.new("RGB", (size, size), (56, 42, 30))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(155)
    palette = [(152, 48, 44), (42, 78, 128), (52, 104, 66), (176, 132, 54), (112, 72, 118), (92, 68, 48), (64, 92, 98)]
    x = 6
    while x < size - 10:
        w = int(rng.integers(14, 28))
        h_top = int(rng.integers(12, 54))
        c = palette[int(rng.integers(0, len(palette)))]
        draw.rectangle([x, h_top, min(size - 4, x + w - 2), size - 4], fill=c, outline=(28, 22, 18), width=2)
        draw.rectangle([x + 2, h_top + 16, min(size - 6, x + w - 4), h_top + 26], fill=(224, 206, 152))
        x += w
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _server_front_tex(path, size=256):
    img = Image.new("RGB", (size, size), (28, 32, 38))
    draw = ImageDraw.Draw(img)
    for r in range(8):
        y0 = 12 + r * 30
        draw.rectangle([12, y0, size - 13, y0 + 24], fill=(42, 46, 54), outline=(18, 20, 24), width=2)
        for vx in range(24, 178, 12):
            draw.rectangle([vx, y0 + 6, vx + 6, y0 + 18], fill=(16, 18, 22))
        draw.ellipse([196, y0 + 8, 206, y0 + 18], fill=(64, 232, 98) if r % 3 != 1 else (238, 176, 44))
        draw.ellipse([216, y0 + 8, 226, y0 + 18], fill=(64, 178, 244) if r % 2 == 0 else (64, 232, 98))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _bus_sign_tex(path, size=128):
    img = Image.new("RGB", (size, size), (34, 82, 156))
    draw = ImageDraw.Draw(img)
    draw.rectangle([6, 6, size - 7, size - 7], outline=(238, 242, 246), width=5)
    draw.rounded_rectangle([32, 24, 96, 84], radius=10, fill=(242, 244, 248))
    draw.rectangle([40, 34, 88, 60], fill=(44, 94, 168))
    draw.ellipse([42, 70, 52, 80], fill=(236, 184, 38))
    draw.ellipse([76, 70, 86, 80], fill=(236, 184, 38))
    draw.rectangle([38, 92, 90, 108], fill=(232, 182, 38))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _crosswalk_face_tex(path, size=128):
    img = Image.new("RGB", (size, size), (22, 24, 26))
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, size - 9, size - 9], outline=(58, 62, 68), width=4)
    # Stylized glowing walking figure
    draw.ellipse([54, 22, 74, 42], fill=(246, 250, 255))
    draw.line([64, 44, 62, 78], fill=(246, 250, 255), width=10)
    draw.line([62, 52, 42, 68], fill=(246, 250, 255), width=7)
    draw.line([62, 52, 86, 64], fill=(246, 250, 255), width=7)
    draw.line([62, 78, 44, 106], fill=(246, 250, 255), width=8)
    draw.line([62, 78, 84, 106], fill=(246, 250, 255), width=8)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_ev_ui_tex(path, size=256):
    img = Image.new("RGB", (size, size), (12, 20, 28))
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, size - 11, 38], fill=(22, 36, 48))
    draw.ellipse([20, 18, 34, 32], fill=(56, 232, 148))
    draw.rectangle([44, 20, 134, 30], fill=(168, 238, 255))
    # Charge arc ring
    draw.ellipse([66, 56, 190, 180], outline=(36, 58, 74), width=14)
    draw.arc([66, 56, 190, 180], start=-90, end=195, fill=(46, 224, 248), width=14)
    # Center bolt bar
    draw.polygon([(134, 86), (112, 122), (128, 122), (120, 152), (146, 114), (130, 114)], fill=(120, 248, 255))
    # Status bar
    draw.rounded_rectangle([32, 200, size - 32, 226], radius=6, fill=(28, 44, 58))
    draw.rounded_rectangle([36, 204, 182, 222], radius=4, fill=(56, 232, 148))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_arrival_led_tex(path, size=256):
    img = Image.new("RGB", (size, size), (14, 16, 20))
    draw = ImageDraw.Draw(img)
    draw.rectangle([6, 6, size - 7, 46], fill=(24, 30, 38))
    draw.rectangle([18, 20, 126, 32], fill=(64, 212, 248))
    draw.rectangle([188, 20, 236, 32], fill=(248, 186, 48))
    rows = [(68, (252, 188, 48), 160), (118, (64, 216, 248), 132), (168, (252, 188, 48), 148), (212, (64, 216, 248), 118)]
    for y, col, w in rows:
        draw.rectangle([14, y - 6, 42, y + 18], fill=col)
        draw.rectangle([54, y, 54 + w, y + 12], fill=col)
        draw.rectangle([208, y, 240, y + 12], fill=(255, 226, 124))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_cafe_menu_tex(path, size=256):
    img = Image.new("RGB", (size, size), (24, 26, 28))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 12, size - 13, size - 13], outline=(218, 222, 226), width=3)
    draw.rectangle([56, 28, 200, 44], fill=(242, 244, 246))
    draw.line([48, 56, 208, 56], fill=(214, 168, 72), width=3)
    for r in range(5):
        y = 78 + r * 30
        draw.rectangle([30, y, 152 - (r % 2) * 26, y + 10], fill=(224, 226, 228))
        draw.rectangle([196, y, 224, y + 10], fill=(214, 168, 72))
    draw.rounded_rectangle([72, 224, 184, 236], radius=3, fill=(84, 198, 178))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_laptop_ui_tex(path, size=256):
    img = Image.new("RGB", (size, size), (34, 88, 152))
    y_g, x_g = np.mgrid[0:size, 0:size].astype(np.float32) / size
    r = np.clip(28 + x_g * 74 + (1.0 - y_g) * 58, 0, 255)
    g = np.clip(78 + x_g * 92 + (1.0 - y_g) * 62, 0, 255)
    b = np.clip(142 + (1.0 - y_g) * 86, 0, 255)
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray(arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    # Top bar
    draw.rectangle([0, 0, size, 16], fill=(228, 234, 242))
    # Floating bright window
    draw.rounded_rectangle([26, 32, 230, 196], radius=8, fill=(244, 247, 251), outline=(188, 198, 212), width=2)
    draw.rectangle([26, 32, 230, 52], fill=(228, 234, 242))
    draw.ellipse([36, 39, 44, 47], fill=(238, 92, 82))
    draw.ellipse([50, 39, 58, 47], fill=(244, 188, 64))
    draw.ellipse([64, 39, 72, 47], fill=(74, 202, 98))
    draw.rectangle([42, 68, 128, 122], fill=(64, 168, 232))
    draw.rectangle([140, 68, 214, 84], fill=(182, 194, 208))
    draw.rectangle([140, 96, 200, 108], fill=(204, 214, 226))
    draw.rectangle([42, 138, 214, 152], fill=(214, 222, 232))
    draw.rectangle([42, 162, 174, 176], fill=(214, 222, 232))
    # Bottom dock
    draw.rounded_rectangle([54, 218, 202, 244], radius=8, fill=(214, 224, 236))
    for i, c in enumerate([(58, 148, 236), (62, 198, 118), (242, 164, 52), (168, 98, 224), (228, 78, 86)]):
        draw.rounded_rectangle([66 + i * 26, 224, 84 + i * 26, 238], radius=4, fill=c)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_lcd_ui_tex(path, size=256):
    img = Image.new("RGB", (size, size), (22, 28, 36))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 56, size], fill=(16, 20, 26))
    draw.rectangle([0, 0, size, 22], fill=(28, 36, 46))
    draw.rectangle([12, 34, 44, 44], fill=(64, 208, 244))
    for i in range(5):
        draw.rectangle([12, 58 + i * 22, 42, 66 + i * 22], fill=(84, 98, 116))
    # Clean code / analytics panels
    draw.rounded_rectangle([68, 34, 242, 126], radius=6, fill=(30, 40, 52))
    for i, (w, c) in enumerate([(92, (82, 212, 248)), (134, (142, 224, 162)), (110, (242, 192, 92)), (146, (162, 184, 214))]):
        draw.rectangle([82, 48 + i * 18, 82 + w, 56 + i * 18], fill=c)
    draw.rounded_rectangle([68, 140, 242, 236], radius=6, fill=(30, 40, 52))
    for i, h in enumerate([26, 48, 34, 66, 54, 72]):
        x = 84 + i * 24
        draw.rectangle([x, 222 - h, x + 14, 222], fill=(48, 196, 232) if i % 2 == 0 else (72, 224, 152))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_printer_ui_tex(path, size=128):
    img = Image.new("RGB", (size, size), (22, 30, 40))
    draw = ImageDraw.Draw(img)
    tiles = [(12, 16, 58, 56, (44, 168, 224)), (70, 16, 116, 56, (56, 192, 134)),
             (12, 68, 58, 108, (232, 168, 48)), (70, 68, 116, 108, (96, 114, 134))]
    for x0, y0, x1, y1, c in tiles:
        draw.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=c)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _screen_tactical_map_tex(path, size=256):
    img = Image.new("RGB", (size, size), (12, 24, 32))
    draw = ImageDraw.Draw(img)
    # Subtle grid
    for i in range(0, size, 32):
        draw.line([(i, 0), (i, size)], fill=(22, 48, 62), width=1)
        draw.line([(0, i), (size, i)], fill=(22, 48, 62), width=1)
    # Stylized buildings / blocks
    for rect in [(36, 42, 86, 84), (108, 38, 164, 72), (184, 54, 228, 112), (48, 128, 112, 174), (146, 148, 218, 206)]:
        draw.rectangle(rect, fill=(22, 46, 58), outline=(44, 148, 176), width=2)
    # Road / vector paths
    draw.line([(0, 106), (256, 106)], fill=(62, 212, 238), width=4)
    draw.line([(128, 0), (128, 256)], fill=(62, 212, 238), width=3)
    draw.line([(48, 198), (128, 126), (196, 126)], fill=(248, 184, 52), width=4)
    # Objective markers & radar ring
    draw.ellipse([78, 76, 178, 176], outline=(46, 218, 242), width=2)
    for px, py, col in [(64, 62, (64, 238, 142)), (128, 126, (252, 184, 48)), (204, 82, (244, 78, 72))]:
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=col, outline=(230, 250, 255), width=2)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _cooler_interior_tex(path, size=256):
    img = Image.new("RGB", (size, size), (198, 226, 238))
    draw = ImageDraw.Draw(img)
    rows = [(14, 72), (90, 148), (166, 224)]
    cols = [(44, 168, 224), (58, 192, 108), (224, 62, 56), (242, 176, 48), (236, 240, 244)]
    for ri, (y0, y1) in enumerate(rows):
        draw.rectangle([10, y1, size - 10, y1 + 8], fill=(82, 92, 104))
        for ci in range(5):
            x0 = 20 + ci * 44
            c = cols[(ci + ri * 2) % len(cols)]
            draw.rounded_rectangle([x0, y0 + 10, x0 + 30, y1], radius=5, fill=c, outline=(46, 54, 64), width=2)
            draw.rectangle([x0 + 4, y0 + 22, x0 + 26, y0 + 34], fill=(242, 246, 250))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _banner_modern_tex(path, size=256):
    img = Image.new("RGB", (size, size), (28, 42, 62))
    draw = ImageDraw.Draw(img)
    draw.polygon([(0, 140), (256, 48), (256, 98), (0, 190)], fill=(44, 198, 224))
    draw.polygon([(0, 192), (256, 100), (256, 124), (0, 216)], fill=(238, 178, 48))
    draw.rectangle([28, 36, 196, 52], fill=(238, 242, 248))
    draw.rectangle([28, 66, 142, 78], fill=(176, 194, 214))
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _drone_case_face_tex(path, size=256):
    img = Image.new("RGB", (size, size), (44, 48, 54))
    draw = ImageDraw.Draw(img)
    for y in range(28, size - 20, 44):
        draw.rectangle([16, y, size - 16, y + 12], fill=(32, 35, 40))
    draw.rectangle([20, 20, 96, 36], fill=(236, 178, 42))
    draw.rectangle([176, 200, 236, 234], outline=(236, 178, 42), width=4)
    draw.line([186, 217, 226, 217], fill=(236, 178, 42), width=4)
    _save_rgb(np.asarray(img, dtype=np.float32), path)


def _keyboard_modern_tex(path, size=256):
    img = Image.new("RGB", (size, size), (192, 196, 202))
    draw = ImageDraw.Draw(img)
    # Recessed dark chiclet keyboard area
    draw.rounded_rectangle([18, 20, size - 18, 148], radius=6, fill=(36, 38, 42))
    for r in range(5):
        y0 = 28 + r * 23
        cols = 13 if r < 4 else 8
        kw = (size - 48) / cols
        for c in range(cols):
            x0 = 24 + c * kw
            draw.rounded_rectangle([x0 + 2, y0, x0 + kw - 3, y0 + 18], radius=2, fill=(52, 55, 62))
    # Centered glass trackpad
    draw.rounded_rectangle([76, 162, 180, 238], radius=6, fill=(168, 172, 178), outline=(142, 146, 152), width=2)
    _save_rgb(np.asarray(img, dtype=np.float32), path)
