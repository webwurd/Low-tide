"""Ladder-back kitchen chair with a rush seat (replaces the factory 'chair').

    python tools/blender/props/chair.py -- <outdir> [font.ttf]

Origin: floor, centre of the seat (0.46 x 0.46 m), seat top at y 0.48, back at -Z (front faces +Z),
like the factory chair. Used twice at the table.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, uv_topdown, soft_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "rush")}
K.tex_wood(TEX["wood"], (0.18, 0.14, 0.11), (0.28, 0.22, 0.17), 10, scuff=0.14, worn=(0.46, 0.38, 0.30))

def save_rush(path, size=512):
    """Twisted rush cord seat: diagonal bands woven to a square pattern, honey-brown, worn pale."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # four triangular quadrants of cord running toward the centre
    cx = cy = size / 2
    dx, dy = xx - cx, yy - cy
    quad_h = (np.abs(dx) > np.abs(dy))
    coord = np.where(quad_h, dx, dy)
    ring = np.maximum(np.abs(dx), np.abs(dy))
    cord = (np.sin(ring * 0.55) * 0.5 + 0.5)
    twist = (np.sin((np.where(quad_h, dy, dx)) * 0.9 + ring * 0.2) * 0.5 + 0.5)
    n = fbm(size, (3, 6, 12, 24), [1, .6, .4, .3])
    base = np.array([0.50, 0.40, 0.22])
    col = base[None, None] * (0.7 + 0.25 * cord + 0.12 * twist + 0.12 * n)[..., None]
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
save_rush(TEX["rush"])
M_WOOD = mat_image("ChairWood", TEX["wood"], 0.6)
M_RUSH = mat_image("RushSeat", TEX["rush"], 0.95)

bm = bmesh.new()
for lx in (-0.2, 0.2):
    for lz in (-0.2, 0.2):
        s = len(bm.verts)
        lathe(bm, [(0, 0), (0.017, 0), (0.021, 0.04), (0.02, 0.2), (0.025, 0.24), (0.025, 0.28), (0.022, 0.32), (0.026, 0.44), (0, 0.44)], 8)
        for v in list(bm.verts)[s:]:
            a, b, c = v.co; v.co = (a + lx, c, b + lz)
uv_box(bm, 1.4); finish("Legs", bm, M_WOOD, smooth=True)
bm = bmesh.new()
for lx in (-0.2, 0.2):                                  # rear posts continue up
    box(bm, lx, 0.72, -0.2, 0.034, 0.5, 0.034)
for sy, sh in ((0.69, 0.06), (0.87, 0.06)):
    box(bm, 0, sy, -0.2, 0.40, sh, 0.022)                # ladder slats
for lz in (-0.2, 0.2):
    box(bm, 0, 0.17, lz, 0.4, 0.022, 0.022)              # side stretchers
box(bm, -0.2, 0.17, 0, 0.022, 0.022, 0.4); box(bm, 0.2, 0.17, 0, 0.022, 0.022, 0.4)
box(bm, 0, 0.43, 0.23, 0.46, 0.04, 0.025); box(bm, 0, 0.43, -0.23, 0.46, 0.04, 0.025)   # seat rails
box(bm, -0.23, 0.43, 0, 0.025, 0.04, 0.46); box(bm, 0.23, 0.43, 0, 0.025, 0.04, 0.46)
uv_box(bm, 1.4); finish("Frame", bm, M_WOOD)
bm = bmesh.new(); soft_box(bm, 0, 0.455, 0, 0.42, 0.04, 0.42, 3, 0.012, 0.004, 5)
uv_topdown(bm, 0, 0, 0.42, 0.42); finish("Seat", bm, M_RUSH, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("chair")
