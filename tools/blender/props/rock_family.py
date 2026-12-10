"""STATUS: SHELVED. The user rejected rock_0 after four review rounds ("looks unnatural and grainy", then
"looks bad"): grainy noise textures read as fake, the lumpy form read as clay, and the final flat
painted version read as plain clay. Nothing from this family is adopted into assets/models, and
rock_1..rock_5 were never built. If rocks are revisited: model the silhouette by hand (a few big
chunky planes plus one strong overhang), paint with a few large deliberate marks, and test in the
painterly shader, not the flat review rig. Do not reuse the numpy grain texture.

Island granite boulders rock_0..rock_5: one generator, six variants.

Each rock is a chiselled, noise-displaced icosphere (soft planar cuts, a few strata ledges),
collapse-decimated to the triangle budget. Surface: a tiled granite texture by box projection
plus baked vertex colour for the big readable features: tide-wet band at the foot, a pale barnacle
line above it, lichen on the upward faces, contact darkening at the base. Origin and size match
the factory rock (unit radius, squash ~(1,.72,.95), flat foot at y = -0.32) so Rocks.tscn
(which scales each instance 1.7-4x) takes it through PropLoader unchanged.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, Matrix, Image, ImageFilter, np, noise3, fbm3, decimate, vcolors, finish, mat_image

# seed, squash (x, y, z), cut count, cut depth range, strata strength, tris
VARIANTS = {
    0: dict(seed=1000, squash=(1.00, 0.74, 0.95), cuts=7, strata=0.010, tris=1700),    # rounded boulder
    1: dict(seed=1001, squash=(1.05, 0.80, 0.90), cuts=11, strata=0.016, tris=1800),   # angular chunk
    2: dict(seed=1002, squash=(1.20, 0.52, 0.95), cuts=9, strata=0.012, tris=1600),    # flat slab
    3: dict(seed=1003, squash=(0.82, 0.95, 0.82), cuts=10, strata=0.014, tris=1700),   # tall rounded
    4: dict(seed=1004, squash=(1.10, 0.68, 0.90), cuts=13, strata=0.020, tris=1900),   # split, cracked
    5: dict(seed=1005, squash=(1.25, 0.46, 1.00), cuts=5, strata=0.008, tris=1400),    # low whaleback
}
BASE_Y = -0.32

def save_granite(path, size=16):
    """Flat painted base colour (cool granite grey). All variation is baked into vertex colour, so
    nothing is grainy and no tile edges show; the painterly shader adds its own macro breakup."""
    Image.new("RGB", (size, size), (96, 95, 98)).save(path)

def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def build(index):
    v = VARIANTS[index]
    name = "rock_%d" % index
    out, _ = K.args()
    K.begin(out, None, seed=v["seed"])
    rs = np.random.default_rng(v["seed"])
    tex = os.path.join(out, name + "_tex_granite.png"); save_granite(tex)
    mat = mat_image("Granite", tex, rough=0.92, vcol="Col")

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    co = np.array([vt.co[:] for vt in bm.verts])
    # Glacier-rounded joint block: three roughly orthogonal joint sets clamp the sphere into a blocky
    # form (soft edges), a few chamfer planes knock the corners, low lumps keep it from looking machined.
    co *= (1.0 + 0.05 * fbm3(co, 1.0, 3, v["seed"]))[:, None]
    yaw = rs.uniform(0, math.pi); tilt = rs.uniform(-0.25, 0.25), rs.uniform(-0.25, 0.25)
    R = np.array(Matrix.Rotation(yaw, 3, "Y") @ Matrix.Rotation(tilt[0], 3, "X") @ Matrix.Rotation(tilt[1], 3, "Z"))
    soft = lambda over, k: 0.5 * (over + np.sqrt(over ** 2 + k * k))
    for i in range(3):
        n = R[:, i]
        d = rs.uniform(0.58, 0.80)
        for sgn in (1, -1):
            dd = d * rs.uniform(0.85, 1.1)
            co -= np.outer(soft(sgn * (co @ n) - dd, 0.02), sgn * n)
    for c in range(max(2, v["cuts"] // 2)):
        nrm = np.array([rs.uniform(-1, 1), rs.uniform(-0.2, 1), rs.uniform(-1, 1)]); nrm /= np.linalg.norm(nrm)
        co -= np.outer(soft(co @ nrm - rs.uniform(0.55, 0.85), 0.012), nrm)
    # Strata: shallow ledges along a tilted axis; one deeper crack on the cracked variants.
    ax = np.array([rs.uniform(-0.3, 0.3), 1.0, rs.uniform(-0.3, 0.3)]); ax /= np.linalg.norm(ax)
    q = co @ ax * 7.0 + fbm3(co, 1.6, 2, v["seed"] + 3) * 1.8
    ledge = np.abs(((q % 1.0) - 0.5) * 2)                       # 0 at a ledge line
    co *= (1.0 - v["strata"] * 0.8 * (1 - np.clip(ledge * 3, 0, 1)))[:, None]
    if index in (1, 4):
        cn = np.array([0.8, 0.1, 0.6]); cn /= np.linalg.norm(cn)
        dist = np.abs(co @ cn - 0.05 + 0.08 * fbm3(co, 3, 2, 9))
        co *= (1.0 - 0.10 * np.clip(1 - dist / 0.04, 0, 1))[:, None]
    # Fine chip noise, then squash, then a flat foot.
    co += 0.003 * np.stack([fbm3(co, 7, 2, s) for s in (21, 22, 23)], 1)
    co *= np.array(v["squash"])
    co[:, 1] = np.maximum(co[:, 1], BASE_Y)
    for vt, p in zip(bm.verts, co):
        vt.co = p.tolist()
    bm = decimate(bm, v["tris"] / 20480.0)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for vt in bm.verts:
        vt.normal_update()

    # Box-projected texture, ~1 repeat per metre of local space.
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((p.z, p.y) if a == 0 else (p.x, p.z) if a == 1 else (p.x, p.y))
            l[uv].uv = (l[uv].uv[0] * 1.3, l[uv].uv[1] * 1.3)

    wet_top = BASE_Y + 0.26; bar_top = BASE_Y + 0.40
    def colour(vt, nrm):
        p = np.array(vt.co[:])
        y = vt.co.y
        n = fbm3(p[None] * 1.0, 2.2, 3, v["seed"] + 5)[0]
        n2 = fbm3(p[None] * 1.0, 5.0, 2, v["seed"] + 9)[0]
        drift = fbm3(p[None], 1.3, 2, v["seed"] + 11)[0]
        c = np.array([0.80, 0.80, 0.82]) * (1.0 + 0.14 * drift * np.array([1.0, 0.2, -0.3]))                                   # dry granite, a touch below the texture
        # Contact darkening at the foot.
        ao = 0.62 + 0.38 * smoothstep(BASE_Y, BASE_Y + 0.35, y)
        # Barnacle line: pale crust band with a broken edge.
        edge_b = bar_top + 0.05 * n
        if y < edge_b:
            t = smoothstep(wet_top - 0.04 + 0.04 * n2, wet_top + 0.05, y)
            c = c * (1 - t) + np.array([1.0, 0.97, 0.90]) * t * 1.0
        # Tide-wet band: dark slate-blue.
        wet = 1.0 - smoothstep(wet_top - 0.10, wet_top + 0.05 * n2 + 0.02, y)
        c = c * (1 - wet) + np.array([0.22, 0.30, 0.40]) * wet
        # Lichen on upward faces, in patches.
        lich = smoothstep(0.30, 0.75, nrm.y) * smoothstep(0.12, 0.24, n + 0.25 * n2) * smoothstep(wet_top + 0.12, wet_top + 0.35, y)
        c = c * (1 - 0.8 * lich) + np.array([0.70, 0.76, 0.62]) * 0.8 * lich
        return tuple(np.clip(c * ao, 0, 1))
    vcolors(bm, colour)
    # Crisp granite edges: split the normals where neighbouring faces turn more than 38 degrees.
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(38):
            e.smooth = False
    ob = finish(name, bm, mat, smooth=True)
    for a in list(ob.data.color_attributes):          # keep exactly one colour layer (COLOR_0 in the GLB)
        if a.name != "Col":
            ob.data.color_attributes.remove(a)
    ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
    print("colour layers:", [a.name for a in ob.data.color_attributes])
    K.export_glb(name)
