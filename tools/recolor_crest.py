"""Recolour the crest layers towards the painted original.

The digital artwork the site is built from is brighter and more saturated than
the painting it was drawn from: its blue leans cyan, its gold is a yellow and
its green is a bright grass green. This maps each tincture onto the colour of
the painting, keeping the artwork's shading.

Every pixel is classed as blue, gold or green by hue (outlines, the silver helm
and the white of the flowers belong to none and are left alone). A classed
pixel gets the painting's colour scaled by how light or dark it was relative
to that tincture's flat fill in the artwork, so highlights and shadows survive.

The targets are the University of Siegen's blue (#0039A6, Pantone 293 C) and
orange (#FF7900, Pantone 151 C), as Paul gave them; the green is the painting's.

Run after tools/make_crest.py and tools/make_crest_layers.py; it rewrites the
four crest-*.png layers, crest.png and the icons in place. Running it twice
does nothing more: recoloured pixels no longer match the artwork's hues.
Dev-only.
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets')

# artwork's flat fill  ->  the painting's colour
TINCTURES = {
    'blue':  ((0, 140, 199),  (0, 57, 166)),    # field, mantling, flowers
    'gold':  ((254, 187, 0),  (255, 121, 0)),    # lion, star, mantling, crown
    'green': ((58, 122, 20),  (92, 123, 63)),     # leaves and stems
}


def luma(c):
    c = np.asarray(c, dtype=np.float32)
    return c[..., 0] * 0.299 + c[..., 1] * 0.587 + c[..., 2] * 0.114


def classify(rgb):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    blue = (b > r + 40) & (b > g + 10)
    gold = (r > b + 60) & (g > b + 20)
    green = (g > r + 15) & (g > b + 15) & ~blue
    return {'blue': blue, 'gold': gold, 'green': green}


def recolour(path):
    im = np.asarray(Image.open(path).convert('RGBA')).copy()
    rgb = im[..., :3].astype(np.float32)
    lum = luma(rgb)
    for name, mask in classify(im[..., :3]).items():
        mask &= im[..., 3] > 0
        src, dst = TINCTURES[name]
        k = (lum[mask] / luma(src))[:, None]
        # Darker than the fill: scale down. Lighter: blend towards white.
        dst = np.asarray(dst, dtype=np.float32)
        out = np.where(k <= 1, dst * k, dst + (255 - dst) * np.clip(k - 1, 0, 1))
        im[mask, :3] = np.clip(out, 0, 255).astype(np.uint8)
    Image.fromarray(im, 'RGBA').quantize(colors=64, method=Image.FASTOCTREE).save(path, optimize=True)
    print(f'  {os.path.basename(path)}: {os.path.getsize(path) / 1e3:.0f} kB')


for name in ('crest-base.png', 'crest-lion.png', 'crest-star.png', 'crest-flowers.png',
             'crest.png', 'favicon-32.png', 'favicon-512.png', 'apple-touch-icon.png'):
    recolour(os.path.join(OUT, name))
