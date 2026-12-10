"""Cast-iron spiral stair (replaces the factory 'spiral_stair'): newel with a collar under every tread, diamond-plate
treads with a stiffening web, round iron balusters, a worn timber handrail following the helix.

    python tools/blender/props/spiral_stair.py -- <outdir> [font.ttf]

Origin: centre of the newel on the floor. 11 treads, 0.27 m rise, 0.52 rad turn per tread, treads reach r = 0.75 (a real
spiral is about 1.5 m across; the factory stair was 2 m with a 0.27 m rise). 17 treads at a 0.2 m rise: the top ones pass
through the stairwell opening in the watch-room ceiling (y = 3.0) into the shaft above. The factory rail and balusters sat
on the wrong side of the treads; here they stand on the tread rims.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Image, ImageDraw, ImageFilter, np, fbm, lathe, tube, finish, mat_image, mat_plain

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng

STEPS, RISE, TURN = 17, 0.20, 0.52
CEIL = 3.55

# ------------------------------------------------------------ textures
def save_tread(path, size=512):
    """Diamond-plate cast iron: dark paint, raised lozenges worn bright on top, rust in the low spots."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cell = size / 8.0
    u = ((xx + yy) / cell) % 1.0; v = ((xx - yy) / cell) % 1.0
    ridge = (np.minimum(abs(u - 0.5), abs(v - 0.5)) < 0.09).astype(np.float32)
    n = fbm(size, (3, 6, 12, 24, 64), [1, .7, .5, .35, .25])
    base = np.array([0.055, 0.058, 0.062])[None, None] * (0.8 + 0.5 * n)[..., None]
    col = base + ridge[..., None] * np.array([0.10, 0.10, 0.10])[None, None] * (0.6 + 0.8 * n)[..., None]
    rust = fbm(size, (5, 10, 24), [1, .6, .4]) > 0.7
    col[rust] = col[rust] * 0.4 + np.array([0.20, 0.09, 0.05]) * 0.6
    wear = (rng.random((size, size)) > 0.996)
    col[wear] = np.array([0.35, 0.33, 0.30])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_iron(path, size=256):
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    col = np.array([0.05, 0.055, 0.06])[None, None] * (0.8 + 0.6 * n)[..., None]
    rust = fbm(size, (4, 9, 20), [1, .6, .4]) > 0.74
    col[rust] = col[rust] * 0.35 + np.array([0.22, 0.10, 0.05]) * 0.65
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

TT, TI, TW = (os.path.join(OUT, f"tex_{k}.png") for k in ("tread", "iron", "rail"))
save_tread(TT); save_iron(TI)
K.tex_wood(TW, (0.17, 0.12, 0.08), (0.27, 0.19, 0.12), 14, scuff=0.12, worn=(0.42, 0.32, 0.22))
M_TREAD = mat_image("DiamondPlate", TT, 0.6, 0.2)
M_IRON = mat_image("CastIron", TI, 0.6, 0.2)
M_RAIL = mat_image("RailTimber", TW, 0.55)

def up(bm, s=0):
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a, c, b)

def uv_top(bm, scale=3.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * scale, l.vert.co.z * scale)

def uv_cyl(bm, per_m=2.0, around=2.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        us = [math.atan2(l.vert.co.z, l.vert.co.x) / (2 * math.pi) + 0.5 for l in f.loops]
        ref = us[0]
        for l, u in zip(f.loops, us):
            while u - ref > 0.5: u -= 1
            while ref - u > 0.5: u += 1
            l[uv].uv = (u * around, l.vert.co.y * per_m)

# ------------------------------------------------------------ newel: column, base flange, a collar under each tread
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.27, 0.0), (0.27, 0.03), (0.22, 0.05), (0.15, 0.10), (0.095, 0.16), (0.075, 0.2), (0.075, 3.7), (0.095, 3.72), (0, 3.74)], 20)
up(bm); uv_cyl(bm)
finish("Newel", bm, M_IRON, smooth=True)
bm = bmesh.new()
for s in range(STEPS):
    y = RISE * (s + 1)
    n0 = len(bm.verts)
    lathe(bm, [(0.075, y - 0.075), (0.115, y - 0.07), (0.115, y - 0.02), (0.075, y - 0.015)], 14)
    up(bm, n0)
uv_cyl(bm)
finish("Collars", bm, M_IRON, smooth=True)

# ------------------------------------------------------------ treads
R0, R1 = 0.07, 0.75
W0, W1 = 0.10, 0.17                               # half width at the newel and at the rim
def tread(bm, a, y):
    """Trapezoidal plate with a stiffening web, laid at angle a (direction (cos a, sin a) in x,z)."""
    ca, sa = math.cos(a), math.sin(a)
    def P(r, w, yy):
        return bm.verts.new((r * ca - w * sa, yy, r * sa + w * ca))
    pts = [(R0, -W0), (R1, -W1), (R1 + 0.0, W1), (R0, W0)]
    top = [P(r, w, y + 0.02) for r, w in pts]
    bot = [P(r, w, y - 0.02) for r, w in pts]
    bm.faces.new(top[::-1]); bm.faces.new(bot)
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    # web: a narrow rib under the middle of the tread, tapering to the rim
    web = [(0.12, -0.012), (R1 - 0.02, -0.012), (R1 - 0.02, 0.012), (0.12, 0.012)]
    wt = [P(r, w, y - 0.02) for r, w in web]
    wb = [P(r, w, y - 0.075) for r, w in web]
    bm.faces.new(wb); 
    for i in range(4):
        bm.faces.new((wb[i], wb[(i + 1) % 4], wt[(i + 1) % 4], wt[i]))
    # rim lip upturned 0.012 along the outer edge
bm = bmesh.new()
for s in range(STEPS):
    tread(bm, s * TURN, RISE * (s + 1))
uv_top(bm)
finish("Treads", bm, M_TREAD, bevel=0.004)

# brass nosing along each rim and a small cast bracket under each tread
M_BRASS = mat_plain("Brass", (0.62, 0.45, 0.2), 0.4, 0.5)
bm = bmesh.new()
for s_ in range(STEPS):
    a = s_ * TURN; y = RISE * (s_ + 1)
    ca, sa = math.cos(a), math.sin(a)
    def P(r, w, yy):
        return (r * ca - w * sa, yy, r * sa + w * ca)
    tube(bm, [P(R1 - 0.004, -W1 + 0.01, y + 0.024), P(R1 - 0.004, W1 - 0.01, y + 0.024)], 0.008, 5)
uv_cyl(bm, 3.0, 1.0)
finish("Nosing", bm, M_BRASS, smooth=True)
bm = bmesh.new()
for s_ in range(STEPS):
    a = s_ * TURN; y = RISE * (s_ + 1)
    ca, sa = math.cos(a), math.sin(a)
    def P(r, w, yy):
        return (r * ca - w * sa, yy, r * sa + w * ca)
    tube(bm, [P(0.13, 0.0, y - 0.075), P(0.30, 0.0, y - 0.12), P(0.50, 0.0, y - 0.05)], 0.010, 5)   # arched web strut
uv_cyl(bm, 3.0, 1.0)
finish("Struts", bm, M_IRON, smooth=True)

# ------------------------------------------------------------ balusters and handrail
RB = 0.71
bm = bmesh.new()
usable = [s for s in range(STEPS) if RISE * (s + 1) + 0.92 <= CEIL]
for s in usable:
    a = s * TURN; y = RISE * (s + 1)
    tube(bm, [(RB * math.cos(a), y + 0.02, RB * math.sin(a)), (RB * math.cos(a), y + 0.90, RB * math.sin(a))], 0.011, 5)
    # foot collar and top cap
    tube(bm, [(RB * math.cos(a), y + 0.02, RB * math.sin(a)), (RB * math.cos(a), y + 0.07, RB * math.sin(a))], 0.020, 6)
    tube(bm, [(RB * math.cos(a), y + 0.46, RB * math.sin(a)), (RB * math.cos(a), y + 0.49, RB * math.sin(a))], 0.017, 6)   # ring bead
uv_cyl(bm, 3.0, 1.0)
finish("Balusters", bm, M_IRON, smooth=True)

bm = bmesh.new()
last = usable[-1]
pts = []
for i in range(int(last * 4) + 1):
    t = i / 4.0
    a = t * TURN
    pts.append((RB * math.cos(a), RISE * (t + 1) + 0.93, RB * math.sin(a)))
tube(bm, pts, 0.028, 7)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * 0.7 + l.vert.co.z * 0.3, l.vert.co.y * 0.7)
finish("Handrail", bm, M_RAIL, smooth=True)

K.export_glb("spiral_stair")
