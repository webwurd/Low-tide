"""Worn flat-woven rug with a fringe (replaces the factory 'rug').

    python tools/blender/props/rug.py -- <outdir> [font.ttf]

Origin: floor, centre of the 2.0 x 1.3 m rug (long side along X), top surface about 15 mm high, like the
factory rug. Faded brick, navy and ochre in a border-and-medallion kilim pattern, worn through
at the middle, fringe at both short ends, edges curling slightly.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm, box, soft_box, uv_topdown, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
RW, RD = 2.0, 1.3
TEX = os.path.join(OUT, "tex_kilim.png")

def save(path, w=1024, h=666):
    brick = (92, 50, 44); navy = (34, 42, 60); ochre = (128, 104, 64); cream = (156, 146, 124); moss = (62, 72, 54)
    img = Image.new("RGB", (w, h), brick)
    d = ImageDraw.Draw(img)
    def frame(inset, col, width):
        d.rectangle([inset, inset, w - inset, h - inset], outline=col, width=width)
    frame(22, navy, 40); frame(70, cream, 10); frame(88, ochre, 14); frame(118, navy, 6)
    # Medallion: nested diamonds down the middle.
    cx, cy = w / 2, h / 2
    for k, col in enumerate((navy, ochre, brick, cream, moss)):
        r = 250 - k * 48
        d.polygon([(cx, cy - r * 0.75), (cx + r * 1.35, cy), (cx, cy + r * 0.75), (cx - r * 1.35, cy)], fill=col)
    # Small repeated lozenges along the border.
    for x in range(150, w - 130, 70):
        for y in (46, h - 46):
            d.polygon([(x, y - 16), (x + 22, y), (x, y + 16), (x - 22, y)], fill=ochre if (x // 70) % 2 else cream)
    for y in range(150, h - 130, 70):
        for x in (46, w - 46):
            d.polygon([(x - 16, y), (x, y + 22), (x + 16, y), (x, y - 22)], fill=ochre if (y // 70) % 2 else cream)
    a = np.asarray(img, np.float32) / 255.0
    n = fbm(1024, (3, 6, 12, 24, 64), [1, .6, .4, .3, .2])[:h, :w]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = (np.sin(xx * 1.1) * np.sin(yy * 0.9)) * 0.03
    a = a * (0.80 + 0.28 * n)[..., None] + weave[..., None]
    wear = fbm(1024, (2, 4, 8, 16), [1, .7, .5, .3])[:h, :w]
    centre = np.exp(-(((xx - w / 2) / (w * 0.35)) ** 2 + ((yy - h / 2) / (h * 0.3)) ** 2))
    worn = (wear * 0.7 + centre * 0.5) > 0.78
    a[worn] = a[worn] * 0.6 + np.array([0.46, 0.40, 0.32]) * 0.4             # threadbare warp showing
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(path)
save(TEX)
M_RUG = mat_image("Kilim", TEX, 0.98)
M_FRINGE = mat_plain("Fringe", (0.62, 0.57, 0.46), 0.98, 0.0)

bm = bmesh.new(); soft_box(bm, 0, 0.008, 0, RW, 0.016, RD, 10, 0.006, 0.0025, 4)
uv_topdown(bm, 0, 0, RW, RD); finish("Rug", bm, M_RUG, smooth=True)
bm = bmesh.new()
import random
r = random.Random(3)
for end in (-1, 1):
    for k in range(26):
        z = -RD / 2 + 0.03 + k * (RD - 0.06) / 25
        L = 0.07 + r.uniform(-0.015, 0.02)
        a = r.uniform(-0.12, 0.12)
        box(bm, end * (RW / 2 + L / 2 - 0.003) + a * 0.02, 0.004, z + a * 0.02, L, 0.006, 0.006)
finish("Fringe", bm, M_FRINGE)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("rug")
