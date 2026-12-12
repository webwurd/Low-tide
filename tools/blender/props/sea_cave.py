"""The echo cave on the west sea stack: a boulder arch (two pillars, a capstone and a backing mass) with weather and dressing
(replaces the factory 'sea_cave'; the acoustic buoy is a separate interactable node).

    python tools/blender/props/sea_cave.py -- <outdir> [font.ttf]

Origin: the SeaCave scene origin (world -74, 5.5, -8). The boulders sit where the factory's did (same centres, same overall
size, same yaw), so the three collision shapes in SeaCave.tscn still fit: pillars at (0.2, y, -4.4) and (0.2, y, 4.4), the capstone over
the opening, the backing mass at (-3.6, 2.2, 0). Rocks are chiselled (plane cuts) and roughened, mapped with a height-banded texture:
dark wet base with weed, grey granite with orange lichen, pale salt and guano streaks high up. The dressing is what a storm leaves:
driftwood jammed in the arch, a rotted lobster pot, tangles of line and net, kelp, barnacle clumps and a few stranded planks.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      tube, finish, mat_image, mat_plain, timber, timber_tex, wrap_xy, wrap_x, save_rgb)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1998)
PI = math.pi; TAU = 2 * PI

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

# ---------------------------------------------------------------- textures
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("rock", "wood", "net", "pot")}

def rock_tex(path):
    """u around (wraps), v up: image bottom = y -0.5 wet base, then granite, then salt-pale top (v spans y -0.5 .. 7)."""
    W, H = 1024, 1024
    n = 1024
    ys = np.linspace(7.0, -0.5, H)[:, None] * np.ones((1, W))
    f = norm(wrap_x(fbm(n, (6, 12, 24, 48, 96, 192), [1, .9, .7, .6, .4, .3])))
    low = norm(wrap_x(fbm(n, (2, 3, 5), [1, .6, .4])))
    dark = np.array((0.30, 0.31, 0.32)); light = np.array((0.58, 0.54, 0.50))
    col = dark + (light - dark) * f[..., None]
    col *= (0.8 + 0.4 * low[..., None])
    # pink feldspar speckle and black mica
    sp = np.random.default_rng(7).random((n, n))
    col[sp > 0.993] = (0.22, 0.21, 0.21); col[sp < 0.006] = (0.74, 0.58, 0.50)
    wet = np.clip((1.3 - ys) / 1.3, 0, 1)[..., None]
    col = col * (1 - 0.55 * wet) + np.array((0.08, 0.10, 0.07)) * 0.55 * wet * (0.5 + f[..., None])
    weed = (ys < 0.7) & (norm(wrap_x(fbm(n, (8, 24, 64), [1, .7, .5]))) > 0.45)
    col[weed] = col[weed] * 0.35 + np.array((0.12, 0.17, 0.08)) * 0.65
    barn = (ys > 0.5) & (ys < 2.6) & (norm(wrap_x(fbm(n, (64, 128, 256), [1, .9, .7]))) > 0.80)
    col[barn] = col[barn] * 0.4 + np.array((0.70, 0.69, 0.64)) * 0.6
    lich = (ys > 1.6) & (ys < 5.8) & (norm(wrap_x(fbm(n, (10, 20, 48, 128), [1, .9, .6, .4]))) > 0.80)
    col[lich] = col[lich] * 0.35 + np.array((0.78, 0.50, 0.14)) * 0.65
    gr = (ys > 3.0) & (norm(wrap_x(fbm(n, (6, 12, 24, 96), [1, .8, .5, .6]))) > 0.78)
    col[gr] = col[gr] * 0.4 + np.array((0.82, 0.82, 0.78)) * 0.6
    salt = np.clip((ys - 3.0) / 4.0, 0, 1)[..., None]
    col = col * (1 - 0.18 * salt) + np.array((0.78, 0.75, 0.70)) * 0.18 * salt
    # white guano streaks running down from ledges
    rng = np.random.default_rng(5)
    img = np.clip(col, 0, 1)
    for _ in range(26):
        x = int(rng.integers(0, W)); top = int(rng.integers(0, H // 2)); ln = int(rng.integers(40, 260)); w = int(rng.integers(1, 5))
        for dy in range(ln):
            yy = top + dy
            if yy >= H: break
            k = (1 - dy / ln) ** 1.3 * 0.6
            for dx in range(-w, w + 1):
                xx = (x + dx) % W
                img[yy, xx] = img[yy, xx] * (1 - k) + np.array((0.86, 0.85, 0.80)) * k
    save_rgb(path, wrap_x(img))
rock_tex(TEX["rock"])
timber_tex(TEX["wood"], (0.30, 0.27, 0.23), (0.58, 0.55, 0.50), freq=12.0)
K.tex_noise(TEX["pot"], (0.22, 0.18, 0.12), (0.42, 0.35, 0.24), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.01, speck_col=(0.1, 0.09, 0.08))
M = {
    "rock": mat_image("ArchGranite", TEX["rock"], 0.92), "wood": mat_image("Driftwood", TEX["wood"], 0.9),
    "pot": mat_image("PotSlats", TEX["pot"], 0.9), "rope": mat_plain("TarredLine", (0.17, 0.15, 0.11), 0.95, 0.0),
    "net": mat_plain("RottedNet", (0.20, 0.18, 0.13), 0.95, 0.0), "kelp": mat_plain("Kelp", (0.11, 0.12, 0.05), 0.6, 0.0),
    "iron": mat_plain("RustIron", (0.22, 0.11, 0.07), 0.8, 0.3), "bladder": mat_plain("Bladderwrack", (0.10, 0.09, 0.03), 0.5, 0.0),
}
BM = {k: bmesh.new() for k in M}

# ---------------------------------------------------------------- chiselled boulders
def boulder(cx, cy, cz, semi, yaw, seed, subdiv=3, cuts=12):
    rr = random.Random(seed)
    bm = BM["rock"]; uv = bm.loops.layers.uv.verify()
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    verts = res["verts"]
    ph = [rr.uniform(0, 6.28) for _ in range(8)]
    planes = []
    for _ in range(cuts):
        a = rr.uniform(0, TAU); e = rr.uniform(-0.6, 0.9)
        nrm = Vector((math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))).normalized()
        planes.append((nrm, rr.uniform(0.62, 0.86)))
    for v in verts:
        p = v.co.copy()
        # bedding-plane terracing: gently quantise height
        p.y += 0.035 * math.sin(p.y * 14 + ph[0]) + 0.02 * math.sin(p.y * 31 + ph[1])
        for nrm, d in planes:
            h = p.dot(nrm)
            if h > d:
                p -= nrm * (h - d) * 0.8
        n = (math.sin(p.x * 3.3 + ph[2]) * math.sin(p.z * 2.9 + ph[3]) * 0.12 + math.sin(p.y * 6.0 + p.x * 4.0 + ph[4]) * 0.06
             + math.sin(p.x * 11 + p.z * 9 + ph[5]) * 0.03)
        p = p * (1 + n)
        q = Vector((p.x * semi[0], p.y * semi[1], p.z * semi[2]))
        q = Matrix.Rotation(yaw, 3, "Y") @ q
        v.co = Vector((cx + q.x, cy + q.y, cz + q.z))
    for f in bm.faces:
        angs = [math.atan2(l.vert.co.z - cz, l.vert.co.x - cx) for l in f.loops]
        mean = math.atan2(sum(math.sin(a_) for a_ in angs), sum(math.cos(a_) for a_ in angs))
        for l, a_ in zip(f.loops, angs):
            d_ = (a_ - mean + PI) % TAU - PI
            l[uv].uv = ((mean + d_) / TAU * 2.5, (l.vert.co.y + 0.5) / 7.5)
    return verts

# (centre, radius, scale, seed) from the factory; the factory's rock() radius is the nominal one, semi-axes = radius * scale
PARTS = [((0.2, 1.6, -4.4), 3.0, (0.95, 1.45, 0.8), 41), ((0.2, 1.6, 4.4), 3.0, (0.9, 1.5, 0.85), 42),
         ((-0.2, 5.5, 0.0), 3.3, (0.9, 0.55, 1.8), 43), ((-3.6, 2.2, 0.0), 3.2, (0.75, 1.25, 1.4), 44),
         ((2.6, 0.6, -6.2), 1.4, (1.2, 0.7, 1.0), 45), ((3.2, 0.4, 5.8), 1.1, (1.1, 0.6, 1.2), 46), ((-1.5, 7.5, -1.5), 1.6, (1.0, 0.6, 1.0), 47)]
SH = 0.92    # chiselled boulders fill a bit less of their bounding ellipsoid than the factory's lumpy ones
for (c, rad, sc, seed) in PARTS:
    semi = (rad * sc[0] * SH, rad * sc[1] * SH, rad * sc[2] * SH)
    boulder(c[0], c[1], c[2], semi, seed * 0.7, seed, subdiv=4 if rad > 2 else 3)

# ---------------------------------------------------------------- dressing
def member(mat, a, b, w, t, up=(0, 1, 0)):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    z = d.normalized(); u = Vector(up) if abs(z.dot(Vector(up))) < 0.95 else Vector((1, 0, 0))
    x = u.cross(z).normalized(); y = z.cross(x)
    m = Matrix(((x.x * w, y.x * t, z.x * L, (a.x + b.x) / 2), (x.y * w, y.y * t, z.y * L, (a.y + b.y) / 2), (x.z * w, y.z * t, z.z * L, (a.z + b.z) / 2), (0, 0, 0, 1)))
    timber(BM[mat], m, (w, t, L), r, 2.2)

def log(a, b, rad, seg=8):
    a = Vector(a); b = Vector(b); d = b - a
    bmesh.ops.create_cone(BM["wood"], cap_ends=True, cap_tris=False, segments=seg, radius1=rad, radius2=rad * 0.8, depth=d.length,
                          matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
# driftwood jammed across the arch's low side and leaning against a pillar
log((2.2, 0.55, -3.0), (4.5, 0.35, -1.0), 0.17)
log((1.8, 0.4, 2.2), (4.0, 0.5, 3.2), 0.13)
log((2.4, 1.6, -3.4), (3.6, 0.5, -2.2), 0.10)
member("wood", (1.0, 0.15, 1.8), (2.6, 0.2, 0.9), 0.22, 0.05)
member("wood", (2.9, 0.3, -1.6), (4.2, 0.3, -0.3), 0.25, 0.05)

# lobster pot (rotted slat trap) wedged on the right of the arch
def pot(cx, cy, cz, yaw):
    M = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y")
    L_, W_, H_ = 0.9, 0.55, 0.38
    for sx in (-1, 1):
        for sz in (-1, 1):
            bmesh.ops.create_cube(BM["pot"], size=1.0, matrix=M @ Matrix.Translation((sx * (L_ / 2 - 0.02), H_ / 2, sz * (W_ / 2 - 0.02))) @ Matrix.Diagonal((0.04, H_, 0.04, 1)))
    for i in range(9):
        z = -W_ / 2 + 0.04 + i * (W_ - 0.08) / 8
        bmesh.ops.create_cube(BM["pot"], size=1.0, matrix=M @ Matrix.Translation((0, 0.02, z)) @ Matrix.Diagonal((L_, 0.025, 0.035, 1)))
    for i in range(8):                                                         # bow slats on top (a few missing)
        if i in (2, 5): continue
        x = -L_ / 2 + 0.06 + i * (L_ - 0.12) / 7
        bmesh.ops.create_cube(BM["pot"], size=1.0, matrix=M @ Matrix.Translation((x, H_ - 0.02 + 0.06 * math.sin(i / 7 * PI), 0)) @ Matrix.Diagonal((0.035, 0.025, W_, 1)))
    for sx in (-1, 1):
        bmesh.ops.create_cube(BM["pot"], size=1.0, matrix=M @ Matrix.Translation((sx * L_ / 2, H_ / 2, 0)) @ Matrix.Diagonal((0.03, 0.025, W_, 1)))
    for sz in (-1, 1):
        bmesh.ops.create_cube(BM["pot"], size=1.0, matrix=M @ Matrix.Translation((0, H_ / 2, sz * W_ / 2)) @ Matrix.Diagonal((L_, 0.025, 0.03, 1)))
    bmesh.ops.create_cube(BM["iron"], size=1.0, matrix=M @ Matrix.Translation((L_ / 2 - 0.02, H_ * 0.2, 0)) @ Matrix.Diagonal((0.18, 0.05, 0.4, 1)))   # brick ballast
pot(2.6, 0.12, 2.4, 0.7)
tube(BM["rope"], [(2.2, 0.35, 2.2), (1.8, 0.2, 1.6), (1.0, 0.1, 1.3), (0.3, 0.05, 1.0), (-0.6, 0.12, 1.8)], 0.02, 4)                         # warp from the pot

# tangled net draped over the right pillar's foot (a few crossing lines in a sheet)
for i in range(5):
    a0 = -3.2 + i * 0.33 + r.uniform(-0.05, 0.05)
    tube(BM["net"], [(2.1, 2.2 - i * 0.18, a0), (2.5, 1.3 - i * 0.12, a0 + 0.2), (2.4, 0.5, a0 + 0.3)], 0.012, 4)
for j in range(3):
    tube(BM["net"], [(2.15 + j * 0.06, 2.0 - j * 0.3, -3.4), (2.55 + j * 0.02, 1.6 - j * 0.3, -2.8), (2.4 + j * 0.04, 1.4 - j * 0.3, -2.0)], 0.012, 4)

# kelp and bladderwrack on the wet base, barnacle clumps
def strand(x, y, z, ln, dx, dz, seed, mat="kelp"):
    rr = random.Random(seed)
    bm = BM[mat]
    segs = 7; pts = [(x + dx * i / segs * ln + math.sin(i + seed) * 0.05, y - (i / segs) ** 2 * ln * 0.6, z + dz * i / segs * ln + math.cos(i * 0.8 + seed) * 0.05) for i in range(segs + 1)]
    L = []; R = []
    for i, p in enumerate(pts):
        w_ = 0.05 * (1 - 0.6 * i / segs) * (0.8 + 0.4 * math.sin(i * 1.3 + seed))
        L.append(bm.verts.new((p[0] - w_, p[1], p[2]))); R.append(bm.verts.new((p[0] + w_, p[1], p[2])))
    for i in range(segs):
        bm.faces.new((L[i], R[i], R[i + 1], L[i + 1]))
for i in range(22):
    a = r.uniform(0, TAU); d = r.uniform(2.0, 5.2)
    x = 0.2 + d * math.cos(a) * 0.9; z = d * math.sin(a) * 1.2
    strand(x, r.uniform(0.2, 0.9), z, r.uniform(0.4, 1.2), r.uniform(-1, 1), r.uniform(-1, 1), i + 3, "kelp" if i % 3 else "bladder")
for i in range(18):                                                           # bladderwrack bladders
    bmesh.ops.create_uvsphere(BM["bladder"], u_segments=6, v_segments=4, radius=0.035, matrix=Matrix.Translation((r.uniform(1.0, 4.5), r.uniform(0.15, 0.5), r.uniform(-4, 4))))

# ---------------------------------------------------------------- finish
NAMES = {"rock": "Granite", "wood": "Driftwood", "pot": "LobsterPot", "rope": "Line", "net": "Net", "kelp": "Kelp", "iron": "Ironwork", "bladder": "Bladderwrack"}
for k, bm in BM.items():
    if len(bm.faces):
        finish(NAMES[k], bm, M[k], smooth=(k in ("rock", "kelp", "bladder")))
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("sea_cave")
