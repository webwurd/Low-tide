"""Cottage front door as hinged parts, for the walk-in cutscene (replaces the factory 'cottage_door').

    python tools/blender/props/cottage_door.py -- <outdir> [font.ttf]

Authored in the cottage's own space (the same space island_assets.gd builds the door in), so the
GLB drops in through PropLoader with an identity transform:
  Frame      fixed: jambs, lintel and drip cap, threshold board, granite step
  FrameIron  fixed: keeper plate and hinge-pin sockets on the jambs
  Leaf       the door. Origin ON the hinge edge (-0.5, 0, 2.58): rotate it about Y to swing it.
             Closed pose = the factory door (1.0 x 2.0 m, bottom at y 0.33, front face z 2.62).
  LeafIron   child of Leaf: strap hinges with pintles, nails, thumb-latch plate and lifter
  Knob       child of Leaf: brass knob, own origin on its turning axis (z) at (0.36, 1.3, 2.627)
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, uv_box, uv_round, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng

HINGE = (-0.5, 0.0, 2.58)
Z0 = 2.58                       # mid-plane of the leaf
LEAF_T = 0.07                   # leaf thickness -> faces at z 2.545 and 2.615
FRONT = Z0 + LEAF_T / 2

# ---------------------------------------------------------------- textures
def save_paint(path, size=512):
    """Sea-green gloss paint, chalked and flaking down to grey-brown wood, with drip streaks."""
    n_low = fbm(size, (2, 3, 5)); n_hi = fbm(size, (32, 64, 128), [1, .6, .35])
    xs = np.linspace(0, 1, size, dtype=np.float32)[None, :].repeat(size, 0)
    grain = np.sin((xs * 26.0 + n_low * 7.0) * math.pi) * 0.5 + 0.5
    wood = np.array([0.44, 0.40, 0.35]) * (0.7 + 0.4 * (grain * 0.6 + n_hi * 0.4))[..., None]
    paint = np.array([0.17, 0.27, 0.22]) * (0.85 + 0.25 * n_low + 0.12 * n_hi)[..., None]
    chalk = fbm(size, (3, 6, 12), [1, .6, .3])
    paint = paint + (chalk[..., None] > 0.7) * np.array([0.05, 0.05, 0.04]) * (chalk[..., None] - 0.7) * 6
    peel = fbm(size, (6, 12, 24, 48), [1, .8, .5, .3])
    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    peel = peel + 0.18 * (yy ** 2)                                   # more at the foot of the door
    mask = (peel > 0.86).astype(np.float32)[..., None]
    streak = (np.sin(xs * 180 + n_low * 20) > 0.93).astype(np.float32)[..., None] * 0.06
    col = paint * (1 - mask) + wood * mask - streak
    img = (np.clip(col, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(img).save(path)

def save_trim(path, size=512):
    """Cream paint on the frame, yellowed and cracked, grey wood at the arrises."""
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    paint = np.array([0.58, 0.55, 0.46]) * (0.8 + 0.3 * n)[..., None]
    wood = np.array([0.36, 0.33, 0.29])
    mask = (fbm(size, (8, 16, 32, 64), [1, .8, .5, .3]) > 0.84)[..., None]
    col = np.where(mask, wood[None, None], paint)
    img = (np.clip(col, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(img).save(path)

def save_granite(path, size=512):
    n = fbm(size, (4, 8, 16, 32, 64, 128), [1, .8, .6, .5, .4, .3])
    spec = (rng.random((size, size)) > 0.93).astype(np.float32)
    base = np.array([0.42, 0.42, 0.40]) * (0.7 + 0.5 * n)[..., None]
    base += (spec * 0.14)[..., None]
    moss = fbm(size, (4, 8, 16), [1, .6, .3]) > 0.8
    base[moss] = base[moss] * np.array([0.8, 1.0, 0.7])
    img = (np.clip(base, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(img).save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("paint", "trim", "granite")}
save_paint(TEX["paint"]); save_trim(TEX["trim"]); save_granite(TEX["granite"])

M_PAINT = mat_image("DoorPaint", TEX["paint"], 0.55)
M_TRIM = mat_image("TrimPaint", TEX["trim"], 0.7)
M_STONE = mat_image("Granite", TEX["granite"], 0.9)
M_IRON = mat_plain("WroughtIron", (0.05, 0.048, 0.045), 0.55, 0.6)
M_BRASS = mat_plain("Brass", (0.70, 0.50, 0.22), 0.35, 1.0)

# ---------------------------------------------------------------- Frame (fixed)
bm = bmesh.new()
for sx in (-0.55, 0.55):
    box(bm, sx, 1.34, Z0, 0.10, 2.08, 0.16)                       # jambs, y 0.30 .. 2.38
box(bm, 0, 2.38, Z0, 1.30, 0.10, 0.16)                             # lintel
box(bm, 0, 2.455, Z0 + 0.02, 1.42, 0.045, 0.20)                    # drip cap board
box(bm, 0, 0.305, Z0 + 0.02, 1.20, 0.05, 0.20)                     # threshold board, top at y 0.33
uv_box(bm, 0.9); finish("Frame", bm, M_TRIM, bevel=0.004)
bm = bmesh.new()
box(bm, 0, 0.15, Z0 + 0.17, 1.40, 0.30, 0.52)                      # granite step
box(bm, 0, 0.29, Z0 + 0.20, 1.30, 0.03, 0.40)                      # worn top
uv_box(bm, 0.8); finish("Step", bm, M_STONE, bevel=0.012)
bm = bmesh.new()
box(bm, 0.5445, 1.30, FRONT - 0.002, 0.012, 0.16, 0.03)            # latch keeper on the lock jamb
for hy in (0.62, 2.0):
    box(bm, -0.5445, hy, FRONT - 0.002, 0.012, 0.09, 0.03)         # pin sockets on the hinge jamb
finish("FrameIron", bm, M_IRON)

# ---------------------------------------------------------------- Leaf (hinged)
bm = bmesh.new()
rng2 = np.random.default_rng(11)
for i in range(5):
    cx = -0.4 + 0.2 * i
    dz = rng2.uniform(-0.0015, 0.0015)
    dh = rng2.uniform(-0.004, 0.004)
    box(bm, cx, 1.33 + dh / 2, Z0 + dz, 0.196, 2.0 + dh, LEAF_T)
for ly in (0.62, 2.0):                                             # inner ledges holding the planks
    box(bm, 0, ly, Z0 - LEAF_T / 2 - 0.015, 0.92, 0.13, 0.03)
box(bm, 0, 1.31, Z0 - LEAF_T / 2 - 0.0125, 0.12, 1.45, 0.025)      # inner brace (vertical, simple)
uv_box(bm, 0.45); leaf = finish("Leaf", bm, M_PAINT, bevel=0.004, pivot=HINGE)

# ---------------------------------------------------------------- LeafIron (child of Leaf)
bm = bmesh.new()
for hy in (0.62, 2.0):
    box(bm, -0.28, hy, FRONT + 0.006, 0.46, 0.065, 0.012)          # strap
    box(bm, -0.04, hy, FRONT + 0.006, 0.06, 0.04, 0.012)           # taper to a point
    cyl(bm, -0.5, hy, Z0 - 0.02, Z0 + 0.075, 0.016, 10)            # pintle barrel on the hinge edge
    for nx in (-0.40, -0.24, -0.08):
        box(bm, nx, hy, FRONT + 0.014, 0.013, 0.013, 0.006)        # nail heads
box(bm, 0.36, 1.30, FRONT + 0.004, 0.05, 0.24, 0.008)              # latch back-plate
box(bm, 0.36, 1.47, FRONT + 0.015, 0.022, 0.07, 0.018)             # thumb-piece
box(bm, 0.36, 1.18, FRONT + 0.004, 0.03, 0.05, 0.012)              # keyhole boss
box(bm, 0.50, 1.30, FRONT - 0.004, 0.03, 0.04, 0.02)               # latch bar's catch on the edge
iron = finish("LeafIron", bm, M_IRON, pivot=HINGE)

# ---------------------------------------------------------------- Knob (child of Leaf)
KX, KY, KZ = 0.36, 1.30, FRONT + 0.011
bm = bmesh.new()
lathe(bm, [(0, KZ), (0.042, KZ), (0.042, KZ + 0.006), (0.020, KZ + 0.012), (0.014, KZ + 0.03),
           (0.026, KZ + 0.044), (0.032, KZ + 0.060), (0.025, KZ + 0.076), (0, KZ + 0.082)], 20)
bmesh.ops.translate(bm, verts=bm.verts, vec=(KX, KY, 0))
knob = finish("Knob", bm, M_BRASS, smooth=True, pivot=(KX, KY, KZ))

bpy.context.view_layer.update()
for child in (iron, knob):
    child.parent = leaf
    child.matrix_parent_inverse = leaf.matrix_world.inverted()

import bpy
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("cottage_door")
