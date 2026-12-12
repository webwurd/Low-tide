"""Chipped cream-enamel kettle with a swing handle and a long spout.

    python tools/blender/props/kettle.py -- <outdir> [font.ttf]

Origin: centre of the base; 0.20 m tall to the lid knob, spout toward +X.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, lathe, tube, finish, mat_image, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT)
rng = K.rng
TE = os.path.join(OUT, "tex_enamel.png")
n = fbm(256, (3, 6, 12, 24), [1, .6, .4, .3])
col = np.array([0.80, 0.76, 0.64])[None, None] * (0.9 + 0.1 * n)[..., None]
col[rng.random((256, 256)) > 0.996] = np.array([0.08, 0.08, 0.08])
col[fbm(256, (4, 8), [1, .6]) > 0.82] *= np.array([0.8, 0.7, 0.55])
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(TE)
M = mat_image("Enamel", TE, 0.4)
M_DARK = mat_plain("Soot", (0.06, 0.05, 0.05), 0.7, 0.2)
def up(bm, dx=0, dy=0, dz=0):
    for v in bm.verts:
        a, b, c = v.co; v.co = (a + dx, c + dy, b + dz)
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.085, 0.0), (0.098, 0.02), (0.095, 0.10), (0.075, 0.14), (0.05, 0.155), (0.0, 0.157)], 18)
up(bm)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (math.atan2(l.vert.co.z, l.vert.co.x) / math.pi * 1.5, l.vert.co.y * 3)
finish("Body", bm, M, smooth=True)
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.048, 0.0), (0.05, 0.012), (0.035, 0.02), (0.012, 0.03), (0.016, 0.042), (0.0, 0.046)], 14)
up(bm, 0, 0.155, 0)
finish("Lid", bm, M, smooth=True)
bm = bmesh.new()
tube(bm, [(0.075, 0.03, 0), (0.12, 0.07, 0), (0.158, 0.125, 0)], 0.017, 7)
finish("Spout", bm, M, smooth=True)
bm = bmesh.new()
arc = [(math.cos(math.pi * i / 12) * 0.095, 0.15 + math.sin(math.pi * i / 12) * 0.075, 0) for i in range(13)]
tube(bm, arc, 0.007, 5)
finish("Handle", bm, M_DARK, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("kettle")
