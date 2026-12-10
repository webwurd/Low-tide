"""Washed-up acoustic research buoy in the sea cave (replaces the factory 'acoustic_buoy'; an interactable, "Examine Washed-Up Acoustic Buoy").

    python tools/blender/props/acoustic_buoy.py -- <outdir> [font.ttf]

Origin: the factory buoy's, on the float's axis (Y up), float centre at y 1.0 (radius 1.0, 1.64 m tall), mast to about y 3.9, hydrophone cage
hanging to y -0.6. Red enamel float, chalked and flaking to primer and rust, a white band round the top, a bolted iron equator band, three
lifting eyes and legs carrying the mast, an instrument box with a brass plate, radar reflector and an unlit lamp, a hinged service hatch
(six bolts and a gasket) on the +Z side, and under it the hydrophone cage with a snapped chain, crusted with barnacles and wrapped in kelp.
Parts: Float, Band (iron), Hatch, Mast (iron), Instruments, Lamp, Cage (iron), Hydrophone (bronze), Chain, Barnacles, Kelp.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, ImageFont, np, fbm, tube, torus,
                      finish, mat_image, mat_plain, mat_glass, FaceBuilder, ylathe, wrap_x, save_rgb)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1999)
PI = math.pi; TAU = 2 * PI
SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("float", "iron", "barn")}

def float_tex(path):
    """u around (0.5 = +Z, where the service hatch is), v up the float (y 0.18 .. 1.82)."""
    W = H = 1024
    ys = np.linspace(1.82, 0.18, H)[:, None] * np.ones((1, W))
    f = norm(wrap_x(fbm(H, (3, 6, 12, 24), [1, .7, .5, .3]))); hi = norm(wrap_x(fbm(H, (48, 96, 192), [1, .7, .4])))
    red = np.array((0.38, 0.10, 0.09))[None, None] * (0.72 + 0.5 * f[..., None])
    # chalking: sun-faded top, darker and greasier near the water line
    fade = np.clip((ys - 1.0) / 0.8, 0, 1)[..., None]
    red = red * (1 - 0.35 * fade) + np.array((0.62, 0.40, 0.36)) * 0.35 * fade * (0.5 + f[..., None])
    band = (ys > 1.42) & (ys < 1.56)
    img = np.where(band[..., None], np.array((0.66, 0.65, 0.60))[None, None] * (0.78 + 0.3 * f[..., None]), red)
    chip = norm(wrap_x(fbm(H, (24, 48, 96, 192), [1, .9, .7, .5])))
    pw = 0.09 + 0.12 * np.clip((1.0 - ys) / 0.8, 0, 1)
    ch = chip > 1 - pw
    prim = chip > 1 - pw * 0.45
    img = np.where(ch[..., None], np.array((0.36, 0.22, 0.17))[None, None], img)
    img = np.where(prim[..., None], np.array((0.30, 0.15, 0.09))[None, None] * (0.7 + 0.6 * hi[..., None]), img)
    # barnacle crust and weed on the lower half (it floated low)
    barn = (ys < 0.78) & (norm(wrap_x(fbm(H, (64, 128, 256), [1, .9, .6]))) > 0.62 - 0.2 * np.clip((0.55 - ys) / 0.4, 0, 1))
    img = np.where(barn[..., None], np.array((0.64, 0.63, 0.58))[None, None] * (0.7 + 0.4 * hi[..., None]), img)
    weed = (ys < 0.5) & (norm(wrap_x(fbm(H, (8, 24, 64), [1, .7, .5]))) > 0.5)
    img = np.where(weed[..., None], np.array((0.11, 0.16, 0.07))[None, None], img)
    # stencilled lettering on the white band, +Z side
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(pil)
    fn = ImageFont.truetype(SANS, 56)
    try: fn.set_variation_by_axes([800])
    except Exception: pass
    cy = int((1.82 - 1.49) / 1.64 * H)
    d.text((W // 2, cy), "ACOUSTIC RESEARCH", font=fn, fill=(70, 30, 26), anchor="mm")
    fs = ImageFont.truetype(SANS, 36)
    try: fs.set_variation_by_axes([700])
    except Exception: pass
    d.text((int(W * 0.25), cy), "PROPERTY OF U.S. GOVT", font=fs, fill=(70, 30, 26), anchor="mm")
    d.text((int(W * 0.75), cy), "DO NOT MOVE", font=fs, fill=(70, 30, 26), anchor="mm")
    out = np.asarray(pil, np.float32) / 255.0
    # the lettering is weathered too
    wear = norm(wrap_x(fbm(H, (48, 96, 192), [1, .8, .5]))) > 0.78
    out = np.where((wear & band)[..., None], np.array((0.50, 0.48, 0.44))[None, None], out)
    # rust streaks running down from the equator band and the lifting eyes
    rng = np.random.default_rng(3)
    for _ in range(30):
        x = int(rng.integers(0, W)); top = int((1.82 - 1.12) / 1.64 * H); ln = int(rng.integers(60, 360)); w = int(rng.integers(1, 5))
        for dy in range(ln):
            yy = top + dy
            if yy >= H: break
            k = (1 - dy / ln) ** 1.4 * 0.5
            for dx in range(-w, w + 1):
                xx = (x + dx) % W
                out[yy, xx] = out[yy, xx] * (1 - k) + np.array((0.34, 0.17, 0.09)) * k
    save_rgb(path, np.clip(out, 0, 1))
float_tex(TEX["float"])
K.tex_noise(TEX["iron"], (0.10, 0.10, 0.10), (0.30, 0.19, 0.12), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.025, speck_col=(0.36, 0.18, 0.08))
def barn_tex(path):
    n = 512
    base = np.array((0.14, 0.13, 0.12))[None, None] * (0.7 + 0.6 * norm(fbm(n, (4, 8, 24), [1, .7, .5]))[..., None])
    crust = norm(fbm(n, (32, 64, 128, 256), [1, .9, .7, .5])) > 0.5
    col = np.where(crust[..., None], np.array((0.64, 0.63, 0.58)) * (0.75 + 0.35 * norm(fbm(n, (96, 192), [1, .6]))[..., None]), base)
    save_rgb(path, np.clip(col, 0, 1))
barn_tex(TEX["barn"])
M_FLOAT = mat_image("BuoyEnamel", TEX["float"], 0.6, 0.0)
M_IRON = mat_image("BuoyIron", TEX["iron"], 0.6, 0.35)
M_BARN = mat_image("Barnacles", TEX["barn"], 0.95)
M_BRASS = mat_plain("Brass", (0.50, 0.38, 0.20), 0.45, 0.75)
M_BRONZE = mat_plain("GreenBronze", (0.28, 0.36, 0.28), 0.6, 0.5)
M_LAMP = mat_plain("LampLens", (0.10, 0.12, 0.12), 0.1, 0.0)
M_KELP = mat_plain("Kelp", (0.10, 0.12, 0.05), 0.6, 0.0)
M_RUBBER = mat_plain("Gasket", (0.05, 0.05, 0.045), 0.95, 0.0)
M_WHITE = mat_plain("ReflectorAlu", (0.34, 0.35, 0.34), 0.5, 0.8)

# ---------------------------------------------------------------- float
fb = FaceBuilder()
prof = [(0.0, 0.18)] + [(math.cos(-PI / 2 + PI * i / 16) * 1.0, 1.0 + math.sin(-PI / 2 + PI * i / 16) * 0.82) for i in range(1, 16)] + [(0.0, 1.82)]
ylathe(fb, prof[1:-1] if False else prof, 40, lambda kf, rr, yy: (kf + 0.5, (yy - 0.18) / 1.64))
# dents on the float
dents = [(0.9, 1.35, 0.05, 0.28), (3.6, 0.95, 0.06, 0.34), (5.2, 0.55, 0.05, 0.30)]
for v in fb.bm.verts:
    x, yy, z = v.co
    rr = math.hypot(x, z)
    if rr < 0.25: continue
    a = math.atan2(x, z)
    push = 0.0
    for (da, dy, depth, size) in dents:
        dd = math.hypot(((a - da + PI) % TAU - PI) * rr, yy - dy)
        push += depth * math.exp(-(dd / size) ** 2)
    k = (rr - push) / rr
    v.co = (x * k, yy - 0.0, z * k)
finish("Float", fb.bm, M_FLOAT, smooth=True, recalc=False)

# ---------------------------------------------------------------- equator band, bolts, lifting eyes
fb = FaceBuilder()
ylathe(fb, [(0.985, 0.92), (1.06, 0.945), (1.06, 1.065), (0.985, 1.09)], 40, lambda kf, rr, yy: (kf * 4, yy * 4))
finish("Band", fb.bm, M_IRON, smooth=True, recalc=False)
bm = bmesh.new()
for i in range(16):
    a = TAU * i / 16
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((math.sin(a) * 1.062, 1.0, math.cos(a) * 1.062)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Diagonal((0.06, 0.06, 0.035, 1.0)))
for a in (0.4, 0.4 + TAU / 3, 0.4 + 2 * TAU / 3):                    # lifting eyes on the shoulder
    d = Vector((math.sin(a), 0, math.cos(a)))
    base = d * 0.72 + Vector((0, 1.62, 0))
    pts = [tuple(base + d * 0.03), tuple(base + d * 0.14 + Vector((0, 0.18, 0))), tuple(base + d * 0.26 + Vector((0, 0.04, 0)))]
    tube(bm, pts, 0.032, 6)
finish("Eyes", bm, M_IRON, smooth=False)

# ---------------------------------------------------------------- service hatch on the +Z side (below the band)
bm = bmesh.new(); bg = bmesh.new()
HC = Vector((0, 0.62, 0.0))
def hatch_pt(a, rr, dz=0.0):
    # point on a disc tangent to the float surface at (0, 0.62) facing +Z+down a little
    return Vector((math.sin(a) * rr, 0.62 + math.cos(a) * rr, 0.0))
zf = math.sqrt(max(0.0, 1.0 - (0.62 - 1.0) ** 2 / 0.82 ** 2))     # float radius at y 0.62
ZH = zf + 0.0
nrm_tilt = math.atan2((0.62 - 1.0) * 1.0 / 0.82 ** 2, zf)           # outward normal tilts downward on the lower float
def at(p, extra=0.0):
    return Matrix.Translation((0, 0.62, ZH)) @ Matrix.Rotation(-nrm_tilt * 0.9, 4, "X") @ Matrix.Translation((p[0], p[1], p[2] + extra))
cyl = lambda bmx, rad0, rad1, d, z: bmesh.ops.create_cone(bmx, cap_ends=True, cap_tris=False, segments=24, radius1=rad0, radius2=rad1, depth=d, matrix=at((0, 0, 0), z) @ Matrix.Rotation(0, 4, "X"))
cyl(bm, 0.30, 0.28, 0.06, 0.03)                           # hatch plate
bmesh.ops.create_cone(bg, cap_ends=False, cap_tris=False, segments=24, radius1=0.31, radius2=0.31, depth=0.03, matrix=at((0, 0, 0), 0.0))
for i in range(6):
    a = TAU * i / 6
    bmesh.ops.create_cube(bm, size=1.0, matrix=at((math.sin(a) * 0.23, math.cos(a) * 0.23, 0.0), 0.075) @ Matrix.Diagonal((0.045, 0.045, 0.03, 1.0)))
bmesh.ops.create_cube(bm, size=1.0, matrix=at((0.0, 0.0, 0.0), 0.075) @ Matrix.Diagonal((0.22, 0.04, 0.035, 1.0)))   # handle bar
for sx in (-1, 1):
    bmesh.ops.create_cube(bm, size=1.0, matrix=at((sx * 0.31, 0.0, 0.0), 0.02) @ Matrix.Diagonal((0.06, 0.1, 0.06, 1.0)))   # hinge knuckles
finish("Hatch", bm, M_IRON)
bmesh.ops.recalc_face_normals(bg, faces=bg.faces)
finish("HatchGasket", bg, M_RUBBER, smooth=True)

# ---------------------------------------------------------------- mast, legs, instruments, reflector, lamp
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.09, radius2=0.07, depth=1.2, matrix=Matrix.Translation((0, 1.78 + 0.6, 0)) @ Matrix.Rotation(-PI / 2, 4, "X"))
for a in (0.0, TAU / 3, 2 * TAU / 3):
    d = Vector((math.sin(a), 0, math.cos(a)))
    tube(bm, [tuple(d * 0.55 + Vector((0, 1.72, 0))), tuple(d * 0.34 + Vector((0, 2.15, 0))), tuple(d * 0.1 + Vector((0, 2.55, 0)))], 0.03, 6)
finish("Mast", bm, M_IRON, smooth=False)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 3.0, 0)) @ Matrix.Diagonal((0.36, 0.22, 0.22, 1.0)))
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.035, radius2=0.025, depth=0.9, matrix=Matrix.Translation((0, 3.4, 0)) @ Matrix.Rotation(-PI / 2, 4, "X"))
for sx in (-1, 1):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * 0.12, 3.14, 0)) @ Matrix.Diagonal((0.06, 0.06, 0.06, 1.0)))
finish("Antenna", bm, M_BRASS)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 3.0, 0.111)) @ Matrix.Diagonal((0.28, 0.12, 0.01, 1.0)))
finish("Plate", bm, M_BRASS)
bm = bmesh.new()
for rot in (0, PI / 2):                                              # radar reflector: three crossed square plates
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 3.35, 0)) @ Matrix.Rotation(rot + PI / 4, 4, "Y") @ Matrix.Diagonal((0.36, 0.36, 0.012, 1.0)))
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 3.35, 0)) @ Matrix.Diagonal((0.36, 0.012, 0.36, 1.0)))
finish("Reflector", bm, M_WHITE)
fb = FaceBuilder()
ylathe(fb, [(0.0, 3.8), (0.10, 3.8), (0.11, 3.84), (0.11, 3.96), (0.0, 4.0)], 12, lambda kf, rr, yy: (kf, yy))
finish("Lamp", fb.bm, M_LAMP, smooth=True, recalc=False)

# ---------------------------------------------------------------- hydrophone cage and a snapped chain
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.12, radius2=0.12, depth=0.5, matrix=Matrix.Translation((0, -0.07, 0)) @ Matrix.Rotation(-PI / 2, 4, "X"))
for i in range(6):
    a = TAU * i / 6
    tube(bm, [(math.cos(a) * 0.12, 0.05, math.sin(a) * 0.12), (math.cos(a) * 0.3, -0.25, math.sin(a) * 0.3), (math.cos(a) * 0.12, -0.55, math.sin(a) * 0.12)], 0.018, 5)
tube(bm, [(0.0, 0.0, 0.0), (0.0, -0.2, 0.0)], 0.0, 3) if False else None
finish("Cage", bm, M_IRON, smooth=False)
fb = FaceBuilder()
ylathe(fb, [(0.0, -0.6), (0.1, -0.58), (0.12, -0.48), (0.1, -0.4), (0.0, -0.38)], 14, lambda kf, rr, yy: (kf, yy))
finish("Hydrophone", fb.bm, M_BRONZE, smooth=True, recalc=False)
bm = bmesh.new()
for i in range(7):
    cx_ = 0.08 * i; cy_ = -0.66 - 0.02 * i
    t = bmesh.new()
    torus(t, 0.045, 0.012, 0.0, 12, 5)
    rot = Matrix.Rotation(PI / 2, 4, "Y") if i % 2 == 0 else Matrix.Rotation(PI / 2, 4, "X")
    bmesh.ops.transform(t, matrix=Matrix.Translation((cx_, cy_, 0.0)) @ rot @ Matrix.Diagonal((1.0, 1.4, 1.0, 1.0)), verts=t.verts)
    tmp = bpy.data.meshes.new("lk"); t.to_mesh(tmp); t.free()
    bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
finish("Chain", bm, M_IRON, smooth=True)

# ---------------------------------------------------------------- barnacle clumps and kelp
bm = bmesh.new()
uvb = bm.loops.layers.uv.verify()
for k in range(26):
    a = r.uniform(0, TAU); yy = r.uniform(0.3, 0.7)
    rad = 0.95 * math.sqrt(max(0.05, 1 - ((yy - 1.0) / 0.82) ** 2)) if False else math.sqrt(max(0.05, 1 - ((yy - 1.0) / 0.82) ** 2))
    c = Vector((math.sin(a) * rad, yy, math.cos(a) * rad))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.05, radius2=0.025, depth=0.08,
                          matrix=Matrix.Translation(c + Vector((math.sin(a), 0, math.cos(a))) * 0.02) @ Vector((math.sin(a), 0, math.cos(a))).to_track_quat("Z", "Y").to_matrix().to_4x4())
for f in bm.faces:
    for l in f.loops: l[uvb].uv = (l.vert.co.x * 3, l.vert.co.z * 3)
finish("Barnacles", bm, M_BARN)
bm = bmesh.new()
for i in range(6):
    a = r.uniform(0, TAU)
    pts = [(math.sin(a) * (0.98 - s * 0.03) + math.sin(s * 1.3) * 0.05, 0.62 - s * 0.14, math.cos(a) * (0.98 - s * 0.03) + math.cos(s * 1.1) * 0.05) for s in range(7)]
    L = []; R = []
    for s, p in enumerate(pts):
        w_ = 0.045 * (1 - 0.5 * s / 6)
        L.append(bm.verts.new((p[0] - w_, p[1], p[2]))); R.append(bm.verts.new((p[0] + w_, p[1], p[2])))
    for s in range(6):
        bm.faces.new((L[s], R[s], R[s + 1], L[s + 1]))
finish("Kelp", bm, M_KELP)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("acoustic_buoy")
