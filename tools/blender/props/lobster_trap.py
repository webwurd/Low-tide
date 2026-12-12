"""Wooden lobster trap (new shore clutter; placed on the pier head, the cottage yard and the cove).

    python tools/blender/props/lobster_trap.py -- <outdir> [font.ttf]

Origin: floor, centre of the footprint, long side along X. 0.95 x 0.55 x 0.42 m to the top of the bow. Oak runners, spruce laths with gaps,
a half-round top (the bow) of bent laths, two net heads (funnel entrances) knitted from tarred twine, a brick ballast, a warp spliced to the
frame, and a faded buoy tag. Parts: Frame (runners and posts), Laths, Heads (twine), Brick, Warp.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, np, fbm, tube, finish, mat_image, mat_plain, timber, timber_tex, save_rgb

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1998)
PI = math.pi; TAU = 2 * PI
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("oak", "spruce", "brick")}
timber_tex(TEX["oak"], (0.13, 0.11, 0.09), (0.30, 0.26, 0.21), freq=14.0)
timber_tex(TEX["spruce"], (0.26, 0.22, 0.17), (0.50, 0.45, 0.38), freq=20.0)
def brick_tex(path):
    n = 256
    base = np.array((0.46, 0.24, 0.18))[None, None] * (0.7 + 0.6 * fbm(n, (4, 8, 16, 32), [1, .7, .5, .3])[..., None])
    sp = fbm(n, (32, 64), [1, .6]) > 0.8
    base[sp] = base[sp] * 0.6 + np.array((0.55, 0.54, 0.5)) * 0.4
    save_rgb(path, np.clip(base, 0, 1))
brick_tex(TEX["brick"])
M_OAK = mat_image("OakRunners", TEX["oak"], 0.9); M_LATH = mat_image("SpruceLaths", TEX["spruce"], 0.9)
M_TWINE = mat_plain("TarredTwine", (0.16, 0.14, 0.10), 0.95, 0.0); M_BRICK = mat_image("Brick", TEX["brick"], 0.95)
M_WARP = mat_plain("Warp", (0.32, 0.27, 0.19), 0.97, 0.0)
L, W, H = 0.95, 0.55, 0.30

def box(bm, mat_bm, cx, cy, cz, sx, sy, sz, tile=2.4, yaw=0.0):
    timber(bm, Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Diagonal((sx, sy, sz, 1.0)), (sx, sy, sz), r, tile)

bm = bmesh.new()                                         # runners, posts, end hoops
for sz in (-1, 1):
    box(bm, None, 0, 0.03, sz * (W / 2 - 0.03), L, 0.06, 0.06)                       # runners
    for sx in (-1, 1):
        box(bm, None, sx * (L / 2 - 0.03), H / 2, sz * (W / 2 - 0.03), 0.05, H, 0.05)   # posts
for sx in (-1, 1):
    box(bm, None, sx * (L / 2 - 0.03), H - 0.02, 0, 0.05, 0.05, W - 0.04)           # end plates
    box(bm, None, sx * (L / 2 - 0.03), 0.03, 0, 0.05, 0.05, W - 0.04)
finish("Frame", bm, M_OAK)

bm = bmesh.new()                                         # laths: floor, long sides (gaps), bowed top
for i in range(9):
    z = -W / 2 + 0.05 + i * (W - 0.1) / 8
    box(bm, None, 0, 0.065, z, L - 0.04, 0.02, 0.045, 2.0)                           # floor laths
for sz in (-1, 1):
    for k in range(4):
        box(bm, None, 0, 0.09 + k * 0.065, sz * (W / 2 - 0.01), L - 0.06, 0.04, 0.014, 2.0)
for i in range(9):                                       # bow: bent laths across, arching over the top
    x = -L / 2 + 0.1 + i * (L - 0.2) / 8
    for s in range(6):
        a0 = PI * s / 6; a1 = PI * (s + 1) / 6
        p0 = Vector((x, H + math.sin(a0) * 0.12 - 0.0, -W / 2 * math.cos(a0))); p1 = Vector((x, H + math.sin(a1) * 0.12, -W / 2 * math.cos(a1)))
        d = p1 - p0; Lm = d.length
        z_ = d.normalized(); x_ = Vector((1, 0, 0)); y_ = z_.cross(x_)
        m = Matrix(((x_.x * 0.04, y_.x * 0.014, z_.x * Lm, (p0.x + p1.x) / 2), (x_.y * 0.04, y_.y * 0.014, z_.y * Lm, (p0.y + p1.y) / 2),
                    (x_.z * 0.04, y_.z * 0.014, z_.z * Lm, (p0.z + p1.z) / 2), (0, 0, 0, 1)))
        timber(bm, m, (0.04, 0.014, Lm), r, 2.0)
finish("Laths", bm, M_LATH)

bm = bmesh.new()                                         # two net heads: funnels of twine on the long sides
for sz in (-1, 1):
    cx = 0.0
    for ring_i in range(5):
        t = ring_i / 4
        rad = 0.11 * (1 - 0.55 * t)
        for k in range(10):
            a0 = TAU * k / 10; a1 = TAU * (k + 1) / 10
            # a loose mesh: sloping strands from the rim inward (cone) plus hoops
            if ring_i < 4:
                p0 = (cx + math.cos(a0) * rad, 0.17 + math.sin(a0) * rad, sz * (W / 2 - 0.01 - 0.12 * t))
                rad2 = 0.11 * (1 - 0.55 * (ring_i + 1) / 4)
                p1 = (cx + math.cos(a0) * rad2, 0.17 + math.sin(a0) * rad2, sz * (W / 2 - 0.01 - 0.12 * (ring_i + 1) / 4))
                tube(bm, [p0, p1], 0.005, 3)
            p2 = (cx + math.cos(a0) * rad, 0.17 + math.sin(a0) * rad, sz * (W / 2 - 0.01 - 0.12 * t)); p3 = (cx + math.cos(a1) * rad, 0.17 + math.sin(a1) * rad, sz * (W / 2 - 0.01 - 0.12 * t))
            tube(bm, [p2, p3], 0.005, 3)
finish("Heads", bm, M_TWINE)

bm = bmesh.new()
box(bm, None, 0.25, 0.115, 0.12, 0.21, 0.075, 0.10, 1.0)
finish("Brick", bm, M_BRICK)
bm = bmesh.new()
tube(bm, [(L / 2 - 0.03, H + 0.1, 0.0), (L / 2 + 0.12, H + 0.1, 0.08), (L / 2 + 0.22, 0.05, 0.18), (L / 2 + 0.38, 0.02, 0.0), (L / 2 + 0.3, 0.02, -0.22)], 0.012, 5)
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.045, radius2=0.045, depth=0.1, matrix=Matrix.Translation((0.0, H + 0.18, 0.0)) @ Matrix.Rotation(PI / 2, 4, "Y"))
finish("Warp", bm, M_WARP, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("lobster_trap")
