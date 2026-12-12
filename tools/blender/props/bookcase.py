"""Tall bookcase (replaces the factory 'bookcase'): painted pine case with a cornice and a plinth.

    python tools/blender/props/bookcase.py -- <outdir> [font.ttf]

Origin: floor, centre of the 1.0 x 0.38 m footprint, faces +Z, 1.9 m tall, like the factory bookcase.
The middle compartment is left clear on purpose: the university logbooks (their own prop, hidden once
taken) stand there, x -0.34 .. 0.24, y 0.96 .. 1.32.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, np, fbm, lathe, tube, box, cyl, uv_box, finish, mat_image, mat_plain,
                      save_book_atlas, add_book)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf")
K.begin(OUT, SERIF)
rng = K.rng
import random
rnd = random.Random(74)
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("paint", "books")}
# Chalky grey-green paint worn through to pine at the edges.
n = K.fbm(512, (3, 6, 12, 32, 64), [1, .7, .5, .4, .3]); xs = np.linspace(0, 1, 512)[None, :].repeat(512, 0)
grain = np.sin((xs * 22 + K.fbm(512, (2, 3, 5)) * 8) * math.pi) * 0.5 + 0.5
paint = np.array([0.30, 0.36, 0.31])[None, None] * (0.85 + 0.2 * n)[..., None]
wood = np.array([0.45, 0.38, 0.28])[None, None] * (0.7 + 0.3 * grain)[..., None]
mask = (K.fbm(512, (8, 16, 32, 64), [1, .8, .5, .3]) > 0.8)[..., None]
from PIL import Image
Image.fromarray((np.clip(np.where(mask, wood, paint), 0, 1) * 255).astype(np.uint8)).save(TEX["paint"])
save_book_atlas(TEX["books"], SERIF)
M_PAINT = mat_image("CasePaint", TEX["paint"], 0.7)
M_BOOKS = mat_image("Books", TEX["books"], 0.85)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)

bm = bmesh.new()
for sx in (-0.48, 0.48):
    box(bm, sx, 0.95, 0.0, 0.04, 1.9, 0.38)                    # sides
box(bm, 0, 0.95, -0.17, 1.0, 1.9, 0.04)                        # back
for sy in (0.10, 0.50, 0.96, 1.42):
    box(bm, 0, sy, 0.0, 0.92, 0.03, 0.36)                      # shelves (the lowest sits on the plinth)
box(bm, 0, 1.885, 0.0, 1.0, 0.03, 0.38)                        # top
box(bm, 0, 1.93, 0.02, 1.06, 0.05, 0.42)                       # cornice
box(bm, 0, 0.05, 0.02, 1.02, 0.10, 0.40)                       # plinth
box(bm, 0, 1.40, 0.19, 0.92, 0.05, 0.015)                      # rail across the top compartment
uv_box(bm, 1.0); finish("Case", bm, M_PAINT, bevel=0.004)

bm = bmesh.new()
def fill(y0, x_from, x_to, hmin, hmax):
    x = x_from
    while x < x_to:
        w = rnd.uniform(0.03, 0.06)
        if x + w > x_to: break
        h = rnd.uniform(hmin, hmax)
        lean = 0.0 if rnd.random() > 0.1 else rnd.uniform(-0.2, 0.2)
        add_book(bm, x + w / 2, y0, 0.0, w, h, rnd.uniform(0.2, 0.28), rnd.randrange(16), lean)
        x += w + 0.004
fill(0.115, -0.44, 0.44, 0.22, 0.36)            # lowest compartment
fill(0.515, -0.44, 0.44, 0.22, 0.36)
fill(0.975, -0.44, -0.36, 0.24, 0.34)           # either side of the logbooks
fill(0.975, 0.26, 0.44, 0.24, 0.34)
fill(1.435, -0.44, -0.05, 0.24, 0.34)           # top compartment half full
finish("Books", bm, M_BOOKS)
# Box of cassettes/tins and a brass lamp-trimmer, the odds and ends of a keeper's shelf.
bm = bmesh.new(); box(bm, 0.28, 1.435 + 0.06, 0.02, 0.2, 0.12, 0.16); box(bm, 0.28, 1.435 + 0.125, 0.02, 0.21, 0.012, 0.17)
uv_box(bm, 2.0); finish("Tin", bm, M_PAINT, bevel=0.003)
bm = bmesh.new()
lathe(bm, [(0, 0), (0.03, 0), (0.028, 0.02), (0.012, 0.03), (0.012, 0.08), (0.02, 0.09), (0.0, 0.1)], 10)
for v in bm.verts:
    a, b, c = v.co; v.co = (a + 0.1, c + 1.435, b)
finish("Ornament", bm, M_BRASS, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("bookcase")
