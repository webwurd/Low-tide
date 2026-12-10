"""Wind-flagged Maine coast spruce: spruce_1 (7.5 m), spruce_2 (9 m), spruce_3 (6 m).

Origin and size match the factory spruce (trunk base at y = -0.3, up +Y, leaning a little to -x).
Design: a strict, readable structure with no per-branch randomness.
  * Whorls spaced by a smooth curve, azimuth advanced by the golden angle per whorl so coverage is even.
  * Branch length from a smooth conic profile; wind (from +x) shortens windward branches with a smooth
    function of azimuth and removes the lowest windward limbs (flagging).
  * Each branch is a feathered spray: an arched spine, a ridged top surface with pointed fingers swept
    forward and down, and a dark belly. Tips are warm and light, the inside is cool and dark.
Colour is a flat painted base times vertex colour (existing spruce convention: tint x height AO, 0.55 at
the ground rising to 1 at 80% of the height). No sway shader existed on the old spruce, so none here.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, Image, np, finish, mat_image

#   h: height, lean: trunk lean scale, whorls: count, base_n/top_n: branches per whorl at the bottom/top,
#   len: max branch length as a fraction of height, flag: strength of the wind flagging, s: tiny variation seed
VARIANTS = {
    1: dict(seed=11, h=7.5, lean=1.0, whorls=19, base_n=6, top_n=3, len=0.25, flag=0.40, low=0.12),
    2: dict(seed=22, h=9.0, lean=0.7, whorls=17, base_n=6, top_n=3, len=0.21, flag=0.45, low=0.17),
    3: dict(seed=33, h=6.0, lean=1.7, whorls=12, base_n=5, top_n=3, len=0.30, flag=0.75, low=0.09),
}
UP = np.array([0.0, 1.0, 0.0])

def lerp(a, b, t): return a + (b - a) * t
def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def flat(path, rgb): Image.new("RGB", (8, 8), rgb).save(path)

class Mesh:
    """Vertex + colour accumulator over a bmesh; faces are wound to face `ref`."""
    def __init__(self): self.bm = bmesh.new(); self.col = []
    def v(self, p, c):
        self.bm.verts.new(tuple(float(x) for x in p)); self.col.append(np.clip(c, 0, 1)); return len(self.col) - 1
    def tri(self, a, b, c, ref):
        self.bm.verts.ensure_lookup_table(); V = self.bm.verts
        n = np.cross(np.array(V[b].co) - np.array(V[a].co), np.array(V[c].co) - np.array(V[a].co))
        if np.dot(n, ref) < 0: b, c = c, b
        try: self.bm.faces.new((V[a], V[b], V[c]))
        except ValueError: pass

def build(index):
    v = VARIANTS[index]; name = "spruce_%d" % index; H = v["h"]
    out, _ = K.args()
    K.begin(out, None, seed=v["seed"])
    rnd = np.random.default_rng(v["seed"])
    t_need = os.path.join(out, name + "_tex_needle.png"); flat(t_need, (72, 108, 92))
    t_bark = os.path.join(out, name + "_tex_bark.png"); flat(t_bark, (58, 50, 48))
    m_need = mat_image("Needles", t_need, rough=0.95, vcol="Col")
    m_bark = mat_image("Bark", t_bark, rough=0.95, vcol="Col")

    lean = np.array([-0.05, 0.0, -0.015]) * v["lean"]
    def trunk_at(y):
        return np.array([lean[0] * y + 0.08 * math.sin(y * 0.5 + v["seed"]) * (y / H), y, lean[2] * y])
    def ao(y): return lerp(0.55, 1.0, min(1.0, max(0.0, (y + 0.3) / (H * 0.8))))

    # ---------------------------------------------------------- trunk
    T = Mesh(); seg = 6; rings = []
    for y in np.linspace(-0.3, H * 0.97, 9):
        r = 0.135 * H / 7.5 * (1 - 0.9 * (y + 0.3) / (H + 0.3)) + 0.015
        c0 = trunk_at(y)
        rings.append([T.v(c0 + np.array([math.cos(a) * r, 0, math.sin(a) * r]), np.array([0.85, 0.82, 0.85]) * ao(y))
                      for a in (2 * math.pi * k / seg + 0.3 for k in range(seg))])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            T.tri(a[k], a[k2], b[k2], np.zeros(3)); T.tri(a[k], b[k2], b[k], np.zeros(3))
    # outward-facing winding for the tube: reference is the radial direction
    T.bm.faces.ensure_lookup_table()
    for f in T.bm.faces: T.bm.faces.remove(f)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            for tri in ((a[k], a[k2], b[k2]), (a[k], b[k2], b[k])):
                cen = sum(np.array(T.bm.verts[i].co) for i in tri) / 3
                ctr = trunk_at(cen[1]); rad = cen - ctr; rad[1] = 0
                T.tri(*tri, rad)

    # ---------------------------------------------------------- foliage
    N = Mesh()
    WIND = 0.0                    # wind blows from +x (azimuth 0)
    PROF = [0.9, 1.0, 0.7, 0.2]
    TS = [0.2, 0.5, 0.78, 1.0]

    def spray(base, az, L, W, f, shade, drop_k):
        d = np.array([math.cos(az), 0.0, math.sin(az)]); side = np.array([-d[2], 0.0, d[0]])
        def spine(t):
            y = -drop_k * L * t + 0.42 * L * t ** 3
            return base + d * L * t + np.array([0, y, 0])
        S = [spine(t) + UP * W * 0.10 for t in TS]
        sid = []
        # Per side: notches N_k (inset) and finger tips T_k between consecutive notches.
        verts_top = {}; verts_bot = {}
        def col(kind, k, bottom):
            tip = {"S": 0.45, "N": 0.65, "T": 1.0}[kind]
            tt = TS[min(k, 3)]
            c = np.array([lerp(0.80, 1.0, tip * (0.4 + 0.6 * tt)), lerp(0.80, 1.0, tip * (0.4 + 0.6 * tt)), lerp(0.80, 0.78, tip)])
            c = c * ao(S[min(k, 3)][1]) * shade
            return c * (np.array([0.62, 0.68, 0.74]) if bottom else 1.0)
        for bottom in (False, True):
            dz = UP * (-W * 0.05 if bottom else 0.0)
            store = verts_bot if bottom else verts_top
            for k in range(4): store[("S", k)] = N.v(S[k] + dz, col("S", k, bottom))
            for sgn in (-1, 1):
                for k in range(4):
                    w = W * PROF[k]
                    store[("N", sgn, k)] = N.v(S[k] + side * sgn * w * 0.30 + UP * w * 0.02 + dz, col("N", k, bottom))
                for k in range(3):
                    w = W * PROF[k] * 0.5 + W * PROF[k + 1] * 0.5
                    mid = (S[k] + S[k + 1]) / 2
                    store[("T", sgn, k)] = N.v(mid + side * sgn * w * 0.9 + d * w * 0.95 - UP * w * 0.26 + dz, col("T", k, bottom))
            apex = S[3] + d * L * 0.10 - UP * W * 0.10 + dz
            store["A"] = N.v(apex, col("T", 3, bottom))
        for bottom in (False, True):
            st = verts_bot if bottom else verts_top
            ref = -UP if bottom else UP
            for sgn in (-1, 1):
                for k in range(3):
                    a, b = st[("S", k)], st[("S", k + 1)]
                    n0, n1, tp = st[("N", sgn, k)], st[("N", sgn, k + 1)], st[("T", sgn, k)]
                    N.tri(a, b, n1, ref); N.tri(a, n1, n0, ref)
                    N.tri(n0, n1, tp, ref)
                N.tri(st[("S", 3)], st[("N", sgn, 3)], st["A"], ref)

    # whorls
    ys = [lerp(H * v["low"], H * 0.94, (i / (v["whorls"] - 1)) ** 0.92) for i in range(v["whorls"])]
    for i, y in enumerate(ys):
        f = i / (v["whorls"] - 1)
        n = int(round(lerp(v["base_n"], v["top_n"], sstep(0.05, 0.95, f))))
        Lmax = H * v["len"] * (1 - f) ** 0.95 + H * 0.035
        az0 = math.radians(137.5) * i
        for k in range(n):
            az = az0 + 2 * math.pi * k / n + rnd.uniform(-0.05, 0.05)
            cx = math.cos(az - WIND)
            wind = sstep(-0.1, 0.95, cx)
            if cx > 0.7 and f < 0.2: continue                        # windward lower limbs are gone
            L = Lmax * (1 - v["flag"] * wind) * rnd.uniform(0.96, 1.04) * (1 + 0.10 * max(0, -cx))
            W = L * 0.48 + 0.05
            spray(trunk_at(y), az, L, W, f, 1.0 - 0.06 * (1 - f), lerp(0.30, 0.18, f) + 0.06 * wind)
    # leader: a short upright feathered tip
    top = trunk_at(H * 0.95)
    for k in range(3):
        az = 2 * math.pi * k / 3 + 0.5
        spray(top - np.array([0, 0.25, 0]), az, H * 0.05, H * 0.02, 1.0, 1.0, -0.5)
    N.tri  # noqa

    # ---------------------------------------------------------- dead stubs (leeward, regular)
    for i, (y, az) in enumerate([(0.55, 2.7), (1.05, 3.6), (1.5, 2.2), (2.0, 4.0)]):
        if y > H * 0.3: continue
        d = np.array([math.cos(az), -0.14, math.sin(az)]); b = trunk_at(y)
        sd = np.array([-d[2], 0, d[0]]); r = 0.03 * H / 7.5; ln = 0.45 + 0.1 * (i % 2)
        p0 = [b + sd * r, b - sd * r, b + UP * r]; p1 = [b + d * ln + sd * r * .4, b + d * ln - sd * r * .4, b + d * ln + UP * r * .4]
        i0 = [T.v(p, np.array([0.6, 0.6, 0.62])) for p in p0]; i1 = [T.v(p, np.array([0.72, 0.72, 0.75])) for p in p1]
        T.bm.verts.ensure_lookup_table()
        for j in range(3):
            j2 = (j + 1) % 3
            mid = (np.array(T.bm.verts[i0[j]].co) + np.array(T.bm.verts[i0[j2]].co)) / 2 - b
            T.tri(i0[j], i0[j2], i1[j2], mid); T.tri(i0[j], i1[j2], i1[j], mid)

    def make(M, nm, mat):
        bm = M.bm; uv = bm.loops.layers.uv.verify(); lay = bm.loops.layers.float_color.new("Col")
        bm.verts.ensure_lookup_table()
        for f in bm.faces:
            for l in f.loops:
                c = M.col[l.vert.index]; l[lay] = (c[0], c[1], c[2], 1.0); l[uv].uv = (0.5, 0.5)
        ob = finish(nm, bm, mat, smooth=True)
        for a in list(ob.data.color_attributes):
            if a.name != "Col": ob.data.color_attributes.remove(a)
        ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
        return ob
    o1 = make(T, "Trunk", m_bark); o2 = make(N, "Needles", m_need)
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    o1.select_set(True); o2.select_set(True); bpy.context.view_layer.objects.active = o1
    bpy.ops.object.join(); bpy.context.active_object.name = name
    K.export_glb(name)
