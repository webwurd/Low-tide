"""Worn wool armchair with a plaid throw (replaces the factory armchair).

    python tools/blender/props/armchair.py -- <outdir> [font.ttf]

Origin: floor, centre of the seat (footprint about 0.9 x 0.85 m), front faces +Z, like the factory
armchair, so the "Sit and wait" interaction and the collider stay valid.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, soft_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wool", "wood", "plaid")}

def save_wool(path, size=512):
    """Brick-red wool, rubbed pale and thin where arms and head rest."""
    n = fbm(size, (3, 6, 12, 24), [1, .6, .4, .3])
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    weave = (np.sin(xx * 0.8) * np.sin(yy * 0.8)) * 0.5 + 0.5
    base = np.array([0.31, 0.19, 0.17])
    col = base[None, None] * (0.84 + 0.16 * n + 0.08 * weave)[..., None]
    wear = fbm(size, (6, 12, 24, 48), [1, .7, .5, .3])
    col = col + ((wear[..., None] > 0.80) * 0.05) * np.array([0.9, 0.7, 0.6])[None, None] * (wear[..., None] - 0.78) * 4
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_plaid(path, size=512):
    img = np.zeros((size, size, 3), np.float32) + np.array([0.15, 0.24, 0.20])
    yy, xx = np.mgrid[0:size, 0:size]
    for period, w, c in ((128, 36, (0.10, 0.14, 0.26)), (128, 6, (0.58, 0.55, 0.40)), (256, 10, (0.45, 0.14, 0.12))):
        mx = ((xx % period) < w); my = ((yy % period) < w)
        img[mx] = img[mx] * 0.5 + np.array(c) * 0.5
        img[my] = img[my] * 0.5 + np.array(c) * 0.5
    n = fbm(size, (3, 6, 12, 24), [1, .5, .4, .3])
    weave = (np.sin(xx * 0.9) * np.sin(yy * 0.9)) * 0.03
    img = img * (0.88 + 0.16 * n)[..., None] + weave[..., None]
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(path)
save_wool(TEX["wool"]); save_plaid(TEX["plaid"])
K.tex_wood(TEX["wood"], (0.20, 0.15, 0.11), (0.30, 0.23, 0.17), 10, scuff=0.12, worn=(0.45, 0.36, 0.28))
M_WOOL = mat_image("ArmchairWool", TEX["wool"], 0.97)
M_WOOD = mat_image("ChairWood", TEX["wood"], 0.55)
M_PLAID = mat_image("PlaidThrow", TEX["plaid"], 0.97)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)

# Turned feet and a low stretcher frame.
bm = bmesh.new()
for lx in (-0.36, 0.36):
    for lz in (-0.34, 0.34):
        s = len(bm.verts)
        lathe(bm, [(0, 0), (0.026, 0), (0.03, 0.02), (0.022, 0.05), (0.032, 0.09), (0.036, 0.14), (0, 0.14)], 10)
        for v in list(bm.verts)[s:]:
            a, b, c = v.co; v.co = (a + lx, c, b + lz)
box(bm, 0, 0.12, 0.34, 0.74, 0.03, 0.03); box(bm, 0, 0.12, -0.34, 0.74, 0.03, 0.03)
uv_box(bm, 1.5); finish("Feet", bm, M_WOOD, smooth=True)

def piece(name, cx, cy, cz, sx, sy, sz, cuts, r, lump, mat, tilt=0.0, seed=0, uvs=1.0):
    bm = bmesh.new(); soft_box(bm, cx, cy, cz, sx, sy, sz, cuts, r, lump, seed)
    if tilt:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(cx, cy, cz), matrix=Matrix.Rotation(tilt, 3, "X"))
    uv_box(bm, uvs); finish(name, bm, mat, smooth=True)

piece("Base", 0, 0.27, 0.0, 0.86, 0.26, 0.82, 4, 0.06, 0.0, M_WOOL, seed=1)
piece("SeatCushion", 0, 0.465, 0.06, 0.66, 0.14, 0.64, 4, 0.06, 0.018, M_WOOL, seed=2)
piece("Back", 0, 0.72, -0.34, 0.84, 0.74, 0.18, 5, 0.07, 0.014, M_WOOL, tilt=-0.16, seed=3)
piece("ArmL", -0.40, 0.53, 0.0, 0.14, 0.28, 0.78, 3, 0.06, 0.0, M_WOOL, seed=4)
piece("ArmR", 0.40, 0.53, 0.0, 0.14, 0.28, 0.78, 3, 0.06, 0.0, M_WOOL, seed=5)
piece("HeadCushion", 0.0, 0.95, -0.255, 0.38, 0.16, 0.07, 3, 0.03, 0.01, M_WOOL, tilt=-0.16, seed=6)
bm = bmesh.new(); soft_box(bm, 0.12, 0.56, 0.14, 0.44, 0.045, 0.32, 4, 0.02, 0.012, 7)
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.12, 0.56, 0.14), matrix=Matrix.Rotation(0.3, 3, "Y"))
uv_box(bm, 1.6); finish("Throw", bm, M_PLAID, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("armchair")
