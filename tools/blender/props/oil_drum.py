"""55-gallon steel drum, rusted and dented (new shore clutter; standing on its foot, lid up).

    python tools/blender/props/oil_drum.py -- <outdir> [font.ttf]

Origin: floor, centre of the base. 0.58 m across, 0.88 m tall. Two rolling hoops, rim chimes at both ends, a bung and a vent plug in the lid,
dented walls, a stencilled grade mark half gone under rust and a faded blue band. Parts: Drum, Hoops, Fittings.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFont, np, fbm, finish, mat_image, mat_plain, FaceBuilder, ylathe, wrap_x, save_rgb)
OUT, FONT = K.args(); K.begin(OUT, FONT)
PI = math.pi; TAU = 2 * PI
SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")
TEX = os.path.join(OUT, "tex_drum.png")
W = H = 1024
ys = np.linspace(0.88, 0.0, H)[:, None] * np.ones((1, W))
f = fbm(H, (3, 6, 12, 24), [1, .7, .5, .3]); f = (f - f.min()) / (f.max() - f.min())
hi = fbm(H, (48, 96, 192), [1, .7, .4]); hi = (hi - hi.min()) / (hi.max() - hi.min())
col = np.array((0.22, 0.30, 0.38))[None, None] * (0.7 + 0.5 * f[..., None])           # faded blue enamel
band = (ys > 0.38) & (ys < 0.5)
col[band] = np.array((0.60, 0.58, 0.52)) * (0.75 + 0.3 * f[band])[..., None]
rust = fbm(H, (6, 12, 32, 96), [1, .9, .7, .6]); rust = (rust - rust.min()) / (rust.max() - rust.min())
pit = rust > 0.60 - 0.18 * np.clip((0.4 - ys) / 0.4, 0, 1)
col[pit] = np.array((0.32, 0.17, 0.09)) * (0.7 + 0.6 * hi[pit])[..., None]
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
fn = ImageFont.truetype(SANS, 60)
try: fn.set_variation_by_axes([800])
except Exception: pass
d.text((W // 2, int((0.88 - 0.44) / 0.88 * H)), "SAE 30", font=fn, fill=(36, 40, 44), anchor="mm")
arr = np.asarray(img, np.float32) / 255.0
ch = hi > 0.8
arr[ch] = np.array((0.30, 0.16, 0.10))
save_rgb(TEX, np.clip(arr, 0, 1))
M_D = mat_image("DrumSteel", TEX, 0.65, 0.2); M_I = mat_plain("DrumHoops", (0.20, 0.12, 0.08), 0.75, 0.3); M_P = mat_plain("Plugs", (0.12, 0.12, 0.12), 0.6, 0.5)
R = 0.29
fb = FaceBuilder()
prof = [(0.0, 0.0), (0.27, 0.0), (0.29, 0.015), (R, 0.04)]
y = 0.04
while y < 0.84:
    y += 0.04; prof.append((R, y))
prof += [(0.29, 0.865), (0.27, 0.88), (0.0, 0.88)]
ylathe(fb, prof, 28, lambda kf, rr, yy: (kf, yy / 0.88))
dents = [(0.8, 0.55, 0.045, 0.14), (3.3, 0.25, 0.05, 0.17), (5.1, 0.7, 0.035, 0.12)]
for v in fb.bm.verts:
    x, yy, z = v.co
    rr = math.hypot(x, z)
    if rr < 0.2: continue
    a = math.atan2(x, z)
    push = sum(dp * math.exp(-(math.hypot(((a - da + PI) % TAU - PI) * R, yy - dy) / sz) ** 2) for (da, dy, dp, sz) in dents)
    k = (rr - push) / rr
    v.co = (x * k, yy, z * k)
finish("Drum", fb.bm, M_D, smooth=True, recalc=False)
fb = FaceBuilder()
for yh in (0.3, 0.6):
    ylathe(fb, [(0.288, yh), (0.302, yh + 0.012), (0.302, yh + 0.036), (0.288, yh + 0.048)], 28, lambda kf, rr, yy: (kf * 3, yy * 3))
for yc in (0.0, 0.84):
    ylathe(fb, [(0.288, yc), (0.305, yc + 0.012), (0.305, yc + 0.04), (0.288, yc + 0.05)], 28, lambda kf, rr, yy: (kf * 3, yy * 3))
finish("Hoops", fb.bm, M_I, smooth=True, recalc=False)
fb = FaceBuilder()
ylathe(fb, [(0.045, 0.88), (0.05, 0.89), (0.05, 0.9), (0.0, 0.9)], 10, lambda kf, rr, yy: (kf, rr))
bm = fb.bm
for (cx, cz, rad) in ((0.12, 0.0, 0.032), (-0.09, 0.08, 0.026)):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rad, radius2=rad, depth=0.02, matrix=Matrix.Translation((cx, 0.89, cz)) @ Matrix.Rotation(-PI / 2, 4, "X"))
finish("Fittings", bm, M_P, smooth=False, recalc=False)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("oil_drum")
