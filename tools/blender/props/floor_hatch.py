"""Lantern-room floor hatch (replaces the factory 'floor_hatch'): an iron-plated trap cover in a timber coaming,
hinge straps, a recessed ring pull, corner bolts and two brass safety hoops.

    python tools/blender/props/floor_hatch.py -- <outdir> [font.ttf]

Origin: centre of the hatch on the floor (top of the coaming at y = 0.04), 1.1 m square, like the factory model.
The two hoops stand at x = +-0.4 and reach about 0.95 m. The Cover is its own node (pivot on the hinge edge, z = -0.45).
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, np, fbm, Image, box, cyl, tube, torus, uv_box, finish, mat_image, mat_plain

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TW, TP, TB = (os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "plate", "brass"))
K.tex_wood(TW, (0.20, 0.15, 0.11), (0.33, 0.25, 0.18), 7, scuff=0.15, worn=(0.50, 0.40, 0.30))

def save_plate(path, size=512):
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    col = np.array([0.07, 0.075, 0.08])[None, None] * (0.8 + 0.6 * n)[..., None]
    rust = fbm(size, (4, 8, 18), [1, .6, .4]) > 0.7
    col[rust] = col[rust] * 0.35 + np.array([0.24, 0.11, 0.06]) * 0.65
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    seam = (abs((xx % (size / 2)) - 2) < 2.5) | (abs((yy % (size / 2)) - 2) < 2.5)          # riveted plate joints
    col[seam] *= 0.55
    for gx in range(1, 16):                                                                   # rivet rows along the joints
        for gy in (0, size // 2):
            r = 3
            col[max(gy - r, 0):gy + r, int(gx * size / 16) - r:int(gx * size / 16) + r] *= 1.5
    col[rng.random((size, size)) > 0.998] = np.array([0.38, 0.35, 0.30])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_brass(path, size=256):
    n = fbm(size, (3, 6, 12, 24), [1, .7, .5, .3])
    col = np.array([0.46, 0.34, 0.15]) + np.array([0.30, 0.24, 0.12]) * n[..., None]
    t = fbm(size, (2, 5), [1, .5]) > 0.65
    col[t] *= np.array([0.7, 0.8, 0.62])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
save_plate(TP); save_brass(TB)
M_WOOD = mat_image("CoamingTimber", TW, 0.8)
M_PLATE = mat_image("PlateIron", TP, 0.6, 0.25)
M_BRASS = mat_image("WornBrass", TB, 0.4, 0.5)
M_IRON = mat_plain("StrapIron", (0.05, 0.05, 0.05), 0.55, 0.3)

# coaming: four boards around the opening, proud of the floor
bm = bmesh.new()
box(bm, 0, 0.012, -0.5, 1.1, 0.056, 0.10); box(bm, 0, 0.012, 0.5, 1.1, 0.056, 0.10)
box(bm, -0.5, 0.012, 0, 0.10, 0.056, 0.90); box(bm, 0.5, 0.012, 0, 0.10, 0.056, 0.90)
uv_box(bm, 1.5)
finish("Coaming", bm, M_WOOD, bevel=0.006)

# cover: riveted iron plate, slightly proud, with a recessed ring pull and a chamfered edge
bm = bmesh.new()
box(bm, 0, 0.040, 0, 0.90, 0.016, 0.90)
uv_box(bm, 1.0)
finish("Cover", bm, M_PLATE, bevel=0.004, pivot=(0, 0.04, -0.45))

bm = bmesh.new()
tr = bmesh.new(); torus(tr, 0.05, 0.007, 0.0, 20, 5)
m = {v: bm.verts.new((v.co.x, 0.058 + v.co.z, v.co.y + 0.28)) for v in tr.verts}
for f in tr.faces:
    bm.faces.new([m[v] for v in f.verts])
tr.free()
box(bm, 0, 0.052, 0.31, 0.04, 0.006, 0.012)                          # ring staple
finish("RingPull", bm, M_IRON, smooth=True)

# hinge straps on the -z edge and corner bolts
bm = bmesh.new()
for x in (-0.28, 0.0, 0.28):
    box(bm, x, 0.052, -0.38, 0.08, 0.008, 0.30)
    box(bm, x, 0.052, -0.46, 0.04, 0.012, 0.04)                       # hinge knuckle
uv_box(bm, 2.0)
finish("Straps", bm, M_IRON, bevel=0.002)

# safety hoops: brass tube from a floor flange, up, over and back down
bm = bmesh.new()
for sx in (-1, 1):
    pts = [(sx * 0.40, 0.04, 0.42), (sx * 0.40, 0.45, 0.44), (sx * 0.40, 0.80, 0.42), (sx * 0.40, 0.93, 0.36),
           (sx * 0.40, 0.95, 0.28), (sx * 0.40, 0.90, 0.20)]
    tube(bm, pts, 0.022, 7)
    fl = bmesh.new(); cyl(fl, 0, 0, 0.0, 0.018, 0.06, 12)
    m = {v: bm.verts.new((sx * 0.40 + v.co.x, 0.04 + v.co.z, 0.42 + v.co.y)) for v in fl.verts}
    for f in fl.faces:
        bm.faces.new([m[v] for v in f.verts])
    fl.free()
uv_box(bm, 2.0)
finish("Hoops", bm, M_BRASS, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("floor_hatch")
