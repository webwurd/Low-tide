"""Hand lantern (replaces the factory 'hand_lantern'): tin-and-iron storm lantern with a caged glass globe.

    python tools/blender/props/hand_lantern.py -- <outdir> [font.ttf]

Origin: centre of the base, standing on the table. About 0.4 m to the top of the bail, 0.18 m wide.
The flame is emissive.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, np, fbm, lathe, tube, box, torus, uv_round, finish, mat_image, mat_plain, mat_glow, mat_glass

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = os.path.join(OUT, "tex_tin.png")
K.tex_noise(TEX, (0.14, 0.15, 0.15), (0.34, 0.31, 0.27), (3, 6, 12, 32, 64), [1, .7, .5, .4, .3], specks=0.004, speck_col=(0.45, 0.22, 0.10))
M_IRON = mat_image("TinIron", TEX, 0.55, 0.35)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)
M_GLASS = mat_glass("Globe", alpha=0.20)
M_FLAME = mat_glow("Flame", (1.0, 0.62, 0.18), 6.0)

def up(bm, s=0, dx=0.0, dy=0.0):
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a + dx, c + dy, b)
bm = bmesh.new()
lathe(bm, [(0, 0), (0.088, 0), (0.092, 0.012), (0.09, 0.045), (0.07, 0.062), (0.052, 0.068), (0, 0.068)], 14); up(bm)       # fount
s = len(bm.verts)
lathe(bm, [(0.050, 0.268), (0.062, 0.272), (0.088, 0.29), (0.07, 0.31), (0.045, 0.325), (0.02, 0.335), (0.0, 0.338)], 14); up(bm, s)   # cap
s = len(bm.verts)
lathe(bm, [(0, 0.338), (0.016, 0.338), (0.016, 0.352), (0.02, 0.358), (0, 0.362)], 10); up(bm, s)                          # chimney vent
uv_round(bm, 0.09); finish("Body", bm, M_IRON, smooth=True)
bm = bmesh.new()
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    tube(bm, [(0.060 * math.cos(a), 0.068, 0.060 * math.sin(a)), (0.078 * math.cos(a), 0.16, 0.078 * math.sin(a)), (0.056 * math.cos(a), 0.268, 0.056 * math.sin(a))], 0.0035, 4)
tube(bm, [(0.1 * math.cos(t / 12 * 2 * math.pi) * 0 + 0.078 * math.cos(t / 12 * 2 * math.pi), 0.16, 0.078 * math.sin(t / 12 * 2 * math.pi)) for t in range(13)], 0.0028, 4)
finish("Cage", bm, M_IRON, smooth=True)
bm = bmesh.new()
lathe(bm, [(0.050, 0.068), (0.068, 0.10), (0.072, 0.16), (0.066, 0.22), (0.052, 0.268), (0.048, 0.268), (0.062, 0.22), (0.068, 0.16), (0.064, 0.10), (0.046, 0.068)], 16); up(bm)
finish("Globe", bm, M_GLASS, smooth=True)
bm = bmesh.new(); lathe(bm, [(0, 0.075), (0.012, 0.085), (0.015, 0.12), (0.008, 0.165), (0, 0.185)], 8); up(bm)
finish("Flame", bm, M_FLAME, smooth=True)
bm = bmesh.new()
tube(bm, [(-0.085, 0.29, 0), (-0.09, 0.36, 0), (-0.05, 0.405, 0), (0, 0.42, 0), (0.05, 0.405, 0), (0.09, 0.36, 0), (0.085, 0.29, 0)], 0.0045, 5)   # bail
finish("Bail", bm, M_IRON, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("hand_lantern")
