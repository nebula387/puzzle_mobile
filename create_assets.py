"""
Generate sample images for the pack-based puzzle game.

Pack structure created:
    assets/packs/pack_a/   — confirm_last: "warning"
    assets/packs/pack_b/   — confirm_last: "number_sum"

Each pack has 4 images with level prefixes:
    1_<name>.png   (level 1 → 3-column grid)
    2_<name>.png   (level 2 → 4-column grid)
    3_<name>.png   (level 3 → 5-column grid)
    3_<name>.png   (level 3, last — triggers confirmation dialog)

Run once before starting the game:
    python create_assets.py
"""
import os
import json
import math
import random
from PIL import Image, ImageDraw, ImageFont

random.seed(42)

# SDXL-friendly resolution (832×1216) works perfectly; we use 832×1216 here.
W, H = 832, 1216


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _canvas(bg=(20, 22, 30)) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new('RGB', (W, H), bg)
    return img, ImageDraw.Draw(img)


def _label(draw: ImageDraw.ImageDraw, text: str):
    """Draw a centred white label near the top (no external font needed)."""
    tw = len(text) * 7
    draw.text((W // 2 - tw // 2, 32), text, fill=(255, 255, 255))


# ---------------------------------------------------------------------------
# Main (puzzle) images
# ---------------------------------------------------------------------------

def _main_circles(title='CIRCLES') -> Image.Image:
    img, d = _canvas((15, 15, 25))
    palette = [(255, 100, 120), (100, 200, 255), (180, 255, 100),
               (255, 200, 60), (200, 100, 255), (60, 220, 200)]
    for i in range(38):
        x = random.randint(0, W)
        y = random.randint(0, H)
        r = random.randint(30, 140)
        c = palette[i % len(palette)]
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse(
            [x - r, y - r, x + r, y + r], fill=(*c, random.randint(140, 220)))
        img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    _label(ImageDraw.Draw(img), title)
    return img


def _main_mosaic(title='MOSAIC') -> Image.Image:
    img, d = _canvas((30, 30, 35))
    cell = 90
    for gy in range(0, H, cell):
        for gx in range(0, W, cell):
            ci = gx // cell + gy // cell
            r = (ci * 37 * 3) % 200 + 55
            g = (ci * 37 * 5 + 80) % 200 + 55
            b = (ci * 37 * 7 + 150) % 200 + 55
            d.rectangle([gx + 2, gy + 2, gx + cell - 2, gy + cell - 2], fill=(r, g, b))
    _label(d, title)
    return img


def _main_waves(title='WAVES') -> Image.Image:
    img, d = _canvas((10, 10, 40))
    for row in range(H):
        t = row / H
        d.line([(0, row), (W, row)],
               fill=(int(20 + t * 80), int(60 + (1 - t) * 100), int(180 + t * 70)))
    for k in range(0, H, 45):
        pts = [(x, k + int(20 * math.sin((x + k * 3) * math.pi / 70)))
               for x in range(0, W + 1, 4)]
        if len(pts) >= 2:
            d.line(pts, fill=(255, 255, 255), width=2)
    _label(d, title)
    return img


def _main_diamonds(title='DIAMONDS') -> Image.Image:
    img, d = _canvas((25, 10, 40))
    colors = [(255, 80, 80), (80, 200, 255), (255, 220, 50), (120, 255, 120)]
    step = 90
    for gy in range(-step, H + step, step):
        for gx in range(-step, W + step, step):
            s = step // 2 - 4
            ci = (gx // step + gy // step) % len(colors)
            d.polygon([(gx, gy - s), (gx + s, gy), (gx, gy + s), (gx - s, gy)],
                      fill=colors[ci])
    _label(d, title)
    return img


def _main_spirals(title='SPIRALS') -> Image.Image:
    img, d = _canvas((5, 5, 20))
    cx, cy = W // 2, H // 2
    for arm in range(5):
        base_ang = arm * 2 * math.pi / 5
        prev = None
        for i in range(400):
            r = i * 1.4
            a = base_ang + i * 0.08
            x = int(cx + r * math.cos(a))
            y = int(cy + r * math.sin(a))
            if prev and 0 <= x < W and 0 <= y < H:
                hue = (arm * 50 + i) % 360
                c = _hsv(hue, 1.0, 1.0)
                d.line([prev, (x, y)], fill=c, width=3)
            prev = (x, y)
    _label(d, title)
    return img


def _main_tiles(title='TILES') -> Image.Image:
    img, d = _canvas((18, 18, 30))
    colors = [(200, 80, 80), (80, 160, 200), (80, 200, 120),
              (200, 180, 60), (160, 80, 200), (200, 120, 60)]
    cell = 70
    for gy in range(0, H, cell):
        for gx in range(0, W, cell):
            ci = (gx // cell * 3 + gy // cell * 7) % len(colors)
            r, g, b = colors[ci]
            jitter = random.randint(-20, 20)
            d.rectangle([gx + 3, gy + 3, gx + cell - 3, gy + cell - 3],
                        fill=(r + jitter, g + jitter, b + jitter))
    _label(d, title)
    return img


def _main_gradient(title='GRADIENT') -> Image.Image:
    img, d = _canvas()
    for y in range(H):
        for x in range(W):
            r = int(255 * x / W)
            g = int(255 * y / H)
            b = int(255 * (1 - x / W) * (1 - y / H))
            d.point((x, y), fill=(r, g, b))
    _label(d, title)
    return img


def _main_stars_bg(title='STARS') -> Image.Image:
    img, d = _canvas((2, 2, 15))
    for _ in range(300):
        x = random.randint(0, W - 1)
        y = random.randint(0, H - 1)
        br = random.randint(150, 255)
        r = random.randint(1, 3)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(br, br, br))
    _label(d, title)
    return img


# ---------------------------------------------------------------------------
# Hidden (reward) images
# ---------------------------------------------------------------------------

def _hidden_sun() -> Image.Image:
    img, d = _canvas((30, 60, 120))
    cx, cy = W // 2, H // 2
    for angle in range(0, 360, 18):
        rad = math.radians(angle)
        d.line([(cx + int(110 * math.cos(rad)), cy + int(110 * math.sin(rad))),
                (cx + int(220 * math.cos(rad)), cy + int(220 * math.sin(rad)))],
               fill=(255, 220, 50), width=14)
    d.ellipse([cx - 100, cy - 100, cx + 100, cy + 100], fill=(255, 240, 80))
    _label(d, '* YOU WIN! *')
    return img


def _hidden_heart() -> Image.Image:
    img, d = _canvas((40, 10, 60))
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)],
               fill=(int(80 + t * 100), int(10 + t * 40), int(80 + t * 80)))
    cx, cy = W // 2, H // 2 + 30
    r = min(W, H) // 5
    d.ellipse([cx - r - r // 2, cy - r, cx - r // 2, cy + r // 2], fill=(255, 60, 100))
    d.ellipse([cx + r // 2 - r, cy - r, cx + r // 2 + r, cy + r // 2], fill=(255, 60, 100))
    d.polygon([(cx - r - r // 2, cy), (cx + r // 2 + r, cy), (cx, cy + int(r * 1.6))],
              fill=(255, 60, 100))
    _label(d, '* LOVE! *')
    return img


def _hidden_star() -> Image.Image:
    img, d = _canvas((10, 20, 60))
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)],
               fill=(int(10 + t * 60), int(20 + t * 40), int(80 + t * 120)))
    cx, cy = W // 2, H // 2
    r_out, r_in = min(W, H) // 3, min(W, H) // 6
    pts = []
    for i in range(10):
        a = math.pi * i / 5 - math.pi / 2
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + int(r * math.cos(a)), cy + int(r * math.sin(a))))
    d.polygon(pts, fill=(255, 230, 0))
    _label(d, '* STAR! *')
    return img


def _hidden_rainbow() -> Image.Image:
    img, d = _canvas((20, 20, 40))
    cx, cy = W // 2, int(H * 0.65)
    colors = [(255, 0, 0), (255, 127, 0), (255, 255, 0),
              (0, 200, 0), (0, 0, 255), (148, 0, 211)]
    for i, c in enumerate(reversed(colors)):
        r = int(min(W, H) * 0.40) - i * 30
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c, outline=c)
    d.rectangle([0, cy, W, H], fill=(20, 20, 40))
    d.ellipse([cx - 85, cy - 85, cx + 85, cy + 85], fill=(20, 20, 40))
    _label(d, '* RAINBOW! *')
    return img


# ---------------------------------------------------------------------------
# HSV helper
# ---------------------------------------------------------------------------

def _hsv(h: float, s: float, v: float) -> tuple:
    h = h % 360
    i = int(h / 60)
    f = h / 60 - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    segments = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
    r, g, b = segments[i % 6]
    return (int(r * 255), int(g * 255), int(b * 255))


# ---------------------------------------------------------------------------
# Pack definitions
# ---------------------------------------------------------------------------

# Each entry: (level_prefix, filename_stem, main_fn, hidden_fn)
PACK_A = [
    (1, 'circles',   _main_circles,  _hidden_sun),
    (2, 'mosaic',    _main_mosaic,   _hidden_heart),
    (3, 'waves',     _main_waves,    _hidden_star),
    (3, 'diamonds',  _main_diamonds, _hidden_rainbow),   # last → warning dialog
]

PACK_B = [
    (1, 'spirals',   _main_spirals,  _hidden_sun),
    (2, 'tiles',     _main_tiles,    _hidden_heart),
    (3, 'gradient',  _main_gradient, _hidden_star),
    (3, 'stars',     _main_stars_bg, _hidden_rainbow),   # last → number_sum dialog
]

PACKS = {
    'pack_a': {'images': PACK_A, 'confirm_last': 'warning'},
    'pack_b': {'images': PACK_B, 'confirm_last': 'number_sum'},
}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    for pack_name, cfg in PACKS.items():
        main_dir   = f'assets/packs/{pack_name}/main'
        hidden_dir = f'assets/packs/{pack_name}/hidden'
        os.makedirs(main_dir,   exist_ok=True)
        os.makedirs(hidden_dir, exist_ok=True)

        # Write config.json
        config_path = f'assets/packs/{pack_name}/config.json'
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump({'confirm_last': cfg['confirm_last']}, f, indent=2)
        print(f'  {config_path}')

        for level, stem, main_fn, hidden_fn in cfg['images']:
            fname = f'{level}_{stem}.png'

            mp = os.path.join(main_dir, fname)
            main_fn(title=stem.upper()).save(mp)
            print(f'  {mp}')

            hp = os.path.join(hidden_dir, fname)
            hidden_fn().save(hp)
            print(f'  {hp}')

    print('\nAll assets ready.  Run:  python main.py')
