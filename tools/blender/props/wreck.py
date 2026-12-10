"""The 1974 wreck on the east sea stack (replaces the factory 'wreck'; the canister is a separate interactable node).

    python tools/blender/props/wreck.py -- <outdir> [font.ttf]

Origin: the Wreck scene origin (world 76, 5.4, 6), the hull the factory's: a 10.6 m wooden fishing boat, bow (stem) towards +X, heeled
and yawed on the stack by the factory's own transform, planking gone above the waterline on the starboard side, frames showing
(sister frames, some broken off), keel, keelson and floor timbers, stern post and a few transom planks, the engine block with its
shaft and a three-blade prop, a winch at the bow, a broken mast lying across the rocks with rigging, boulders, kelp and wrack.
The terrain around it is the game's own; boulders are placed on a sampled copy of its height (build/wreck_ground.json, written by
a throwaway Godot script) so they sit on it, and a review-only ground surface is exported beside the GLB (wreck_ground_review.glb).
The canister at (2.5, 0.55, 2.2) is kept clear.
"""
import math, os, sys, random, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      tube, finish, mat_image, mat_plain, timber, timber_tex, wrap_xy, save_rgb)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1974)
PI = math.pi; TAU = 2 * PI
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
G = json.load(open(os.path.join(ROOT, "build", "wreck_ground.json")))

def ground(x, z):
    """Terrain height (relative to the Wreck origin) by bilinear lookup; flat extrapolation outside the sampled patch."""
    fx = (x - G["x0"]) / G["step"]; fz = (z - G["z0"]) / G["step"]
    rows = G["rows"]; nz = len(rows); nx = len(rows[0])
    fx = min(max(fx, 0), nx - 1.001); fz = min(max(fz, 0), nz - 1.001)
    ix, iz = int(fx), int(fz); ax, az = fx - ix, fz - iz
    a = rows[iz][ix] * (1 - ax) + rows[iz][ix + 1] * ax
    b = rows[iz + 1][ix] * (1 - ax) + rows[iz + 1][ix + 1] * ax
    return a * (1 - az) + b * az

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

# ---------------------------------------------------------------- textures
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "weedy", "rust", "barnacle", "rock", "rockweed", "ground")}
timber_tex(TEX["wood"], (0.16, 0.145, 0.125), (0.36, 0.33, 0.29), freq=14.0)

def weedy_tex(path):
    n = 512
    base = np.array(Image.open(TEX["wood"]).convert("RGB"), np.float32) / 255.0
    w = norm(fbm(n, (4, 8, 24, 64), [1, .8, .5, .4]))[..., None]
    green = np.array((0.12, 0.17, 0.10)) * (0.7 + 0.6 * norm(fbm(n, (16, 48), [1, .6]))[..., None])
    save_rgb(path, np.clip(base * (1 - 0.65 * w) + green * 0.65 * w, 0, 1))
weedy_tex(TEX["weedy"])
K.tex_noise(TEX["rust"], (0.14, 0.08, 0.06), (0.30, 0.17, 0.10), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.03, speck_col=(0.07, 0.05, 0.045))

def barnacle_tex(path):
    n = 512
    base = np.array((0.12, 0.12, 0.11))[None, None] * (0.7 + 0.6 * norm(fbm(n, (4, 8, 24), [1, .7, .5]))[..., None])
    crust = norm(wrap_xy(fbm(n, (32, 64, 128, 256), [1, .9, .7, .5]))) > 0.52
    shade = (0.75 + 0.3 * norm(fbm(n, (96, 192), [1, .6])))[..., None]
    col = np.where(crust[..., None], np.array((0.62, 0.61, 0.56)) * shade, base)
    save_rgb(path, np.clip(col, 0, 1))
barnacle_tex(TEX["barnacle"])

def rock_tex(path, weed):
    n = 512
    d = np.array((0.28, 0.30, 0.31)); l = np.array((0.50, 0.47, 0.44))
    f = norm(wrap_xy(fbm(n, (8, 16, 32, 64, 128), [1, .8, .6, .5, .4])))
    col = d + (l - d) * f[..., None]
    col *= (0.8 + 0.35 * norm(wrap_xy(fbm(n, (2, 4), [1, .5])))[..., None])
    if weed:
        wv = norm(wrap_xy(fbm(n, (6, 12, 32), [1, .7, .5]))) > 0.5
        col[wv] = col[wv] * 0.35 + np.array((0.14, 0.20, 0.10)) * 0.65
    barn = norm(wrap_xy(fbm(n, (64, 128, 256), [1, .8, .6]))) > 0.80
    col[barn] = col[barn] * 0.4 + np.array((0.66, 0.65, 0.60)) * 0.6
    save_rgb(path, np.clip(col, 0, 1))
rock_tex(TEX["rock"], False); rock_tex(TEX["rockweed"], True)

M = {
    "wood": mat_image("WreckWood", TEX["wood"], 0.9), "weedy": mat_image("WeedyWood", TEX["weedy"], 0.9),
    "rust": mat_image("RustIron", TEX["rust"], 0.85, 0.25), "barn": mat_image("Barnacles", TEX["barnacle"], 0.95),
    "rock": mat_image("StackRock", TEX["rock"], 0.92), "rockweed": mat_image("WeedRock", TEX["rockweed"], 0.92),
    "kelp": mat_plain("Kelp", (0.11, 0.12, 0.05), 0.6, 0.0), "rope": mat_plain("RottedRope", (0.30, 0.26, 0.19), 0.95, 0.0),
    "brass": mat_plain("TarnishedBronze", (0.30, 0.34, 0.24), 0.6, 0.6),
}
BM = {k: bmesh.new() for k in M}

# ---------------------------------------------------------------- hull geometry (the factory formulas) and its heel on the stack
def hull_w(x): return 1.75 * math.sqrt(max(0.0, 1 - (x / 5.4) ** 2))
def hull_d(x): return 1.7 * (0.75 + 0.25 * math.sqrt(max(0.0, 1 - (x / 5.4) ** 2)))
def hull_pt(x, th): return Vector((x, hull_d(x) * (1 - math.cos(th)), hull_w(x) * math.sin(th)))

HEEL = Matrix.Translation((-0.6, -0.55, -0.4)) @ Matrix.Rotation(0.5, 4, "Y") @ Matrix.Rotation(0.26, 4, "X") @ Matrix.Rotation(0.05, 4, "Z")
def H(p): return HEEL @ Vector(p)

def member(mat, a, b, w, t, up_hint=None, bevel_len=0.0, tile=2.4):
    """A square-section timber from a to b (world points); w across, t thick; grain along its length."""
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    if L < 1e-4: return
    z = d.normalized()
    up = Vector(up_hint) if up_hint is not None else (Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0)))
    x = up.cross(z).normalized(); y = z.cross(x)
    m = Matrix(((x.x * w, y.x * t, z.x * L, (a.x + b.x) / 2), (x.y * w, y.y * t, z.y * L, (a.y + b.y) / 2),
                (x.z * w, y.z * t, z.z * L, (a.z + b.z) / 2), (0, 0, 0, 1)))
    timber(BM[mat], m, (w, t, L), r, tile)

def plank(mat, a, b, outward, w, t):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    z = d.normalized(); y = (Vector(outward) - z * Vector(outward).dot(z)).normalized(); x = y.cross(z)
    m = Matrix(((x.x * w, y.x * t, z.x * (L + 0.04), (a.x + b.x) / 2), (x.y * w, y.y * t, z.y * (L + 0.04), (a.y + b.y) / 2),
                (x.z * w, y.z * t, z.z * (L + 0.04), (a.z + b.z) / 2), (0, 0, 0, 1)))
    timber(BM[mat], m, (w, t, L + 0.04), r, 2.0)

# keel, keelson, stem and stern posts
member("wood", H((-5.3, 0.05, 0)), H((5.3, 0.05, 0)), 0.24, 0.22)
member("wood", H((-4.9, 0.30, 0)), H((4.6, 0.30, 0)), 0.18, 0.16)                      # keelson on the floor timbers
stem = [H((5.2 + math.sin(i / 6 * 1.2) * 0.6, i / 6 * 2.3, 0)) for i in range(7)]
for i in range(6):
    member("wood", stem[i], stem[i + 1], 0.26, 0.2, up_hint=(0, 0, 1))
member("wood", H((-5.2, 0.05, 0)), H((-5.55, 2.0, 0)), 0.22, 0.2, up_hint=(0, 0, 1))   # stern post leaning aft
member("weedy", H((-5.1, 0.08, 0)), H((-4.7, 0.5, 0)), 0.2, 0.18, up_hint=(0, 0, 1))   # deadwood knee

# frames: sister pairs, some broken short on the starboard side
for i in range(10):
    x = -4.6 + i * 1.02
    broken = r.random() < 0.5
    th_max = PI / 2 if not broken else r.uniform(0.6, 1.2)
    for off in (0.0, 0.2):
        xx = x + off
        pts = [H(hull_pt(xx, th) * Vector((1, 1, 1.02)) + Vector((0, 0, 0))) for th in [(-PI / 2) + (th_max + PI / 2) * s / 11 for s in range(12)]]
        for a, b in zip(pts, pts[1:]):
            member("wood", a, b, 0.13, 0.1, up_hint=(1, 0, 0))
    # floor timber across the keel and a broken cross beam
    member("wood", H(hull_pt(x, -0.5)), H(hull_pt(x, 0.5)), 0.16, 0.09, up_hint=(1, 0, 0))
for bx in (-2.0, 0.7, 3.1):                                                                # beam shelves, two broken
    bw = hull_w(bx) * (0.55 if bx == 0.7 else 0.95)
    member("wood", H((bx, 0.95, -hull_w(bx))), H((bx, 0.95, bw)), 0.14, 0.12, up_hint=(1, 0, 0))

# planking (strakes): complete low down and on the port side, gone above on the starboard side
for j in range(11):
    th = -1.45 + 2.9 * j / 10
    keep_from, keep_to = -5.2, 5.2
    if th > 0.35:
        keep_from = r.uniform(-3.0, 0.5); keep_to = keep_from + r.uniform(1.0, 3.0)
    mat = "weedy" if abs(th) < 0.5 else "wood"
    for s in range(18):
        xa = -5.2 + 10.4 * s / 18; xb = -5.2 + 10.4 * (s + 1) / 18
        if xa < keep_from or xb > keep_to or r.random() < 0.07:
            continue
        a = hull_pt(xa, th); b = hull_pt(xb, th)
        out = Vector((0, -math.cos(th), math.sin(th))).normalized()
        j2 = r.uniform(-0.012, 0.012)
        plank(mat, H(a + out * 0.075 + Vector((0, 0, j2))), H(b + out * 0.075), HEEL.to_3x3() @ out, 0.285, 0.05)
# the keel garboard and barnacled lower strakes
for sgn in (-1, 1):
    for s in range(18):
        xa = -5.2 + 10.4 * s / 18; xb = -5.2 + 10.4 * (s + 1) / 18
        a = hull_pt(xa, sgn * 0.22); b = hull_pt(xb, sgn * 0.22)
        out = Vector((0, -math.cos(0.22), sgn * math.sin(0.22)))
        plank("barn", H(a + out * 0.085), H(b + out * 0.085), HEEL.to_3x3() @ out, 0.30, 0.04)
# gunwale stub, port side
gun = [H(hull_pt(-5.0 + 6.0 * s / 8, -PI / 2) + Vector((0, 0.05, 0))) for s in range(9)]
for a, b in zip(gun, gun[1:]):
    member("wood", a, b, 0.12, 0.1, up_hint=(1, 0, 0))
# a few transom planks left at the stern
for k in range(3):
    xa = -5.25 - k * 0.0
    member("wood", H((-5.25, 0.35 + k * 0.28, -0.7 + k * 0.1)), H((-5.25, 0.35 + k * 0.28, 0.7 - k * 0.1)), 0.26, 0.05, up_hint=(1, 0, 0))

# engine block, shaft and propeller; bow winch (all rusted, in the hull's frame)
def ibox(cx, cy, cz, sx, sy, sz):
    Mm = HEEL @ Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(BM["rust"], size=1.0, matrix=Mm)
def icyl(mat, a, b, rad, seg=8):
    a = H(a); b = H(b); d = b - a
    bmesh.ops.create_cone(BM[mat], cap_ends=True, cap_tris=False, segments=seg, radius1=rad, radius2=rad, depth=d.length,
                          matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
ibox(-3.5, 0.62, 0.0, 1.0, 0.62, 0.62)
for k in range(4):
    icyl("rust", (-3.9 + k * 0.26, 0.9, 0.0), (-3.9 + k * 0.26, 1.28, 0.0), 0.12, 8)       # cylinder heads
ibox(-3.0, 0.5, 0.0, 0.45, 0.4, 0.5)                                                      # gearbox
icyl("rust", (-5.0, 0.28, 0.0), (-3.1, 0.5, 0.0), 0.045, 6)                               # shaft
for k in range(3):                                                                         # propeller (bronze, green)
    a = TAU * k / 3 + 0.5
    px = -5.05; pc = H((px, 0.2, 0.0))
    bl = [pc, pc + HEEL.to_3x3() @ Vector((-0.04, math.cos(a) * 0.3, math.sin(a) * 0.3))]
    ba = bl[0]; bb = bl[1]
    d = bb - ba
    Mm = Matrix.Translation((ba + bb) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.12, 0.025, d.length, 1.0))
    bmesh.ops.create_cube(BM["brass"], size=1.0, matrix=Mm)
icyl("brass", (-5.1, 0.2, 0.0), (-4.95, 0.2, 0.0), 0.07, 8)
ibox(3.7, 0.55, 0.0, 0.7, 0.3, 0.5)                                                       # winch base
icyl("rust", (3.7, 0.9, -0.28), (3.7, 0.9, 0.28), 0.17, 10)
icyl("rust", (3.3, 0.5, -0.2), (3.3, 1.1, -0.2), 0.04, 6)

# broken mast lying across the rocks (world frame, as the factory's)
mast = [Vector(p) for p in ((-1.4, 0.35, 1.9), (0.6, 1.0, 2.6), (3.4, 1.7, 3.6))]
pts = []
for i in range(13):
    t = i / 12
    q = (1 - t) ** 2 * mast[0] + 2 * (1 - t) * t * mast[1] + t * t * mast[2]
    pts.append(q)
bmM = BM["wood"]
for i in range(12):
    rad0 = 0.16 - 0.06 * (i / 12); rad1 = 0.16 - 0.06 * ((i + 1) / 12)
    d = pts[i + 1] - pts[i]
    bmesh.ops.create_cone(bmM, cap_ends=True, cap_tris=False, segments=8, radius1=rad0, radius2=rad1, depth=d.length,
                          matrix=Matrix.Translation((pts[i] + pts[i + 1]) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
# splintered break at the thick end: a few jagged cones
for k in range(5):
    a = TAU * k / 5
    d0 = Vector((math.cos(a) * 0.05, math.sin(a) * 0.08, -0.25 - r.uniform(0, 0.15)))
    bmesh.ops.create_cone(bmM, cap_ends=True, cap_tris=False, segments=4, radius1=0.045, radius2=0.004, depth=0.3,
                          matrix=Matrix.Translation(pts[0] + d0 * 0.8) @ Matrix.Rotation(PI / 2 + r.uniform(-0.3, 0.3), 4, "Y"))
for t in (0.25, 0.55):                                                                      # iron bands on the spar
    q = (1 - t) ** 2 * mast[0] + 2 * (1 - t) * t * mast[1] + t * t * mast[2]
    d = (mast[1] - mast[0]) * (1 - t) + (mast[2] - mast[1]) * t
    bmesh.ops.create_cone(BM["rust"], cap_ends=False, cap_tris=False, segments=10, radius1=0.17 - 0.06 * t, radius2=0.17 - 0.06 * t, depth=0.08,
                          matrix=Matrix.Translation(q) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
# rotted rigging running from the spar to the hull and rocks
tube(BM["rope"], [tuple(pts[4]), (pts[4].x + 0.5, pts[4].y - 0.25, pts[4].z - 0.6), (0.4, 0.9, 1.0), tuple(H((0.5, 1.15, hull_w(0.5))))], 0.018, 4)
tube(BM["rope"], [tuple(pts[8]), (pts[8].x + 0.3, pts[8].y - 0.6, pts[8].z + 0.2), (pts[8].x + 0.7, ground(pts[8].x + 0.7, pts[8].z + 0.4) + 0.05, pts[8].z + 0.5)], 0.018, 4)
tube(BM["rust"], [tuple(pts[2]), (pts[2].x - 0.4, pts[2].y - 0.1, pts[2].z + 0.3), (-2.1, 0.15, 1.6), (-2.4, ground(-2.4, 1.2) + 0.1, 1.1)], 0.022, 5)   # shroud chain
ibox(-2.2, 0.25, 1.2, 0.5, 0.35, 0.5)                                                      # factory's rusty lump, here a crushed locker (unrotated: world)

# ---------------------------------------------------------------- boulders on the terrain, kelp and wrack
def rock(cx, cz, size, seed, weed):
    rr = random.Random(seed)
    bm = BM["rockweed" if weed else "rock"]; uv = bm.loops.layers.uv.verify()
    gy = ground(cx, cz)
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    ph = [rr.uniform(0, 6.28) for _ in range(6)]
    size *= 1.35
    sx, sy, sz = size * rr.uniform(0.9, 1.3), size * rr.uniform(0.7, 1.0), size * rr.uniform(0.9, 1.2)
    yaw = rr.uniform(0, TAU)
    for v in res["verts"]:
        p = v.co.copy()
        n = (math.sin(p.x * 3.1 + ph[0]) * math.sin(p.z * 2.7 + ph[1]) * 0.30 + math.sin(p.y * 5.0 + p.x * 4.0 + ph[2]) * 0.14 + math.sin(p.z * 7.0 + p.y * 3.0 + ph[3]) * 0.07)
        p = p * (1 + n)
        p = Vector((p.x * sx, p.y * sy, p.z * sz))
        p = Matrix.Rotation(yaw, 3, "Y") @ p
        v.co = Vector((cx + p.x, gy + p.y * 0.8 - sy * 0.25, cz + p.z))
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((p.x + p.z) * 0.5, (p.y + p.x * 0.3) * 0.5)
for i, (cx, cz, sz, wd) in enumerate([(-4.2, -1.8, 0.75, True), (4.2, -2.0, 0.65, False), (-3.4, 2.6, 0.8, True), (1.4, 3.2, 0.45, False), (5.6, 1.2, 0.7, True),
                                       (-5.8, 0.3, 0.6, False), (3.0, -3.0, 0.8, True), (-1.0, -3.2, 0.7, False), (0.6, 4.4, 0.55, True)]):
    if (cx - 2.5) ** 2 + (cz - 2.2) ** 2 < 1.4: continue                                    # keep the canister clear
    rock(cx, cz, sz, 300 + i, wd)

def kelp(x, z, ln, y0, dx, dz, seed):
    rr = random.Random(seed)
    segs = 7; pts = []
    for i in range(segs + 1):
        t = i / segs
        pts.append((x + dx * t * ln + math.sin(t * 5 + seed) * 0.08, y0 - t * t * ln * 0.55 + (0.12 if i == 0 else 0), z + dz * t * ln + math.cos(t * 4 + seed) * 0.08))
    bm = BM["kelp"]
    wid = 0.05
    left = []; right = []
    for i, p in enumerate(pts):
        w_ = wid * (1 - 0.6 * i / segs) * (0.8 + 0.4 * math.sin(i * 1.3 + seed))
        left.append(bm.verts.new((p[0] - w_, p[1], p[2]))); right.append(bm.verts.new((p[0] + w_, p[1], p[2])))
    for i in range(segs):
        bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
for i in range(16):
    a = r.uniform(0, TAU); d = r.uniform(1.0, 4.8)
    x = d * math.cos(a) * 1.3; z = d * math.sin(a)
    kelp(x, z, r.uniform(0.5, 1.3), ground(x, z) + r.uniform(0.2, 0.6), r.uniform(-1, 1), r.uniform(-1, 1), i + 5)
for (rx_, rz_, rl) in ((-2.5, -0.5, 0.9), (1.8, -0.8, 0.8)):                                # kelp draped on the planking
    kelp(rx_, rz_, rl, 0.95 + ground(rx_, rz_) * 0.0, 0.3, -0.7, int(rx_ * 10 + 40))

# loose planks washed onto the rocks
for k in range(5):
    cx = r.uniform(-5.5, 5.5); cz = r.uniform(-3.5, 3.8)
    if (cx - 2.5) ** 2 + (cz - 2.2) ** 2 < 2.0: continue
    gy = ground(cx, cz) + 0.12
    yaw = r.uniform(0, PI); L = r.uniform(0.9, 1.9)
    a = Vector((cx - math.cos(yaw) * L / 2, gy + r.uniform(0, 0.25), cz - math.sin(yaw) * L / 2)); b = Vector((cx + math.cos(yaw) * L / 2, gy + r.uniform(0, 0.25), cz + math.sin(yaw) * L / 2))
    member("wood", a, b, 0.26, 0.05, up_hint=(0, 1, 0))

# ---------------------------------------------------------------- review-only ground (not part of the shipped model)
gb = bmesh.new(); guv = gb.loops.layers.uv.verify()
rows = G["rows"]; nz = len(rows); nx = len(rows[0])
vs = [[gb.verts.new((G["x0"] + i * G["step"], rows[j][i], G["z0"] + j * G["step"])) for i in range(nx)] for j in range(nz)]
for j in range(nz - 1):
    for i in range(nx - 1):
        f = gb.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1]))
        for l in f.loops:
            l[guv].uv = (l.vert.co.x * 0.5, l.vert.co.z * 0.5)
bmesh.ops.recalc_face_normals(gb, faces=gb.faces)
ground_obj = finish("ReviewGround", gb, M["rock"], smooth=True, recalc=False)
ground_obj.hide_render = False

NAMES = {"wood": "Timbers", "weedy": "WeedyTimbers", "rust": "Ironwork", "barn": "BarnacledStrakes", "rock": "Boulders", "rockweed": "WeedBoulders", "kelp": "Kelp", "rope": "Rigging", "brass": "Propeller"}
for k, bm in BM.items():
    if len(bm.faces):
        finish(NAMES[k], bm, M[k], smooth=(k in ("rock", "rockweed", "kelp")))

# export the review ground separately and the shipped model without it
bpy.ops.object.select_all(action="DESELECT")
ground_obj.select_set(True)
gpath = os.path.join(OUT, "wreck_ground_review.glb")
bpy.ops.export_scene.gltf(filepath=gpath, export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
bpy.data.objects.remove(ground_obj, do_unlink=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("wreck")
