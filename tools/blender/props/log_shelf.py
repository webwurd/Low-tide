"""Keeper's wall shelf: a painted plank shelf on iron brackets holding bound station logs, a leaning ledger, a tin of lamp
wicks, a brass inkwell with a pen, and a folded chart. The upright books carry spine labels.

    python tools/blender/props/log_shelf.py -- <outdir> [font.ttf]

Origin: centre of the shelf on the wall plane at the shelf's top surface level (z = 0), +Z into the room, 0.9 m wide,
0.22 m deep.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, box, cyl, lathe, tube, uv_box, finish, mat_image, mat_plain, add_book
OUT, FONT = K.args()
if FONT is None:
    FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "CormorantGaramond.ttf")
K.begin(OUT, FONT); rng = K.rng
TW, TA, TT = (os.path.join(OUT, f"tex_{k}.png") for k in ("shelf", "books", "tin"))
K.tex_wood(TW, (0.27, 0.33, 0.28), (0.38, 0.44, 0.37), 10, scuff=0.15, worn=(0.52, 0.46, 0.34))
K.save_book_atlas(TA, FONT)
n = fbm(256, (3, 6, 12, 24), [1, .7, .5, .3])
c = np.array([0.50, 0.40, 0.20]) + np.array([0.20, 0.18, 0.12]) * n[..., None]
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TT)
M_S = mat_image("ShelfPaint", TW, 0.75); M_BK = mat_image("Books", TA, 0.85); M_T = mat_image("TinPlate", TT, 0.5, 0.4)
M_I = mat_plain("Bracket", (0.06, 0.06, 0.06), 0.55, 0.4); M_BR = mat_plain("Inkwell", (0.62, 0.45, 0.2), 0.4, 0.6)
M_P = mat_plain("Paper", (0.80, 0.74, 0.58), 0.9, 0.0)
bm = bmesh.new()
box(bm, 0, -0.015, 0.11, 0.90, 0.03, 0.22); box(bm, 0, 0.04, 0.012, 0.90, 0.10, 0.024)           # plank + back rail
box(bm, 0, -0.045, 0.21, 0.90, 0.03, 0.02)                                                          # front lip below
uv_box(bm, 2.0); finish("Shelf", bm, M_S, bevel=0.004)
bm = bmesh.new()
for x in (-0.36, 0.36):
    tube(bm, [(x, -0.03, 0.02), (x, -0.13, 0.02), (x, -0.03, 0.20)], 0.009, 5)
    box(bm, x, -0.075, 0.021, 0.012, 0.10, 0.012)
finish("Brackets", bm, M_I, smooth=True)
# books: upright row on the left, one leaning, one lying flat on top
bm = bmesh.new()
x = -0.40
for i, (w, h, d) in enumerate(((0.04, 0.22, 0.16), (0.05, 0.25, 0.17), (0.035, 0.21, 0.15), (0.06, 0.27, 0.17), (0.04, 0.23, 0.16), (0.05, 0.26, 0.17))):
    add_book(bm, x + w / 2, 0.0, 0.11, w, h, d, i % 8, lean=0.0, yaw=0.0)
    x += w + 0.003
add_book(bm, x + 0.09, 0.0, 0.11, 0.045, 0.24, 0.16, 3, lean=-0.30, yaw=0.0)
add_book(bm, -0.18, 0.0, 0.11, 0.22, 0.03, 0.16, 5, lean=0.0, yaw=0.1)
finish("Books", bm, M_BK, bevel=0.002)
# tin of wicks and brass inkwell with a pen
bm = bmesh.new()
cyl(bm, 0, 0, 0, 0.07, 0.04, 14)
for v in bm.verts:
    a, b, c = v.co; v.co = (a + 0.16, c, b + 0.12)
finish("WickTin", bm, M_T, smooth=True)
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.028, 0.0), (0.03, 0.01), (0.026, 0.038), (0.018, 0.04), (0.018, 0.034), (0, 0.034)], 14)
for v in bm.verts:
    a, b, c = v.co; v.co = (a + 0.31, c, b + 0.11)
tube(bm, [(0.31, 0.03, 0.11), (0.33, 0.12, 0.09), (0.36, 0.20, 0.07)], 0.003, 4)
finish("Inkwell", bm, M_BR, smooth=True)
bm = bmesh.new()
box(bm, 0.37, 0.012, 0.13, 0.15, 0.024, 0.11); box(bm, 0.37, 0.028, 0.13, 0.14, 0.01, 0.10)      # folded chart
finish("Chart", bm, M_P, bevel=0.002)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("log_shelf")
