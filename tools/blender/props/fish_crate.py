"""Slatted wooden fish crate with rope handles (new shore clutter).

    python tools/blender/props/fish_crate.py -- <outdir> [font.ttf]

Origin: floor, centre of the footprint. 0.7 x 0.42 x 0.3 m, long side along X. Salt-bleached boards, end handholds, a stencilled
cannery mark worn to a ghost (Work Sans), tide and scale stains, nailed corner battens. Parts: Crate (boards), Battens, Handles (rope).
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFont, np, fbm, tube, finish, mat_image, mat_plain, timber, timber_tex, save_rgb

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1998)
SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")
TEX = os.path.join(OUT, "tex_boards.png")
timber_tex(TEX, (0.34, 0.31, 0.27), (0.58, 0.55, 0.49), freq=16.0)
img = Image.open(TEX).convert("RGB"); d = ImageDraw.Draw(img)
f = ImageFont.truetype(SANS, 70)
try: f.set_variation_by_axes([800])
except Exception: pass
d.text((256, 256), "ATLANTIC", font=f, fill=(78, 60, 52), anchor="mm")
a = np.asarray(img, np.float32) / 255.0
stain = fbm(512, (3, 6, 12), [1, .6, .4]); a *= (0.82 + 0.3 * stain)[..., None]
a[(fbm(512, (48, 96, 192), [1, .8, .5]) > 0.86)] *= 0.7
save_rgb(TEX, np.clip(a, 0, 1))
M_B = mat_image("FishBoards", TEX, 0.9); M_ROPE = mat_plain("Rope", (0.34, 0.29, 0.2), 0.97, 0.0); M_NAIL = mat_plain("Nails", (0.08, 0.07, 0.07), 0.6, 0.5)
L, W, H = 0.70, 0.42, 0.30
bm = bmesh.new()
def bx(cx, cy, cz, sx, sy, sz, tile=1.6):
    timber(bm, Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), (sx, sy, sz), r, tile)
for sx in (-1, 1):
    for sz in (-1, 1):
        bx(sx * (L / 2 - 0.025), H / 2, sz * (W / 2 - 0.025), 0.05, H, 0.05)
for i in range(4):
    y = 0.045 + i * 0.075
    bx(0, y + r.uniform(-0.004, 0.004), W / 2 - 0.007, L - 0.02, 0.066, 0.014)
    bx(0, y + r.uniform(-0.004, 0.004), -W / 2 + 0.007, L - 0.02, 0.066, 0.014)
for sx in (-1, 1):
    for i in range(3):
        y = 0.05 + i * 0.1
        if i == 2:                                                       # handhold gap
            continue
        bx(sx * (L / 2 - 0.007), y, 0, 0.014, 0.09, W - 0.04)
    bx(sx * (L / 2 - 0.007), 0.25, 0, 0.014, 0.035, W - 0.04)
for i in range(5):
    bx(0, 0.012, -W / 2 + 0.05 + i * (W - 0.1) / 4, L - 0.04, 0.02, 0.06)
finish("Crate", bm, M_B)
bm = bmesh.new()
tube(bm, [(L / 2 + 0.01, 0.23, -0.07), (L / 2 + 0.05, 0.2, -0.05), (L / 2 + 0.06, 0.19, 0.0), (L / 2 + 0.05, 0.2, 0.05), (L / 2 + 0.01, 0.23, 0.07)], 0.011, 5)
tube(bm, [(-L / 2 - 0.01, 0.23, -0.07), (-L / 2 - 0.05, 0.2, -0.05), (-L / 2 - 0.06, 0.19, 0.0), (-L / 2 - 0.05, 0.2, 0.05), (-L / 2 - 0.01, 0.23, 0.07)], 0.011, 5)
finish("Handles", bm, M_ROPE, smooth=True)
bm = bmesh.new()
for sx in (-1, 1):
    for sz in (-1, 1):
        for y in (0.06, 0.2):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * (L / 2 - 0.025), y, sz * (W / 2 + 0.002))) @ Matrix.Diagonal((0.012, 0.012, 0.006, 1.0)))
finish("Nails", bm, M_NAIL)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("fish_crate")
