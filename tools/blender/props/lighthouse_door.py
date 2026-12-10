"""Keeper's door of the lighthouse (replaces the factory 'lighthouse_door', the interactable "Enter the lighthouse").

    python tools/blender/props/lighthouse_door.py -- <outdir> [font.ttf]

Authored in the lighthouse's own space (the same space island_assets.gd builds the door in), so it drops in through
PropLoader with an identity transform: 1.12 x 2.2 m, bottom at y 0.05, front face z 4.41 in the granite surround
(the tower GLB leaves a 1.2 m opening). Parts: Planks (five vertical boards), Battens (ledges and brace), Ironwork
(strap hinges with pintles, nail heads, keeper plate), Knob (brass, own origin on its turning axis at (0.38, 1.12, 4.44)).
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      finish, mat_image, mat_plain, beam_between, save_rgb)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1884)
PI = math.pi
W, H = 1.12, 2.2
X0, Y0 = -W / 2, 0.05
ZB, ZF = 4.34, 4.41            # back and front of the planks
NPL = 5
PW = W / NPL

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("paint", "iron")}

def paint_tex(path):
    """Planar over the door: u across (0..1 = left..right), v up. Keeper-red paint, flaking to grey wood, rust under the straps."""
    n = 1024
    u = np.linspace(0, 1, n)[None, :] * np.ones((n, 1))
    v = np.linspace(1, 0, n)[:, None] * np.ones((1, n))           # image top = door top
    low = norm(fbm(n, (3, 6, 12, 24), [1, .7, .45, .3])); hi = norm(fbm(n, (48, 96, 192), [1, .7, .4]))
    red = np.array((0.40, 0.125, 0.105))[None, None] * (0.78 + 0.42 * low[..., None])
    # grey wood grain showing through where the paint has gone (vertical grain, per plank offset)
    plank = np.floor(u * NPL)
    grain = np.sin((u * 140 + norm(fbm(n, (2, 4), [1, .5])) * 6 + plank * 1.7) * PI) * 0.5 + 0.5
    wood = np.array((0.46, 0.42, 0.37))[None, None] * (0.65 + 0.4 * (0.6 * grain + 0.4 * hi))[..., None]
    wear = 0.18 + 0.22 * np.clip((0.35 - v) / 0.35, 0, 1) + 0.10 * np.clip((u - 0.8) / 0.2, 0, 1)    # worst at the foot and the weather edge
    flake = norm(fbm(n, (12, 24, 48, 96), [1, .9, .7, .5])) > 1 - wear
    col = np.where(flake[..., None], wood, red)
    # darker rim round each flake reads as lifted paint
    # salt and rain streaks running down the planks
    rng = np.random.default_rng(1884)
    img = np.clip(col, 0, 1)
    def streak(x0, ytop, ln, w, c, k):
        x = int(x0 * n); top = int((1 - ytop) * n)
        for dy in range(int(ln * n / H)):
            yy = top + dy
            if yy >= n: break
            f = (1 - dy / (ln * n / H)) ** 1.4 * k
            for dx in range(-w, w + 1):
                xx = min(max(x + dx, 0), n - 1)
                img[yy, xx] = img[yy, xx] * (1 - f) + np.array(c) * f
    for _ in range(22):
        streak(rng.random(), rng.uniform(0.5, 1.0), rng.uniform(0.2, 0.9), int(rng.integers(1, 3)), (0.62, 0.58, 0.52), 0.35)
    # rust bleed under the strap hinges and nails
    for yy in ((0.35 - Y0) / H, (1.95 - Y0) / H):
        for i in range(7):
            streak(0.04 + i * 0.07 + rng.uniform(-0.01, 0.01), yy + 0.01, rng.uniform(0.2, 0.5), 1, (0.34, 0.18, 0.10), 0.5)
    # plank seams
    for k in range(1, NPL):
        x = int(k * n / NPL)
        img[:, x - 2:x + 2] *= 0.55
    # damp, algae and salt at the foot
    foot = np.clip((0.12 - v) / 0.12, 0, 1)[..., None]
    img = img * (1 - 0.45 * foot) + np.array((0.16, 0.2, 0.14))[None, None] * 0.45 * foot * (0.5 + hi[..., None])
    save_rgb(path, np.clip(img, 0, 1))

paint_tex(TEX["paint"])
K.tex_noise(TEX["iron"], (0.07, 0.07, 0.07), (0.20, 0.17, 0.14), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.012, speck_col=(0.30, 0.16, 0.08))
M_PAINT = mat_image("DoorPaint", TEX["paint"], 0.8)
M_IRON = mat_image("DoorIron", TEX["iron"], 0.55, 0.35)
M_BRASS = mat_plain("Brass", (0.50, 0.38, 0.20), 0.4, 0.75)

def planar_uv(bm):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((p.x - X0) / W, (p.y - Y0) / H)

def cube(bm, cx, cy, cz, sx, sy, sz, yaw=0.0, roll=0.0):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(roll, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0)))

# ---------------------------------------------------------------- planks (slightly different heights and gaps, a touch of warp)
bm = bmesh.new()
for i in range(NPL):
    cx = X0 + PW * (i + 0.5)
    cube(bm, cx, Y0 + H / 2 + r.uniform(-0.004, 0.0), (ZB + ZF) / 2 + r.uniform(-0.003, 0.003), PW - 0.008, H - r.uniform(0, 0.006), ZF - ZB, roll=r.uniform(-0.002, 0.002))
planar_uv(bm)
finish("Planks", bm, M_PAINT)

# ---------------------------------------------------------------- ledges and brace
bm = bmesh.new()
for y in (0.38, 1.15, 1.92):
    cube(bm, 0.0, y, ZF + 0.014, W - 0.06, 0.15, 0.03)
beam_between(bm, (X0 + 0.12, 0.45, ZF + 0.043), (-X0 - 0.12, 1.08, ZF + 0.043), 0.11, 0.03, r) if False else None
# diagonal brace from the hinge-side foot up to the latch-side middle, laid as a rotated board
a = math.atan2(1.15 - 0.38, W - 0.35)
cube(bm, 0.0, 0.76, ZF + 0.044, math.hypot(W - 0.35, 1.15 - 0.38) - 0.08, 0.11, 0.03, roll=-a)
planar_uv(bm)
finish("Battens", bm, M_PAINT)

# ---------------------------------------------------------------- ironwork: straps, pintles, nails, keeper plate
bm = bmesh.new()
for y in (0.38, 1.92):
    cube(bm, X0 + 0.42, y, ZF + 0.037, 0.84, 0.085, 0.014)                 # strap, tapering is hidden by the ledge
    cube(bm, X0 + 0.02, y, ZF + 0.03, 0.05, 0.12, 0.05)                     # eye on the hinge edge
    for i in range(6):
        cube(bm, X0 + 0.12 + i * 0.14, y, ZF + 0.047, 0.026, 0.026, 0.016)
cube(bm, X0 + 0.42, 1.15, ZF + 0.037, 0.0, 0.0, 0.0) if False else None
cube(bm, 0.38, 0.92, ZF + 0.034, 0.07, 0.15, 0.012)                          # keeper plate
cube(bm, 0.38, 0.92, ZF + 0.041, 0.016, 0.07, 0.006)                         # keyhole slot (reads dark in the texture-less iron)
cube(bm, 0.38, 1.15, ZF + 0.034, 0.12, 0.07, 0.01)                           # knob rose backing
planar = bm.loops.layers.uv.verify()
K.uv_box(bm, 1.5)
finish("Ironwork", bm, M_IRON)

# ---------------------------------------------------------------- brass knob (own origin on its turning axis)
bm = bmesh.new()
prof = [(0.0, 0.0), (0.075, 0.0), (0.075, 0.012), (0.03, 0.02), (0.022, 0.05), (0.04, 0.06), (0.052, 0.085), (0.05, 0.11), (0.03, 0.135), (0.0, 0.14)]
rings = []
seg = 14
for rr, z in prof:
    if rr == 0: rings.append([bm.verts.new((0, 0, z))])
    else: rings.append([bm.verts.new((rr * math.cos(2 * PI * k / seg), rr * math.sin(2 * PI * k / seg), z)) for k in range(seg)])
for a_, b_ in zip(rings, rings[1:]):
    for k in range(seg):
        k2 = (k + 1) % seg
        if len(a_) == 1: bm.faces.new((a_[0], b_[k2], b_[k]))
        elif len(b_) == 1: bm.faces.new((a_[k], a_[k2], b_[0]))
        else: bm.faces.new((a_[k], a_[k2], b_[k2], b_[k]))
bmesh.ops.translate(bm, verts=bm.verts, vec=(0.38, 1.15, ZF + 0.039 - 0.0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
finish("Knob", bm, M_BRASS, smooth=True, pivot=(0.38, 1.15, ZF + 0.039))

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("lighthouse_door")
