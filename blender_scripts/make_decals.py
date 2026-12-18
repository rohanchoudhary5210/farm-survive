import math
import os
import sys
import random
import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


# Clean vector stroke glyphs in normalized [0..1]x[0..1] box per character
VECTOR_FONT = {
    'A': [((0.08, 0.0), (0.50, 1.0), (0.92, 0.0)), ((0.22, 0.38), (0.78, 0.38))],
    'D': [((0.12, 0.0), (0.12, 1.0), (0.65, 0.96), (0.90, 0.72), (0.90, 0.28), (0.65, 0.04), (0.12, 0.0))],
    'E': [((0.88, 1.0), (0.12, 1.0), (0.12, 0.0), (0.88, 0.0)), ((0.12, 0.52), (0.74, 0.52))],
    'G': [((0.88, 0.85), (0.60, 1.0), (0.25, 0.90), (0.10, 0.50), (0.25, 0.08), (0.68, 0.02), (0.88, 0.22), (0.88, 0.48), (0.55, 0.48))],
    'H': [((0.12, 0.0), (0.12, 1.0)), ((0.88, 0.0), (0.88, 1.0)), ((0.12, 0.52), (0.88, 0.52))],
    'I': [((0.20, 1.0), (0.80, 1.0)), ((0.50, 1.0), (0.50, 0.0)), ((0.20, 0.0), (0.80, 0.0))],
    'K': [((0.12, 0.0), (0.12, 1.0)), ((0.88, 1.0), (0.15, 0.48), (0.88, 0.0))],
    'L': [((0.15, 1.0), (0.15, 0.0), (0.88, 0.0))],
    'N': [((0.12, 0.0), (0.12, 1.0), (0.88, 0.0), (0.88, 1.0))],
    'O': [((0.50, 1.0), (0.16, 0.84), (0.10, 0.50), (0.16, 0.16), (0.50, 0.0), (0.84, 0.16), (0.90, 0.50), (0.84, 0.84), (0.50, 1.0))],
    'R': [((0.12, 0.0), (0.12, 1.0), (0.72, 0.98), (0.88, 0.78), (0.82, 0.55), (0.12, 0.50)), ((0.46, 0.50), (0.90, 0.0))],
    'T': [((0.06, 1.0), (0.94, 1.0)), ((0.50, 1.0), (0.50, 0.0))],
    'Z': [((0.10, 1.0), (0.90, 1.0), (0.10, 0.0), (0.90, 0.0))],
    ' ': [],
}


def _stamp_soft_alpha(buf, cx, cy, r, rgb, max_alpha):
    """Straight-alpha Porter-Duff Over stamp (no dark fringing on transparent BG!)."""
    h, w, _ = buf.shape
    ix0 = max(0, int(cx - r - 2))
    ix1 = min(w, int(cx + r + 3))
    iy0 = max(0, int(cy - r - 2))
    iy1 = min(h, int(cy + r + 3))
    if ix1 <= ix0 or iy1 <= iy0:
        return
    yy, xx = np.ogrid[iy0:iy1, ix0:ix1]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    a_src = np.clip(1.0 - (d / max(1e-5, r)), 0.0, 1.0) ** 1.4 * max_alpha
    a_dst = buf[iy0:iy1, ix0:ix1, 3]
    a_out = a_src + a_dst * (1.0 - a_src)
    safe = np.maximum(a_out, 1e-6)
    for ch in range(3):
        buf[iy0:iy1, ix0:ix1, ch] = (
            rgb[ch] * a_src + buf[iy0:iy1, ix0:ix1, ch] * a_dst * (1.0 - a_src)
        ) / safe
    buf[iy0:iy1, ix0:ix1, 3] = a_out


def _draw_spray_stroke(buf, x0, y0, x1, y1, radius, rgb, alpha, rng, drip_prob=0.18):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist / max(1.5, radius * 0.28)))
    for t in np.linspace(0.0, 1.0, steps):
        jx = x0 + (x1 - x0) * t + rng.gauss(0, radius * 0.07)
        jy = y0 + (y1 - y0) * t + rng.gauss(0, radius * 0.07)
        _stamp_soft_alpha(buf, jx, jy, radius, rgb, alpha)
        # Fine overspray speckles around stroke
        for _ in range(2):
            ang = rng.uniform(0, 6.28)
            sr = rng.uniform(radius * 0.5, radius * 1.9)
            _stamp_soft_alpha(buf, jx + math.cos(ang) * sr, jy + math.sin(ang) * sr,
                              rng.uniform(1.2, 2.8), rgb, alpha * 0.35)
        if rng.random() < drip_prob * 0.045:
            dl = rng.uniform(18, 64)
            for di in range(int(dl)):
                _stamp_soft_alpha(buf, jx + rng.gauss(0, 0.4), jy - di,
                                  2.8, rgb, alpha * 0.65 * (1.0 - di / dl))


def _draw_spray_text(buf, text_str, x_start, y_bot, char_w, char_h, radius, rgb, alpha, rng):
    cx = x_start
    for ch in text_str.upper():
        strokes = VECTOR_FONT.get(ch, [])
        for poly in strokes:
            for k in range(len(poly) - 1):
                p0, p1 = poly[k], poly[k + 1]
                _draw_spray_stroke(
                    buf,
                    cx + p0[0] * char_w, y_bot + p0[1] * char_h,
                    cx + p1[0] * char_w, y_bot + p1[1] * char_h,
                    radius, rgb, alpha, rng, drip_prob=0.14
                )
        cx += char_w * 1.24


def make_blood_decals():
    """Generate 4 dried blood stain textures (512x512 RGBA PNG, straight alpha)."""
    ak.reset_scene()
    blood_dark = (0.14, 0.015, 0.012)
    blood_edge = (0.24, 0.024, 0.016)

    for idx in range(1, 5):
        rng = random.Random(300 + idx * 31)
        c = ak.Canvas2D(512, 512, bg=(0.0, 0.0, 0.0, 0.0))

        if idx == 1:
            for _ in range(11):
                ang = rng.uniform(0, 6.28)
                dist = rng.uniform(0, 65)
                _stamp_soft_alpha(c.buf, 256 + math.cos(ang) * dist, 256 + math.sin(ang) * dist,
                                  rng.uniform(48, 105), blood_dark, 0.92)
            for _ in range(46):
                ang = rng.uniform(0, 6.28)
                dist = rng.uniform(95, 225)
                _stamp_soft_alpha(c.buf, 256 + math.cos(ang) * dist, 256 + math.sin(ang) * dist,
                                  rng.uniform(5, 18), blood_edge, 0.78)
        elif idx == 2:
            for t in np.linspace(0.0, 1.0, 36):
                cx = 85 + 340 * t + rng.gauss(0, 8)
                cy = 185 + 125 * math.sin(t * 2.2) + rng.gauss(0, 10)
                r = 52 * (1.0 - 0.55 * t) + rng.uniform(-6, 8)
                _stamp_soft_alpha(c.buf, cx, cy, r, blood_dark, 0.86 * (1.0 - 0.3 * t))
            for _ in range(30):
                _stamp_soft_alpha(c.buf, rng.uniform(70, 440), rng.uniform(110, 390),
                                  rng.uniform(4, 13), blood_edge, 0.75)
        elif idx == 3:
            ox, oy = 110, 130
            _stamp_soft_alpha(c.buf, ox, oy, 54, blood_dark, 0.92)
            for _ in range(18):
                ang = rng.uniform(0.15, 1.35)
                L = rng.uniform(90, 330)
                _draw_spray_stroke(c.buf, ox, oy, ox + math.cos(ang) * L, oy + math.sin(ang) * L,
                                   rng.uniform(5, 12), blood_edge, 0.80, rng, drip_prob=0.0)
        else:
            for cx, cy, cr in [(190, 290, 64), (310, 210, 52), (240, 165, 40)]:
                _stamp_soft_alpha(c.buf, cx, cy, cr, blood_dark, 0.90)
            for _ in range(68):
                _stamp_soft_alpha(c.buf, rng.uniform(55, 455), rng.uniform(55, 455),
                                  rng.uniform(4, 16), blood_edge, 0.78)

        noise = np.random.default_rng(idx + 50).normal(0.0, 0.04, (512, 512))
        mask = c.buf[:, :, 3] > 0.05
        c.buf[mask, 0] = np.clip(c.buf[mask, 0] + noise[mask] * 0.4, 0.0, 1.0)
        c.buf[mask, 3] = np.clip(c.buf[mask, 3] + noise[mask] * 1.2, 0.0, 1.0)

        out_p = os.path.join(ak.OUTPUT_DIR, f"blood_decal_0{idx}.png")
        c.save_image(out_p, is_png=True)
        print(f"SAVED DECAL: {out_p} (512x512 RGBA PNG)")


def make_graffiti_decals():
    """Generate 4 spray-painted wall message decals (1024x512 RGBA PNG)."""
    ak.reset_scene()

    # 1. "ZINDA HAIN"
    c1 = ak.Canvas2D(1024, 512, bg=(0.0, 0.0, 0.0, 0.0))
    rng1 = random.Random(701)
    _draw_spray_text(c1.buf, "ZINDA HAIN", 78, 200, 72, 130, 13, (0.88, 0.85, 0.78), 0.75, rng1)
    _draw_spray_stroke(c1.buf, 85, 160, 910, 170, 11, (0.72, 0.11, 0.08), 0.78, rng1, drip_prob=0.35)
    c1.save_image(os.path.join(ak.OUTPUT_DIR, "graffiti_decal_01.png"), is_png=True)

    # 2. "DO NOT ENTER"
    c2 = ak.Canvas2D(1024, 512, bg=(0.0, 0.0, 0.0, 0.0))
    rng2 = random.Random(702)
    _draw_spray_text(c2.buf, "DO NOT", 195, 290, 86, 135, 14, (0.74, 0.09, 0.07), 0.78, rng2)
    _draw_spray_text(c2.buf, "ENTER", 235, 95, 88, 135, 14, (0.74, 0.09, 0.07), 0.78, rng2)
    c2.save_image(os.path.join(ak.OUTPUT_DIR, "graffiti_decal_02.png"), is_png=True)

    # 3. "GONE TO LAKE"
    c3 = ak.Canvas2D(1024, 512, bg=(0.0, 0.0, 0.0, 0.0))
    rng3 = random.Random(703)
    _draw_spray_text(c3.buf, "GONE TO", 160, 285, 82, 128, 13, (0.86, 0.74, 0.18), 0.76, rng3)
    _draw_spray_text(c3.buf, "LAKE", 215, 95, 84, 128, 13, (0.86, 0.74, 0.18), 0.76, rng3)
    _draw_spray_stroke(c3.buf, 660, 155, 880, 155, 11, (0.86, 0.74, 0.18), 0.76, rng3, drip_prob=0.25)
    _draw_spray_stroke(c3.buf, 815, 210, 885, 155, 11, (0.86, 0.74, 0.18), 0.76, rng3, drip_prob=0.2)
    _draw_spray_stroke(c3.buf, 815, 100, 885, 155, 11, (0.86, 0.74, 0.18), 0.76, rng3, drip_prob=0.2)
    c3.save_image(os.path.join(ak.OUTPUT_DIR, "graffiti_decal_03.png"), is_png=True)

    # 4. Spray-painted directional arrow
    c4 = ak.Canvas2D(1024, 512, bg=(0.0, 0.0, 0.0, 0.0))
    rng4 = random.Random(704)
    col = (0.88, 0.85, 0.78)
    _draw_spray_stroke(c4.buf, 140, 256, 850, 256, 20, col, 0.80, rng4, drip_prob=0.45)
    _draw_spray_stroke(c4.buf, 645, 405, 860, 256, 20, col, 0.80, rng4, drip_prob=0.32)
    _draw_spray_stroke(c4.buf, 645, 107, 860, 256, 20, col, 0.80, rng4, drip_prob=0.32)
    c4.save_image(os.path.join(ak.OUTPUT_DIR, "graffiti_decal_04.png"), is_png=True)

    print("SAVED 4 GRAFFITI DECALS (1024x512 RGBA PNG)")


if __name__ == "__main__":
    make_blood_decals()
    make_graffiti_decals()
