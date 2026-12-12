"""Flaked coil of three-strand manila rope with a whipped end, lying on the floor.

    python tools/blender/props/rope_coil.py -- <outdir> [font.ttf]

Origin: centre of the coil on the floor; 0.5 m across, 0.07 m high.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, tube, uv_box, finish, mat_image
OUT, FONT = K.args(); K.begin(OUT, FONT)
TR = os.path.join(OUT, "tex_rope.png")
K.tex_fabric(TR, (0.62, 0.52, 0.34), 140, 0.20, stripe=((0.40, 0.31, 0.20), 20, 6))
M = mat_image("Manila", TR, 0.95)
bm = bmesh.new()
pts = []
loops, r0, r1 = 4.6, 0.095, 0.245
steps = int(loops * 22)
for i in range(steps + 1):
    t = i / steps
    a = 2 * math.pi * loops * t
    r = r0 + (r1 - r0) * t
    pts.append((r * math.cos(a), 0.0125 + 0.012 * math.sin(a * 1.0) + 0.02 * (1 - t), r * math.sin(a)))
pts += [(pts[-1][0] + 0.10, 0.0125, pts[-1][2] + 0.05), (pts[-1][0] + 0.17, 0.0125, pts[-1][2] + 0.03)]   # loose tail
tube(bm, pts, 0.0125, 6)
uv = bm.loops.layers.uv.verify()
k = 0
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (k * 0.002, l.vert.co.y * 4)
    k += 1
finish("Rope", bm, M, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("rope_coil")
