"""Split the family arms into layers for the landing page.

The landing page animates three parts of the arms on their own: the flowers of
the crest sway, the star turns, the lion rears. This cuts them out of the same
source that tools/make_crest.py uses and writes four 720 px wide PNGs that
stack exactly:

    assets/crest-base.png      everything else, with the field painted in
                               where the lion and the star were
    assets/crest-lion.png
    assets/crest-star.png
    assets/crest-flowers.png

How the parts are found:

- The flowers are everything above the crown, plus the green of the stems
  where they dip behind it.
- The lion and the star are whatever inside the shield is not field blue. They
  touch (the lion holds the star), so they come out as one component; the star
  is the part of it inside a circle around the star's centre.

The pixel positions below are for the 720 px artwork and belong to this
drawing. If the source artwork changes, look at the output before trusting it.

Dev-only. Needs numpy, scipy and Pillow, and assets/crest-source.png (which is
gitignored — see tools/make_crest.py).
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'crest-source.png')
OUT = os.path.join(ROOT, 'assets')
WIDTH = 720


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def cut_out(src):
    """The same background removal as tools/make_crest.py."""
    rgb = np.asarray(src).astype(np.float32) / 255.0
    mask = ndimage.binary_closing(rgb.max(axis=2) > 0.55, structure=disk(14))
    labels, n = ndimage.label(mask)
    if n > 1:
        sizes = ndimage.sum(mask, labels, range(1, n + 1))
        mask = labels == (int(np.argmax(sizes)) + 1)
    holes = ndimage.binary_fill_holes(mask) & ~mask
    hl, hn = ndimage.label(holes)
    if hn:
        limit = 0.004 * mask.size
        for i, area in enumerate(ndimage.sum(holes, hl, range(1, hn + 1)), start=1):
            if area < limit:
                mask |= hl == i
    alpha = ndimage.gaussian_filter(mask.astype(np.float32), 0.8)
    alpha = np.clip((alpha - 0.35) / 0.4, 0, 1)
    crest = Image.fromarray(
        np.dstack([np.asarray(src), (alpha * 255).astype(np.uint8)]), mode='RGBA')
    return crest.crop(crest.getbbox())


def largest(mask):
    labels, n = ndimage.label(mask)
    if n < 2:
        return mask
    sizes = ndimage.sum(mask, labels, range(1, n + 1))
    return labels == (int(np.argmax(sizes)) + 1)


def save(arr, name):
    path = os.path.join(OUT, name)
    Image.fromarray(arr, 'RGBA').quantize(colors=64, method=Image.FASTOCTREE).save(
        path, optimize=True)
    print(f'  {name}: {os.path.getsize(path) / 1e3:.0f} kB')


crest = cut_out(Image.open(SRC).convert('RGB'))
crest = crest.resize((WIDTH, round(crest.height * WIDTH / crest.width)), Image.LANCZOS)
a = np.asarray(crest).copy()
H, W = a.shape[:2]
rgb = a[..., :3].astype(int)
alpha = a[..., 3]
base = a.copy()

# ---- flowers ----
green = (rgb[..., 1] > rgb[..., 0] + 25) & (rgb[..., 1] > rgb[..., 2] + 25)
fl = np.zeros((H, W), bool)
fl[:338] = True
fl[338:362] = green[338:362]
fl &= alpha > 0
flowers = np.zeros_like(a)
flowers[fl] = a[fl]
base[fl] = 0

# ---- lion and star ----
blue = (rgb[..., 2] > 150) & (rgb[..., 0] < 60) & (rgb[..., 1] > 90)
box = np.zeros((H, W), bool)
box[640:1062, 176:548] = True
charges = largest(box & ~blue & (alpha > 0))
charges[:668, 280:485] = False          # the helm's collar dips into the box here
charges = ndimage.binary_dilation(charges, iterations=2) & box

yy, xx = np.mgrid[:H, :W]
star_m = charges & ((xx - 229) ** 2 + (yy - 690) ** 2 <= 47 ** 2)
lion_m = largest(charges & ~star_m)

field = np.median(a[blue & box][:, :3], axis=0).astype(np.uint8)
base[charges, :3] = field
base[charges, 3] = 255

print(f'artwork {W} x {H}, field colour {tuple(int(v) for v in field)}')
save(base, 'crest-base.png')
save(flowers, 'crest-flowers.png')
for mask, name in ((star_m, 'crest-star.png'), (lion_m, 'crest-lion.png')):
    layer = np.zeros_like(a)
    layer[mask] = a[mask]
    save(layer, name)
