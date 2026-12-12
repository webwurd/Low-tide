"""Stacked split firewood against a pair of stakes (shore clutter, cottage yard).

    python tools/blender/props/woodpile.py -- <outdir> [font.ttf]

Origin: floor, centre of the footprint. 1.5 m long (X), 0.45 m deep, 0.95 m high. Five courses of split spruce and birch logs
(squarish, uneven, a few with bark), held by four tarred stakes. A scrap of grey tarp on top. Parts: Logs, Stakes, Tarp.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, np, fbm, finish, mat_image, mat_plain, rbox, timber_tex, save_rgb
OUT, FONT = K.args(); K.begin(OUT, FONT)
r = random.Random(1998)
TEX = os.path.join(OUT, "tex_logs.png")
timber_tex(TEX, (0.30, 0.23, 0.16), (0.62, 0.52, 0.38), freq=14.0)
a = np.asarray(__import__("PIL.Image", fromlist=["Image"]).open(TEX).convert("RGB"), np.float32) / 255.0
a *= (0.8 + 0.35 * fbm(512, (3, 8, 24), [1, .6, .4]))[..., None]
save_rgb(TEX, np.clip(a, 0, 1))
M_L = mat_image("Logs", TEX, 0.92); M_S = mat_plain("TarredStake", (0.07, 0.06, 0.055), 0.85, 0.0); M_T = mat_plain("Tarp", (0.22, 0.25, 0.27), 0.95, 0.0)
L, D, H = 1.5, 0.45, 0.95
bm = bmesh.new()
x = -L / 2 + 0.06
for course in range(5):
    y = 0.07 + course * 0.17
    x = -L / 2 + 0.06 + r.uniform(0, 0.04)
    while x < L / 2 - 0.08:
        w = r.uniform(0.09, 0.15); h = r.uniform(0.1, 0.16)
        for zz in (-D / 2 + 0.09, 0.0, D / 2 - 0.09):
            rbox(bm, x + w / 2 + r.uniform(-0.01, 0.01), y + r.uniform(-0.01, 0.015), zz + r.uniform(-0.015, 0.015),
                 w, h, 0.14, r, yaw=r.uniform(-0.06, 0.06), roll=r.uniform(-0.05, 0.05), tile=2.0)
        x += w + 0.01
finish("Logs", bm, M_L)
bm = bmesh.new()
for sx in (-1, 1):
    for sz in (-1, 1):
        rbox(bm, sx * (L / 2 + 0.03), 0.5, sz * (D / 2 + 0.04), 0.07, 1.0, 0.07, r, roll=sx * 0.03, tile=2.0)
finish("Stakes", bm, M_S)
bm = bmesh.new()
NX, NZ = 9, 5                                    # grey tarp slung over the top course, front lip hanging down
grid = []
for i in range(NX + 1):
    row = []
    for j in range(NZ + 1):
        u = i / NX; v = j / NZ
        x = -0.72 + 1.2 * u
        z = -0.27 + 0.62 * v
        y = H + 0.02 + 0.02 * math.sin(u * 11 + v * 3)
        if v > 0.8:
            y -= 0.28 * ((v - 0.8) / 0.2) ** 1.5
            z += 0.04 * ((v - 0.8) / 0.2)
        row.append(bm.verts.new((x, y, z)))
    grid.append(row)
for i in range(NX):
    for j in range(NZ):
        bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
finish("Tarp", bm, M_T, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("woodpile")
