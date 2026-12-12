"""Hero spruces spruce_1 (7.5 m), spruce_2 (9 m), spruce_3 (6 m), built by hand-written Blender script as stylised bough clumps.

A tapered, slightly bent trunk with grey dead stubs on the sheltered lower side, and whorls of branches. Each branch is a
curved bough card carrying the painted needle texture (assets/textures/spruce_needles.png, tools/blender/spruce_card.py)
plus two smaller side boughs, so the crown is built from many soft clumps with a strong tiered silhouette, not from a few
big leaves. Wind blows from +x: boughs on that side are short, the lowest windward limbs are gone, the crown skews to leeward.
Order is deterministic (golden angle per whorl); only a few percent of variation per bough.
Surfaces: Leaves (tools/vegetation_assets.gd gives it the foliage shader and the needle card) and Bark (painterly bark).
Origin: trunk base at y = -0.3, like the factory spruce.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, np, finish, mat_plain
import bpy

VARIANTS = {
    1: dict(seed=11, h=7.5, lean=1.0, whorls=16, per=5, len=0.30, flag=0.50, low=0.13),
    2: dict(seed=22, h=9.0, lean=0.7, whorls=19, per=5, len=0.24, flag=0.40, low=0.16),
    3: dict(seed=33, h=6.0, lean=1.6, whorls=13, per=5, len=0.34, flag=0.62, low=0.10),
}
UP = np.array([0.0, 1.0, 0.0])
def lerp(a, b, t): return a + (b - a) * t
def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def build(index):
    v = VARIANTS[index]; name = "spruce_%d" % index; H = v["h"]
    out, _ = K.args(); K.begin(out, None, seed=v["seed"])
    rnd = np.random.default_rng(v["seed"])
    lean = np.array([-0.05, 0.0, -0.015]) * v["lean"]
    def trunk_at(y): return lean * y + np.array([0.0, y, 0.0]) + np.array([0.08 * math.sin(y * 0.5 + v["seed"]) * (y / H), 0, 0])

    # ---------------------------------------------------------- trunk and stubs
    bt = bmesh.new(); seg = 7; rings = []
    for y in np.linspace(-0.3, H * 0.97, 9):
        r = 0.15 * H / 7.5 * (1 - 0.88 * (y + 0.3) / (H + 0.3)) + 0.015; c0 = trunk_at(y)
        rings.append([bt.verts.new(tuple(c0 + np.array([math.cos(a) * r, 0, math.sin(a) * r]))) for a in (2 * math.pi * k / seg for k in range(seg))])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg; bt.faces.new((a[k2], a[k], b[k], b[k2]))
    bt.faces.new(rings[0][::-1]); bt.faces.new(rings[-1])
    for (y, az) in [(0.6, 2.7), (1.1, 3.6), (1.6, 2.2), (2.2, 4.0), (2.8, 3.1)]:
        if y > H * 0.34: continue
        d = np.array([math.cos(az), -0.14, math.sin(az)]); b = trunk_at(y); sd = np.array([-d[2], 0, d[0]]); r = 0.03 * H / 7.5; ln = 0.5
        p0 = [bt.verts.new(tuple(b + sd * r)), bt.verts.new(tuple(b - sd * r)), bt.verts.new(tuple(b + UP * r))]
        p1 = [bt.verts.new(tuple(b + d * ln + sd * r * .4)), bt.verts.new(tuple(b + d * ln - sd * r * .4)), bt.verts.new(tuple(b + d * ln + UP * r * .4))]
        for i in range(3):
            j = (i + 1) % 3; bt.faces.new((p0[i], p0[j], p1[j], p1[i]))
    bmesh.ops.recalc_face_normals(bt, faces=bt.faces)

    # ---------------------------------------------------------- foliage
    bn = bmesh.new(); uvl = bn.loops.layers.uv.verify()
    def bough(base, d, length, width, droop, roof):
        """A curved card from `base` along horizontal direction d: 4 rings x (left, ridge, right); v = 0 at the base, 1 at the tip."""
        side = np.array([-d[2], 0.0, d[0]]); rows = []
        for j in range(5):
            t = j / 4
            c = base + d * length * t + np.array([0, -droop * length * t + 0.40 * length * t ** 3, 0])
            w = width * 0.5
            rows.append((c - side * w - UP * w * roof, c + UP * w * roof * 0.35, c + side * w - UP * w * roof, t))
        vs = [[bn.verts.new(tuple(p)) for p in row[:3]] for row in rows]
        for j in range(4):
            for k in range(2):
                f = bn.faces.new((vs[j][k], vs[j][k + 1], vs[j + 1][k + 1], vs[j + 1][k]))
                for l in f.loops:
                    jj = [vs[j], vs[j + 1]]; rj = 0 if l.vert in vs[j] else 1
                    kk = vs[j + rj].index(l.vert) if l.vert in vs[j + rj] else 0
                    l[uvl].uv = (0.5 * kk, (j + rj) / 4)
    for i in range(v["whorls"]):
        f = i / (v["whorls"] - 1)
        y = lerp(H * v["low"], H * 0.94, f ** 0.92)
        Lmax = H * v["len"] * (1 - f) ** 0.92 + H * 0.035
        n = v["per"] if f < 0.82 else 3
        az0 = math.radians(137.5) * i
        for k in range(n):
            az = az0 + 2 * math.pi * k / n + rnd.uniform(-0.06, 0.06)
            cx = math.cos(az); wind = sstep(-0.1, 0.95, cx)
            if cx > 0.62 and f < 0.22: continue
            L = Lmax * (1 - v["flag"] * wind) * rnd.uniform(0.96, 1.05) * (1 + 0.10 * max(0.0, -cx))
            d = np.array([cx, 0.0, math.sin(az)]); base = trunk_at(y + rnd.uniform(-0.1, 0.1))
            droop = lerp(0.30, 0.18, f) + 0.06 * wind
            bough(base, d, L, L * 0.62, droop, 0.20)
            for sgn in (-1, 1):                               # two side boughs, angled out, shorter
                a2 = az + sgn * 0.62
                d2 = np.array([math.cos(a2), 0.0, math.sin(a2)])
                bough(base + d * L * 0.30, d2, L * 0.62, L * 0.40, droop + 0.04, 0.2)
    top = trunk_at(H * 0.95)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5; d = np.array([math.cos(a), 0, math.sin(a)])
        bough(top - np.array([0, 0.3, 0]), d, H * 0.06, H * 0.035, -0.5, 0.2)

    leaf = mat_plain("Leaves", (0.2, 0.3, 0.25), 0.95, 0.0); bark = mat_plain("Bark", (0.2, 0.17, 0.15), 0.95, 0.0)
    o1 = finish("Trunk", bt, bark, smooth=False); o2 = finish("Leaves", bn, leaf, smooth=True)
    bpy.ops.object.select_all(action="DESELECT")
    o1.select_set(True); o2.select_set(True); bpy.context.view_layer.objects.active = o1
    bpy.ops.object.join(); bpy.context.active_object.name = name
    K.export_glb(name)
