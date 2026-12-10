"""Flaked coil of tarred hemp line (new shore clutter).

    python tools/blender/props/rope_coil.py -- <outdir> [font.ttf]

Origin: floor, centre of the coil. 0.62 m across, 0.1 m high: a flat spiral of three-strand rope laid clockwise with a tail leading off
and a whipped end. Parts: Coil (twisted strand look comes from a rope texture along the tube), Tail.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, np, fbm, tube, finish, mat_image, mat_plain, save_rgb

OUT, FONT = K.args()
K.begin(OUT, FONT)
PI = math.pi; TAU = 2 * PI
TEX = os.path.join(OUT, "tex_rope.png")
def rope_tex(path):
    n = 256
    x = np.linspace(0, 1, n)[None, :] * np.ones((n, 1)); y = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    twist = np.sin((x * 3 + y * 4) * TAU) * 0.5 + 0.5             # diagonal strand pattern
    noise = fbm(n, (8, 16, 64), [1, .7, .4])
    col = np.array((0.18, 0.14, 0.09))[None, None] + (np.array((0.42, 0.34, 0.22)) - np.array((0.18, 0.14, 0.09)))[None, None] * (0.55 * twist + 0.45 * noise)[..., None]
    save_rgb(path, np.clip(col, 0, 1))
rope_tex(TEX)
M = mat_image("TarredHemp", TEX, 0.95)
bm = bmesh.new()
uv = bm.loops.layers.uv.verify()
N = 140; seg = 6
pts = []
for i in range(N):
    a = i * 0.16
    rr = 0.06 + 0.0036 * i
    pts.append(Vector((math.cos(a) * rr, 0.022 + (i // 70) * 0.0, math.sin(a) * rr)))
rad = 0.02
rings = []
for i, p in enumerate(pts):
    tgt = (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]).normalized()
    up = Vector((0, 1, 0)); side = tgt.cross(up).normalized()
    rings.append([bm.verts.new(p + (side * math.cos(TAU * k / seg) + up * math.sin(TAU * k / seg)) * rad) for k in range(seg)])
for i in range(N - 1):
    for k in range(seg):
        k2 = (k + 1) % seg
        f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
        for l, (u, v) in zip(f.loops, ((i * 0.05, k / seg), (i * 0.05, (k + 1) / seg), ((i + 1) * 0.05, (k + 1) / seg), ((i + 1) * 0.05, k / seg))): l[uv].uv = (u, v)
# second layer, stacked and flaked on top
pts2 = []
for i in range(N // 2):
    a = i * 0.2 + 0.4
    rr = 0.09 + 0.0036 * i
    pts2.append(Vector((math.cos(a) * rr, 0.064, math.sin(a) * rr)))
rings2 = []
for i, p in enumerate(pts2):
    tgt = (pts2[min(i + 1, len(pts2) - 1)] - pts2[max(i - 1, 0)]).normalized()
    up = Vector((0, 1, 0)); side = tgt.cross(up).normalized()
    rings2.append([bm.verts.new(p + (side * math.cos(TAU * k / seg) + up * math.sin(TAU * k / seg)) * rad) for k in range(seg)])
for i in range(len(pts2) - 1):
    for k in range(seg):
        k2 = (k + 1) % seg
        f = bm.faces.new((rings2[i][k], rings2[i][k2], rings2[i + 1][k2], rings2[i + 1][k]))
        for l, (u, v) in zip(f.loops, ((i * 0.05, k / seg), (i * 0.05, (k + 1) / seg), ((i + 1) * 0.05, (k + 1) / seg), ((i + 1) * 0.05, k / seg))): l[uv].uv = (u, v)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
finish("Coil", bm, M, smooth=True, recalc=False)
bm = bmesh.new(); uv2 = bm.loops.layers.uv.verify()
tail = [Vector(p) for p in ((0.06, 0.022, 0.0), (0.12, 0.02, -0.06), (0.22, 0.02, -0.12), (0.34, 0.02, -0.08), (0.42, 0.02, 0.02), (0.5, 0.02, 0.05))]
tube(bm, [tuple(p) for p in tail], 0.02, 6)
for f in bm.faces:
    for l in f.loops: l[uv2].uv = (l.vert.co.x * 4, l.vert.co.z * 4)
finish("Tail", bm, M, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("rope_coil")
