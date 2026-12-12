"""Gannet Rock lighthouse (1884): granite plinth, whitewashed tapered tower with a red day-mark band, bracketed
iron gallery, glazed lantern with a red roof. Replaces the factory 'lighthouse' mesh (the lens and the keeper's
door are separate nodes in the scene: 'lighthouse_lens', 'lighthouse_door').

    python tools/blender/props/lighthouse.py -- <outdir> [font.ttf]

Origin: the scene origin of Lighthouse.tscn (tower axis, y = 0 at the plinth's ground line, plinth base at -1.4,
vent-ball rod tip at 24.9). The keeper's door faces +Z (toward the cottage and pier). Dimensions follow the factory
tower exactly (radius 3.3 m at y 3.1 tapering to 2.25 m at 17.7; gallery at 18.0; lantern to 23.3) so the
collider, the beam pivot (y 19.8) and the lens line up. Paint, stone courses, rust bleed and salt are in the textures.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      tube, finish, mat_image, mat_plain, mat_glow, mat_glass, FaceBuilder, wrap_x, wrap_xy, save_rgb)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1884)
PI = math.pi; TAU = 2 * PI

def tower_r(y): return 3.3 - 1.05 * (min(max((y - 3.1) / 14.6, 0.0), 1.0) ** 1.1)
Y0, Y1 = 3.1, 17.7            # tower start / end (texture v spans this)
BAND = (9.25, 12.75)
BRACKETS = 16
WINDOWS = [(6.6, 0.0), (10.8, PI * 0.75), (14.8, -PI * 0.6)]     # height, angle (0 = +Z, as the factory)

# ---------------------------------------------------------------- textures
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("tower", "granite", "iron", "trim", "cap")}

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

def tower_tex(path):
    """u around (0.5 at +Z... wraps), v up the tower from Y0 to Y1 (image top = Y1)."""
    W = H = 1024
    ys = np.linspace(Y1, Y0, H)[:, None] * np.ones((1, W))
    us = np.ones((H, 1)) * np.linspace(0, 1, W, endpoint=False)[None, :]      # 0..1 = angle from -Z around
    low = norm(wrap_x(fbm(H, (3, 6, 12, 24), [1, .7, .45, .3])))
    hi = norm(wrap_x(fbm(H, (48, 96, 192), [1, .7, .4])))
    white = np.array((0.80, 0.79, 0.74)); red = np.array((0.40, 0.125, 0.105)); stone = np.array((0.44, 0.42, 0.39))
    inband = (ys > BAND[0]) & (ys < BAND[1])
    edge = np.clip(1 - np.abs(ys - np.where(ys < 11, BAND[0], BAND[1])) / 0.06, 0, 1)   # soft edge of the red
    base = np.where(inband[..., None], red[None, None] * (0.80 + 0.35 * low[..., None]),
                    white[None, None] * (0.80 + 0.28 * low[..., None]))
    # masonry courses (faint) under the paint: 0.42 m courses with staggered joints
    course = np.floor((ys - Y0) / 0.42)
    cy = ((ys - Y0) / 0.42) % 1.0
    mortar = (cy < 0.06) | (cy > 0.97)
    circ = TAU * 2.9
    jw = 0.9 / circ
    joint = (((us + (course % 2) * 0.5 * jw) % jw) < 0.0035)
    base = np.where((mortar | joint)[..., None], base * 0.972, base)
    # paint failure: chips to grey stone, mostly low and under the gallery
    chip_n = norm(wrap_x(fbm(H, (16, 32, 64, 128), [1, .9, .6, .4])))
    pw = 0.09 + 0.14 * np.clip((6.5 - ys) / 4.0, 0, 1) + 0.07 * np.clip((ys - 15.5) / 2.2, 0, 1)
    chip = chip_n > 1 - pw
    base = np.where(chip[..., None], stone[None, None] * (0.8 + 0.4 * hi[..., None]), base)
    # grime and algae near the splash zone, salt bloom a little above
    low_g = np.clip((5.5 - ys) / 3.0, 0, 1)[..., None]
    base = base * (1 - 0.5 * low_g) + np.array((0.16, 0.20, 0.13))[None, None] * 0.5 * low_g * (0.5 + hi[..., None])
    # rust streaks below each gallery bracket and each window sill; soot above the lantern door side
    img = np.clip(base, 0, 1)
    rng = np.random.default_rng(1884)
    def streak(u, y_top, ln, w, col, k):
        x = int((u % 1.0) * W)
        top = int((Y1 - y_top) / (Y1 - Y0) * H)
        for dy in range(int(ln / (Y1 - Y0) * H)):
            yy = top + dy
            if yy >= H: break
            f = (1 - dy / (ln / (Y1 - Y0) * H)) ** 1.5 * k
            for dx in range(-w, w + 1):
                xx = (x + dx) % W
                img[yy, xx] = img[yy, xx] * (1 - f) + np.array(col) * f
    for i in range(BRACKETS):
        a = TAU * i / BRACKETS
        streak(0.5 + a / TAU, 17.7, rng.uniform(1.0, 3.2), int(rng.integers(2, 6)), (0.35, 0.19, 0.10), 0.55)
    for (wy, wa) in WINDOWS:
        streak(0.5 + wa / TAU, wy - 0.7, 2.4, 6, (0.30, 0.25, 0.20), 0.30)
    for _ in range(20):
        streak(rng.random(), rng.uniform(8, 17), rng.uniform(0.6, 2.0), 1, (0.55, 0.52, 0.46), 0.30)
    # darker weather staining on the lee side of the red band, soft sun-bleach on one side
    img = img * (0.93 + 0.07 * np.cos((us - 0.9) * TAU))[..., None]
    img = wrap_x(img)
    save_rgb(path, np.clip(img, 0, 1))

def granite_tex(path):
    n = 512
    pink = np.array((0.45, 0.42, 0.41)); grey = np.array((0.57, 0.54, 0.51))
    sp = norm(fbm(n, (16, 32, 64, 128), [1, .8, .6, .5]))
    col = pink + (grey - pink) * sp[..., None]
    low = norm(fbm(n, (2, 4, 8), [1, .6, .4]))
    col = col * (0.82 + 0.3 * low[..., None])
    speck = np.random.default_rng(3).random((n, n))
    col[speck > 0.985] = (0.22, 0.20, 0.19); col[speck < 0.01] = (0.80, 0.77, 0.72)
    lich = norm(fbm(n, (6, 12, 24), [1, .7, .4])) > 0.82
    col[lich] = col[lich] * 0.6 + np.array((0.45, 0.50, 0.38)) * 0.4
    col = wrap_xy(col)
    rngb = np.random.default_rng(11)
    for c in range(4):
        off = 0 if c % 2 == 0 else 128
        for b in range(2):
            x0 = (off + b * 256) % n
            tone = rngb.uniform(0.88, 1.08) * np.array((rngb.uniform(0.97, 1.03), 1.0, rngb.uniform(0.97, 1.05)))
            xs_ = (np.arange(x0, x0 + 256) % n)
            col[c * 128:(c + 1) * 128][:, xs_] *= tone
    # block joints: 4 courses per tile (2 m), 2 blocks per course, staggered
    img = (np.clip(col, 0, 1) * 255).astype(np.uint8)
    d = Image.fromarray(img); dr = ImageDraw.Draw(d)
    for c in range(4):
        y = c * 128
        dr.line((0, y, n, y), fill=(66, 62, 60), width=3)
        off = 0 if c % 2 == 0 else 128
        for b in range(2):
            x = (off + b * 256) % n
            dr.line((x, y, x, y + 128), fill=(66, 62, 60), width=3)
    d = d.filter(ImageFilter.GaussianBlur(0.8))
    d.save(path)

def trim_tex(path):
    n = 512
    low = norm(wrap_xy(fbm(n, (3, 6, 12, 24), [1, .7, .5, .3])))
    col = np.array((0.80, 0.79, 0.74))[None, None] * (0.80 + 0.28 * low[..., None])
    ch = norm(wrap_xy(fbm(n, (24, 48, 96, 192), [1, .9, .6, .4]))) > 0.88
    col[ch] = (0.36, 0.28, 0.22)
    save_rgb(path, col)

def cap_tex(path):
    n = 512
    low = norm(wrap_x(fbm(n, (3, 6, 12, 24), [1, .7, .5, .3])))
    col = np.array((0.40, 0.125, 0.105))[None, None] * (0.78 + 0.4 * low[..., None])
    ch = norm(wrap_x(fbm(n, (24, 48, 96, 192), [1, .9, .6, .4]))) > 0.90
    col[ch] = (0.26, 0.17, 0.13)
    # salt-bleached streaks running down the cone
    xs = np.linspace(0, 1, n)[None, :] * np.ones((n, 1))
    st = norm(wrap_x(fbm(n, (48, 96, 4), [1, .6, .1]))) > 0.86
    col[st] = col[st] * 0.85 + np.array((0.55, 0.50, 0.45)) * 0.15
    save_rgb(path, wrap_x(col))

tower_tex(TEX["tower"]); granite_tex(TEX["granite"]); trim_tex(TEX["trim"]); cap_tex(TEX["cap"])
K.tex_noise(TEX["iron"], (0.08, 0.09, 0.09), (0.25, 0.23, 0.20), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.012, speck_col=(0.30, 0.16, 0.08))

M_TOWER = mat_image("Whitewash", TEX["tower"], 0.85)
M_GRANITE = mat_image("Granite", TEX["granite"], 0.9)
M_TRIM = mat_image("TrimPaint", TEX["trim"], 0.8)
M_CAP = mat_image("RedRoof", TEX["cap"], 0.75)
M_IRON = mat_image("BlackIron", TEX["iron"], 0.55, 0.35)
M_GLASS = mat_glass("LanternGlass", (0.75, 0.85, 0.88), 0.16)
# the game's own window glass (dim by day, lamplit by night): PropLoader maps project_<name> to res://assets/materials/<name>.tres
M_GLOW = mat_plain("project_window_glow", (0.11, 0.13, 0.16), 0.15, 0.0)
M_COPPER = mat_plain("Conductor", (0.42, 0.30, 0.20), 0.5, 0.5)

# ---------------------------------------------------------------- revolved surfaces about the y axis, +Z at angle 0
def ylathe(fb, profile, seg, uvfn, closed_top=False):
    """profile [(r, y), ...] walked with the outside on its right (up the wall, inward across the top).
    uvfn(k_frac, r, y) -> (u, v). Points: (r sin a, y, r cos a), a = TAU k/seg."""
    P = lambda rr, y, a: (rr * math.sin(a), y, rr * math.cos(a))
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        dr, dy = r1 - r0, y1 - y0
        L = math.hypot(dr, dy)
        if L < 1e-6: continue
        nr, ny = dy / L, -dr / L
        for k in range(seg):
            a0, a1 = TAU * k / seg, TAU * (k + 1) / seg
            am = (a0 + a1) / 2
            want = (nr * math.sin(am), ny, nr * math.cos(am))
            fb.face([P(r0, y0, a0), P(r0, y0, a1), P(r1, y1, a1), P(r1, y1, a0)] if r0 > 1e-6 or r1 > 1e-6 else [],
                    [uvfn(k / seg, r0, y0), uvfn((k + 1) / seg, r0, y0), uvfn((k + 1) / seg, r1, y1), uvfn(k / seg, r1, y1)], want)

def uv_wrap(R, tile=2.0, y_scale=1.0):
    """Granite/paint tiles: u around (integer repeats), v up."""
    n = max(1, round(TAU * R / tile))
    return lambda kf, rr, y: (kf * n, y * y_scale / tile)

def prism(bm, cx, cy, cz, sx, sy, sz, yaw=0.0):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Diagonal((sx, sy, sz, 1.0)))

def place(bm, kind, d, y, yaw, local):
    """Create a box at local (x, y, z) offset (sx, sy, sz) in a frame at radial direction d / height y rotated by yaw."""
    pass

def ring_pts(R, y, n, a0=0.0):
    return [(R * math.sin(a0 + TAU * i / n), y, R * math.cos(a0 + TAU * i / n)) for i in range(n + 1)]

# ---------------------------------------------------------------- tower (whitewash lathe)
fb = B = FaceBuilder()
prof = []
steps = 24
for i in range(steps + 1):
    y = Y0 + (Y1 - Y0) * i / steps
    prof.append((tower_r(y), y))
TOWER_SEG = 40
ylathe(fb, prof, TOWER_SEG, lambda kf, rr, y: (0.5 + kf, (y - Y0) / (Y1 - Y0)))
finish("Tower", fb.bm, M_TOWER, smooth=True, recalc=False)

# ---------------------------------------------------------------- granite: plinth, door surround, steps, window surrounds
fb = FaceBuilder()
plinth = [(4.45, -1.4), (4.45, 0.15), (4.3, 0.3), (4.12, 0.42), (4.0, 2.55), (3.86, 2.7), (3.86, 2.85), (3.5, 3.05), (3.3, 3.12)]
ylathe(fb, plinth, 40, uv_wrap(4.45))
finish("Plinth", fb.bm, M_GRANITE, smooth=True, recalc=False)
bm = bmesh.new()
# Keeper's door surround: jambs, lintel and hood; opening 1.2 m wide, door panel (separate node) sits in it.
for sx in (-0.8, 0.8):
    prism(bm, sx, 1.25, 4.0, 0.4, 2.5, 0.76)
prism(bm, 0, 2.7, 4.0, 2.0, 0.4, 0.78)
prism(bm, 0, 3.0, 4.06, 2.4, 0.16, 0.9)
prism(bm, 0, 0.07, 4.62, 2.3, 0.16, 1.15)             # threshold step
prism(bm, 0, -0.02, 5.1, 1.9, 0.18, 0.55)              # lower step
# Stair windows: stone surround, sill, hood
for (wy, wa) in WINDOWS:
    rr = tower_r(wy) - 0.05
    M = Matrix.Translation((math.sin(wa) * rr, wy, math.cos(wa) * rr)) @ Matrix.Rotation(wa, 4, "Y")
    def lb(dx, dy, dz, sx, sy, sz):
        bmesh.ops.create_cube(bm, size=1.0, matrix=M @ Matrix.Translation((dx, dy, dz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    lb(-0.40, 0, 0.05, 0.16, 1.22, 0.3); lb(0.40, 0, 0.05, 0.16, 1.22, 0.3)     # jambs
    lb(0, 0.64, 0.05, 0.96, 0.14, 0.32)                                         # lintel
    lb(0, -0.66, 0.08, 0.98, 0.12, 0.40)                                        # sill
K.uv_box(bm, 0.5)
finish("GraniteDetail", bm, M_GRANITE)

# dark reveal behind the door panel so the opening is not see-through
bm = bmesh.new()
prism(bm, 0, 1.3, 4.29, 1.2, 2.4, 0.08)
finish("DoorReveal", bm, M_IRON)

# ---------------------------------------------------------------- cornice rings and string course (white trim)
fb = FaceBuilder()
tw = uv_wrap(3.3, 1.5)
for yb in BAND:
    rb = tower_r(yb)
    ylathe(fb, [(rb - 0.02, yb - 0.07), (rb + 0.06, yb - 0.05), (rb + 0.06, yb + 0.05), (rb - 0.02, yb + 0.07)], 40, tw)
ylathe(fb, [(3.3, 2.97), (3.56, 3.02), (3.56, 3.1), (3.3, 3.16)], 40, tw)
finish("Cornice", fb.bm, M_TRIM, smooth=True, recalc=False)

# ---------------------------------------------------------------- gallery: corbel flare, brackets, deck, rails
rt = tower_r(Y1)
fb = FaceBuilder()
ylathe(fb, [(rt, 17.45), (rt + 0.14, 17.72), (2.75, 17.93), (3.0, 17.97), (3.2, 18.0)], 40, uv_wrap(3.2, 1.5))
ylathe(fb, [(3.2, 18.0), (3.26, 18.04), (3.26, 18.2), (3.2, 18.24), (0.0, 18.24)], 40, uv_wrap(3.2, 1.5))      # deck, edge and top
ylathe(fb, [(3.04, 18.24), (3.04, 18.31), (3.24, 18.31), (3.24, 18.24)], 40, uv_wrap(3.2, 1.5))                  # toe rail
finish("Gallery", fb.bm, M_IRON, smooth=False, recalc=False)

bm = bmesh.new()
for i in range(BRACKETS):
    a = TAU * i / BRACKETS
    M = Matrix.Translation((math.sin(a) * (rt + 0.02), 17.4, math.cos(a) * (rt + 0.02))) @ Matrix.Rotation(a, 4, "Y")
    # triangular bracket in the radial/vertical plane, 0.12 thick (tangent direction x)
    pts = [(0.0, 0.0), (0.0, 0.55), (0.72, 0.58)]
    top = [bm.verts.new(M @ Vector((-0.06, py, pz))) for pz, py in pts]
    bot = [bm.verts.new(M @ Vector((0.06, py, pz))) for pz, py in pts]
    bm.faces.new(top[::-1]); bm.faces.new(bot)
    for j in range(3):
        bm.faces.new((top[j], top[(j + 1) % 3], bot[(j + 1) % 3], bot[j]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
finish("Brackets", bm, M_IRON)

bm = bmesh.new()
RP = 3.08
for i in range(24):
    a = TAU * i / 24
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5, radius1=0.04, radius2=0.032, depth=1.0,
                          matrix=Matrix.Translation((RP * math.sin(a), 18.74, RP * math.cos(a))) @ Matrix.Rotation(-PI / 2, 4, "X"))
tube(bm, ring_pts(RP, 19.24, 40), 0.045, 5)
tube(bm, ring_pts(RP, 18.74, 40), 0.026, 4)
finish("Rails", bm, M_IRON)

# ---------------------------------------------------------------- lantern: parapet drum, mullions, astragals, glass, roof, ball, rod
fb = FaceBuilder()
ylathe(fb, [(1.95, 18.24), (1.95, 19.0), (2.03, 19.07), (2.03, 19.14), (1.86, 19.14), (1.86, 19.2)], 12, lambda kf, rr, y: (kf * 4, y), )
finish("Parapet", fb.bm, M_IRON, smooth=False, recalc=False)

bm = bmesh.new()
for i in range(12):
    a = TAU * i / 12 + PI / 12
    prism(bm, 1.86 * math.sin(a), 20.2, 1.86 * math.cos(a), 0.07, 2.2, 0.08, yaw=a)
for yy in (19.6, 20.2, 20.75):
    tube(bm, ring_pts(1.87, yy, 12, PI / 12), 0.022, 4)
tube(bm, ring_pts(1.87, 21.28, 12, PI / 12), 0.03, 4)
# lantern door frame (iron) on the +Z face
a = PI / 12 + 0.0
prism(bm, 0, 20.2, 1.9, 0.05, 2.2, 0.1)     # (kept thin: reads as a sash bar behind the glass)
finish("LanternCage", bm, M_IRON)

fb = FaceBuilder()
ylathe(fb, [(1.84, 19.14), (1.84, 21.3)], 12, lambda kf, rr, y: (kf, y))
fb2 = fb
finish("LanternGlass", fb.bm, M_GLASS, smooth=False, recalc=False)

fb = FaceBuilder()
cap_u = lambda kf, rr, y: (kf * 3, (y - 21.2) * 0.9)
ylathe(fb, [(0.0, 21.22), (2.26, 21.22), (2.26, 21.3), (2.34, 21.37), (2.22, 21.5), (1.82, 22.0), (1.26, 22.55), (0.62, 23.0), (0.20, 23.25), (0.14, 23.3), (0.0, 23.32)], 32, cap_u)
finish("RoofCap", fb.bm, M_CAP, smooth=True, recalc=False)

fb = FaceBuilder()
ball = [(0.0, 23.29)] + [(0.26 * math.cos(-PI / 2 + PI * i / 8), 23.55 + 0.26 * math.sin(-PI / 2 + PI * i / 8)) for i in range(1, 8)] + [(0.0, 23.81)]
ylathe(fb, [(0.1, 23.3), (0.1, 23.32)] + ball[1:-1] + [(0.06, 23.8), (0.025, 23.82), (0.025, 24.9), (0.0, 24.92)], 12, lambda kf, rr, y: (kf, y * 0.3))
finish("VentBall", fb.bm, M_IRON, smooth=True, recalc=False)
bm = bmesh.new()
prism(bm, 0, 24.45, 0, 0.04, 0.04, 0.8)               # vane arm
prism(bm, 0, 24.45, 0.46, 0.03, 0.2, 0.14)            # tail
prism(bm, 0, 24.45, -0.47, 0.03, 0.12, 0.12)          # head
finish("Vane", bm, M_IRON)

# ---------------------------------------------------------------- lens: the same design as the lantern room's lens (tools/prop_assets.gd
# _lantern_lens), 1:1, standing on the lantern floor (y 18.24): cast iron pedestal, seven barrel-shaped glass rings with
# brass bands, eight bowed brass struts, domed crown and flue. The glowing burner is the separate 'Lens' mesh (the game lights it).
FY = 18.24
BRASS = mat_plain("Brass", (0.50, 0.38, 0.20), 0.45, 0.7)
M_PRISM = mat_glass("LensGlass", (0.85, 0.92, 0.90), 0.30, 0.08)
fb = FaceBuilder()
ylathe(fb, [(0.0, FY), (0.42, FY), (0.42, FY + 0.08), (0.28, FY + 0.14), (0.22, FY + 0.5), (0.3, FY + 0.56), (0.36, FY + 0.6), (0.0, FY + 0.6)], 20, lambda kf, rr, y: (kf * 2, y))
finish("LensPedestal", fb.bm, M_IRON, smooth=False, recalc=False)
fg = FaceBuilder(); fbr = FaceBuilder()
for i in range(7):
    y0 = FY + 0.62 + i * 0.16
    t = (i + 0.5) / 7 - 0.5
    rad = 0.46 - t * t * 0.5
    ylathe(fg, [(rad - 0.04, y0), (rad, y0 + 0.05), (rad, y0 + 0.11), (rad - 0.05, y0 + 0.16)], 20, lambda kf, rr, y: (kf * 2, y * 2))
    ylathe(fbr, [(rad + 0.002, y0 - 0.008), (rad + 0.012, y0), (rad + 0.012, y0 + 0.01), (rad + 0.002, y0 + 0.016)], 20, lambda kf, rr, y: (kf * 3, y))
ylathe(fbr, [(0.0, FY + 1.76), (0.42, FY + 1.76), (0.3, FY + 1.86), (0.12, FY + 1.92), (0.0, FY + 1.93)], 20, lambda kf, rr, y: (kf * 3, y))
finish("LensGlass", fg.bm, M_PRISM, smooth=False, recalc=False)
finish("LensBrass", fbr.bm, BRASS, smooth=False, recalc=False)
bm = bmesh.new()
for i in range(8):
    a = TAU * i / 8
    tube(bm, [(0.45 * math.cos(a), FY + 0.6, 0.45 * math.sin(a)), (0.47 * math.cos(a), FY + 1.18, 0.47 * math.sin(a)), (0.42 * math.cos(a), FY + 1.76, 0.42 * math.sin(a))], 0.012, 4)
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.05, radius2=0.04, depth=0.4,
                      matrix=Matrix.Translation((0, FY + 2.12, 0)) @ Matrix.Rotation(-PI / 2, 4, "X"))
finish("LensStruts", bm, BRASS)

# ---------------------------------------------------------------- lightning conductor down the north (-Z) side
bm = bmesh.new()
pts = []
for i in range(0, 9):
    y = 3.2 + (17.9 - 3.2) * i / 8
    rr = tower_r(min(y, Y1)) + 0.035
    pts.append((0.0, y, -rr))
tube(bm, pts, 0.012, 4)
finish("Conductor", bm, M_COPPER)

# ---------------------------------------------------------------- stair window panes
bm = bmesh.new()
for (wy, wa) in WINDOWS:
    rr = tower_r(wy) - 0.05
    prism(bm, math.sin(wa) * (rr + 0.13), wy, math.cos(wa) * (rr + 0.13), 0.60, 1.0, 0.06, yaw=wa)
finish("WindowGlow", bm, M_GLOW)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("lighthouse")
