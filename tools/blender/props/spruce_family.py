"""Coast spruce rebuilt from the factory spruce (tools/vegetation_assets.gd `_spruce`), which the user prefers.

Same vocabulary as the factory tree: a chunky bark trunk and stacked jagged tiers, each a cone whose rim is a
ring of drooping pointed tips with notches between them. What changes is craft only:
  * even tier spacing and tier radii from one smooth profile, golden-angle rotation per tier, a fixed tip
    count per tier (no jitter), so the rhythm is clean;
  * each tip is a two-facet blade with a raised centre ridge (the factory tip is one flat triangle);
  * dark underside under every tier so the layers read, light tips, cool inside;
  * a gentle wind flag (windward +x tips shorter, crown skewed leeward) and the factory's lean;
  * proper bark trunk and a slim leader. Same origin (trunk base y = -0.3), height and lean as the factory.
Colour: flat painted base times vertex colour (existing spruce convention: tint x height AO, 0.55 at the
ground to 1 at 80% of the height). No wind sway existed on the old spruce, so none is added.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, Image, np, finish, mat_image

#  h: height, tiers: tier count, n: tips per tier, flag: wind-flag strength, lean: trunk lean scale
VARIANTS = {
    1: dict(seed=1, h=7.5, tiers=9, n=10, flag=0.22, lean=1.0),
    2: dict(seed=2, h=9.0, tiers=10, n=10, flag=0.18, lean=0.8),
    3: dict(seed=3, h=6.0, tiers=8, n=9, flag=0.35, lean=1.5),
}
UP = np.array([0.0, 1.0, 0.0])
def lerp(a, b, t): return a + (b - a) * t
def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def flat(path, rgb): Image.new("RGB", (8, 8), rgb).save(path)

class Mesh:
    def __init__(self): self.bm = bmesh.new(); self.col = []
    def v(self, p, c):
        self.bm.verts.new(tuple(float(x) for x in p)); self.col.append(np.clip(c, 0, 1)); return len(self.col) - 1
    def tri(self, a, b, c, ref):
        self.bm.verts.ensure_lookup_table(); V = self.bm.verts
        n = np.cross(np.array(V[b].co) - np.array(V[a].co), np.array(V[c].co) - np.array(V[a].co))
        if np.dot(n, ref) < 0: b, c = c, b
        self.bm.faces.new((V[a], V[b], V[c]))

def build(index):
    v = VARIANTS[index]; name = "spruce_%d" % index; H = v["h"]
    out, _ = K.args(); K.begin(out, None, seed=v["seed"])
    t_need = os.path.join(out, name + "_tex_needle.png"); flat(t_need, (46, 70, 58))
    t_bark = os.path.join(out, name + "_tex_bark.png"); flat(t_bark, (80, 64, 54))
    m_need = mat_image("Needles", t_need, rough=0.95, vcol="Col")
    m_bark = mat_image("Bark", t_bark, rough=0.95, vcol="Col")
    lean = np.array([-0.06, 0.0, -0.02]) * v["lean"]
    def trunk_at(y): return lean * y + np.array([0.0, y, 0.0])
    def ao(y): return lerp(0.55, 1.0, min(1.0, max(0.0, (y + 0.3) / (H * 0.8))))

    # ---------------------------------------------------------------- trunk (tapered, 7 sides like the factory)
    T = Mesh(); seg = 7; rings = []
    for y in np.linspace(-0.3, H * 0.96, 8):
        r = 0.16 * H / 7.0 * (1 - 0.82 * (y + 0.3) / (H + 0.3))
        c0 = trunk_at(y)
        rings.append([T.v(c0 + np.array([math.cos(a) * r, 0, math.sin(a) * r]), np.array([0.9, 0.88, 0.9]) * ao(y))
                      for a in (2 * math.pi * k / seg for k in range(seg))])
    T.bm.verts.ensure_lookup_table()
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            for tri in ((a[k], a[k2], b[k2]), (a[k], b[k2], b[k])):
                cen = sum(np.array(T.bm.verts[i].co) for i in tri) / 3
                rad = cen - trunk_at(cen[1]); rad[1] = 0
                T.tri(*tri, rad)
    top = trunk_at(H * 0.96) + np.array([0, 0.15, 0]); tc = T.v(top, np.array([0.9, 0.9, 0.9]))
    for k in range(seg): T.tri(rings[-1][k], rings[-1][(k + 1) % seg], tc, UP)

    # ---------------------------------------------------------------- tiers
    N = Mesh()
    def tier(y, r, h, n, az0, centre, flag, shade):
        """Apex above, n drooping two-facet tips on the rim, notches between, dark underside."""
        def P(a, rad, yy): return centre + np.array([math.cos(a) * rad, yy, math.sin(a) * rad])
        step = 2 * math.pi / n
        def rr(a): return r * (1 - flag * sstep(-0.2, 0.9, math.cos(a)))
        apex_y = y + h
        col = lambda k, b: np.array({"apex": (0.62, 0.74, 0.72), "ridge": (0.88, 0.96, 0.86), "notch": (0.78, 0.88, 0.80),
                                     "tip": (1.0, 1.0, 0.80), "under": (0.36, 0.42, 0.50)}[k]) * ao(y) * shade
        ap = N.v(centre + np.array([0, apex_y, 0]), col("apex", 0))
        tips, notch, ridge = [], [], []
        for i in range(n):
            a = az0 + step * i; R = rr(a)
            ridge.append(N.v(P(a, R * 0.52, y + h * 0.20), col("ridge", 0)))
            tips.append(N.v(P(a, R, y - h * 0.38), col("tip", 0)))
            am = a + step / 2; Rm = rr(am)
            notch.append(N.v(P(am, Rm * 0.66, y + h * 0.10), col("notch", 0)))
        for i in range(n):
            pn = notch[i - 1]
            N.tri(ap, ridge[i], notch[i], UP); N.tri(ap, pn, ridge[i], UP)
            N.tri(ridge[i], tips[i], notch[i], UP); N.tri(ridge[i], pn, tips[i], UP)
        # underside: its own darker vertices, fan from a centre point
        ub = N.v(centre + np.array([0, y + h * 0.18, 0]), col("under", 0))
        ut = [N.v(P(az0 + step * i, rr(az0 + step * i), y - h * 0.40), col("under", 0) * 0.9) for i in range(n)]
        un = [N.v(P(az0 + step * i + step / 2, rr(az0 + step * i + step / 2) * 0.66, y + h * 0.06), col("under", 0)) for i in range(n)]
        for i in range(n):
            N.tri(ub, ut[i], un[i], -UP); N.tri(ub, un[i - 1], ut[i], -UP)

    for i in range(v["tiers"]):
        f = i / (v["tiers"] - 1)
        y = lerp(H * 0.20, H * 0.90, f)
        r = lerp(H * 0.30, H * 0.075, f ** 0.95)
        h = H * 0.18
        n = v["n"] if f < 0.75 else max(6, v["n"] - 3)
        centre = trunk_at(y) * np.array([1, 0, 1]) + np.array([-v["flag"] * 0.35 * r, 0, 0])   # horizontal only: tier() adds the height
        tier(y, r, h, n, math.radians(137.5) * i, centre, v["flag"], 1.0 - 0.07 * (i % 2))
    tier(H * 0.945, H * 0.055, H * 0.11, 6, 0.4, trunk_at(H * 0.945) * np.array([1, 0, 1]), 0.0, 1.0)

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
