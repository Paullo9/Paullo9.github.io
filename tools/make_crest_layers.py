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
- The lion is whatever inside the shield is not field blue, minus the star. In
  the artwork the lion's paw covers the star's lower point, so the star cannot
  be cut out whole. It is drawn instead: a regular hexagram in the artwork's
  gold and ink, centred where the drawn one is. The page stacks it *behind*
  the lion, so the paw stays whole and holds a star that is complete and can
  turn. Lion pixels inside the drawn star are dropped down to the top of the
  paw (PAW_TOP); below that they are paw and are kept.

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
FRAME = (14, 10, 1010, 1518)  # source px; fixed so the positions below stay put
OUTLINE = 11          # px at the source's 1024 width: the artwork's black outline


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def cut_out(src):
    """Cut the artwork out of the glow it was painted on.

    The glow is olive and brown, dark enough near the edges to pass for ink
    and light enough elsewhere to pass for paint, so neither colour alone
    finds the edge. Every part of the artwork has a black outline of about
    the same width, though: take the painted areas, then the black within
    that width of them, and nothing else.
    """
    rgb = np.asarray(src).astype(np.float32) / 255.0
    hi, lo = rgb.max(axis=2), rgb.min(axis=2)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    leaf = (g > r + 0.15) & (g > b + 0.15) & (g > 0.35)
    glow = (hi < 0.66) & (hi - lo > 0.15) & (r >= g - 0.03)    # olive and brown
    paint = ndimage.binary_opening(((hi > 0.55) & ~glow) | leaf, structure=disk(2))
    paint = ndimage.binary_closing(paint, structure=disk(2))
    paint = ndimage.binary_fill_holes(paint) | paint
    ink = (hi < 0.22) & (hi - lo < 0.12)
    near = ndimage.distance_transform_edt(~paint) <= OUTLINE
    mask = paint | (ink & near)
    mask = ndimage.binary_opening(mask, structure=disk(1))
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
    alpha = ndimage.gaussian_filter(mask.astype(np.float32), 0.7)
    alpha = np.clip((alpha - 0.3) / 0.4, 0, 1)
    crest = Image.fromarray(
        np.dstack([np.asarray(src), (alpha * 255).astype(np.uint8)]), mode='RGBA')
    return crest.crop(FRAME)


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
fl[:343] = True
fl[343:367] = green[343:367]
fl &= alpha > 0
flowers = np.zeros_like(a)
flowers[fl] = a[fl]
base[fl] = 0

# ---- lion and star ----
blue = (rgb[..., 2] > 150) & (rgb[..., 0] < 60) & (rgb[..., 1] > 90)
box = np.zeros((H, W), bool)
box[645:1067, 176:548] = True
charges = largest(box & ~blue & (alpha > 0))
charges[:673, 280:485] = False          # the helm's collar dips into the box here
charges = ndimage.binary_dilation(charges, iterations=2) & box
charges[:678, 290:430] = False         # ...and its tip sits right on the lion's head
charges[678, 340:380] = False

# The star as drawn in the artwork, read off it by eye (see the docstring).
STAR_X, STAR_Y, STAR_R = 228, 701, 49    # centre and outer radius, ink included
INK_W = 5.5                              # width of the black outline
PAW_TOP = 730                            # the paw starts here, under the star
GOLD, INK = (254, 187, 0), (1, 2, 1)


def hexagram(cx, cy, r):
    up = [(cx + r * np.cos(np.radians(a)), cy + r * np.sin(np.radians(a))) for a in (-90, 30, 150)]
    down = [(cx + r * np.cos(np.radians(a)), cy + r * np.sin(np.radians(a))) for a in (90, 210, 330)]
    return up, down


def draw_star():
    """A hexagram with a mitred outline, supersampled 4x for clean edges."""
    from PIL import ImageDraw
    S = 4
    big = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    for r, colour in ((STAR_R, INK), (STAR_R - INK_W * 2, GOLD)):
        # Shrinking a hexagram's outer radius by 2w moves every edge in by w.
        for tri in hexagram(STAR_X * S, STAR_Y * S, r * S):
            d.polygon([(x, y) for x, y in tri], fill=colour + (255,))
    return np.asarray(big.resize((W, H), Image.LANCZOS))


yy, xx = np.mgrid[:H, :W]
star = draw_star()
inside = ((xx - STAR_X) ** 2 + (yy - STAR_Y) ** 2 <= (STAR_R + 3) ** 2) & (yy < PAW_TOP)
lion_m = largest(charges & ~inside)

field = np.median(a[blue & box][:, :3], axis=0).astype(np.uint8)
base[charges, :3] = field
base[charges, 3] = 255

# The charges mask runs into the shield's own top edge beside the helm, which
# left a notch in the outline above the star. Put back whatever is drawn there
# that is neither the lion nor the old star.
edge = charges & ~blue & ~lion_m & ~inside & (yy < 685)
el, en = ndimage.label(edge)                 # the old star's tips poke out of
sizes = ndimage.sum(edge, el, range(1, en + 1))   # `inside` as specks: skip them
edge = np.isin(el, [i + 1 for i, n in enumerate(sizes) if n >= 40])
base[edge] = a[edge]

print(f'artwork {W} x {H}, field colour {tuple(int(v) for v in field)}')
save(base, 'crest-base.png')
save(flowers, 'crest-flowers.png')
save(star, 'crest-star.png')
lion = np.zeros_like(a)
lion[lion_m] = a[lion_m]

# Around the star the lion now sits on gold as well as on field blue, so the
# blue fringe it was cut with would show; drop it there. And the paw's top is a
# cut, not a drawn edge: give it the artwork's ink outline, two pixels deep.
near = (xx - STAR_X) ** 2 + (yy - STAR_Y) ** 2 <= (STAR_R + 12) ** 2
lion[near & blue & lion_m] = 0
paw = lion[..., 3] > 0
top = paw & ~np.roll(paw, 1, axis=0) & near & (yy >= PAW_TOP - 1)
top |= np.roll(top, 1, axis=0) & paw
lion[top, :3] = INK
save(lion, 'crest-lion.png')
