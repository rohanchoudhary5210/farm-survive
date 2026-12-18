"""Make the zombie villager textures dirty: dead skin tone, grimy clothes, blood stains.
Run from godot/:  python tools/dirty_zombies.py   -> assets/new/<name>_dirty_bc.png
The pale originals read as white in the sun (cel light)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def noise(size, cells, seed):
    r = np.random.default_rng(seed).random((cells, cells))
    return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), np.float32) / 255

def dirty(name, seed):
    src = f"assets/new/{name}_{name}_bc.jpg"
    a = np.asarray(Image.open(src).convert("RGB"), np.float32) / 255
    n = a.shape[0]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    gap = mx < 0.06                                  # black between UV islands
    skin = (sat < 0.14) & (b >= r - 0.03) & ~gap     # the grey-blue skin
    blood = (r > g * 1.6) & (r > b * 1.5) & (sat > 0.45) & ~gap & (lum < 0.5)
    grime = noise(n, 24, seed) * 0.6 + noise(n, 96, seed + 1) * 0.4
    out = a.copy()
    # dead skin: grey olive-brown, darker in blotches
    tone = np.array([0.5, 0.5, 0.4], np.float32)
    out[skin] = (tone * (0.55 + 0.6 * lum[skin, None])) * (0.8 + 0.3 * grime[skin, None])
    # clothes: darker, browner, mud everywhere and heavier low down in each island (grime noise)
    cloth = ~skin & ~gap & ~blood
    mud = np.array([0.36, 0.28, 0.2], np.float32)
    k = (0.25 + 0.5 * grime[cloth])[:, None]
    out[cloth] = (a[cloth] * 0.68) * (1 - k) + mud * k * (0.6 + 0.6 * lum[cloth, None])
    # old blood soaked in: dark red-brown blots, plus fresh splatter dots
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(seed + 2)
    for _ in range(26):   # a stain is a cluster of small blots that runs downward
        x, y = rng.integers(0, n), rng.integers(0, n)
        for _ in range(rng.integers(4, 12)):
            s = rng.integers(5, 22)
            x2, y2 = x + rng.integers(-30, 30), y + rng.integers(-15, 50)
            d.ellipse([x2 - s, y2 - s * 0.6, x2 + s, y2 + s * 1.6], fill=int(rng.integers(140, 255)))
    for _ in range(260):
        x, y, s = rng.integers(0, n), rng.integers(0, n), rng.integers(2, 7)
        d.ellipse([x - s, y - s, x + s, y + s], fill=255)
    stain = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32)[..., None] / 255
    stain = np.clip(stain * (0.6 + 0.8 * grime[..., None]), 0, 1)
    blood_c = np.array([0.33, 0.05, 0.035], np.float32)
    out = out * (1 - stain * 0.85) + blood_c * stain * 0.85
    out[blood] = blood_c * (0.9 + 0.4 * grime[blood, None])
    out[gap] = a[gap]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(f"assets/new/{name}_dirty_bc.png")
    assert out.mean() < a.mean() * 0.8, "dirty texture should be clearly darker"
    print(name, "mean", round(float(a.mean()), 3), "->", round(float(out.mean()), 3), "skin px", int(skin.sum()))

dirty("zombie_villager_male", 3)
dirty("zombie_villager_female", 5)
