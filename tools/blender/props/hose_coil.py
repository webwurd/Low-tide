"""Coiled black rubber hose with brass couplings (shore clutter, pier and yard).

    python tools/blender/props/hose_coil.py -- <outdir> [font.ttf]

Origin: floor, centre of the coil. 0.6 m across, 0.14 m high. Three stacked turns of 4 cm hose, a brass coupling on each end,
the free end trailing off. Parts: Hose (rubber), Brass.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, np, tube, finish, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT)
r = random.Random(7)
M_H = mat_plain("Rubber", (0.045, 0.047, 0.05), 0.55, 0.0); M_B = mat_plain("Brass", (0.50, 0.38, 0.14), 0.45, 0.8)
R = 0.02
pts = []
n = 3 * 28
for i in range(n + 1):
    t = i / 28.0                                   # turns
    ang = t * 2 * math.pi
    rad = 0.27 - 0.012 * t + 0.004 * math.sin(i * 1.7)
    pts.append((rad * math.cos(ang), R + 0.04 * t, rad * math.sin(ang)))
# three turns stacked 4 cm apart, then the free end leaves the coil
e = Vector(pts[-1]); ang = 3 * 2 * math.pi
out = Vector((math.cos(ang), 0, math.sin(ang)))                       # the free end runs off outward, lying on the ground
side = Vector((-out.z, 0, out.x))
tail = [e + out * (0.05 + 0.10 * k) + side * (0.0 + 0.012 * k * k) + Vector((0, (0.016 - e.y) * min(1.0, k / 3.0), 0)) for k in range(1, 8)]
bm = bmesh.new()
tube(bm, pts + tail, R, 7)
finish("Hose", bm, M_H, smooth=True)
bm = bmesh.new()
for (c, d) in ((pts[0], (pts[1][0] - pts[0][0], 0, pts[1][2] - pts[0][2])), (tail[-1], (tail[-1] - tail[-2]))):
    dv = Vector(d).normalized()
    tube(bm, [Vector(c) - dv * 0.01, Vector(c) + dv * 0.05], 0.027, 8)
finish("Brass", bm, M_B, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("hose_coil")
