"""Oilskin slicker on a wall peg (replaces the factory 'oilskin').

    python tools/blender/props/oilskin.py -- <outdir> [font.ttf]

Origin: the peg's back on the wall plane (z = 0), faces +Z; the coat hangs from the peg to 0.85 m below
(factory: a cone from y -0.05 to -0.85, up to 0.24 m radius). Sou'wester yellow gone dull and cracked,
a hood bunched behind the collar, sleeves hanging, toggles and a chest flap.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, np, fbm, lathe, tube, box, uv_box, soft_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("oilskin", "wood")}
n = fbm(512, (3, 6, 12, 24, 64), [1, .6, .4, .3, .2])
base = np.array([0.34, 0.29, 0.15])[None, None] * (0.78 + 0.28 * n)[..., None]
crack = fbm(512, (16, 32, 64, 128), [1, .8, .6, .4]); cm = (np.abs(crack - 0.5) < 0.008)[..., None]
base = np.where(cm, base * 0.75, base)
Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).save(TEX["oilskin"])
K.tex_wood(TEX["wood"], (0.20, 0.15, 0.11), (0.32, 0.25, 0.19), 10, scuff=0.15, worn=(0.5, 0.4, 0.3))
M_SKIN = mat_image("Oilskin", TEX["oilskin"], 0.45)
M_WOOD = mat_image("PegWood", TEX["wood"], 0.7)
M_BONE = mat_plain("Toggles", (0.48, 0.42, 0.30), 0.6, 0.0)
M_IRON = mat_plain("Iron", (0.06, 0.06, 0.06), 0.55, 0.5)

# Peg: a wall plate and a turned peg with an iron screw head.
bm = bmesh.new(); box(bm, 0, 0.0, 0.01, 0.12, 0.06, 0.02)
s = len(bm.verts)
lathe(bm, [(0, 0), (0.018, 0), (0.016, 0.04), (0.02, 0.09), (0.026, 0.12), (0.016, 0.135), (0, 0.14)], 10)
for v in list(bm.verts)[s:]:
    a, b, c = v.co; v.co = (a, b, c + 0.02)
uv_box(bm, 3.0); finish("Peg", bm, M_WOOD, bevel=0.003)

# Coat: lofted elliptical sections (y, half-width, half-depth, z-centre), wrinkled around the circumference.
secs = [(-0.04, 0.07, 0.05, 0.09), (-0.08, 0.16, 0.08, 0.10), (-0.16, 0.22, 0.10, 0.11), (-0.35, 0.215, 0.115, 0.12),
        (-0.55, 0.23, 0.125, 0.125), (-0.72, 0.255, 0.13, 0.13), (-0.85, 0.275, 0.13, 0.13)]
SEG = 20
bm = bmesh.new()
rings = []
import random
r = random.Random(5)
ph = [r.uniform(0, 6.28) for _ in range(3)]
for (y, hw, hd, zc) in secs:
    ring = []
    for k in range(SEG):
        a = 2 * math.pi * k / SEG
        wr = 1 + 0.07 * math.sin(a * 5 + ph[0] + y * 8) + 0.04 * math.sin(a * 9 + ph[1])
        ring.append(bm.verts.new((math.cos(a) * hw * wr, y, zc + math.sin(a) * hd * wr)))
    rings.append(ring)
for A, B in zip(rings, rings[1:]):
    for k in range(SEG):
        bm.faces.new((A[k], A[(k + 1) % SEG], B[(k + 1) % SEG], B[k]))
bm.faces.new(rings[0][::-1])
# Sleeves hanging at the sides, slightly bowed.
for sx in (-1, 1):
    tube(bm, [(sx * 0.19, -0.11, 0.10), (sx * 0.245, -0.28, 0.115), (sx * 0.255, -0.5, 0.125), (sx * 0.235, -0.7, 0.135)], 0.05, 8)
for sx in (-0.12, 0.12):
    box(bm, sx, -0.30, 0.243, 0.11, 0.05, 0.012)                    # chest-pocket flaps, proud of the cloth
# Hood bunched behind the collar.
sb = bmesh.new()
bm2 = bmesh.new()
soft_box(bm2, 0.0, -0.13, 0.03, 0.2, 0.18, 0.1, 3, 0.04, 0.01, 9)
bmesh.ops.rotate(bm2, verts=bm2.verts, cent=(0, -0.13, 0.03), matrix=Matrix.Rotation(0.3, 3, "X"))
mesh_tmp = bpy.data.meshes.new("t"); bm2.to_mesh(mesh_tmp); bm2.free()
bm.from_mesh(mesh_tmp); bpy.data.meshes.remove(mesh_tmp)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co; l[uv].uv = (p.x * 1.6 + 0.5, -p.y * 1.0 + p.z)
finish("Coat", bm, M_SKIN, smooth=True)
# Toggles down the front, a chest flap, a strap loop for the peg.
bm = bmesh.new()
for k in range(4):
    y = -0.2 - k * 0.15
    box(bm, 0.0, y, 0.246, 0.012, 0.045, 0.012)
finish("Toggles", bm, M_BONE)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("oilskin")
