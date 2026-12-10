"""Wind-flagged Maine coast spruce: spruce_1 (7.5 m), spruce_2 (9 m), spruce_3 (6 m).

Origin and size match the factory spruce (trunk base at y = -0.3, up the +Y axis, leaning a little to -x).
Winter spruce, painted not photographic: a tapering trunk with grey dead stubs, and whorls of drooping
branch sprays (a serrated, lens-section ribbon per branch) that sweep down then lift at the tip. The wind
comes from +x, so branches on that side are short or missing (flagging).
Colour is a flat painted base times vertex colour, using the existing spruce convention: vertex colour =
tint x height ambient-occlusion (0.55 at the ground rising to 1 at 80% of the height), plus a cool shadow
and warm sunlit tip. No wind sway shader exists on the old spruce, so none is added here.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, Matrix, Vector, Image, np, finish, mat_image

VARIANTS = {
    1: dict(seed=101, h=7.5, lean=1.0, levels=17, per=6),
    2: dict(seed=102, h=9.0, lean=0.7, levels=19, per=6),
    3: dict(seed=103, h=6.0, lean=1.6, levels=14, per=6),
}

def flat(path, rgb):
    Image.new("RGB", (8, 8), rgb).save(path)

def lerp(a, b, t): return a + (b - a) * t

def build(index):
    v = VARIANTS[index]; name = "spruce_%d" % index; H = v["h"]
    out, _ = K.args()
    K.begin(out, None, seed=v["seed"])
    rnd = np.random.default_rng(v["seed"])
    t_need = os.path.join(out, name + "_tex_needle.png"); flat(t_need, (52, 80, 72))
    t_bark = os.path.join(out, name + "_tex_bark.png"); flat(t_bark, (66, 58, 56))
    m_need = mat_image("Needles", t_need, rough=0.95, vcol="Col")
    m_bark = mat_image("Bark", t_bark, rough=0.95, vcol="Col")

    lean = np.array([-0.06, 0.0, -0.02]) * v["lean"]
    def trunk_at(y):                      # trunk centre line: lean plus a gentle S
        return np.array([lean[0] * y + 0.10 * math.sin(y * 0.55 + v["seed"]) * (y / H),
                         y, lean[2] * y + 0.07 * math.sin(y * 0.4)])
    def ao(y): return lerp(0.55, 1.0, min(1.0, max(0.0, (y + 0.3) / (H * 0.8))))

    # ---------------------------------------------------------- trunk
    bt = bmesh.new(); ct = []
    def tv(p, c): bt.verts.new(p); ct.append(c)
    ys = np.linspace(-0.3, H * 0.97, 10); seg = 6; rings = []
    for y in ys:
        r = 0.11 * H / 7.5 * (1 - 0.88 * (y + 0.3) / (H + 0.3)) + 0.02
        c0 = trunk_at(y); row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg + 0.3
            tv(c0 + np.array([math.cos(a) * r, 0, math.sin(a) * r]), (ao(y) * 0.95, ao(y) * 0.92, ao(y) * 0.95)); row.append(len(ct) - 1)
        rings.append(row)
    bt.verts.ensure_lookup_table()
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            bt.faces.new((bt.verts[a[k]], bt.verts[a[k2]], bt.verts[b[k2]], bt.verts[b[k]]))
    tv(trunk_at(-0.3), (0.5, 0.5, 0.5)); bt.verts.ensure_lookup_table()
    for k in range(seg):
        bt.faces.new((bt.verts[rings[0][(k + 1) % seg]], bt.verts[rings[0][k]], bt.verts[len(ct) - 1]))

    # ---------------------------------------------------------- foliage
    bn = bmesh.new(); cn = []
    def nv(p, c): bn.verts.new(tuple(p)); cn.append(c)
    def spray(base, az, L, y_rel, width, light):
        """One drooping branch spray: rings of (left, ridge, right) along a down-then-up spine."""
        d = np.array([math.cos(az), 0, math.sin(az)])
        side = np.array([-d[2], 0, d[0]])
        ts = [0.2, 0.45, 0.72, 1.0]
        ring_ids = []
        for i, t in enumerate(ts):
            drop = -0.24 * L * t + 0.40 * L * t ** 3 - 0.06 * L * t * wind_tilt(d)
            c = base + d * L * t + np.array([0, drop, 0])
            w = width * [0.8, 1.0, 0.78, 0.25][i] * (1.0 if i % 2 == 0 else 0.7)   # serrated edge
            lift = w * 0.30
            col_base = ao(c[1])
            tipw = t                                     # warm sunlit tips, cool inner shadow
            col = np.array([lerp(0.62, 0.95, tipw), lerp(0.70, 1.0, tipw), lerp(0.74, 0.82, tipw)]) * col_base * light
            under = col * 0.55
            ids = []
            for p, cc in ((c - side * w, col * 0.9), (c + np.array([0, lift, 0]), col * 1.08), (c + side * w, col * 0.9)):
                nv(p, np.clip(cc, 0, 1)); ids.append(len(cn) - 1)
            ring_ids.append(ids)
        bn.verts.ensure_lookup_table()
        V = lambda i: bn.verts[i]
        for a, b in zip(ring_ids, ring_ids[1:]):
            bn.faces.new((V(a[0]), V(a[1]), V(b[1]), V(b[0])))     # left-top
            bn.faces.new((V(a[1]), V(a[2]), V(b[2]), V(b[1])))     # right-top
            bn.faces.new((V(a[2]), V(a[0]), V(b[0]), V(b[2])))     # belly (darker below via shading)
        # recolour belly verts is not possible per face with shared verts; the shader's light does it.
        # Seal the base of the spray against the branch stub.
        a = ring_ids[0]
        bn.faces.new((V(a[0]), V(a[2]), V(a[1])))

    def wind_tilt(d): return max(0.0, d[0])           # +x branches sag a little more

    levels = v["levels"]
    y0, y1 = H * 0.10, H * 0.93
    for li in range(levels):
        f = li / (levels - 1)
        y = lerp(y0, y1, f ** 0.9)
        Lmax = lerp(H * 0.27, H * 0.045, f ** 0.85) * rnd.uniform(0.9, 1.1)
        n = v["per"] if f < 0.85 else 3
        off = rnd.uniform(0, 2 * math.pi)
        for k in range(n):
            az = off + 2 * math.pi * k / n + rnd.uniform(-0.25, 0.25)
            cx = math.cos(az)
            if cx > 0.35 and f < 0.28:                  # windward (+x) lower limbs are gone
                continue
            L = Lmax * (1 - 0.5 * max(0.0, cx)) * rnd.uniform(0.8, 1.05)
            base = trunk_at(y + rnd.uniform(-0.15, 0.15))
            shade = 1.0 - 0.1 * (1 - f) * rnd.random()
            spray(base, az, L, 0, width=L * 0.52, light=shade)
    # Slender leader: three short upward sprigs.
    top = trunk_at(H * 0.97)
    for k in range(3):
        az = 2 * math.pi * k / 3 + 0.4
        spray(trunk_at(H * 0.9), az, H * 0.045, 0, width=H * 0.016, light=1.0)

    # ---------------------------------------------------------- dead stubs on the lower trunk
    for k in range(5):
        y = rnd.uniform(0.5, H * 0.3); az = rnd.uniform(0, 2 * math.pi)
        if math.cos(az) > 0.3: continue
        d = np.array([math.cos(az), -0.12, math.sin(az)]); b = trunk_at(y)
        r = 0.035 * H / 7.5; ln = rnd.uniform(0.35, 0.7)
        side = np.array([-d[2], 0, d[0]]); up = np.array([0, 1, 0])
        p0 = [b + side * r, b - side * r, b + up * r]
        p1 = [b + d * ln + side * r * 0.4, b + d * ln - side * r * 0.4, b + d * ln + up * r * 0.4]
        ids0 = []; ids1 = []
        for p in p0: tv(p, (0.55, 0.55, 0.57)); ids0.append(len(ct) - 1)
        for p in p1: tv(p, (0.65, 0.65, 0.68)); ids1.append(len(ct) - 1)
        bt.verts.ensure_lookup_table()
        for i in range(3):
            j = (i + 1) % 3
            bt.faces.new((bt.verts[ids0[i]], bt.verts[ids0[j]], bt.verts[ids1[j]], bt.verts[ids1[i]]))

    def make(bm, cols, nm, mat):
        uv = bm.loops.layers.uv.verify()
        lay = bm.loops.layers.float_color.new("Col")
        bm.verts.ensure_lookup_table()
        for f in bm.faces:
            for l in f.loops:
                c = cols[l.vert.index]; l[lay] = (c[0], c[1], c[2], 1.0); l[uv].uv = (0.5, 0.5)
        ob = finish(nm, bm, mat, smooth=True)
        for a in list(ob.data.color_attributes):
            if a.name != "Col": ob.data.color_attributes.remove(a)
        ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
        return ob
    ob1 = make(bt, ct, "Trunk", m_bark); ob2 = make(bn, cn, "Needles", m_need)
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    ob1.select_set(True); ob2.select_set(True); bpy.context.view_layer.objects.active = ob1
    bpy.ops.object.join()
    bpy.context.active_object.name = name
    K.export_glb(name)
