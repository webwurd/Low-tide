"""Wall barometer (banjo type), the reference prop for the Blender workflow.

    python tools/blender/props/barometer.py -- <outdir> [font.ttf]

Origin is the dial centre on the wall plane (z = 0), front faces +Z, like the factory
barometer, so the GLB drops in through PropLoader without moving. The needle and the
setting hand are separate nodes pivoting on the origin so the game can turn them.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, Matrix, Image, ImageDraw, ImageFont, ImageFilter, np, rng, fbm,
                      lathe, torus, box, cyl, uv_box, uv_round, uv_planar, finish, mat_image, mat_plain)

OUT, FONT = K.args()
if FONT is None:
    FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "CormorantGaramond.ttf")
K.begin(OUT, FONT)
rng = K.rng

# ---------------------------------------------------------------- textures
def polar(cx, cy, r, deg):          # deg clockwise from straight up
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)

def pressure_deg(p):                # 28.0 inHg at -132 deg, 31.0 at +132 deg
    return -132.0 + (p - 28.0) / 3.0 * 264.0

def save_dial(path, size=1024):
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
    base = np.array([0.93, 0.89, 0.77]); edge = np.array([0.80, 0.73, 0.57])
    t = np.clip(r, 0, 1) ** 2.2
    col = base[None, None] * (1 - t[..., None]) + edge[None, None] * t[..., None]
    stains = fbm(size, (3, 6, 12, 24), [1, .7, .4, .25])
    col *= (0.93 + 0.12 * stains)[..., None]
    speck = (rng.random((size, size)) > 0.9985).astype(np.float32) * 0.28
    col -= speck[..., None] * np.array([0.5, 0.5, 0.5])
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    ink = (38, 30, 24)
    red = (150, 38, 30)
    # Rings.
    d.ellipse([c - 0.955 * c, c - 0.955 * c, c + 0.955 * c, c + 0.955 * c], outline=ink, width=6)
    d.ellipse([c - 0.62 * c, c - 0.62 * c, c + 0.62 * c, c + 0.62 * c], outline=ink, width=3)
    # Ticks: every 0.1 inHg, long at each whole inch, medium at each half.
    for i in range(31):
        p = 28.0 + i * 0.1
        deg = pressure_deg(p)
        whole = i % 10 == 0; half = i % 5 == 0
        r0 = 0.945 * c; r1 = (0.80 if whole else 0.845 if half else 0.885) * c
        x0, y0 = polar(c, c, r0, deg); x1, y1 = polar(c, c, r1, deg)
        d.line([x0, y0, x1, y1], fill=red if whole else ink, width=9 if whole else 5 if half else 3)
    # Numerals (the project's Cormorant Garamond, SIL OFL).
    f = ImageFont.truetype(FONT, 96)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    for p in (28, 29, 30, 31):
        x, y = polar(c, c, 0.68 * c, pressure_deg(p))
        d.text((x, y), str(p), font=f, fill=ink, anchor="mm")
    # Weather words on the inner ring, set tangent to the dial.
    wf = ImageFont.truetype(FONT, 52)
    try:
        wf.set_variation_by_axes([600])
    except Exception:
        pass
    for word, p in (("STORMY", 28.45), ("RAIN", 29.15), ("CHANGE", 29.8), ("FAIR", 30.45)):
        deg = pressure_deg(p)
        layer = Image.new("RGBA", (460, 90), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((230, 45), word, font=wf, fill=ink + (255,), anchor="mm")
        layer = layer.rotate(-deg, expand=True, resample=Image.BICUBIC)
        x, y = polar(c, c, 0.455 * c, deg)
        img.paste(layer, (int(x - layer.width / 2), int(y - layer.height / 2)), layer)
    # Little maker's mark under the hub.
    mf = ImageFont.truetype(FONT, 44)
    d.text((c, c + 0.30 * c), "Aneroid", font=mf, fill=ink, anchor="mm")
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(path)

def save_thermo(path, w=128, h=512):
    img = Image.new("RGB", (w, h), (232, 224, 200))
    d = ImageDraw.Draw(img)
    ink = (38, 30, 24)
    for i in range(0, 41):
        y = h - 40 - i * (h - 90) / 40.0
        long = i % 10 == 0; mid = i % 5 == 0
        d.line([w * 0.62, y, w * (0.92 if long else 0.82 if mid else 0.74), y], fill=ink, width=4 if long else 2)
    d.rectangle([w * 0.30, 46, w * 0.46, h - 36], fill=(214, 206, 180), outline=(120, 110, 90))
    d.rectangle([w * 0.33, h * 0.46, w * 0.43, h - 36], fill=(150, 38, 30))     # mercury
    d.ellipse([w * 0.26, h - 52, w * 0.50, h - 24], fill=(150, 38, 30))
    img.save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "dial", "thermo")}
K.save_wood(TEX["wood"]); save_dial(TEX["dial"]); save_thermo(TEX["thermo"])

M_WOOD = mat_image("StainedWood", TEX["wood"], 0.55)
M_DIAL = mat_image("DialFace", TEX["dial"], 0.8)
M_THERMO = mat_image("ThermometerScale", TEX["thermo"], 0.7)
M_BRASS = mat_plain("Brass", (0.80, 0.58, 0.26), 0.32, 1.0)
M_IRON = mat_plain("BlackIron", (0.035, 0.033, 0.03), 0.45, 0.6)

# ---------------------------------------------------------------- parts (glTF space)

# Case: turned wood ring with a recessed dial well.
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.26, 0.0), (0.26, 0.038), (0.247, 0.056), (0.222, 0.056), (0.222, 0.040), (0, 0.040)], 48)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
uv_round(bm, 0.26)
finish("Case", bm, M_WOOD)

# Brass bezel ring around the dial.
bm = bmesh.new(); torus(bm, 0.202, 0.0115, 0.0475, 40, 6); finish("Bezel", bm, M_BRASS)

# Dial face with printed scale; planar UVs fit the disc to the texture.
bm = bmesh.new()
c = bm.verts.new((0, 0, 0.0427))
rim = [bm.verts.new((0.196 * math.cos(2 * math.pi * k / 48), 0.196 * math.sin(2 * math.pi * k / 48), 0.0427)) for k in range(48)]
for k in range(48):
    bm.faces.new((c, rim[k], rim[(k + 1) % 48]))
uv_planar(bm, 0.196, 0.196)
finish("Dial", bm, M_DIAL)

# Banjo neck, raised pediment and finial.
bm = bmesh.new(); box(bm, 0, 0.40, 0.02, 0.11, 0.50, 0.04); uv_box(bm); finish("Neck", bm, M_WOOD, bevel=0.004)
bm = bmesh.new(); cyl(bm, 0, 0.665, 0.0, 0.047, 0.085, 32); uv_round(bm, 0.085); finish("Pediment", bm, M_WOOD, bevel=0.004)
bm = bmesh.new()
lathe(bm, [(0, 0.745), (0.013, 0.745), (0.011, 0.756), (0.019, 0.766), (0.028, 0.782), (0.02, 0.80), (0.008, 0.81), (0, 0.812)], 16)
# Lathe axis is z; stand the turning up along y and centre it on the pediment boss.
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, "X"))
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.03))
uv_round(bm, 0.03); finish("Finial", bm, M_WOOD)

# Thermometer: ivory scale plate on the neck, brass caps.
bm = bmesh.new(); box(bm, 0, 0.425, 0.042, 0.05, 0.30, 0.004); uv_planar(bm, 0.025, 0.15, 0.0, 0.425); finish("Thermometer", bm, M_THERMO)
bm = bmesh.new(); box(bm, 0, 0.58, 0.045, 0.06, 0.012, 0.008); box(bm, 0, 0.27, 0.045, 0.06, 0.012, 0.008); finish("ThermometerCaps", bm, M_BRASS, bevel=0.001)

# Hub, needle and setting hand pivot on the origin and sit on the dial.
bm = bmesh.new(); lathe(bm, [(0, 0.0427), (0.016, 0.0427), (0.016, 0.052), (0.01, 0.060), (0, 0.062)], 16); finish("Hub", bm, M_BRASS)

def hand(name, material, pts, z, depth, angle_deg):
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z)) for x, y in pts]
    hi = [bm.verts.new((x, y, z + depth)) for x, y in pts]
    bm.faces.new(hi); bm.faces.new(lo[::-1])
    n = len(pts)
    for i in range(n):
        bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.radians(angle_deg), 3, "Z"))
    finish(name, bm, material)

hand("Needle", M_IRON, [(-0.0045, -0.045), (0.0045, -0.045), (0.0016, 0.172), (-0.0016, 0.172)], 0.053, 0.0025, pressure_deg(30.1))
hand("SetHand", M_BRASS, [(-0.006, -0.02), (0.006, -0.02), (0.003, 0.12), (-0.003, 0.12)], 0.0485, 0.0025, pressure_deg(29.6))


K.export_glb("barometer")
