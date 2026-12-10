"""Keeper's sea chest (replaces the factory grey steel 'locker', which was out of place in a 1998 lantern room): a
weathered pine chest with a domed lid, iron straps, rope beckets, brass lock plate and bun feet. It still holds Walt's
last tape (the interaction is unchanged).

    python tools/blender/props/locker.py -- <outdir> [font.ttf]

Origin: centre of the floor under the chest, lid hinged at the back (-Z), front faces +Z, 0.92 m wide (x) x 0.5 m deep x
0.52 m tall to the crown of the lid. The Lid is its own node (pivot on the hinge) so it can open.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, box, cyl, tube, uv_box, finish, mat_image, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT)
rng = K.rng
TP, TI, TB, TR = (os.path.join(OUT, f"tex_{k}.png") for k in ("paint", "iron", "brass", "rope"))
def paint(path, size=512):
    """Faded sea-chest blue-green over pine, scuffed to bare wood at the edges, vertical grain."""
    xs = np.linspace(0, 1, size)[None, :].repeat(size, 0)
    n_low = fbm(size, (2, 3, 5)); fine = fbm(size, (32, 64, 128), [1, .6, .4])
    g = np.sin((xs * 16 + n_low * 8.0) * math.pi) * 0.5 + 0.5
    col = np.array([0.20, 0.30, 0.30])[None, None] * (0.80 + 0.2 * g * 0.5 + 0.3 * fine * 0.4)[..., None]
    wear = (fbm(size, (6, 14, 32, 64), [1, .8, .6, .4]) > 0.80)
    col[wear] = np.array([0.42, 0.32, 0.22]) * (0.8 + 0.4 * g[wear])[..., None]
    col *= (1 - 0.15 * np.clip((np.linspace(0, 1, size)[:, None] - 0.75) / 0.25, 0, 1))[..., None]
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
paint(TP)
n = fbm(256, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
c = np.array([0.06, 0.06, 0.065]) * (0.8 + 0.6 * n[..., None]); r = fbm(256, (4, 9, 20), [1, .6, .4]) > 0.72
c[r] = c[r] * 0.35 + np.array([0.22, 0.10, 0.05]) * 0.65
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TI)
n = fbm(256, (3, 6, 12, 24), [1, .7, .5, .3])
c = np.array([0.46, 0.34, 0.15]) + np.array([0.30, 0.24, 0.12]) * n[..., None]
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TB)
K.tex_fabric(TR, (0.58, 0.48, 0.32), 120, 0.2, stripe=((0.38, 0.30, 0.2), 18, 5))
M_P = mat_image("ChestPaint", TP, 0.8); M_I = mat_image("ChestIron", TI, 0.6, 0.25)
M_B = mat_image("LockBrass", TB, 0.4, 0.5); M_R = mat_image("Rope", TR, 0.95)

W, D = 0.92, 0.50                      # footprint (x, z)
BH = 0.36                              # top of the body
bm = bmesh.new()
box(bm, 0, (BH + 0.05) / 2, 0, W, BH - 0.05, D)                       # carcase from y 0.05 to BH
uv_box(bm, 1.6); finish("Body", bm, M_P, bevel=0.006)
bm = bmesh.new()
for sx in (-1, 1):
    for sz in (-1, 1):
        box(bm, sx * (W / 2 - 0.05), 0.025, sz * (D / 2 - 0.05), 0.07, 0.05, 0.07)   # feet
uv_box(bm, 1.6); finish("Feet", bm, M_P, bevel=0.004)

# domed lid: arc profile in (z, y), extruded along x; hinge at the back, so the pivot is (0, BH, -D/2)
bm = bmesh.new()
arc = []
for i in range(13):
    t = math.pi * i / 12.0
    arc.append((-D / 2 + (D / 2) * (1 - math.cos(t)) , BH + math.sin(t) * 0.14))
rows = []
for xx in (-W / 2, W / 2):
    rows.append([bm.verts.new((xx, y, z)) for z, y in arc])
for i in range(12):
    bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
# end caps: fan from a centre point on the lid's lower edge
for side, xx in enumerate((-W / 2, W / 2)):
    c0 = bm.verts.new((xx, BH, 0.0))
    ring = rows[side]
    for i in range(12):
        bm.faces.new((c0, ring[i], ring[i + 1]) if side else (c0, ring[i + 1], ring[i]))
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * 1.2, l.vert.co.z * 1.2 + l.vert.co.y)
finish("Lid", bm, M_P, bevel=0.004, smooth=True, pivot=(0, BH, -D / 2))
# iron straps around the lid (arc ribbons) and body (front/back/side strips)
bm = bmesh.new()
for x in (-0.3, 0.0, 0.3):
    pts = [(x, y + 0.004, z) for z, y in arc]
    tube(bm, pts, 0.014, 4)
for x in (-0.3, 0.3):
    box(bm, x, BH / 2 + 0.02, D / 2 + 0.004, 0.05, BH - 0.06, 0.008); box(bm, x, BH / 2 + 0.02, -D / 2 - 0.004, 0.05, BH - 0.06, 0.008)
box(bm, 0, 0.065, D / 2 + 0.004, W + 0.01, 0.025, 0.008); box(bm, 0, 0.065, -D / 2 - 0.004, W + 0.01, 0.025, 0.008)    # base bands
uv_box(bm, 3.0); finish("Straps", bm, M_I)
# lock plate and hasp on the front of the lid, rope beckets on the ends
bm = bmesh.new()
box(bm, 0, BH - 0.02, D / 2 + 0.010, 0.09, 0.11, 0.012)
box(bm, 0, BH - 0.045, D / 2 + 0.019, 0.018, 0.03, 0.008)
uv_box(bm, 4.0); finish("LockPlate", bm, M_B, bevel=0.002)
bm = bmesh.new()
for sx in (-1, 1):
    loop = [(sx * (W / 2 + 0.004 + 0.045 * math.sin(math.pi * i / 10)), BH - 0.07 - 0.07 * math.cos(math.pi * i / 10) + 0.0, 0.0) for i in range(11)]
    tube(bm, [(x, y + 0.0, z) for x, y, z in loop], 0.011, 5)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.y * 6, l.vert.co.x * 3)
finish("Beckets", bm, M_R, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("locker")
