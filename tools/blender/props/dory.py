"""Upturned clinker dory, resting on the shore (new shore clutter).

    python tools/blender/props/dory.py -- <outdir> [font.ttf]

Origin: floor, centre of the hull, bow towards +X, keel up. 4.3 m long, 1.4 m beam, 0.6 m to the keel. Four lapped strakes a side in faded
sea-green paint chipped to grey wood, cross-planked bottom, a transom, stem, keel batten, gunwale rails, two thwarts and a pair of oars
leaning against the stern end. Parts: Strakes, Bottom, Frame (stem, transom, keel, rails, thwarts), Oars.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, np, fbm, finish, mat_image, mat_plain, timber, timber_tex, save_rgb

OUT, FONT = K.args(); K.begin(OUT, FONT)
r = random.Random(1998)
PI = math.pi; TAU = 2 * PI
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("paint", "wood")}
timber_tex(TEX["wood"], (0.24, 0.21, 0.18), (0.46, 0.42, 0.36), freq=16.0)
wd = np.asarray(Image.open(TEX["wood"]).convert("RGB"), np.float32) / 255.0 if False else None
from PIL import Image
wd = np.asarray(Image.open(TEX["wood"]).convert("RGB"), np.float32) / 255.0
n = 512
f = fbm(n, (3, 6, 12, 24), [1, .7, .5, .3]); f = (f - f.min()) / (f.max() - f.min())
paint = np.array((0.34, 0.46, 0.40))[None, None] * (0.72 + 0.5 * f[..., None])
ch = fbm(n, (24, 48, 96, 192), [1, .9, .6, .4]); ch = (ch - ch.min()) / (ch.max() - ch.min())
paint = np.where((ch > 0.78)[..., None], wd * 0.9, paint)
paint = np.where((ch > 0.90)[..., None], np.array((0.2, 0.18, 0.16))[None, None], paint)
save_rgb(TEX["paint"], np.clip(paint, 0, 1))
M_P = mat_image("DoryPaint", TEX["paint"], 0.8); M_W = mat_image("DoryWood", TEX["wood"], 0.9)

def wg(x):           # half-width at the gunwale
    t = (x - 0.15) / 2.1
    return 0.7 * math.sqrt(max(0.0, 1 - t * t)) ** 0.9 if -1.0 < t < 1.0 else 0.0
X0, X1 = -1.95, 2.18
def pt(x, t, s):     # t: 0 bottom edge .. 1 gunwale; s = +1/-1 side
    w = wg(x); wb = 0.42 * w
    y = 0.58 - 0.54 * t - 0.05 * (x / 2.1) ** 2 * 0.0
    return Vector((x, y, s * (wb + (w - wb) * t)))
def member(bm, a, b, w, t, up=(0, 1, 0), tile=2.0):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    if L < 1e-4: return
    z = d.normalized(); u = Vector(up) if abs(z.dot(Vector(up))) < 0.95 else Vector((1, 0, 0))
    x = u.cross(z).normalized(); y = z.cross(x)
    m = Matrix(((x.x * w, y.x * t, z.x * L, (a.x + b.x) / 2), (x.y * w, y.y * t, z.y * L, (a.y + b.y) / 2), (x.z * w, y.z * t, z.z * L, (a.z + b.z) / 2), (0, 0, 0, 1)))
    timber(bm, m, (w, t, L), r, tile)

bm = bmesh.new()                                         # lapped side strakes
NSEG = 14
for s in (-1, 1):
    for k in range(4):
        t0 = k / 4 - 0.01; t1 = (k + 1) / 4 + 0.03
        for i in range(NSEG):
            xa = X0 + (X1 - X0) * i / NSEG; xb = X0 + (X1 - X0) * (i + 1) / NSEG
            a = (pt(xa, t0, s) + pt(xa, t1, s)) / 2; b = (pt(xb, t0, s) + pt(xb, t1, s)) / 2
            wide = (pt(xa, t0, s) - pt(xa, t1, s)).length
            if wg(xa) < 0.02 or wg(xb) < 0.02: continue
            out = Vector((0, 0.35, s)).normalized()
            # plank spans between the two edge lines; thickness along the outward normal
            d = b - a; Lm = d.length
            z_ = d.normalized(); y_ = (out - z_ * out.dot(z_)).normalized(); x_ = y_.cross(z_)
            # width direction is the strake slope across (edge to edge)
            edge = (pt(xa, t1, s) - pt(xa, t0, s)).normalized()
            y2 = z_.cross(edge).normalized() * (1 if z_.cross(edge).dot(out) > 0 else -1)
            m = Matrix(((edge.x * wide, y2.x * 0.028, z_.x * (Lm + 0.01), (a.x + b.x) / 2), (edge.y * wide, y2.y * 0.028, z_.y * (Lm + 0.01), (a.y + b.y) / 2),
                        (edge.z * wide, y2.z * 0.028, z_.z * (Lm + 0.01), (a.z + b.z) / 2), (0, 0, 0, 1)))
            timber(bm, m, (wide, 0.028, Lm + 0.01), r, 1.6)
finish("Strakes", bm, M_P)

bm = bmesh.new()                                         # cross-planked bottom (keel up, so these are the "floor" seen from above)
x = X0 + 0.08
while x < X1 - 0.1:
    w = wg(x) * 0.42 * 2 - 0.02
    if w > 0.05:
        member(bm, (x, 0.605, -w / 2), (x, 0.605, w / 2), 0.2, 0.03, up=(0, 1, 0), tile=1.4)
    x += 0.215
finish("Bottom", bm, M_P)

bm = bmesh.new()
member(bm, (X0 + 0.0, 0.645, 0.0), (X1 - 0.06, 0.645, 0.0), 0.07, 0.04, up=(0, 0, 1))             # keel batten (on top, boat is upside down)
for s in (-1, 1):                                                                                   # gunwale rails
    for i in range(NSEG):
        xa = X0 + (X1 - X0) * i / NSEG; xb = X0 + (X1 - X0) * (i + 1) / NSEG
        if wg(xa) < 0.02 or wg(xb) < 0.02: continue
        member(bm, pt(xa, 1.0, s) + Vector((0, 0.01, 0)), pt(xb, 1.0, s) + Vector((0, 0.01, 0)), 0.05, 0.045, up=(0, 1, 0))
# stem post at the bow and the transom at the stern
sa = pt(X1 - 0.05, 0.0, 1) * Vector((1, 1, 0)); 
member(bm, (X1 - 0.02, 0.62, 0), (X1 + 0.04, 0.1, 0), 0.06, 0.07, up=(0, 0, 1))
w = wg(X0 + 0.05) + 0.0
member(bm, (X0, 0.58, -0.36), (X0, 0.06, -0.62), 0.04, 0.05, up=(1, 0, 0))
member(bm, (X0, 0.58, 0.36), (X0, 0.06, 0.62), 0.04, 0.05, up=(1, 0, 0))
for k in range(5):
    y = 0.12 + k * 0.09
    half = 0.4 + (0.62 - 0.4) * (0.58 - y) / 0.52 - 0.0
    member(bm, (X0 - 0.01, y, -half), (X0 - 0.01, y, half), 0.085, 0.03, up=(1, 0, 0), tile=1.8)
for tx in (-0.6, 0.6):                                                                              # thwarts (seen across the open side)
    member(bm, (tx, 0.28, -wg(tx) * 0.8), (tx, 0.28, wg(tx) * 0.8), 0.26, 0.035, up=(0, 1, 0), tile=1.4)
finish("Frame", bm, M_W)

bm = bmesh.new()                                         # two oars leaning on the stern end
for i, (dz, lean) in enumerate(((-0.28, 0.12), (0.12, 0.2))):
    foot = Vector((X0 - 0.5 - i * 0.12, 0.0, dz)); top = foot + Vector((0.55, 1.85, 0.0)) * 0.95
    member(bm, foot, top, 0.05, 0.05, up=(0, 0, 1))
    member(bm, foot + Vector((0.0, 0.0, 0.0)), foot + Vector((-0.18, 0.12, 0.0)), 0.15, 0.025, up=(0, 0, 1))  # blade
finish("Oars", bm, M_W)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("dory")
