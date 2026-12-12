"""Interior ledged-and-braced plank door with a wooden frame (replaces the factory 'door').

    python tools/blender/props/door.py -- <outdir> [font.ttf]

Origin: floor, centre of the doorway, front face +Z (the room side), 1.0 x 2.0 m leaf in a frame of
1.22 m overall, like the factory door (cottage and lighthouse both place it). The outside face of the
cottage door is the separate hinged 'cottage_door' prop.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, np, fbm, lathe, tube, box, uv_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("planks", "frame")}
K.tex_wood(TEX["planks"], (0.20, 0.16, 0.12), (0.33, 0.26, 0.19), 9, scuff=0.12, worn=(0.50, 0.41, 0.31))
K.tex_wood(TEX["frame"], (0.34, 0.30, 0.24), (0.50, 0.45, 0.36), 8, scuff=0.18, worn=(0.62, 0.57, 0.47))
M_PLANK = mat_image("DoorPlanks", TEX["planks"], 0.7)
M_FRAME = mat_image("DoorFrame", TEX["frame"], 0.75)
M_IRON = mat_plain("WroughtIron", (0.05, 0.048, 0.045), 0.55, 0.6)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)
import random
r = random.Random(8)

# Frame: jambs, lintel, a worn sill.
bm = bmesh.new()
for sx in (-0.56, 0.56):
    box(bm, sx, 1.04, 0.0, 0.10, 2.12, 0.12)
box(bm, 0, 2.08, 0.0, 1.22, 0.10, 0.12)
box(bm, 0, 0.012, 0.0, 1.0, 0.025, 0.14)
uv_box(bm, 1.0); finish("Frame", bm, M_FRAME, bevel=0.004)
# Leaf: six planks with gaps, slightly warped; two ledges and a diagonal brace on the room side.
bm = bmesh.new()
for p in range(6):
    box(bm, -0.42 + p * 0.168, 1.0 + r.uniform(-0.004, 0.004), 0.02 + r.uniform(-0.002, 0.002), 0.162, 2.0 + r.uniform(-0.008, 0.0), 0.045)
for ly in (0.35, 1.65):
    box(bm, 0, ly, 0.06, 0.94, 0.14, 0.035)
s = len(bm.verts)
box(bm, 0, 1.0, 0.062, 0.11, 1.30, 0.03)           # Z-brace, hinge-side foot to latch-side head, between the ledges
bmesh.ops.rotate(bm, verts=list(bm.verts)[s:], cent=(0, 1.0, 0.06), matrix=Matrix.Rotation(-0.66, 3, "Z"))
uv_box(bm, 0.8); finish("Leaf", bm, M_PLANK, bevel=0.004, pivot=(-0.5, 0.0, 0.02))
# Ironwork on the leaf: strap hinges on the ledges, a latch bar and thumb-latch.
bm = bmesh.new()
for ly in (0.35, 1.65):
    box(bm, -0.22, ly, 0.083, 0.5, 0.05, 0.012)
    box(bm, -0.48, ly, 0.03, 0.03, 0.09, 0.035)
    for nx in (-0.40, -0.25, -0.10):
        box(bm, nx, ly, 0.092, 0.012, 0.012, 0.006)
box(bm, 0.38, 1.0, 0.09, 0.04, 0.2, 0.03)
box(bm, 0.34, 1.12, 0.1, 0.14, 0.02, 0.02)
box(bm, 0.46, 1.0, 0.07, 0.04, 0.05, 0.03)
finish("Ironwork", bm, M_IRON, pivot=(-0.5, 0.0, 0.02))
bm = bmesh.new(); lathe(bm, [(0, 0), (0.014, 0), (0.016, 0.01), (0.012, 0.022), (0, 0.025)], 8)
for v in bm.verts:
    a, b, c = v.co; v.co = (a + 0.32, b + 1.0, c + 0.1)
finish("Handle", bm, M_BRASS, smooth=True, pivot=(0.32, 1.0, 0.1))
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("door")
