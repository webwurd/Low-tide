"""Galvanised pail with a wire bail and a rolled rim, dented and rust-bloomed.

    python tools/blender/props/bucket.py -- <outdir> [font.ttf]

Origin: centre of the base on the floor; 0.27 m tall, 0.28 m across the rim.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, lathe, tube, torus, finish, mat_image, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT)
rng = K.rng
TZ = os.path.join(OUT, "tex_zinc.png")
n = fbm(512, (3, 6, 12, 24, 64), [1, .7, .5, .3, .2])
col = np.array([0.42, 0.44, 0.45]) + np.array([0.20, 0.19, 0.18]) * n[..., None]
rust = fbm(512, (5, 10, 24), [1, .6, .4]) > 0.76
col[rust] = col[rust] * 0.4 + np.array([0.32, 0.15, 0.07]) * 0.6
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(TZ)
M = mat_image("Galvanised", TZ, 0.5, 0.5)
M_IRON = mat_plain("Bail", (0.12, 0.12, 0.12), 0.5, 0.5)
M_WATER = mat_plain("Water", (0.06, 0.1, 0.12), 0.1, 0.0)
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.105, 0.0), (0.108, 0.012), (0.138, 0.255), (0.145, 0.262), (0.146, 0.272), (0.138, 0.274), (0.134, 0.262), (0.0, 0.015)][::1], 20)
for v in bm.verts:
    a, b, c = v.co
    d = 1 + 0.012 * math.sin(c * 40 + math.atan2(b, a) * 3)      # hand-beaten dents
    v.co = (a * d, c, b * d)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (math.atan2(l.vert.co.z, l.vert.co.x) / math.pi, l.vert.co.y * 3)
finish("Pail", bm, M, smooth=True)
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.126, 0.0), (0.126, 0.002), (0, 0.002)], 20)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c + 0.19, b)
finish("Water", bm, M_WATER)
bm = bmesh.new()
arc = [(math.cos(math.pi * i / 14) * 0.138, 0.26 + math.sin(math.pi * i / 14) * 0.15, 0) for i in range(15)]
tube(bm, arc, 0.0045, 4)
finish("Bail", bm, M_IRON)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("bucket")
