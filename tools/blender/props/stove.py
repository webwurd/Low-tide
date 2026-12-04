"""Cast-iron cottage stove with a kettle and a coffee pot on the hob (replaces the factory stove).

    python tools/blender/props/stove.py -- <outdir> [font.ttf]

Origin: floor, centre of the footprint (0.9 x 0.7 m), front faces +Z, like the factory stove, so the
interaction and the "brew coffee" ritual keep working. The fire glows through the grate door
(FireGlow is emissive). Door, Lids, Kettle and CoffeePot are separate nodes with their own pivots.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, uv_round, uv_planar, finish, mat_image, mat_plain, mat_glow)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("iron", "blue", "cream", "fire", "fire_glow")}

# ---------------------------------------------------------------- textures
K.tex_noise(TEX["iron"], (0.10, 0.10, 0.10), (0.24, 0.21, 0.19), (4, 8, 16, 32, 64), [1, .8, .6, .5, .4], specks=0.002, speck_col=(0.5, 0.3, 0.15))
K.tex_noise(TEX["blue"], (0.17, 0.27, 0.40), (0.26, 0.38, 0.52), (3, 6, 12, 24), [1, .5, .3, .2], specks=0.004, speck_col=(0.06, 0.06, 0.06))
K.tex_noise(TEX["cream"], (0.80, 0.77, 0.66), (0.90, 0.87, 0.76), (3, 6, 12, 24), [1, .5, .3, .2], specks=0.003, speck_col=(0.12, 0.10, 0.09))
def fire(path, glow, size=256):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    n = fbm(size, (3, 6, 12, 24), [1, .8, .6, .4])
    heat = np.clip(1.1 - yy * 0.9, 0, 1) * (0.55 + 0.7 * n)             # hotter low down
    col = np.stack([np.clip(heat * 1.35, 0, 1), np.clip(heat * heat * 0.75, 0, 1), np.clip(heat ** 3 * 0.15, 0, 1)], -1)
    col = col * (0.35 if not glow else 1.0) + 0.02
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
fire(TEX["fire"], False); fire(TEX["fire_glow"], True)

M_IRON = mat_image("CastIron", TEX["iron"], 0.6, 0.3)
M_BLUE = mat_image("EnamelBlue", TEX["blue"], 0.3)
M_CREAM = mat_image("EnamelCream", TEX["cream"], 0.3)
M_BRASS = mat_plain("Brass", (0.68, 0.48, 0.20), 0.38, 1.0)
M_FIRE = mat_image("FireGlow", TEX["fire"], 0.8, 0.0, emit_path=TEX["fire_glow"], emit_strength=2.0)

# ---------------------------------------------------------------- body
bm = bmesh.new()
for lx in (-0.34, 0.34):
    for lz in (-0.24, 0.24):
        tube(bm, [(lx, 0.0, lz), (lx * 1.07, 0.12, lz * 1.07), (lx, 0.265, lz)], 0.033, 6)
box(bm, 0, 0.275, 0, 0.88, 0.05, 0.68)                                     # plinth
box(bm, 0, 0.575, 0, 0.78, 0.55, 0.58)                                     # firebox
box(bm, 0, 0.9, 0, 0.90, 0.05, 0.70)                                       # hob plate (top y 0.925)
for sx in (-0.4, 0.4):
    box(bm, sx, 0.575, 0, 0.012, 0.50, 0.50)                               # moulded side panel edge
uv_box(bm, 1.2); finish("Stove", bm, M_IRON, bevel=0.006)

# front: frame round the grate door, ash drawer, draft knob
bm = bmesh.new()
box(bm, 0, 0.64, 0.30, 0.50, 0.04, 0.03); box(bm, 0, 0.48, 0.30, 0.50, 0.04, 0.03)
box(bm, -0.235, 0.56, 0.30, 0.04, 0.2, 0.03); box(bm, 0.235, 0.56, 0.30, 0.04, 0.2, 0.03)
box(bm, 0, 0.36, 0.30, 0.34, 0.075, 0.03)                                  # ash drawer face
uv_box(bm, 1.2); finish("FrontFrame", bm, M_IRON)
bm = bmesh.new(); cyl(bm, 0.0, 0.0, 0.0, 0.012, 0.018, 10); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0));
bm.free()
bm = bmesh.new(); lathe(bm, [(0, 0), (0.016, 0), (0.016, 0.016), (0.026, 0.028), (0.026, 0.04), (0, 0.042)], 12)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0.28, 0.45, 0.315)); finish("DrawerPull", bm, M_BRASS, smooth=True)

# grate door (hinged on the left edge) with bars over the glowing fire
HX, HY, HZ = -0.205, 0.56, 0.322
bm = bmesh.new()
box(bm, 0, 0.64 - HY - 0.015, 0, 0.41, 0.03, 0.014); box(bm, 0, 0.48 - HY + 0.015, 0, 0.41, 0.03, 0.014)
box(bm, -0.19, 0, 0, 0.03, 0.2, 0.014); box(bm, 0.19, 0, 0, 0.03, 0.2, 0.014)
for gx in (-0.08, 0.0, 0.08):
    box(bm, gx, 0, 0, 0.014, 0.16, 0.012)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0.205, 0, 0))                    # leaf spans x -0.205 .. 0.205 from the hinge
uv_box(bm, 1.2)
bmesh.ops.translate(bm, verts=bm.verts, vec=(HX, HY, HZ))
finish("Door", bm, M_IRON, pivot=(HX, HY, HZ))
bm = bmesh.new(); box(bm, 0.0, 0.56, 0.299, 0.34, 0.15, 0.004); uv_planar(bm, 0.17, 0.075, 0.0, 0.56)
finish("FireGlow", bm, M_FIRE)
bm = bmesh.new()                                                            # brass latch lever on the door
box(bm, 0.17, 0.56, 0.336, 0.012, 0.09, 0.012); box(bm, 0.17, 0.605, 0.342, 0.04, 0.012, 0.012)
finish("Latch", bm, M_BRASS)

# hob lids
bm = bmesh.new()
for lx in (-0.2, 0.2):
    start = len(bm.verts)
    lathe(bm, [(0, 0.0), (0.145, 0.0), (0.145, 0.008), (0.115, 0.014), (0.045, 0.016), (0.0, 0.016)], 20)
    for v in list(bm.verts)[start:]:
        # lathe stands about z; lay it flat (axis -> y)
        x, y, z = v.co
        v.co = (lx + x, 0.925 + z, y)
    box(bm, lx, 0.935, 0.0, 0.05, 0.012, 0.014)                              # lifter slot boss
uv_round(bm, 0.145); finish("Lids", bm, M_IRON, smooth=True)

# flue pipe up through the ceiling: collar, band, damper
bm = bmesh.new()
for (y0, y1, r) in ((0.925, 3.05, 0.085), (0.925, 1.0, 0.10), (1.48, 1.54, 0.098)):
    start = len(bm.verts)
    cyl(bm, 0, 0, y0, y1, r, 12)
    for v in list(bm.verts)[start:]:
        x, y, z = v.co
        v.co = (x, z, -y)                                                   # cone axis z -> y
uv_box(bm, 1.5); finish("Pipe", bm, M_IRON, smooth=True)
bm = bmesh.new(); box(bm, 0.0, 1.25, 0.0, 0.205, 0.012, 0.012); box(bm, 0.115, 1.25, 0.0, 0.04, 0.03, 0.03)
finish("Damper", bm, M_BRASS)

# kettle (blue enamel, chipped) with handle, spout and a lid knob
KX, KZ = -0.2, 0.0
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.115, 0.0), (0.13, 0.04), (0.128, 0.09), (0.105, 0.15), (0.06, 0.175), (0.052, 0.18), (0.0, 0.18)], 18)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + KX, 0.941 + z, y + KZ)
tube(bm, [(KX + 0.11, 0.99, KZ), (KX + 0.19, 1.03, KZ), (KX + 0.235, 1.12, KZ)], 0.016, 6)   # spout
tube(bm, [(KX - 0.09, 1.07, KZ), (KX - 0.11, 1.20, KZ), (KX, 1.255, KZ), (KX + 0.11, 1.20, KZ), (KX + 0.09, 1.07, KZ)], 0.0085, 5)  # bail handle
uv_round(bm, 0.12); finish("Kettle", bm, M_BLUE, smooth=True)
bm = bmesh.new(); lathe(bm, [(0, 0), (0.012, 0), (0.014, 0.012), (0.008, 0.02), (0, 0.022)], 8)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + KX, 1.119 + z, y + KZ)
finish("KettleKnob", bm, M_BRASS, smooth=True)

# coffee pot (cream enamel with a blue rim and a bent wooden-ish handle in iron)
PX, PZ = 0.2, 0.02
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.082, 0.0), (0.076, 0.1), (0.062, 0.2), (0.07, 0.215), (0.0, 0.215)], 16)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + PX, 0.941 + z, y + PZ)
tube(bm, [(PX - 0.07, 1.06, PZ), (PX - 0.135, 1.07, PZ), (PX - 0.14, 1.12, PZ), (PX - 0.1, 1.17, PZ), (PX - 0.062, 1.155, PZ)], 0.011, 5)
tube(bm, [(PX + 0.075, 1.0, PZ), (PX + 0.13, 1.07, PZ), (PX + 0.145, 1.12, PZ)], 0.013, 5)    # spout
uv_round(bm, 0.08); finish("CoffeePot", bm, M_CREAM, smooth=True)
bm = bmesh.new(); lathe(bm, [(0.0, 0.0), (0.062, 0.0), (0.05, 0.018), (0.0, 0.02)], 14)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + PX, 1.156 + z, y + PZ)
finish("CoffeePotLid", bm, M_BLUE, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("stove")
