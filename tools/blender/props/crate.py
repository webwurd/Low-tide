"""Slatted wooden crate holding split firewood (replaces the factory 'crate', the woodbox by the stove).

    python tools/blender/props/crate.py -- <outdir> [font.ttf]

Origin: floor, centre of the 0.6 x 0.42 m footprint. About 0.4 m tall to the top slat, logs stand a little
above it. Grey salt-weathered boards with gaps, nailed corner posts, rope-hole handles, a stencilled
shipper's mark that has mostly worn off, split birch and spruce logs inside.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, ImageFont, np, fbm, lathe, tube, box, cyl, uv_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SANS = os.path.join(ASSETS, "WorkSans.ttf")
K.begin(OUT, FONT)
rng = K.rng
import random
r = random.Random(21)
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("boards", "bark", "cut")}
K.tex_wood(TEX["boards"], (0.30, 0.28, 0.25), (0.46, 0.43, 0.38), 8, scuff=0.15, worn=(0.6, 0.57, 0.5))
# Stencil on the boards texture (it is tiled per board, so keep it faint).
img = Image.open(TEX["boards"]).convert("RGB"); d = ImageDraw.Draw(img)
f = ImageFont.truetype(SANS, 64)
try: f.set_variation_by_axes([800])
except Exception: pass
d.text((256, 256), "CASCO BAY", font=f, fill=(96, 70, 60), anchor="mm")
img = Image.blend(Image.open(TEX["boards"]).convert("RGB"), img, 0.5); img.save(TEX["boards"])
K.tex_noise(TEX["bark"], (0.36, 0.33, 0.28), (0.58, 0.55, 0.48), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.01, speck_col=(0.15, 0.13, 0.12))   # birch bark, black lenticels
K.tex_wood(TEX["cut"], (0.55, 0.42, 0.28), (0.72, 0.58, 0.40), 5)
M_BOARD = mat_image("Boards", TEX["boards"], 0.85)
M_BARK = mat_image("BirchBark", TEX["bark"], 0.9)
M_CUT = mat_image("SplitWood", TEX["cut"], 0.85)
M_IRON = mat_plain("Nails", (0.07, 0.06, 0.06), 0.6, 0.5)
M_ROPE = mat_plain("Rope", (0.30, 0.23, 0.14), 0.97, 0.0)

W, D, H = 0.6, 0.42, 0.40
bm = bmesh.new()
for sx in (-1, 1):
    for sz in (-1, 1):
        box(bm, sx * (W / 2 - 0.02), H / 2, sz * (D / 2 - 0.02), 0.04, H, 0.04)       # corner posts
box(bm, 0, 0.025, 0, W - 0.04, 0.03, D - 0.04)                                          # floor board
for k in range(4):
    y = 0.06 + k * 0.1
    gap = r.uniform(-0.004, 0.004)
    box(bm, 0, y + gap, D / 2 - 0.006, W - 0.02, 0.085, 0.012)                          # front slats
    box(bm, 0, y - gap, -D / 2 + 0.006, W - 0.02, 0.085, 0.012)
    box(bm, W / 2 - 0.006, y + gap, 0, 0.012, 0.085, D - 0.05)                          # end slats
    box(bm, -W / 2 + 0.006, y - gap, 0, 0.012, 0.085, D - 0.05)
uv_box(bm, 1.6); finish("Crate", bm, M_BOARD)
# Rope handle loops through the end boards.
bm = bmesh.new()
for sx in (-1, 1):
    tube(bm, [(sx * (W / 2 + 0.01), 0.31, -0.06), (sx * (W / 2 + 0.05), 0.285, -0.04), (sx * (W / 2 + 0.06), 0.255, 0), (sx * (W / 2 + 0.05), 0.285, 0.04), (sx * (W / 2 + 0.01), 0.31, 0.06)], 0.009, 5)
finish("RopeHandles", bm, M_ROPE, smooth=True)
# Firewood: split logs standing on end, jostled, a few above the top slat, a couple laid across the top.
bm = bmesh.new()
logs = []
for ix in range(8):
    for iz in range(5):
        x = -W / 2 + 0.06 + ix * 0.07 + r.uniform(-0.012, 0.012)
        z = -D / 2 + 0.06 + iz * 0.075 + r.uniform(-0.012, 0.012)
        h = r.uniform(0.34, 0.44)
        rad = r.uniform(0.026, 0.036)
        logs.append((x, z, h, rad))
for (x, z, h, rad) in logs:
    s = len(bm.verts)
    cyl(bm, 0, 0, 0.05, 0.05 + h, rad, 7)
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a + x, c, b + z)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co
        l[uv].uv = ((math.atan2(p.z, p.x) / math.pi) * 0.5 + 0.5, p.y * 2.0) if abs(f.normal.y) < 0.5 else (p.x * 9 % 1.0, p.z * 9 % 1.0)
finish("Logs", bm, M_BARK)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("crate")
