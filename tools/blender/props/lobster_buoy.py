"""Painted lobster buoy / toggle (new shore clutter): a spindle-shaped float with two colour bands and a rope eye.

    python tools/blender/props/lobster_buoy.py -- <outdir> [font.ttf]

Origin: the buoy's centre, long axis along Y (it hangs or lies). 0.42 m long, 0.14 m across. Spruce-and-foam spindle painted in faded
red over white with a black stripe, scuffed to bare wood at the tips, a stencilled licence number, an iron eye at the top with a short
tail of rope. Parts: Float, Eye (iron), Rope.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFont, np, fbm, tube, finish, mat_image, mat_plain, FaceBuilder, ylathe, wrap_x, save_rgb)
OUT, FONT = K.args(); K.begin(OUT, FONT)
PI = math.pi; TAU = 2 * PI
SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")
TEX = os.path.join(OUT, "tex_buoy.png")
W = H = 512
ys = np.linspace(0.21, -0.21, H)[:, None] * np.ones((1, W))
f = fbm(H, (3, 6, 12, 32), [1, .7, .5, .3]); f = (f - f.min()) / (f.max() - f.min())
col = np.zeros((H, W, 3))
col[:] = np.array((0.62, 0.60, 0.55))                                       # white-ish base
col[(ys > 0.02)] = np.array((0.46, 0.12, 0.10))                              # red upper
col[(ys > -0.03) & (ys < 0.02)] = np.array((0.06, 0.06, 0.06))               # black stripe
col *= (0.72 + 0.5 * f)[..., None]
bare = (np.abs(ys) > 0.17) & (fbm(H, (16, 48, 96), [1, .8, .5]) > 0.45)
col[bare] = np.array((0.46, 0.38, 0.28)) * (0.8 + 0.3 * f[bare])[..., None]
chips = fbm(H, (32, 64, 128), [1, .8, .5]) > 0.83
col[chips] = np.array((0.52, 0.45, 0.36))
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
fn = ImageFont.truetype(SANS, 44)
try: fn.set_variation_by_axes([800])
except Exception: pass
cy = int((0.21 - 0.12) / 0.42 * H)
d.text((W // 2, cy), "ME 1998", font=fn, fill=(196, 186, 170), anchor="mm")
img.save(TEX)
M_F = mat_image("BuoyPaint", TEX, 0.55); M_I = mat_plain("Eye", (0.14, 0.13, 0.12), 0.6, 0.5); M_R = mat_plain("Rope", (0.34, 0.29, 0.2), 0.97, 0.0)
fb = FaceBuilder()
prof = [(0.0, -0.21)] + [(0.07 * math.sin(PI * i / 12) ** 0.7, -0.21 + 0.42 * i / 12) for i in range(1, 12)] + [(0.0, 0.21)]
ylathe(fb, prof, 14, lambda kf, rr, yy: (kf, (yy + 0.21) / 0.42))
finish("Float", fb.bm, M_F, smooth=True, recalc=False)
bm = bmesh.new()
tube(bm, [(0, 0.2, 0), (0.02, 0.25, 0), (0.0, 0.29, 0), (-0.02, 0.25, 0), (0, 0.2, 0)], 0.007, 5)
finish("Eye", bm, M_I, smooth=True)
bm = bmesh.new()
tube(bm, [(0, 0.28, 0), (0.04, 0.34, 0.02), (0.1, 0.3, 0.0), (0.16, 0.2, 0.05)], 0.009, 5)
finish("Rope", bm, M_R, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("lobster_buoy")
