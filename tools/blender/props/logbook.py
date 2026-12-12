"""Open keeper's logbook with a pencil and a brass oil lamp (replaces the factory logbook).

    python tools/blender/props/logbook.py -- <outdir> [font.ttf]

Origin: on the desk top, centre of the book, spread 0.46 x 0.32 m, like the factory model; the oil
lamp stands at x -0.42 as before. The lamp's flame is emissive. The page text is the keeper's
daily entries in the project serif (it is a log, so it is full of weather and tide times).
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, ImageFont, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, finish, mat_image, mat_plain, mat_glow, mat_glass)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf")
K.begin(OUT, SERIF)
rng = K.rng
BW, BD = 0.42, 0.29          # page spread

def font(size, w=500):
    f = ImageFont.truetype(SERIF, size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f

def save_pages(path, w=1024, h=724):
    n = fbm(1024, (3, 6, 12, 24, 64), [1, .5, .4, .3, .2])[:h, :w]
    col = np.array([0.90, 0.86, 0.74])[None, None] * (0.9 + 0.12 * n)[..., None]
    xs = np.linspace(-1, 1, w)[None, :]
    col *= (1 - 0.35 * np.exp(-(xs / 0.08) ** 2))[..., None]               # gutter shadow
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    ink = (34, 40, 78); rule = (176, 168, 140)
    lines = [
        ("Mon 14 Dec", "Wind NW 20, gusting 30. Glass 29.6 and falling."), ("", "Low water 07:30 (0.2). Cleaned the lens, wound the weights."),
        ("", "Radio check 09:00. C. says the supply boat"), ("", "is held at the quay till Thursday."),
        ("Tue 15 Dec", "Rain, then fog by noon. Glass 29.4."), ("", "Horn on from 14:10 to 22:00. Cottage stove"),
        ("", "drawing badly in the east wind; swept the flue."), ("Wed 16 Dec", "Clear and cold. Glass 29.9 steady."),
        ("", "High water 12:30 (4.2). Painted the rail."), ("", "Lamp lit 15:48. Nothing passing.")]
    for side, x0 in ((0, 40), (1, w // 2 + 56)):
        for r in range(18):
            y = 90 + r * 34
            d.line([x0, y + 4, x0 + w // 2 - 100, y + 4], fill=rule, width=1)
        for i, (a, b) in enumerate(lines[side * 5: side * 5 + 5]):
            y = 80 + i * 68 + (0 if a else 0)
            if a: d.text((x0 + 4, y), a, font=font(30, 700), fill=ink)
            d.text((x0 + 4, y + 34), b, font=font(26, 500), fill=ink)
    img = img.filter(ImageFilter.GaussianBlur(0.5)); img.save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("pages", "leather")}
save_pages(TEX["pages"])
K.tex_noise(TEX["leather"], (0.20, 0.10, 0.08), (0.30, 0.17, 0.13), (3, 6, 12, 32, 64), [1, .6, .4, .3, .3])
M_PAGES = mat_image("Pages", TEX["pages"], 0.9)
M_LEATHER = mat_image("Leather", TEX["leather"], 0.55)
M_BRASS = mat_plain("Brass", (0.66, 0.47, 0.20), 0.4, 1.0)
M_GLASS = mat_glass("Chimney")
M_FLAME = mat_glow("Flame", (1.0, 0.62, 0.18), 6.0)
M_PENCIL = mat_plain("Pencil", (0.62, 0.55, 0.20), 0.6, 0.0)
M_WOODTIP = mat_plain("PencilWood", (0.65, 0.50, 0.33), 0.7, 0.0)
M_ERASER = mat_plain("Eraser", (0.62, 0.30, 0.28), 0.8, 0.0)
M_RIBBON = mat_plain("Ribbon", (0.40, 0.10, 0.10), 0.8, 0.0)

# Cover boards, spine and a fore-edge lip.
bm = bmesh.new()
box(bm, 0, 0.007, 0, BW + 0.04, 0.014, BD + 0.025)
box(bm, 0, 0.012, 0, 0.03, 0.012, BD + 0.025)
for side in (-1, 1):
    box(bm, side * (BW / 2 + 0.018), 0.0165, 0, 0.012, 0.007, BD + 0.025)
uv_box(bm, 2.0); finish("Cover", bm, M_LEATHER, bevel=0.003)

# Page blocks, each side tilted up towards the gutter, with the top-down text texture.
def pages(side):
    bm = bmesh.new()
    box(bm, side * (BW / 4 + 0.004), 0.0, 0.0, BW / 2 - 0.006, 0.022, BD)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-side * 0.055, 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0.027, 0))
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = (p.x / BW + 0.5, -p.z / BD + 0.5)
    finish("Pages" + ("R" if side > 0 else "L"), bm, M_PAGES, bevel=0.0015)
pages(-1); pages(1)

# Ribbon marker, pencil, brass lamp.
bm = bmesh.new(); tube(bm, [(0.01, 0.042, 0.14), (0.05, 0.047, 0.17), (0.07, 0.044, 0.19)], 0.0025, 4)
box(bm, 0.07, 0.044, 0.205, 0.009, 0.001, 0.03); finish("Ribbon", bm, M_RIBBON)
bm = bmesh.new()
a = (0.04, 0.052, -0.06); b = (0.185, 0.050, 0.075)
tube(bm, [a, b], 0.0042, 6)
finish("Pencil", bm, M_PENCIL)
bm = bmesh.new(); tube(bm, [b, (0.205, 0.0495, 0.0945)], 0.0042, 6); finish("PencilTip", bm, M_WOODTIP)
bm = bmesh.new(); tube(bm, [a, (0.033, 0.0525, -0.075)], 0.0046, 6); finish("PencilEraser", bm, M_ERASER)

LX, LZ = -0.42, -0.05
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.085, 0.0), (0.088, 0.012), (0.06, 0.03), (0.034, 0.05), (0.052, 0.075), (0.075, 0.105), (0.07, 0.13), (0.034, 0.145), (0.025, 0.15), (0.0, 0.15)], 18)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + LX, z, y + LZ)
finish("LampBase", bm, M_BRASS, smooth=True)
bm = bmesh.new()
lathe(bm, [(0.032, 0.15), (0.034, 0.158), (0.052, 0.19), (0.052, 0.24), (0.04, 0.29), (0.032, 0.335), (0.026, 0.335), (0.032, 0.29), (0.046, 0.24), (0.046, 0.19), (0.028, 0.158), (0.027, 0.15)], 16)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + LX, z, y + LZ)
finish("Chimney", bm, M_GLASS, smooth=True)
bm = bmesh.new()
lathe(bm, [(0, 0.158), (0.007, 0.168), (0.0075, 0.19), (0.004, 0.215), (0.0, 0.232)], 8)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + LX, z, y + LZ)
finish("Flame", bm, M_FLAME, smooth=True)
bm = bmesh.new(); box(bm, LX, 0.157, LZ, 0.014, 0.012, 0.004); cyl(bm, LX, 0, 0.14, 0.158, 0.012, 8)
for v in list(bm.verts)[-9:]:
    pass
bm.free()
bm = bmesh.new()
lathe(bm, [(0.0, 0.0), (0.012, 0.0), (0.012, 0.014), (0.0, 0.014)], 8)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + LX, 0.148 + z, y + LZ)
finish("WickCap", bm, M_BRASS)
bm = bmesh.new()                                                    # filler screw + carry ring
torus(bm, 0.03, 0.004, 0.0, 14, 5)
for v in bm.verts:
    x, y, z = v.co; v.co = (x + LX, 0.13 + z, y + LZ)
finish("LampRing", bm, M_BRASS, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("logbook")
