"""The 1974 waterproof canister on the wreck (replaces the factory 'canister'; an interactable, "Inspect 1974 Waterproof Canister").

    python tools/blender/props/canister.py -- <outdir> [font.ttf]

Origin: the centre of the cylinder, axis along Y, 0.6 m across, 1.1 m from the foot to the top of the lid (the scene lays it down
with its own transform). Dented olive-grey steel with chipped paint and rust, three rolling hoops, a faded white stencil band
("WATERPROOF" and a serial, in the project's Work Sans, on opposite sides), a gasketed clamp lid with two toggle latches, a carry
handle, a brass data plate and a frayed lanyard. Parts: Body, Hoops (iron), Lid, Gasket, Latches (iron), Handle (iron), Plate (brass), Lanyard.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, ImageFont, np, fbm, tube,
                      finish, mat_image, mat_plain, FaceBuilder, ylathe, wrap_x, save_rgb)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1974)
PI = math.pi; TAU = 2 * PI
SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")

def norm(a):
    a = a - a.min(); return a / max(a.max(), 1e-6)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("body", "iron", "lid")}

def body_tex(path):
    """u around (0 at +Z, wraps), v up (0 foot .. 1 top of the barrel, y -0.52 .. 0.47)."""
    W = H = 1024
    ys = np.linspace(0.47, -0.52, H)[:, None] * np.ones((1, W))
    f = norm(wrap_x(fbm(H, (3, 6, 12, 24), [1, .7, .5, .3]))); hi = norm(wrap_x(fbm(H, (48, 96, 192), [1, .7, .4])))
    paint = np.array((0.30, 0.34, 0.27))[None, None] * (0.78 + 0.4 * f[..., None])
    band = (ys > 0.08) & (ys < 0.23)
    paint = np.where(band[..., None], np.array((0.70, 0.69, 0.62))[None, None] * (0.8 + 0.3 * f[..., None]), paint)
    rust = norm(wrap_x(fbm(H, (8, 16, 32, 96), [1, .9, .7, .6])))
    pit = rust > 0.74 - 0.12 * np.clip((-ys + 0.1) / 0.5, 0, 1)             # worse towards the foot (it lay in the wet)
    img = np.where(pit[..., None], np.array((0.30, 0.15, 0.09))[None, None] * (0.7 + 0.6 * hi[..., None]), paint)
    steel = norm(wrap_x(fbm(H, (24, 64, 160), [1, .8, .5]))) > 0.88
    img = np.where(steel[..., None] & ~pit[..., None], np.array((0.30, 0.30, 0.30))[None, None], img)
    # salt crust and barnacle specks near the foot
    salt = (ys < -0.3) & (norm(wrap_x(fbm(H, (64, 128, 256), [1, .9, .6]))) > 0.78)
    img = np.where(salt[..., None], np.array((0.66, 0.65, 0.60))[None, None], img)
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(pil)
    def text(cu, y_c, s, size):
        f_ = ImageFont.truetype(SANS, size)
        try: f_.set_variation_by_axes([800])
        except Exception: pass
        cy = int((0.47 - y_c) / 0.99 * H)
        d.text((int(cu * W), cy), s, font=f_, fill=(46, 48, 44), anchor="mm")
    text(0.5, 0.185, "WATERPROOF", 54)
    text(0.5, 0.115, "74 - 1183", 40)
    text(0.25, 0.15, "U.S. NAVY", 44)
    text(0.75, 0.15, "DO NOT OPEN", 40)
    out = np.asarray(pil, np.float32) / 255.0
    # a worn look over the stencil: chip it with the same chips
    ch = norm(wrap_x(fbm(H, (48, 96, 192), [1, .8, .5]))) > 0.80
    out = np.where(ch[..., None], np.array((0.30, 0.28, 0.24))[None, None], out)
    save_rgb(path, wrap_x(out) if False else np.clip(out, 0, 1))
body_tex(TEX["body"])
K.tex_noise(TEX["iron"], (0.09, 0.09, 0.09), (0.26, 0.17, 0.11), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.02, speck_col=(0.34, 0.17, 0.08))
K.tex_noise(TEX["lid"], (0.24, 0.27, 0.22), (0.42, 0.40, 0.33), (3, 6, 12, 32), [1, .7, .5, .3], specks=0.02, speck_col=(0.3, 0.15, 0.08))
M_BODY = mat_image("CanisterSteel", TEX["body"], 0.7, 0.2)
M_LID = mat_image("CanisterLid", TEX["lid"], 0.7, 0.2)
M_IRON = mat_image("CanisterIron", TEX["iron"], 0.6, 0.35)
M_RUBBER = mat_plain("Gasket", (0.05, 0.05, 0.045), 0.95, 0.0)
M_BRASS = mat_plain("DataPlate", (0.46, 0.36, 0.18), 0.45, 0.7)
M_ROPE = mat_plain("Lanyard", (0.34, 0.29, 0.21), 0.97, 0.0)

# ---------------------------------------------------------------- barrel: lathe with dents
R = 0.30
fb = FaceBuilder()
prof = [(0.0, -0.52), (0.18, -0.52), (0.27, -0.515), (0.295, -0.49), (0.3, -0.45)]
y = -0.45
while y < 0.40:
    y += 0.04; prof.append((R, y))
prof += [(0.3, 0.42), (0.285, 0.45), (0.285, 0.47)]
ylathe(fb, prof, 32, lambda kf, rr, yy: (kf + 0.5, (yy + 0.52) / 0.99))
# dents: soft inward pushes at a few (angle, height) spots
dents = [(0.6, 0.15, 0.055, 0.16), (2.4, -0.25, 0.045, 0.20), (4.1, 0.28, 0.035, 0.12), (5.3, -0.08, 0.05, 0.14), (1.4, -0.42, 0.06, 0.22)]
for v in fb.bm.verts:
    x, yy, z = v.co
    rr = math.hypot(x, z)
    if rr < 0.2: continue
    a = math.atan2(x, z)
    push = 0.0
    for (da, dy, depth, size) in dents:
        dd = math.hypot(((a - da + PI) % TAU - PI) * R, yy - dy)
        push += depth * math.exp(-(dd / size) ** 2)
    k = (rr - push) / rr
    v.co = (x * k, yy, z * k)
finish("Body", fb.bm, M_BODY, smooth=True, recalc=False)

fb = FaceBuilder()
for yh in (-0.42, -0.05, 0.3):                       # rolling hoops
    ylathe(fb, [(0.298, yh), (0.318, yh + 0.012), (0.318, yh + 0.048), (0.298, yh + 0.06)], 32, lambda kf, rr, yy: (kf * 3, yy * 3))
finish("Hoops", fb.bm, M_IRON, smooth=True, recalc=False)

fb = FaceBuilder()
ylathe(fb, [(0.0, 0.5), (0.31, 0.5), (0.318, 0.525), (0.30, 0.575), (0.12, 0.6), (0.0, 0.6)][::-1][::-1], 32, lambda kf, rr, yy: (kf * 2, rr * 2))
finish("Lid", fb.bm, M_LID, smooth=True, recalc=False)
fb = FaceBuilder()
ylathe(fb, [(0.288, 0.468), (0.304, 0.478), (0.304, 0.502), (0.288, 0.512)], 32, lambda kf, rr, yy: (kf * 4, yy * 4))
finish("Gasket", fb.bm, M_RUBBER, smooth=True, recalc=False)

# ---------------------------------------------------------------- latches, handle, plate, lanyard
bm = bmesh.new()
def cube(cx, cy, cz, sx, sy, sz, yaw=0.0):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Diagonal((sx, sy, sz, 1.0)))
for a in (0.0, PI):
    d = Vector((math.sin(a), 0, math.cos(a)))
    base = d * 0.318
    cube(base.x, 0.42, base.z, 0.05, 0.10, 0.09, yaw=a)           # latch body on the barrel
    cube(base.x + d.x * 0.012, 0.495, base.z + d.z * 0.012, 0.055, 0.035, 0.11, yaw=a)   # toggle pivot
    cube(base.x + d.x * 0.02, 0.56, base.z + d.z * 0.02, 0.03, 0.14, 0.06, yaw=a)        # hook up over the lid lip
    cube(base.x + d.x * 0.032, 0.62 - 0.005, base.z + d.z * 0.032, 0.05, 0.03, 0.09, yaw=a)
for sx in (-1, 1):                                                  # handle lugs
    cube(sx * 0.17, 0.605, 0.0, 0.035, 0.03, 0.05)
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0)) @ Matrix.Diagonal((0.0001, 0.0001, 0.0001, 1.0)))
finish("Latches", bm, M_IRON)
bm = bmesh.new()
arc = [(math.cos(PI * i / 14) * 0.17, 0.605 + math.sin(PI * i / 14) * 0.13, 0.0) for i in range(15)]
tube(bm, arc, 0.019, 6)
finish("Handle", bm, M_IRON, smooth=True)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.303)) @ Matrix.Diagonal((0.16, 0.10, 0.008, 1.0)))
finish("Plate", bm, M_BRASS)
bm = bmesh.new()
pts = [(0.17, 0.605, 0.0), (0.2, 0.52, 0.03), (0.28, 0.42, 0.08), (0.34, 0.25, 0.10), (0.33, 0.12, 0.13), (0.37, 0.02, 0.12)]
tube(bm, pts, 0.011, 4)
tube(bm, [(0.37, 0.02, 0.12), (0.40, -0.05, 0.13)], 0.007, 3)
finish("Lanyard", bm, M_ROPE, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("canister")
