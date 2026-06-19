"""
Generate placeholder images for the pack-based puzzle game.

Creates assets/packs/ with 4 packs: city, europe, asia, brasil.
Each pack has 4 images named 1.png … 4.png plus hidden/ versions.

Replace these files with your own photos when ready.

Run:
    python create_assets.py
"""
import os
import json
import math
import random
from PIL import Image, ImageDraw

random.seed(0)

# 832×1216 matches SDXL portrait resolution
W, H = 832, 1216


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def _canvas(bg=(20, 22, 30)):
    img = Image.new('RGB', (W, H), bg)
    return img, ImageDraw.Draw(img)


def _label(draw, text: str, y: int = 40, size: int = 7):
    tw = len(text) * (size + 1)
    draw.text((W // 2 - tw // 2, y), text, fill=(255, 255, 255))


def _hsv(h, s, v):
    h = h % 360
    i = int(h / 60)
    f = h / 60 - i
    p, q, t = v*(1-s), v*(1-s*f), v*(1-s*(1-f))
    seg = [(v,t,p),(q,v,p),(p,v,t),(p,q,v),(t,p,v),(v,p,q)]
    r, g, b = seg[i % 6]
    return (int(r*255), int(g*255), int(b*255))


# ---------------------------------------------------------------------------
# Main (puzzle) images — one per style
# ---------------------------------------------------------------------------

def _circles(bg, palette, title=''):
    img, d = _canvas(bg)
    for i in range(40):
        x = random.randint(0, W)
        y = random.randint(0, H)
        r = random.randint(30, 150)
        c = palette[i % len(palette)]
        ov = Image.new('RGBA', img.size, (0,0,0,0))
        ImageDraw.Draw(ov).ellipse([x-r,y-r,x+r,y+r], fill=(*c, random.randint(130,210)))
        img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    _label(ImageDraw.Draw(img), title)
    return img


def _mosaic(bg, colors, cell=88, title=''):
    img, d = _canvas(bg)
    for gy in range(0, H, cell):
        for gx in range(0, W, cell):
            ci = (gx//cell + gy//cell) % len(colors)
            r,g,b = colors[ci]
            j = random.randint(-18,18)
            d.rectangle([gx+2,gy+2,gx+cell-2,gy+cell-2], fill=(r+j,g+j,b+j))
    _label(d, title)
    return img


def _waves(bg1, bg2, wave_col, title=''):
    img, d = _canvas(bg1)
    for row in range(H):
        t = row / H
        r = int(bg1[0]*(1-t) + bg2[0]*t)
        g = int(bg1[1]*(1-t) + bg2[1]*t)
        b = int(bg1[2]*(1-t) + bg2[2]*t)
        d.line([(0,row),(W,row)], fill=(r,g,b))
    for k in range(0, H, 42):
        pts = [(x, k+int(22*math.sin((x+k*3)*math.pi/65))) for x in range(0,W+1,4)]
        if len(pts)>=2:
            d.line(pts, fill=wave_col, width=2)
    _label(d, title)
    return img


def _diamonds(bg, colors, step=88, title=''):
    img, d = _canvas(bg)
    for gy in range(-step, H+step, step):
        for gx in range(-step, W+step, step):
            s = step//2 - 4
            ci = (gx//step + gy//step) % len(colors)
            d.polygon([(gx,gy-s),(gx+s,gy),(gx,gy+s),(gx-s,gy)], fill=colors[ci])
    _label(d, title)
    return img


# ---------------------------------------------------------------------------
# Hidden (reward) images
# ---------------------------------------------------------------------------

def _hidden_sun(sky=(30,60,120)):
    img, d = _canvas(sky)
    cx, cy = W//2, H//2
    for angle in range(0, 360, 18):
        a = math.radians(angle)
        d.line([(cx+int(110*math.cos(a)), cy+int(110*math.sin(a))),
                (cx+int(230*math.cos(a)), cy+int(230*math.sin(a)))],
               fill=(255,220,50), width=14)
    d.ellipse([cx-100,cy-100,cx+100,cy+100], fill=(255,240,80))
    _label(d, 'ОТКРЫТО!')
    return img


def _hidden_star(sky=(10,15,50)):
    img, d = _canvas(sky)
    for y in range(H):
        t = y/H
        d.line([(0,y),(W,y)], fill=(int(10+t*60), int(15+t*40), int(50+t*120)))
    cx, cy = W//2, H//2
    ro, ri = min(W,H)//3, min(W,H)//6
    pts = []
    for i in range(10):
        a = math.pi*i/5 - math.pi/2
        r = ro if i%2==0 else ri
        pts.append((cx+int(r*math.cos(a)), cy+int(r*math.sin(a))))
    d.polygon(pts, fill=(255,230,0))
    _label(d, 'ОТКРЫТО!')
    return img


def _hidden_heart():
    img, d = _canvas((40,10,60))
    for y in range(H):
        t = y/H
        d.line([(0,y),(W,y)], fill=(int(80+t*100), int(10+t*40), int(80+t*80)))
    cx, cy = W//2, H//2+30
    r = min(W,H)//5
    d.ellipse([cx-r-r//2,cy-r,cx-r//2,cy+r//2], fill=(255,60,100))
    d.ellipse([cx+r//2-r,cy-r,cx+r//2+r,cy+r//2], fill=(255,60,100))
    d.polygon([(cx-r-r//2,cy),(cx+r//2+r,cy),(cx,cy+int(r*1.6))], fill=(255,60,100))
    _label(d, 'ОТКРЫТО!')
    return img


def _hidden_rainbow():
    img, d = _canvas((20,20,40))
    cx, cy = W//2, int(H*0.65)
    colors = [(255,0,0),(255,127,0),(255,255,0),(0,200,0),(0,0,255),(148,0,211)]
    for i, c in enumerate(reversed(colors)):
        r = int(min(W,H)*0.40) - i*30
        d.ellipse([cx-r,cy-r,cx+r,cy+r], fill=c, outline=c)
    d.rectangle([0,cy,W,H], fill=(20,20,40))
    d.ellipse([cx-80,cy-80,cx+80,cy+80], fill=(20,20,40))
    _label(d, 'ОТКРЫТО!')
    return img


# ---------------------------------------------------------------------------
# Pack definitions
# ---------------------------------------------------------------------------
# Each pack: list of (index 1-4, main_fn, hidden_fn)

PACKS = {
    'city': {
        'confirm_last'   : 'warning',
        'confirm_message': '[позже заполню]',
        'images': [
            (1, lambda: _circles((10,14,22), [(200,220,255),(100,180,255),(80,200,230),(255,200,80)],  'city 1'),
                lambda: _hidden_sun((25,50,100))),
            (2, lambda: _mosaic((20,20,30),  [(60,80,120),(80,100,150),(40,60,100),(100,120,160)],     title='city 2'),
                lambda: _hidden_star()),
            (3, lambda: _waves((10,14,30),(30,40,80),(180,200,255), 'city 3'),
                lambda: _hidden_heart()),
            (4, lambda: _diamonds((15,18,28),[(200,60,60),(60,140,200),(200,180,60),(80,200,120)],     title='city 4'),
                lambda: _hidden_rainbow()),
        ],
    },
    'europe': {
        'confirm_last'   : 'warning',
        'confirm_message': '[позже заполню]',
        'images': [
            (1, lambda: _circles((22,18,14), [(230,200,160),(200,160,100),(180,220,180),(230,180,100)], 'europe 1'),
                lambda: _hidden_sun((80,50,20))),
            (2, lambda: _mosaic((25,20,15),  [(180,140,100),(200,160,120),(160,120,80),(220,180,140)],  title='europe 2'),
                lambda: _hidden_star((20,10,5))),
            (3, lambda: _waves((20,15,10),(60,40,20),(240,220,180), 'europe 3'),
                lambda: _hidden_heart()),
            (4, lambda: _diamonds((18,14,10),[(200,100,60),(60,120,200),(220,200,80),(100,200,100)],   title='europe 4'),
                lambda: _hidden_rainbow()),
        ],
    },
    'asia': {
        'confirm_last'   : 'warning',
        'confirm_message': '[позже заполню]',
        'images': [
            (1, lambda: _circles((18,10,14), [(255,100,80),(255,180,60),(80,200,200),(200,80,200)],    'asia 1'),
                lambda: _hidden_sun((60,20,40))),
            (2, lambda: _mosaic((22,12,18),  [(180,60,80),(200,80,60),(80,160,180),(160,80,180)],      title='asia 2'),
                lambda: _hidden_star((20,5,15))),
            (3, lambda: _waves((20,10,16),(60,20,40),(255,180,200), 'asia 3'),
                lambda: _hidden_heart()),
            (4, lambda: _diamonds((16,10,14),[(220,80,80),(80,200,220),(220,200,60),(160,80,220)],     title='asia 4'),
                lambda: _hidden_rainbow()),
        ],
    },
    'brasil': {
        'confirm_last'   : 'number_sum',
        'confirm_message': '[позже заполню]',
        'images': [
            (1, lambda: _circles((10,20,10), [(60,200,60),(255,220,0),(80,180,80),(200,255,80)],       'brasil 1'),
                lambda: _hidden_sun((0,60,0))),
            (2, lambda: _mosaic((12,22,12),  [(40,160,40),(80,200,60),(60,180,80),(100,220,80)],       title='brasil 2'),
                lambda: _hidden_star((5,20,5))),
            (3, lambda: _waves((10,20,10),(20,60,20),(180,255,100), 'brasil 3'),
                lambda: _hidden_heart()),
            (4, lambda: _diamonds((10,18,10),[(60,200,60),(255,220,0),(80,200,255),(255,100,60)],      title='brasil 4'),
                lambda: _hidden_rainbow()),
        ],
    },
}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    for pack_name, cfg in PACKS.items():
        pack_dir   = f'assets/packs/{pack_name}'
        hidden_dir = f'{pack_dir}/hidden'
        os.makedirs(pack_dir,   exist_ok=True)
        os.makedirs(hidden_dir, exist_ok=True)

        config = {
            'confirm_last'   : cfg['confirm_last'],
            'confirm_message': cfg['confirm_message'],
        }
        with open(f'{pack_dir}/config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        print(f'  {pack_dir}/config.json')

        for n, main_fn, hidden_fn in cfg['images']:
            mp = f'{pack_dir}/{n}.png'
            main_fn().save(mp)
            print(f'  {mp}')

            hp = f'{hidden_dir}/{n}.png'
            hidden_fn().save(hp)
            print(f'  {hp}')

    print('\nDone. Run:  python main.py')
    print('Replace PNG files in assets/packs/<name>/ with your own photos.')
