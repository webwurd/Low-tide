"""Enamel mug (replaces the factory 'mug'): cream enamel, blue rim, chips, coffee stain, a dark pour inside.

    python tools/blender/props/mug.py -- <outdir> [font.ttf]

Origin: centre of the base, on the table/shelf. 0.084 m tall, handle at +X, like the factory mug.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, lathe, tube, uv_round, finish, mat_image, mat_plain

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = os.path.join(OUT, "tex_enamel.png")
def save_enamel(path, size=256):
    n = fbm(size, (3, 6, 12, 24), [1, .6, .4, .3])
    col = np.array([0.80, 0.77, 0.66])[None, None] * (0.9 + 0.1 * n)[..., None]
    yy = np.linspace(0, 1, size)[:, None]
    col = np.where((yy < 0.07)[..., None], np.array([0.20, 0.30, 0.42])[None, None], col)          # blue rim band
    col = np.where((yy > 0.96)[..., None], np.array([0.20, 0.30, 0.42])[None, None], col)
    m = rng.random((size, size)) > 0.9965; col[m] = np.array([0.10, 0.09, 0.08])                    # chips down to iron
    stain = fbm(size, (4, 8), [1, .6]) > 0.8; col[stain] *= np.array([0.85, 0.75, 0.6])
    from PIL import Image
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
save_enamel(TEX)
M_ENAMEL = mat_image("Enamel", TEX, 0.35)
M_COFFEE = mat_plain("Coffee", (0.05, 0.03, 0.02), 0.1, 0.0)
M_RIM = mat_plain("RimIron", (0.12, 0.13, 0.15), 0.5, 0.5)

def up(bm, s=0):
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a, c, b)
bm = bmesh.new()
lathe(bm, [(0, 0), (0.037, 0), (0.040, 0.006), (0.042, 0.02), (0.0425, 0.084), (0.0395, 0.084), (0.0385, 0.012), (0, 0.010)], 18)
up(bm)
uv_round(bm, 0.04); finish("Mug", bm, M_ENAMEL, smooth=True)
def smooth(pts, n=6):
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(3)))
    out.append(pts[-1]); return out
bm = bmesh.new()
tube(bm, smooth([(0.04, 0.072, 0), (0.062, 0.07, 0), (0.075, 0.052, 0), (0.07, 0.03, 0), (0.0415, 0.021, 0)], 5), 0.0065, 6)
for f in bm.faces:
    pass
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops: l[uv].uv = (0.5, 0.5)
finish("Handle", bm, M_ENAMEL, smooth=True)
bm = bmesh.new()
from prop_kit import Matrix
import bmesh as _b
c = bm.verts.new((0, 0.068, 0)); rim = [bm.verts.new((0.0385 * math.cos(2 * math.pi * k / 18), 0.068, 0.0385 * math.sin(2 * math.pi * k / 18))) for k in range(18)]
for k in range(18):
    bm.faces.new((c, rim[(k + 1) % 18], rim[k]))
finish("Coffee", bm, M_COFFEE)
bm = bmesh.new(); lathe(bm, [(0.0395, 0.084), (0.0425, 0.084), (0.043, 0.0865), (0.0395, 0.0865)], 18); up(bm)
finish("RimBead", bm, M_RIM, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("mug")
