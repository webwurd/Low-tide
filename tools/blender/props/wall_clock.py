"""Brass-cased station clock for the watch room: a heavy brass bezel with glass, a cream dial with roman numerals and a
maker's name, blued hands, a small brass bracket. Hung where the keeper checks the watch.

    python tools/blender/props/wall_clock.py -- <outdir> [font.ttf]

Origin: centre of the dial on the wall plane (z = 0), +Z into the room, 0.34 m across. Hands are separate nodes pivoting
on the centre (HourHand, MinuteHand) and set to ten past ten.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, ImageDraw, ImageFont, ImageFilter, lathe, torus, box, finish, mat_image, mat_plain, mat_glass
OUT, FONT = K.args()
if FONT is None:
    FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "CormorantGaramond.ttf")
K.begin(OUT, FONT); rng = K.rng
TD, TB = os.path.join(OUT, "tex_dial.png"), os.path.join(OUT, "tex_brass.png")
def dial(path, size=1024):
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
    n = fbm(size, (3, 6, 12, 24), [1, .7, .4, .25])
    col = np.array([0.90, 0.86, 0.74])[None, None] * (0.92 + 0.12 * n)[..., None]
    col = col * (1 - 0.12 * np.clip(r, 0, 1) ** 3)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    ink = (34, 28, 24)
    d.ellipse([c - 0.93 * c, c - 0.93 * c, c + 0.93 * c, c + 0.93 * c], outline=ink, width=5)
    d.ellipse([c - 0.70 * c, c - 0.70 * c, c + 0.70 * c, c + 0.70 * c], outline=ink, width=2)
    for i in range(60):
        a = math.radians(i * 6)
        r0 = 0.93 * c; r1 = (0.82 if i % 5 == 0 else 0.88) * c
        d.line([c + r0 * math.sin(a), c - r0 * math.cos(a), c + r1 * math.sin(a), c - r1 * math.cos(a)], fill=ink, width=7 if i % 5 == 0 else 3)
    f = ImageFont.truetype(FONT, 118)
    try: f.set_variation_by_axes([700])
    except Exception: pass
    for h, txt in enumerate(["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]):
        a = math.radians(h * 30)
        d.text((c + 0.58 * c * math.sin(a), c - 0.58 * c * math.cos(a)), txt, font=f, fill=ink, anchor="mm")
    mf = ImageFont.truetype(FONT, 54)
    d.text((c, c - 0.30 * c), "Eight-Day", font=mf, fill=ink, anchor="mm")
    d.text((c, c + 0.34 * c), "Seth Thomas", font=mf, fill=ink, anchor="mm")
    img.filter(ImageFilter.GaussianBlur(0.7)).save(path)
dial(TD)
n = fbm(256, (3, 6, 12, 24), [1, .7, .5, .3])
c = np.array([0.46, 0.34, 0.15]) + np.array([0.30, 0.24, 0.12]) * n[..., None]
c[fbm(256, (2, 5), [1, .5]) > 0.64] *= np.array([0.7, 0.8, 0.62])
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TB)
M_D = mat_image("Dial", TD, 0.8); M_B = mat_image("Brass", TB, 0.4, 0.5)
M_G = mat_glass("DialGlass", (0.85, 0.9, 0.9), 0.10, 0.02); M_H = mat_plain("BluedSteel", (0.05, 0.06, 0.12), 0.35, 0.6)
bm = bmesh.new()
lathe(bm, [(0.0, 0.0), (0.185, 0.0), (0.185, 0.03), (0.172, 0.045), (0.172, 0.05), (0.14, 0.05), (0.14, 0.0)][::1], 32)
finish("Case", bm, M_B, smooth=True)
bm = bmesh.new()
torus(bm, 0.158, 0.014, 0.060, 32, 6)
finish("Bezel", bm, M_B, smooth=True)
bm = bmesh.new()
c0 = bm.verts.new((0, 0, 0.040)); rim = [bm.verts.new((0.150 * math.cos(2 * math.pi * k / 40), 0.150 * math.sin(2 * math.pi * k / 40), 0.040)) for k in range(40)]
for k in range(40): bm.faces.new((c0, rim[k], rim[(k + 1) % 40]))
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.30 + 0.5, l.vert.co.y / 0.30 + 0.5)
finish("Dial", bm, M_D)
bm = bmesh.new()
lathe(bm, [(0.0, 0.066), (0.150, 0.066), (0.0, 0.082)], 32)
finish("Glass", bm, M_G)
def hand(name, length, width, z, ang_deg, tail):
    bm = bmesh.new()
    pts = [(-width * 0.5, -tail), (width * 0.5, -tail), (width * 0.35, length * 0.8), (0, length), (-width * 0.35, length * 0.8)]
    lo = [bm.verts.new((x, y, z)) for x, y in pts]; hi = [bm.verts.new((x, y, z + 0.003)) for x, y in pts]
    bm.faces.new(hi); bm.faces.new(lo[::-1])
    for i in range(5): bm.faces.new((lo[i], lo[(i + 1) % 5], hi[(i + 1) % 5], hi[i]))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(-math.radians(ang_deg), 3, "Z"))
    finish(name, bm, M_H, pivot=(0, 0, 0))
hand("HourHand", 0.085, 0.016, 0.050, 305, 0.02)      # ten past ten
hand("MinuteHand", 0.125, 0.012, 0.054, 60, 0.03)
bm = bmesh.new(); lathe(bm, [(0, 0.05), (0.012, 0.05), (0.012, 0.062), (0, 0.064)], 12); finish("Hub", bm, M_B, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("wall_clock")
