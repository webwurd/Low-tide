"""The Coast Guard tender that carries Arthur to Gannet Rock in the prologue (replaces the factory 'tender').

    python tools/blender/props/tender.py -- <outdir> [font.ttf]

Origin and orientation match the factory hull: bow points to -Z, deck about y 1.1 (rising to 1.65 at the bow),
keel at y -0.9, 11 m long, 3.8 m beam. The prologue camera rides on the foredeck at (0.35, 2.45, 1.0) looking
forward, so the foredeck, bulwarks, pulpit and the wheelhouse front carry the detail; the hull outside is mostly
a silhouette in the fog. Window panes are emissive ("WindowGlow"). The hull cross-section is the factory formula.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      tube, torus, finish, mat_image, mat_plain, mat_glow, rbox, beam_between, timber_tex)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1998)
PI = math.pi

# ---------------------------------------------------------------- hull geometry (factory formula)
def lerp(a, b, w): return a + (b - a) * w
def beam(t): return 1.9 * (1 - (max(0.0, t - 0.45) / 0.55) ** 1.6) * (0.9 + 0.1 * math.sin(t * PI))
def sheer(t): return 1.1 + (t ** 2.5) * 0.55
def depth(t): return 0.9 * (1 - (t ** 3) * 0.4)
def zof(t): return lerp(5.5, -5.5, t)
def tof(z): return (5.5 - z) / 11.0
def pt(t, th): return (beam(t) * math.sin(th), lerp(sheer(t), -depth(t), math.cos(th)), zof(t))
def deck(z): return sheer(min(max(tof(z), 0.0), 1.0)) + 0.03
BW = 0.38        # bulwark height above the sheer line

# ---------------------------------------------------------------- textures
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("hull", "paint", "red", "deck", "rail", "iron")}

def tileable(a):
    """Make a 2-D noise field wrap seamlessly (cross-fade with a half-rolled copy)."""
    n = a.shape[0]; x = np.linspace(0, 1, n)
    t = 1 - np.abs(2 * x - 1)
    tx = t[None, :]; ty = t[:, None]
    return (a * tx * ty + np.roll(a, n // 2, 1) * (1 - tx) * ty + np.roll(a, n // 2, 0) * tx * (1 - ty)
            + np.roll(np.roll(a, n // 2, 0), n // 2, 1) * (1 - tx) * (1 - ty))

def save(path, col):
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def paint_tex(path, base, primer=(0.36, 0.27, 0.21), chips=0.875, grime=0.16):
    """Worn marine paint: a mottled grimy coat, chips down to red-lead primer and bare steel, rust bleed."""
    n = 512
    m = tileable(fbm(n, (3, 6, 12, 24), [1, .7, .45, .3]))
    m = (m - m.min()) / (m.max() - m.min())
    col = np.array(base)[None, None] * (1 - grime + grime * 1.6 * m[..., None])
    c = tileable(fbm(n, (24, 48, 96, 192), [1, .8, .6, .4]))
    c = (c - c.min()) / (c.max() - c.min())
    chip = c > chips
    bare = c > chips + 0.07
    col[chip] = np.array(primer) * (0.8 + 0.4 * m[chip][:, None])
    col[bare] = np.array((0.20, 0.20, 0.19))
    # rust bleed: soft brown streaks below chips
    st = tileable(fbm(n, (2, 3, 4, 96), [1, .4, .3, 1.0]))
    streak = np.clip((st - 0.62) * 3.0, 0, 1) * 0.35
    col = col * (1 - streak[..., None]) + np.array((0.36, 0.22, 0.13)) * streak[..., None]
    save(path, col)

def hull_tex(path):
    """Whole hull, u along the length (stern 0 .. bow 1), v around the section: port sheer .. keel .. starboard sheer,
    extended 0.15 rad past each sheer for the outer face of the bulwark."""
    W, H = 1024, 512
    th = np.linspace(-PI / 2 - 0.15, PI / 2 + 0.15, H)[::-1][:, None] * np.ones((1, W))
    a = np.abs(th)
    white = np.array((0.79, 0.79, 0.75)); red = np.array((0.40, 0.13, 0.12)); blk = np.array((0.075, 0.085, 0.085))
    m = fbm(H, (3, 6, 12, 32), [1, .6, .4, .3])
    m = np.resize(m, (H, W)) if m.shape != (H, W) else m
    m2 = np.hstack([m, fbm(H, (3, 6, 12, 32), [1, .6, .4, .3])])[:, :W]
    col = np.where((a > 0.66)[..., None], white * (0.86 + 0.22 * m2[..., None]),
                   np.where((a > 0.44)[..., None], red * (0.8 + 0.35 * m2[..., None]), blk * (0.7 + 0.8 * m2[..., None])))
    # white paint chips down to primer along the sheer and rub rail, and rust running down from fittings
    chips = np.hstack([fbm(H, (48, 96, 192), [1, .8, .5]), fbm(H, (48, 96, 192), [1, .8, .5])])[:, :W] > 0.86
    col[chips & (a > 0.66)] = (0.34, 0.2, 0.14)
    rng = np.random.default_rng(5)
    for _ in range(26):
        u = rng.integers(0, W); top = rng.integers(0, 90); ln = rng.integers(60, 230)
        for dy in range(ln):
            y = top + dy
            if y >= H: break
            k = (1 - dy / ln) ** 1.4 * 0.45
            for dx in (-1, 0, 1):
                xx = (u + dx) % W
                col[y, xx] = col[y, xx] * (1 - k) + np.array((0.36, 0.20, 0.11)) * k
    # waterline weed and barnacles on the bottom
    wl = (a < 0.30)
    col = np.where(wl[..., None], col * np.array((0.8, 1.1, 0.9)), col)
    save(path, np.clip(col, 0, 1))

hull_tex(TEX["hull"])
paint_tex(TEX["paint"], (0.78, 0.77, 0.72))
paint_tex(TEX["red"], (0.40, 0.13, 0.12), primer=(0.28, 0.19, 0.15), chips=0.9)
timber_tex(TEX["deck"], (0.20, 0.185, 0.165), (0.36, 0.33, 0.28), freq=10.0)
timber_tex(TEX["rail"], (0.21, 0.18, 0.14), (0.38, 0.33, 0.26), freq=14.0)
K.tex_noise(TEX["iron"], (0.045, 0.05, 0.05), (0.15, 0.14, 0.13), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.006, speck_col=(0.26, 0.14, 0.08))

M_HULL = mat_image("Hull", TEX["hull"], 0.75)
M_PAINT = mat_image("WhitePaint", TEX["paint"], 0.7)
M_RED = mat_image("RedPaint", TEX["red"], 0.7)
M_DECK = mat_image("DeckWood", TEX["deck"], 0.9)
M_RAIL = mat_image("RailWood", TEX["rail"], 0.8)
M_IRON = mat_image("Ironwork", TEX["iron"], 0.6, 0.35)
M_FENDER = mat_plain("Fender", (0.07, 0.065, 0.06), 0.9, 0.0)
M_ROPE = mat_plain("Rope", (0.30, 0.25, 0.17), 0.97, 0.0)
# the game's own window glass (the prologue is at dawn; it brightens with the island's light): PropLoader maps project_<name> to res://assets/materials/<name>.tres
M_GLOW = mat_plain("project_window_glow", (0.11, 0.13, 0.16), 0.15, 0.0)
M_RING = mat_plain("LifeRing", (0.62, 0.22, 0.13), 0.8, 0.0)

# ---------------------------------------------------------------- mesh builder with outward-facing winding
class B:
    def __init__(self):
        self.bm = bmesh.new(); self.cache = {}; self.uv = self.bm.loops.layers.uv.verify()
    def v(self, p):
        k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if k not in self.cache: self.cache[k] = self.bm.verts.new(p)
        return self.cache[k]
    def face(self, pts, uvs, want):
        vs, us = [], []
        for p, u in zip(pts, uvs):
            vv = self.v(p)
            if vs and vs[-1] is vv: continue
            vs.append(vv); us.append(u)
        if len(vs) > 1 and vs[0] is vs[-1]: vs.pop(); us.pop()
        if len(set(vs)) < 3: return
        n = Vector((0, 0, 0))
        for i in range(len(vs)):
            a = vs[i].co; b = vs[(i + 1) % len(vs)].co
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if n.dot(Vector(want)) < 0:
            vs.reverse(); us.reverse()
        try: f = self.bm.faces.new(vs)
        except ValueError: return
        for l in f.loops:
            l[self.uv].uv = us[vs.index(l.vert)]

NS, NA = 26, 16
UV0 = PI / 2 + 0.15; UVW = PI + 0.30
def hv(th): return (th + UV0) / UVW

# ---------------------------------------------------------------- hull shell, transom, underdeck
hb = B()
ths = [-PI / 2 + PI * j / NA for j in range(NA + 1)]
for i in range(NS):
    t0, t1 = i / NS, (i + 1) / NS
    for j in range(NA):
        tm = (ths[j] + ths[j + 1]) / 2
        hb.face([pt(t0, ths[j]), pt(t0, ths[j + 1]), pt(t1, ths[j + 1]), pt(t1, ths[j])],
                [(t0, hv(ths[j])), (t0, hv(ths[j + 1])), (t1, hv(ths[j + 1])), (t1, hv(ths[j]))],
                (math.sin(tm), -math.cos(tm) * 0.8, 0.0))
    # outer face of each bulwark continues the hull paint
    for sgn in (-1, 1):
        for (ha, hb2) in ((0, 1),):
            pass
        thv0 = sgn * PI / 2; thv1 = sgn * (PI / 2 + 0.15)
        a0 = pt(t0, thv0); a1 = (a0[0], a0[1] + BW, a0[2]); b0 = pt(t1, thv0); b1 = (b0[0], b0[1] + BW, b0[2])
        if beam(t1) > 0.06:
            hb.face([a0, a1, b1, b0], [(t0, hv(thv0)), (t0, hv(thv1)), (t1, hv(thv1)), (t1, hv(thv0))], (sgn, 0, 0))
    hb.face([pt(t0, -PI / 2), pt(t0, PI / 2), pt(t1, PI / 2), pt(t1, -PI / 2)], [(.5, .5)] * 4, (0, 1, 0))
hb.face([pt(0.0, th) for th in ths], [(0.30 + 0.2 * pt(0.0, th)[0] / 1.9, hv(PI / 2 - 0.15)) for th in ths], (0, 0, 1))
bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces) if False else None
finish("Hull", hb.bm, M_HULL, smooth=True, recalc=False)

# ---------------------------------------------------------------- bulwark inner face and cap
bi = B(); bc = B()
for sgn in (-1, 1):
    for i in range(NS - 1):
        t0, t1 = i / NS, (i + 1) / NS
        if beam(t1) < 0.10: break
        def inner(t, h): return (sgn * (beam(t) - 0.05), sheer(t) + h, zof(t))
        bi.face([inner(t0, 0.0), inner(t0, BW), inner(t1, BW), inner(t1, 0.0)],
                [(zof(t0) * 0.6, 0.0), (zof(t0) * 0.6, BW * 0.9), (zof(t1) * 0.6, BW * 0.9), (zof(t1) * 0.6, 0.0)], (-sgn, 0, 0))
        def cap(t, k): return (sgn * (beam(t) - 0.05 + k * 0.07), sheer(t) + BW + 0.035 * (k == 0 or k == 1), zof(t))
        # cap: top face + two sides (a flat teak rail 0.12 wide, 0.035 thick)
        xo = lambda t: sgn * (beam(t) + 0.015); xi = lambda t: sgn * (beam(t) - 0.065)
        yt = lambda t: sheer(t) + BW + 0.035; yb = lambda t: sheer(t) + BW
        u0, u1 = zof(t0) * 0.9, zof(t1) * 0.9
        bc.face([(xo(t0), yt(t0), zof(t0)), (xi(t0), yt(t0), zof(t0)), (xi(t1), yt(t1), zof(t1)), (xo(t1), yt(t1), zof(t1))],
                [(0, u0), (1, u0), (1, u1), (0, u1)], (0, 1, 0))
        bc.face([(xo(t0), yb(t0), zof(t0)), (xo(t0), yt(t0), zof(t0)), (xo(t1), yt(t1), zof(t1)), (xo(t1), yb(t1), zof(t1))],
                [(0, u0), (0.3, u0), (0.3, u1), (0, u1)], (sgn, 0, 0))
        bc.face([(xi(t0), yb(t0), zof(t0)), (xi(t0), yt(t0), zof(t0)), (xi(t1), yt(t1), zof(t1)), (xi(t1), yb(t1), zof(t1))],
                [(0, u0), (0.3, u0), (0.3, u1), (0, u1)], (-sgn, 0, 0))
finish("BulwarkInner", bi.bm, M_PAINT, smooth=False, recalc=False)
finish("BulwarkCap", bc.bm, M_RAIL, smooth=False, recalc=False)

# ---------------------------------------------------------------- deck planks
bm = bmesh.new()
z = 5.3
while z > -5.35:
    t = tof(z); b = beam(t) - 0.06
    if b < 0.12: break
    w = 0.2 + r.uniform(-0.012, 0.01)
    ds = (sheer(min(t + 0.01, 1)) - sheer(max(t - 0.01, 0))) / (0.02 * 11.0)
    rbox(bm, r.uniform(-0.02, 0.02), deck(z) - 0.025, z, 2 * b, 0.05, w, r, yaw=r.uniform(-0.01, 0.01), pitch=math.atan(ds), tile=2.0)
    z -= w + 0.026
finish("Deck", bm, M_DECK)

# ---------------------------------------------------------------- wheelhouse
def prism(bm, cx, cy, cz, sx, sy, sz):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
def vcyl(bm, x, y0, y1, z, r0, r1, seg=8):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=y1 - y0,
                          matrix=Matrix.Translation((x, (y0 + y1) / 2, z)) @ Matrix.Rotation(-PI / 2, 4, "X"))
def hcyl_x(bm, x0, x1, y, z, rad, seg=10):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=rad, radius2=rad, depth=x1 - x0,
                          matrix=Matrix.Translation(((x0 + x1) / 2, y, z)) @ Matrix.Rotation(PI / 2, 4, "Y"))
WZ, WY0 = 2.9, 1.10
bm = bmesh.new()
prism(bm, 0, WY0 + 0.85, WZ, 2.6, 1.7, 2.4)
prism(bm, 0, 1.72, 4.22, 1.9, 1.24, 0.14)           # aft door surround / lazarette box
prism(bm, -0.52, 1.17, -1.35, 0.98, 0.15, 0.80)      # forward hatch coaming (painted)
prism(bm, 0.0, 3.0, WZ + 0.1, 1.1, 0.22, 0.9)        # chart-room skylight / lantern box on the roof
K.uv_box(bm, 0.35)
finish("Wheelhouse", bm, M_PAINT)
bm = bmesh.new()
prism(bm, 0, 2.86, WZ, 2.9, 0.12, 2.8)
vcyl(bm, 0.55, 1.1, 2.4, 4.75, 0.2, 0.17, 10)        # funnel aft of the house
K.uv_box(bm, 0.35)
finish("RoofAndFunnel", bm, M_RED)
bm = bmesh.new()
for wx in (-0.72, 0.0, 0.72):
    prism(bm, wx, 2.30, WZ - 1.2 - 0.015, 0.58, 0.52, 0.03)
for sx in (-1, 1):
    for wz in (2.45, 3.3):
        prism(bm, sx * 1.315, 2.30, wz, 0.03, 0.50, 0.55)
finish("WindowGlow", bm, M_GLOW)

# ---------------------------------------------------------------- ironwork: frames, mast, windlass, cleats, bitts, pulpit
bm = bmesh.new()
for wx in (-0.72, 0.0, 0.72):                        # window frames (dark surrounds, glow sits proud of them)
    prism(bm, wx, 2.30, WZ - 1.2 - 0.006, 0.72, 0.66, 0.02)
for sx in (-1, 1):
    for wz in (2.45, 3.3):
        prism(bm, sx * 1.306, 2.30, wz, 0.02, 0.62, 0.67)
vcyl(bm, 0.0, 2.92, 5.3, WZ, 0.05, 0.03, 8)          # mast
prism(bm, 0, 4.55, WZ, 1.0, 0.04, 0.04)              # yard
prism(bm, 0.45, 3.30, WZ - 0.55, 0.12, 0.2, 0.12)    # searchlight can
prism(bm, -0.55, 3.2, WZ + 0.45, 0.62, 0.035, 0.12)  # radar scanner
vcyl(bm, -0.55, 2.92, 3.2, WZ + 0.45, 0.025, 0.025, 6)
vcyl(bm, 0.75, 2.92, 4.4, WZ + 0.7, 0.012, 0.008, 5) # whip aerial
# Windlass on the foredeck
dz = deck(-3.35)
prism(bm, 0, dz + 0.11, -3.35, 0.95, 0.22, 0.62)
hcyl_x(bm, -0.34, 0.34, dz + 0.36, -3.35, 0.15, 10)
for sx in (-0.38, 0.38):
    hcyl_x(bm, sx - 0.02, sx + 0.02, dz + 0.36, -3.35, 0.2, 10)
prism(bm, 0.26, dz + 0.56, -3.35, 0.04, 0.04, 0.5)  # brake / pump lever
# Bitts, forward
for sx in (-0.24, 0.24):
    vcyl(bm, sx, deck(-4.55), deck(-4.55) + 0.32, -4.55, 0.075, 0.07, 8)
prism(bm, 0, deck(-4.55) + 0.27, -4.55, 0.55, 0.05, 0.06)
# Mooring cleats inboard of the bulwark, three a side, and a pair on the stern
def cleat(cx, cy, cz, yaw):
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y")
    for (dx, dy, dz_, sx, sy, sz) in ((0, 0.02, 0, 0.30, 0.04, 0.09), (-0.10, 0.065, 0, 0.09, 0.05, 0.07), (0.10, 0.065, 0, 0.09, 0.05, 0.07), (0, 0.045, 0, 0.12, 0.04, 0.05)):
        bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Translation((dx, dy, dz_)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
for sgn in (-1, 1):
    for zc in (3.9, 0.0, -2.6):
        t = tof(zc)
        cleat(sgn * (beam(t) - 0.22), deck(zc) + 0.015, zc, PI / 2 + sgn * 0.05)
cleat(-1.2, deck(5.2) + 0.015, 5.2, 0.0); cleat(1.2, deck(5.2) + 0.015, 5.2, 0.0)
# Bow pulpit with stanchions, a stem jackstaff, and a stern rail
pul = [Vector(pt(tt, (-1 if i < 4 else 1) * PI / 2)) + Vector((0, BW + 0.4, 0)) for i, tt in enumerate([0.72, 0.82, 0.9, 0.96, 1.0, 0.96, 0.9, 0.82, 0.72])]
for p in pul: p.x *= 0.92
tube(bm, [tuple(p) for p in pul], 0.03, 6)
for i in (0, 2, 4, 6, 8):
    base = pul[i] - Vector((0, 0.4, 0)); tube(bm, [tuple(base), tuple(pul[i])], 0.025, 6)
vcyl(bm, 0, sheer(0.98) + BW, sheer(0.98) + BW + 1.1, zof(0.98), 0.025, 0.018, 6)
srail = [(-beam(0.02) + 0.05, deck(5.3) + 0.9, 5.4), (beam(0.02) - 0.05, deck(5.3) + 0.9, 5.4)]
tube(bm, srail, 0.025, 6)
for sx in (-1, 1):
    tube(bm, [(sx * (beam(0.02) - 0.05), deck(5.3), 5.4), (sx * (beam(0.02) - 0.05), deck(5.3) + 0.9, 5.4)], 0.025, 6)
# Anchor lashed on the foredeck (fluke type), starboard side
ax, az = 0.78, -1.9; ay = deck(az) + 0.05
tube(bm, [(ax, ay + 0.04, az + 0.5), (ax, ay + 0.04, az - 0.55)], 0.03, 6)          # shank
tube(bm, [(ax - 0.28, ay + 0.04, az + 0.46), (ax + 0.28, ay + 0.04, az + 0.46)], 0.022, 6)  # stock
tube(bm, [(ax, ay + 0.04, az - 0.55), (ax - 0.26, ay + 0.04, az - 0.78)], 0.026, 6)  # arms
tube(bm, [(ax, ay + 0.04, az - 0.55), (ax + 0.26, ay + 0.04, az - 0.78)], 0.026, 6)
for sx in (-1, 1):
    prism(bm, ax + sx * 0.28, ay + 0.04, az - 0.84, 0.17, 0.03, 0.14)                   # flukes
# Chain from the windlass to the hawse
chain = [(0.0, dz + 0.3, -3.5), (0.02, dz + 0.04, -3.85), (-0.05, deck(-4.2) + 0.04, -4.3), (0.04, deck(-4.7) + 0.05, -4.8), (0.0, deck(-5.1) + 0.05, -5.15)]
tube(bm, chain, 0.022, 5)
finish("Ironwork", bm, M_IRON)
bm = bmesh.new()
for sgn in (-1, 1):                                  # rubbing strake along each sheer
    tube(bm, [pt(i / 24, sgn * (PI / 2 - 0.06)) for i in range(0, 25, 2)], 0.045, 6)
finish("Fender", bm, M_FENDER, smooth=True)
bm = bmesh.new()
for i, cx in enumerate([(-0.6, -2.2), ]):
    pts = []
    for k in range(52):
        a = k * 0.42; rr = 0.15 + k * 0.0030
        pts.append((cx[0] + math.cos(a) * rr, deck(cx[1]) + 0.04 + (k // 27) * 0.045, cx[1] + math.sin(a) * rr))
    tube(bm, pts, 0.024, 5)
finish("RopeCoil", bm, M_ROPE, smooth=True)
bm = bmesh.new()
n0 = len(bm.verts)
torus(bm, 0.27, 0.045, 0.0, 20, 6)
bmesh.ops.transform(bm, matrix=Matrix.Translation((-1.33, 2.15, 3.3)) @ Matrix.Rotation(PI / 2, 4, "Y"), verts=bm.verts)
finish("LifeRing", bm, M_RING, smooth=True)
bm = bmesh.new()
prism(bm, -0.52, 1.17 + 0.09, -1.35, 0.84, 0.03, 0.66)  # hatch lid, proud of the coaming
finish("HatchLid", bm, M_DECK)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("tender")
