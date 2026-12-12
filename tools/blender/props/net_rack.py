"""Net-drying rack: two tarred posts, a crossbar, a tarred seine hung to dry with cork floats and a lobster buoy (shore clutter).

    python tools/blender/props/net_rack.py -- <outdir> [font.ttf]

Origin: floor, centre between the posts. 2.4 m wide (X), 1.7 m high. Net hangs from the bar in a sagging lattice of 5 mm twine,
bottom edge weighted and ragged, a mended hole, a string of cork floats along the head line. Parts: Frame, Net, Floats.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, np, fbm, tube, finish, mat_image, mat_plain, rbox, beam_between, timber_tex
OUT, FONT = K.args(); K.begin(OUT, FONT)
r = random.Random(1998)
TEX = os.path.join(OUT, "tex_posts.png")
timber_tex(TEX, (0.07, 0.06, 0.055), (0.30, 0.26, 0.21), freq=12.0)
M_F = mat_image("TarredPosts", TEX, 0.9); M_N = mat_plain("Twine", (0.30, 0.27, 0.19), 0.97, 0.0); M_C = mat_plain("Cork", (0.58, 0.44, 0.27), 0.95, 0.0)
W, H = 2.4, 1.7
bm = bmesh.new()
for sx in (-1, 1):
    rbox(bm, sx * W / 2, H / 2, 0, 0.12, H, 0.12, r, roll=-sx * 0.015, tile=2.0)
    beam_between(bm, (sx * W / 2, 0.5, 0.05), (sx * (W / 2 + 0.25), 0.0, 0.5), 0.06, 0.06, r)
rbox(bm, 0, H - 0.12, 0.0, W + 0.3, 0.08, 0.1, r, tile=2.0)
finish("Frame", bm, M_F)
NV, NH = 26, 15
x0, x1 = -W / 2 + 0.1, W / 2 - 0.1
def node(i, j):
    u = i / NV; v = j / NH
    x = x0 + (x1 - x0) * u
    drop = (0.95 - 0.12 * math.sin(math.pi * u) ** 2) * v + 0.03 * math.sin(u * 9 + v * 5)   # sag in the middle
    return Vector((x + 0.02 * math.sin(v * 4 + i), H - 0.17 - drop, 0.035 + 0.05 * v * math.sin(math.pi * u) + 0.01 * math.sin(i)))
bm = bmesh.new()
hole = (13, 8)
for i in range(NV + 1):
    seg = []
    for j in range(NH + 1):
        if abs(i - hole[0]) <= 1 and abs(j - hole[1]) <= 1 and not (i == hole[0] - 1 or i == hole[0] + 1):
            if seg and len(seg) > 1: tube(bm, seg, 0.0035, 3)
            seg = []; continue
        seg.append(node(i, j))
    if len(seg) > 1: tube(bm, seg, 0.0035, 3)
for j in range(NH + 1):
    seg = []
    for i in range(NV + 1):
        if abs(i - hole[0]) <= 1 and abs(j - hole[1]) <= 1:
            if len(seg) > 1: tube(bm, seg, 0.0035, 3)
            seg = []; continue
        seg.append(node(i, j))
    if len(seg) > 1: tube(bm, seg, 0.0035, 3)
tube(bm, [node(i, 0) + Vector((0, 0.0, 0.0)) for i in range(NV + 1)], 0.008, 4)
finish("Net", bm, M_N, smooth=True)
bm = bmesh.new()
for k in range(9):
    p = node(1 + k * 3, 0) + Vector((0, -0.03, 0.02))
    tube(bm, [p + Vector((0, 0.04, 0)), p + Vector((0, -0.04, 0))], 0.026, 7)
finish("Floats", bm, M_C, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("net_rack")
