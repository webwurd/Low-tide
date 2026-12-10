"""The keeper's cottage, outside (replaces the factory 'cottage' mesh; the front door is 'cottage_door', the interior is 'cottage_room').

    python tools/blender/props/cottage.py -- <outdir> [font.ttf]

Origin and layout are the factory cottage's (the scene, the 6.5 x 3.6 x 5.0 collider, the porch light at (0.9, 2.3, 3.1) and
the chimney smoke at (1.8, 6.3, -0.8) stay as they are): footing 6.9 x 5.4, walls 6.5 x 3.0 x 5.0 from y 0.3 to 3.3, front (+Z)
towards the lighthouse path, red-shingled gable roof on a 35 degree pitch with 0.5 m eaves, brick chimney at (1.8, -0.8).
New here: real lapped clapboard and shingle courses, sash windows (6 over 6) with casings, drip caps and sills, louvred
shutters on the front, a transom over the door, bargeboards, gutters and a downspout, a corbelled chimney with flashing and a
pot, a lantern on the porch, a stave rain barrel and a stack of split firewood. Window glass uses the game's own
window_glow material ("project_window_glow") so it dims by day and glows at night; the porch bulb is emissive.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      tube, finish, mat_image, mat_plain, mat_glow, wrap_xy, wrap_x, save_rgb, timber_tex)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1998)
PI = math.pi; TAU = 2 * PI

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

# ---------------------------------------------------------------- textures (512 tiles, wrapping)
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("clap", "shingle", "brick", "trim", "green", "granite", "iron", "bark", "cut")}

def clap_tex(path):
    """14 boards per 1.96 m tile: painted slate-blue clapboard, board-to-board tone, flaking to grey wood, mildew and salt."""
    n = 512; rng = np.random.default_rng(5)
    low = norm(wrap_xy(fbm(n, (3, 6, 12, 24), [1, .7, .5, .3])))
    hi = norm(wrap_xy(fbm(n, (48, 96, 192), [1, .7, .4])))
    row = (np.arange(n)[:, None] * 14 // n)
    tone = (rng.uniform(0.9, 1.1, 14))[row] * np.ones((1, n))
    base = np.array((0.38, 0.43, 0.45))[None, None] * (tone * (0.82 + 0.3 * low))[..., None]
    grain = (np.sin(np.linspace(0, 1, n)[None, :] * 2 * PI * 9 + hi * 4) * 0.5 + 0.5) * np.ones((n, 1))
    wood = np.array((0.50, 0.47, 0.42))[None, None] * (0.7 + 0.35 * (0.5 * grain + 0.5 * hi))[..., None]
    flake = wrap_xy(fbm(n, (12, 24, 48, 96), [1, .9, .7, .5])); flake = norm(flake) > 0.84
    col = np.where(flake[..., None], wood, base)
    # board edges: a dark shadow line under each board, a light line at the top lap
    ry = (np.arange(n) * 14 % n) / n
    col *= np.where(ry < 0.07, 0.72, 1.0)[:, None][..., None] if False else 1.0
    line = ((np.arange(n) * 14) % n) < 14
    col[line, :] *= 0.72
    mil = norm(wrap_xy(fbm(n, (2, 3, 5, 96), [1, .4, .3, .8]))) > 0.8
    col[mil] = col[mil] * 0.8 + np.array((0.17, 0.22, 0.16)) * 0.2
    save_rgb(path, wrap_xy(np.clip(col, 0, 1)) if False else np.clip(col, 0, 1))

def shingle_tex(path):
    """12 courses per 1.8 m tile (0.15 m exposure): cedar shingles in red-brown, grey-weathered and mossy, staggered joints."""
    n = 512; rng = np.random.default_rng(9)
    low = norm(wrap_xy(fbm(n, (3, 6, 12, 24), [1, .7, .5, .3])))
    img = np.zeros((n, n, 3))
    ch = n / 12
    for c in range(12):
        y0, y1 = int(c * ch), int((c + 1) * ch)
        x = -int(rng.integers(0, 40))
        while x < n:
            w = int(rng.integers(26, 52))
            tone = rng.uniform(0.75, 1.15)
            grey = rng.random() < 0.27
            col = np.array((0.31, 0.19, 0.15)) * tone if not grey else np.array((0.36, 0.33, 0.30)) * tone
            for xx in range(max(x, 0), min(x + w, n)):
                img[y0:y1, xx] = col
                f = (xx - x) / max(w, 1)
                img[y0:y1, xx] *= (0.78 + 0.22 * np.sin(f * PI))              # shingle rounded in tone
            img[y0:y1, max(x, 0):max(x, 0) + 2] *= 0.55                          # joint
            x += w
        img[y0:y0 + 3] *= 0.6                                                    # butt shadow line
        img[y1 - 8:y1] *= np.linspace(1.0, 0.86, 8)[:, None, None]
    img *= (0.84 + 0.3 * low)[..., None]
    moss = norm(wrap_xy(fbm(n, (4, 8, 16, 64), [1, .6, .4, .6]))) > 0.78
    img[moss] = img[moss] * 0.5 + np.array((0.20, 0.27, 0.15)) * 0.5
    save_rgb(path, np.clip(img, 0, 1))

def brick_tex(path):
    """20 courses per 1.6 m (0.08 m), bricks 0.2 m, soot and efflorescence."""
    n = 512; rng = np.random.default_rng(13)
    low = norm(wrap_xy(fbm(n, (3, 6, 12), [1, .7, .5])))
    img = np.zeros((n, n, 3)); mortar = np.array((0.52, 0.50, 0.46))
    ch = n / 20; bw = n / 8
    for c in range(20):
        y0, y1 = int(c * ch), int((c + 1) * ch)
        off = (bw / 2) if c % 2 else 0
        for b in range(9):
            x0 = int(b * bw - off); x1 = int(x0 + bw)
            tone = rng.uniform(0.78, 1.18)
            col = np.array((0.47, 0.25, 0.19)) * tone
            for xx in range(max(x0, 0), min(x1, n)):
                img[y0:y1, xx] = col
            img[y0:y1, max(x0, 0):max(x0, 0) + 3] = mortar
        img[y0:y0 + 3] = mortar
    img *= (0.85 + 0.25 * low)[..., None]
    sp = norm(wrap_xy(fbm(n, (64, 128), [1, .6]))) > 0.86
    img[sp] = img[sp] * 0.5 + 0.5 * np.array((0.66, 0.64, 0.60)) * 0.9
    save_rgb(path, np.clip(img, 0, 1))

def paint_tile(path, base, chips=0.88, grime=0.16, primer=(0.34, 0.27, 0.22)):
    n = 512
    low = norm(wrap_xy(fbm(n, (3, 6, 12, 24), [1, .7, .45, .3])))
    col = np.array(base)[None, None] * (1 - grime + grime * 1.6 * low[..., None])
    ch = norm(wrap_xy(fbm(n, (24, 48, 96, 192), [1, .9, .6, .4]))) > chips
    col[ch] = np.array(primer)
    save_rgb(path, np.clip(col, 0, 1))

def granite_tex(path):
    n = 512
    pink = np.array((0.45, 0.42, 0.41)); grey = np.array((0.57, 0.54, 0.51))
    sp = norm(fbm(n, (16, 32, 64, 128), [1, .8, .6, .5]))
    col = pink + (grey - pink) * sp[..., None]
    col = col * (0.82 + 0.3 * norm(fbm(n, (2, 4, 8), [1, .6, .4]))[..., None])
    speck = np.random.default_rng(3).random((n, n))
    col[speck > 0.985] = (0.22, 0.20, 0.19); col[speck < 0.01] = (0.80, 0.77, 0.72)
    col = wrap_xy(col)
    rngb = np.random.default_rng(11)
    for c in range(4):
        off = 0 if c % 2 == 0 else 128
        for b in range(2):
            x0 = (off + b * 256) % n
            col[c * 128:(c + 1) * 128][:, np.arange(x0, x0 + 256) % n] *= rngb.uniform(0.88, 1.08)
    d = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); dr = ImageDraw.Draw(d)
    for c in range(4):
        dr.line((0, c * 128, n, c * 128), fill=(66, 62, 60), width=3)
        off = 0 if c % 2 == 0 else 128
        for b in range(2):
            x = (off + b * 256) % n
            dr.line((x, c * 128, x, c * 128 + 128), fill=(66, 62, 60), width=3)
    d.filter(ImageFilter.GaussianBlur(0.8)).save(path)

clap_tex(TEX["clap"]); shingle_tex(TEX["shingle"]); brick_tex(TEX["brick"]); granite_tex(TEX["granite"])
paint_tile(TEX["trim"], (0.76, 0.75, 0.70), 0.93)
paint_tile(TEX["green"], (0.17, 0.29, 0.23), 0.90)
K.tex_noise(TEX["iron"], (0.08, 0.09, 0.09), (0.24, 0.22, 0.20), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.012, speck_col=(0.30, 0.16, 0.08))
K.tex_noise(TEX["bark"], (0.30, 0.26, 0.22), (0.50, 0.46, 0.40), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.01, speck_col=(0.12, 0.10, 0.09))
K.tex_wood(TEX["cut"], (0.55, 0.42, 0.28), (0.72, 0.58, 0.40), 5)
BARREL_TEX = os.path.join(OUT, "tex_barrel.png"); timber_tex(BARREL_TEX, (0.20, 0.17, 0.13), (0.38, 0.32, 0.25), freq=16.0)

MAT = {
    "clap": mat_image("Clapboard", TEX["clap"], 0.85), "shingle": mat_image("Shingles", TEX["shingle"], 0.9),
    "brick": mat_image("Brick", TEX["brick"], 0.9), "trim": mat_image("TrimPaint", TEX["trim"], 0.75),
    "green": mat_image("ShutterGreen", TEX["green"], 0.7), "granite": mat_image("Granite", TEX["granite"], 0.9),
    "iron": mat_image("Ironwork", TEX["iron"], 0.55, 0.3), "bark": mat_image("Bark", TEX["bark"], 0.9),
    "cut": mat_image("SplitWood", TEX["cut"], 0.85), "barrel": mat_image("BarrelWood", BARREL_TEX, 0.85),
    # the game's own window glass (dim by day, lamplit by night): PropLoader maps project_<name> to res://assets/materials/<name>.tres
    "glass": mat_plain("project_window_glow", (0.11, 0.13, 0.16), 0.15, 0.0),
    "bulb": mat_glow("PorchBulb", (1.0, 0.81, 0.54), 4.0),
    "lead": mat_plain("Flashing", (0.34, 0.35, 0.36), 0.6, 0.5),
    "water": mat_plain("RainWater", (0.05, 0.07, 0.08), 0.1, 0.0),
}
BM = {k: bmesh.new() for k in MAT}

# ---------------------------------------------------------------- box helpers with texture coordinates following the box's own axes
def mbox(mat, M, size, scale=1.0):
    bm = BM[mat]
    Mb = M @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    verts = bmesh.ops.create_cube(bm, size=1.0, matrix=Mb)["verts"]
    inv = Mb.inverted(); uv = bm.loops.layers.uv.verify()
    for f in {f for v in verts for f in v.link_faces}:
        nl = inv.to_3x3() @ f.normal
        ax = max(range(3), key=lambda i: abs(nl[i]))
        a, b = [i for i in range(3) if i != ax]
        for l in f.loops:
            c = inv @ l.vert.co
            l[uv].uv = (c[a] * size[a] / scale, c[b] * size[b] / scale)

def T(x, y, z): return Matrix.Translation((x, y, z))
def RY(a): return Matrix.Rotation(a, 4, "Y")
def RX(a): return Matrix.Rotation(a, 4, "X")
def RZ(a): return Matrix.Rotation(a, 4, "Z")

def lap_strip(mat, M, u0, u1, v0, h, depth, scale):
    """A lapped board along local x (u0..u1) from local height v0 to v0+h, thick at the bottom edge, flush at the top."""
    bm = BM[mat]; uv = bm.loops.layers.uv.verify()
    prof = [(0.0, v0), (depth, v0), (depth * 0.6, v0 + h - 0.012), (0.0, v0 + h)]
    ring0 = [bm.verts.new(M @ Vector((u0, y, z))) for z, y in prof]
    ring1 = [bm.verts.new(M @ Vector((u1, y, z))) for z, y in prof]
    def mk(vs, uvs):
        f = bm.faces.new(vs)
        for l, u in zip(f.loops, uvs): l[uv].uv = u
    for i in range(4):
        j = (i + 1) % 4
        mk([ring0[i], ring0[j], ring1[j], ring1[i]], [(u0 / scale, prof[i][1] / scale), (u0 / scale, prof[j][1] / scale), (u1 / scale, prof[j][1] / scale), (u1 / scale, prof[i][1] / scale)])
    mk(ring0[::-1], [(u0 / scale, p[1] / scale) for p in prof][::-1]); mk(ring1, [(u1 / scale, p[1] / scale) for p in prof])

def wall_frame(yaw, o): return T(*o) @ RY(yaw)

# ---------------------------------------------------------------- footing, walls, corner boards, cornice
WX, WZ, WY0, WY1 = 3.25, 2.5, 0.3, 3.3
mbox("granite", T(0, -0.01, 0), (6.9, 0.72, 5.4), 1.0)
mbox("trim", T(0, 0.375, 0), (7.0, 0.05, 5.5), 1.0)                       # water-table ledge on the footing
mbox("clap", T(0, 1.8, 0), (6.5, 3.0, 5.0), 1.96)
for cx in (-3.2, 3.2):
    for cz in (-2.45, 2.45):
        mbox("trim", T(cx, 1.8, cz), (0.2, 3.05, 0.2), 1.0)
for cz in (-2.54, 2.54):
    mbox("trim", T(0, 3.2, cz), (6.6, 0.22, 0.08), 1.0)
# lapped clapboards on all four walls (boards 0.14 m)
BOARD = 0.14
for (yaw, o, half) in ((0.0, (0, 0, WZ), 3.1), (PI, (0, 0, -WZ), 3.1), (PI / 2, (WX, 0, 0), 2.3), (-PI / 2, (-WX, 0, 0), 2.3)):
    M = wall_frame(yaw, o)
    y = WY0 + 0.04
    while y + BOARD <= 3.12:
        lap_strip("clap", M, -half, half, y, BOARD, 0.032, 1.96)
        y += BOARD
# gables (x = +-3.25): rows shrink with the roof line
GH = 1.75
for sx in (-1, 1):
    M = wall_frame(sx * PI / 2, (sx * WX, 0, 0))
    mbox("clap", T(sx * 3.15, 3.3 + GH / 3, 0), (0.2, GH * 2 / 3 + 0.02, 3.4), 1.96) if False else None
    y = 3.3
    while y + BOARD < 3.3 + GH - 0.1:
        wlen = 2.5 * (1 - (y + BOARD - 3.3) / GH) - 0.05
        lap_strip("clap", M, -wlen, wlen, y, BOARD, 0.032, 1.96)
        y += BOARD
# gable core: a triangular prism
def gable_core(sx):
    bm = BM["clap"]; uv = bm.loops.layers.uv.verify()
    x0, x1 = sx * 3.05, sx * 3.25
    pts = [(-2.5, 3.3), (2.5, 3.3), (0.0, 3.3 + GH)]
    a = [bm.verts.new((x0, y, z)) for z, y in pts]; b = [bm.verts.new((x1, y, z)) for z, y in pts]
    def mk(vs):
        f = bm.faces.new(vs)
        for l in f.loops: l[uv].uv = (l.vert.co.z / 1.96, l.vert.co.y / 1.96)
    mk(a[::-1]); mk(b)
    for i in range(3):
        j = (i + 1) % 3
        mk([a[i], a[j], b[j], b[i]])
gable_core(-1); gable_core(1)

# ---------------------------------------------------------------- roof: slab, courses, eave fascia, ridge, bargeboards
pitch = math.atan2(1.75, 2.5)
run = 2.5 + 0.48
SL = run / math.cos(pitch)
ridge = Vector((0, 5.15, 0))
S, C = math.sin(pitch), math.cos(pitch)
for side in (1.0, -1.0):
    d = Vector((0, -S, C * side)); n = Vector((0, C, S * side))
    Mc = T(*(ridge + d * SL * 0.5 + n * 0.02)) @ RX(pitch * side)
    mbox("shingle", Mc, (7.3, 0.16, SL), 1.8)
    # shingle courses (laps) from the eave up
    E = ridge + d * SL + n * 0.10
    vup = Vector((0, S, -C * side)); t = Vector((1, 0, 0))
    Mr = Matrix(((t.x, vup.x, n.x, E.x), (t.y, vup.y, n.y, E.y), (t.z, vup.z, n.z, E.z), (0, 0, 0, 1)))
    v = 0.0
    while v + 0.15 < SL - 0.1:
        lap_strip("shingle", Mr, -3.65, 3.65, v, 0.15, 0.03, 1.8)
        v += 0.15
    mbox("trim", T(*(ridge + d * SL + n * -0.04)) @ RX(pitch * side), (7.32, 0.2, 0.06), 1.0)           # eave fascia
    mbox("shingle", T(*(ridge + d * 0.08 + n * 0.17)) @ RX(pitch * side), (7.35, 0.04, 0.26), 1.8)     # ridge cap boards
    for bx in (-3.66, 3.66):                                                                              # bargeboards on the rake
        mbox("trim", T(bx, *(ridge + d * SL * 0.5 + n * 0.02))[0:1] if False else T(bx, (ridge + d * SL * 0.5 + n * 0.02).y, (ridge + d * SL * 0.5 + n * 0.02).z) @ RX(pitch * side), (0.045, 0.24, SL + 0.05), 1.0)
    # half-round gutter along the eave, on iron brackets
    ge = ridge + d * (SL + 0.02) + n * -0.17
    tube(BM["lead"], [(-3.6, ge.y, ge.z), (3.6, ge.y, ge.z)], 0.045, 6) if False else None
# gutters: written after the loop so the tube helper can use the right bmesh
class _B: pass
for side in (1.0, -1.0):
    d = Vector((0, -S, C * side)); n = Vector((0, C, S * side))
    ge = ridge + d * (SL + 0.02) + n * -0.17
    tube(BM["lead"], [(-3.55, ge.y, ge.z), (3.55, ge.y, ge.z)], 0.05, 6)
    for bx in (-3.0, -1.0, 1.0, 3.0):
        tube(BM["iron"], [(bx, ge.y + 0.06, ge.z - 0.0), (bx, ge.y - 0.04, ge.z + 0.0)], 0.012, 4)
# downspout on the front-left corner and a short return toward the barrel
gz = ridge.z + (SL + 0.02) * C - 0.0
gy = ridge.y - (SL + 0.02) * S - 0.17 * C
tube(BM["lead"], [(-3.48, gy - 0.02, 2.82), (-3.48, 0.6, 2.82)], 0.038, 6)
tube(BM["lead"], [(-3.48, 0.6, 2.82), (-3.62, 0.42, 2.45), (-3.72, 0.38, 2.0)], 0.038, 6)

# ---------------------------------------------------------------- chimney: brick, corbelled cap, flashing, pot
CX, CZ = 1.8, -0.8
mbox("brick", T(CX, 4.35, CZ), (0.82, 2.9, 0.82), 1.6)
for (w, y0, h) in ((0.92, 5.62, 0.08), (1.0, 5.70, 0.08)):
    mbox("brick", T(CX, y0 + h / 2, CZ), (w, h, w), 1.6)
mbox("granite", T(CX, 5.85, CZ), (1.08, 0.14, 1.08), 1.0)
mbox("lead", T(CX, 3.55, CZ + 0.46), (0.98, 0.06, 0.14), 1.0)                          # flashing on the uphill face
mbox("lead", T(CX, 3.7, CZ - 0.46), (0.98, 0.06, 0.14), 1.0)
for sx in (-1, 1):
    mbox("lead", T(CX + sx * 0.46, 3.5, CZ), (0.12, 0.06, 0.98), 1.0)
bmI = BM["iron"]
bmesh.ops.create_cone(bmI, cap_ends=True, cap_tris=False, segments=10, radius1=0.2, radius2=0.15, depth=0.42,
                      matrix=T(CX, 6.14, CZ) @ RX(-PI / 2))
mbox("iron", T(CX, 6.37 - 0.02, CZ), (0.4, 0.04, 0.4), 1.0)

# ---------------------------------------------------------------- windows (local frame: wall plane z = 0, +Z outward, origin at the opening centre)
def window(M, w=1.0, h=1.2, shutters=True):
    W_ = lambda mat, x, y, z, sx, sy, sz, sc=1.0: mbox(mat, M @ T(x, y, z), (sx, sy, sz), sc)
    for sx in (-1, 1):
        W_("trim", sx * (w / 2 + 0.06), 0, 0.045, 0.12, h + 0.14, 0.09)                  # side casings
    W_("trim", 0, h / 2 + 0.12, 0.05, w + 0.34, 0.13, 0.10)                              # head casing
    W_("trim", 0, h / 2 + 0.20, 0.075, w + 0.42, 0.04, 0.15)                             # drip cap
    W_("trim", 0, -h / 2 - 0.09, 0.10, w + 0.40, 0.07, 0.22)                             # sill
    W_("trim", 0, -h / 2 - 0.19, 0.035, w + 0.2, 0.12, 0.05)                             # apron
    W_("glass", 0, 0, 0.05, w, h, 0.012)                                                 # the game's window glass
    st = 0.045; d = 0.045; zz = 0.075
    for (s0, s1) in ((-h / 2, 0.02), (-0.02, h / 2)):                                     # lower and upper sash
        hh = s1 - s0; cy = (s0 + s1) / 2
        W_("trim", 0, s0 + st / 2, zz, w, st, d); W_("trim", 0, s1 - st / 2, zz, w, st, d)
        for sx in (-1, 1): W_("trim", sx * (w / 2 - st / 2), cy, zz, st, hh, d)
        for k in (1, 2): W_("trim", 0, s0 + hh * k / 3, zz + 0.004, w, 0.016, d - 0.012)
        W_("trim", 0, cy, zz + 0.004, 0.016, hh, d - 0.012)
    W_("iron", 0, 0.0, 0.10, 0.07, 0.02, 0.03)                                            # sash lock
    if shutters:
        for sx in (-1, 1):
            cx = sx * (w / 2 + 0.38); sh = h + 0.2
            W_("green", cx, 0, 0.065, 0.46, sh, 0.04)
            for yy in (-sh / 2 + 0.05, sh / 2 - 0.05):
                W_("green", cx, yy, 0.093, 0.46, 0.09, 0.018)
            for sl in range(9):
                yy = -sh / 2 + 0.17 + sl * (sh - 0.34) / 8
                mbox("green", M @ T(cx, yy, 0.095) @ RX(-0.5), (0.34, 0.035, 0.03), 1.0)
            for hy in (-sh / 2 + 0.18, sh / 2 - 0.18):
                W_("iron", cx + sx * -0.21, hy, 0.103, 0.08, 0.03, 0.012)                  # strap hinge
            W_("iron", sx * (w / 2 + 0.17), -h * 0.5 - 0.02, 0.09, 0.04, 0.04, 0.03)      # shutter dog

for wx in (-1.75, 1.75):
    window(T(wx, 1.95, 2.5), 1.0, 1.2, True)
for wx in (-1.6, 1.6):
    window(T(wx, 1.95, -2.5) @ RY(PI), 1.0, 1.2, False)
for sx in (-1, 1):
    window(T(sx * WX, 1.95, 0) @ RY(sx * PI / 2), 0.9, 1.1, False)
    window(T(sx * WX, 4.0, 0) @ RY(sx * PI / 2), 0.6, 0.6, False)
# Transom over the front door (the door and its frame are the separate cottage_door model)
M = T(0, 2.78, 2.5)
mbox("trim", M @ T(0, 0, 0.045), (1.3, 0.34, 0.09), 1.0)
mbox("glass", M @ T(0, 0, 0.1), (0.92, 0.2, 0.012), 1.0)
for k in (-1, 1):
    mbox("trim", M @ T(k * 0.153, 0, 0.1), (0.016, 0.2, 0.02), 1.0)

# ---------------------------------------------------------------- porch lantern on an iron bracket (the PorchLight is a node in the scene)
tube(BM["iron"], [(0.9, 2.28, 2.52), (0.9, 2.42, 2.62), (0.9, 2.46, 2.82)], 0.016, 5)
mbox("iron", T(0.9, 2.36, 2.52), (0.1, 0.22, 0.03), 1.0)
LX, LY, LZ = 0.9, 2.2, 2.82
bmI = BM["iron"]
bmesh.ops.create_cone(bmI, cap_ends=True, cap_tris=False, segments=8, radius1=0.09, radius2=0.12, depth=0.06,
                      matrix=T(LX, LY - 0.0, LZ) @ RX(-PI / 2))                           # base
bmesh.ops.create_cone(bmI, cap_ends=True, cap_tris=False, segments=8, radius1=0.15, radius2=0.03, depth=0.12,
                      matrix=T(LX, LY + 0.42, LZ) @ RX(-PI / 2))                          # cap
for k in range(4):
    a = TAU * k / 4 + PI / 4
    mbox("iron", T(LX + 0.1 * math.cos(a), LY + 0.2, LZ + 0.1 * math.sin(a)), (0.02, 0.38, 0.02), 1.0)
bmb = BM["bulb"]
bmesh.ops.create_uvsphere(bmb, u_segments=8, v_segments=6, radius=0.075, matrix=T(LX, LY + 0.2, LZ))

# ---------------------------------------------------------------- rain barrel (stave barrel with iron hoops) at (-3.75, 0.34, 1.7)
bx, by, bz = -3.75, 0.34, 1.7
def barrel_profile():
    prof = [(0.36, 0.0), (0.40, 0.2), (0.42, 0.45), (0.40, 0.7), (0.36, 0.9)]
    return prof
seg = 16
rings = []
bmB = BM["barrel"]; uvB = bmB.loops.layers.uv.verify()
prof = barrel_profile()
for rr, y in prof:
    rings.append([bmB.verts.new((bx + rr * math.cos(TAU * k / seg), by + y, bz + rr * math.sin(TAU * k / seg))) for k in range(seg)])
for a_, b_, (r0, y0), (r1, y1) in zip(rings, rings[1:], prof, prof[1:]):
    for k in range(seg):
        k2 = (k + 1) % seg
        f = bmB.faces.new((a_[k], a_[k2], b_[k2], b_[k]))
        for l, (u, vv) in zip(f.loops, ((k, y0), (k + 1, y0), (k + 1, y1), (k, y1))):
            l[uvB].uv = (u / seg * 3.0, vv * 1.2)
top = bmB.faces.new(rings[-1][::-1])
for l in top.loops: l[uvB].uv = (l.vert.co.x * 2, l.vert.co.z * 2)
bmesh.ops.recalc_face_normals(bmB, faces=bmB.faces)
bmI = BM["iron"]
for hy, hr in ((0.1, 0.385), (0.3, 0.41), (0.62, 0.41), (0.8, 0.385)):
    rr0 = [[bmI.verts.new((bx + rad * math.cos(TAU * k / seg), by + y, bz + rad * math.sin(TAU * k / seg))) for k in range(seg)]
           for rad, y in ((hr - 0.005, hy), (hr + 0.012, hy), (hr + 0.012, hy + 0.045), (hr - 0.005, hy + 0.045))]
    for i in range(4):
        i2 = (i + 1) % 4
        for k in range(seg):
            k2 = (k + 1) % seg
            bmI.faces.new((rr0[i][k], rr0[i][k2], rr0[i2][k2], rr0[i2][k]))
bmW = BM["water"]
bmesh.ops.create_circle(bmW, cap_ends=True, radius=0.33, segments=16, matrix=T(bx, by + 0.82, bz) @ RX(-PI / 2))

# ---------------------------------------------------------------- firewood stack against the back wall (log ends face -Z)
def log(bsides, bcaps, x, y, z0, z1, rad):
    n = 8
    ph = r.uniform(0, 6.28)
    a = [(x + rad * math.cos(ph + TAU * k / n) * r.uniform(0.92, 1.05), y + rad * math.sin(ph + TAU * k / n) * r.uniform(0.92, 1.05)) for k in range(n)]
    uvs = bsides.loops.layers.uv.verify(); uvc = bcaps.loops.layers.uv.verify()
    v0 = [bsides.verts.new((px, py, z0)) for px, py in a]; v1 = [bsides.verts.new((px, py, z1)) for px, py in a]
    for k in range(n):
        k2 = (k + 1) % n
        f = bsides.faces.new((v0[k], v0[k2], v1[k2], v1[k]))
        for l, (u, vv) in zip(f.loops, ((k, z0), (k + 1, z0), (k + 1, z1), (k, z1))): l[uvs].uv = (u / n * 2, vv * 1.5)
    for zz, rev in ((z0, True), (z1, False)):
        vs = [bcaps.verts.new((px, py, zz)) for px, py in a]
        f = bcaps.faces.new(vs[::-1] if rev else vs)
        for l in f.loops: l[uvc].uv = ((l.vert.co.x - x) * 3 + 0.5, (l.vert.co.y - y) * 3 + 0.5)
bs = BM["bark"]; bc = BM["cut"]
for row in range(4):
    for i in range(6 - row):
        rad = r.uniform(0.09, 0.125)
        zlen = r.uniform(0.82, 0.95)
        log(bs, bc, -1.4 + i * 0.26 + row * 0.13 + r.uniform(-0.01, 0.01), 0.45 + row * 0.215 + rad * 0.3, -2.5 - 0.02 - zlen - r.uniform(0, 0.06), -2.52, rad)
for sx in (-1.56, 0.08):                                                          # end stakes holding the stack
    mbox("barrel", T(sx, 0.62, -2.96), (0.06, 1.1, 0.06), 1.0)

# ---------------------------------------------------------------- finish
SMOOTH = {"barrel": True, "water": True, "bark": True}
for k, bm in BM.items():
    if len(bm.faces):
        finish({"clap": "Clapboard", "shingle": "Shingles", "brick": "Brick", "trim": "Trim", "green": "Shutters", "granite": "Footing", "iron": "Ironwork",
                "bark": "Firewood", "cut": "FirewoodEnds", "barrel": "RainBarrel", "glass": "WindowGlass", "bulb": "PorchBulb", "lead": "Flashing", "water": "BarrelWater"}[k],
               bm, MAT[k], smooth=SMOOTH.get(k, False))
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("cottage")
