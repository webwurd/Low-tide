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
    1: dict(seed=11, h=7.5, lean=1.0, whorls=19, base_n=6, top_n=3, len=0.30, flag=0.40, low=0.12),
    2: dict(seed=22, h=9.0, lean=0.7, whorls=17, base_n=6, top_n=3, len=0.25, flag=0.45, low=0.17),
    3: dict(seed=33, h=6.0, lean=1.7, whorls=12, base_n=5, top_n=3, len=0.36, flag=0.75, low=0.09),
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

    # ---------------------------------------------------------- foliage: stacked scalloped skirts
    N = Mesh()
    def skirt(y, R_of, f, shade, nf, az0, centre, drop_k):
        """One tier: nf drooping fingers around the trunk, radius R_of(azimuth), centred on `centre`."""
        az = [az0 + 2 * math.pi * i / nf for i in range(nf)]
        def P(a, rr, yy): return centre + np.array([math.cos(a) * rr, yy, math.sin(a) * rr])
        def colr(k, bottom):
            c = {"in": (0.62, 0.74, 0.74), "n": (0.82, 0.92, 0.82), "m": (0.92, 1.0, 0.86), "t": (1.0, 1.0, 0.78)}[k]
            return np.array(c) * ao(y) * shade * (np.array([0.62, 0.68, 0.74]) if bottom else 1.0)
        for bottom in (False, True):
            ref = -UP if bottom else UP
            dz = -0.05 * R_of(0) * 0 if not bottom else 0
            tips = []; notch = []; ridge = []; inner = []
            for i, a in enumerate(az):
                R = R_of(a) * (1.0 if i % 2 == 0 else 0.84)      # alternating long and short fingers
                inner.append(N.v(P(a, R * 0.16, 0.10 * R), colr("in", bottom)))
                ridge.append(N.v(P(a, R * 0.58, 0.06 * R - drop_k * R * 0.35 + (-0.04 * R if bottom else 0)), colr("m", bottom)))
                tips.append(N.v(P(a, R, -drop_k * R - (0.03 * R if bottom else 0)), colr("t", bottom)))
            for i, a in enumerate(az):
                a2 = az[(i + 1) % nf]; am = (a + (a2 if a2 > a else a2 + 2 * math.pi)) / 2
                Rn = (R_of(a) + R_of(a2)) / 2 * 0.92
                notch.append(N.v(P(am, Rn * 0.62, 0.02 * Rn - drop_k * Rn * 0.22 + (-0.04 * Rn if bottom else 0)), colr("n", bottom)))
            for i in range(nf):
                j = (i + 1) % nf; pn = notch[i - 1]
                N.tri(pn, tips[i], ridge[i], ref); N.tri(tips[i], notch[i], ridge[i], ref)
                N.tri(inner[i], pn, ridge[i], ref); N.tri(inner[i], ridge[i], notch[i], ref)
                N.tri(inner[i], notch[i], inner[j], ref)
            # close the middle
            if not bottom:
                for i in range(1, nf - 1): N.tri(inner[0], inner[i], inner[i + 1], ref)
            else:
                for i in range(1, nf - 1): N.tri(inner[0], inner[i], inner[i + 1], ref)

    # whorls (tiers): golden-angle rotation, smooth conic radius, windward side held in by a smooth function
    for i in range(v["whorls"]):
        f = i / (v["whorls"] - 1)
        y = lerp(H * v["low"], H * 0.95, f ** 0.92)
        R0 = H * v["len"] * (1 - f) ** 0.9 + H * 0.03
        nf = 10 if f < 0.5 else (8 if f < 0.8 else 6)
        centre = trunk_at(y) + np.array([-v["flag"] * 0.22 * R0, 0, 0])      # crown skewed to leeward
        def R_of(a, R0=R0, f=f):
            cx = math.cos(a)
            return R0 * (1 - v["flag"] * sstep(-0.2, 0.9, cx)) * (1 + 0.08 * math.sin(3 * a + f * 6))
        az0 = math.radians(137.5) * i
        skirt(y, R_of, f, 1.0 - 0.14 * (i % 2) - 0.05 * (1 - f), nf, az0, centre, lerp(0.34, 0.24, f))
        # a second, shorter row between the fingers of the first fills the tier out
        skirt(y - H * 0.02, lambda a, R_of=R_of: R_of(a) * 0.80, f, 0.92, nf, az0 + math.pi / nf, centre, lerp(0.40, 0.30, f))
    # leader
    skirt(H * 0.955, lambda a: H * 0.035, 1.0, 1.0, 5, 0.3, trunk_at(H * 0.955), 1.1)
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
