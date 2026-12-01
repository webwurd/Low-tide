"""Portable cassette recorder with a few tapes (replaces the factory 'cassette_player').

    python tools/blender/props/cassette_player.py -- <outdir> [font.ttf]

Origin: centre of the base, on the side table top. Body 0.42 x 0.13 x 0.22 m, front faces +Z, three
tapes stacked at +X (x 0.3), like the factory model. A 1970s set: pale grey casing, silver
speaker grille, a cassette showing in the window, five piano keys on top, a carry handle,
and a red record lamp that glows.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, ImageFont, np, fbm,
                      lathe, tube, box, cyl, uv_box, uv_planar, finish, mat_image, mat_plain, mat_glow, mat_glass)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf"); SANS = os.path.join(ASSETS, "WorkSans.ttf")
K.begin(OUT, SERIF)
rng = K.rng
def font(path, size, w=None):
    f = ImageFont.truetype(path, size)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f
W, H, D = 0.42, 0.13, 0.22
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("case", "front", "label")}
K.tex_noise(TEX["case"], (0.50, 0.49, 0.44), (0.62, 0.60, 0.54), (3, 6, 12, 32, 64), [1, .6, .4, .3, .3], specks=0.002, speck_col=(0.2, 0.18, 0.15))

def save_front(path, w=1024, h=320):
    pxm = w / W
    n = fbm(1024, (3, 6, 12, 24, 64), [1, .6, .4, .3, .2])[:h, :w]
    col = np.array([0.52, 0.51, 0.46])[None, None] * (0.9 + 0.12 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    def X(x): return (x + W / 2) * pxm
    def Y(y): return (H - y) * pxm * 1.0
    # Speaker grille: field of small holes on a silver plate.
    gx0, gx1, gy0, gy1 = -0.19, -0.03, 0.02, 0.115
    d.rectangle([X(gx0), Y(gy1), X(gx1), Y(gy0)], fill=(150, 150, 146))
    for ix in range(14):
        for iy in range(9):
            cx = X(gx0 + 0.008 + ix * (gx1 - gx0 - 0.016) / 13); cy = Y(gy0 + 0.008 + iy * (gy1 - gy0 - 0.016) / 8)
            d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(30, 30, 30))
    # VU meter window and the maker's name.
    d.rectangle([X(0.0), Y(0.11), X(0.05), Y(0.07)], fill=(214, 200, 150), outline=(30, 30, 30), width=2)
    d.arc([X(0.0) + 4, Y(0.11) + 6, X(0.05) - 4, Y(0.11) + 70], 200, 340, fill=(30, 30, 30), width=2)
    d.text((X(-0.11), Y(0.0125)), "KESTREL  CR-220", font=font(SANS, 18, 600), fill=(210, 208, 196), anchor="mm")
    d.text((X(0.0), Y(0.0125)), "stereo  cassette-corder", font=font(SERIF, 20, 500), fill=(40, 38, 34), anchor="lm")
    img = img.filter(ImageFilter.GaussianBlur(0.4)); img.save(path)
save_front(TEX["front"])

def save_label(path, size=256):
    n = fbm(size, (3, 6, 12, 32), [1, .5, .3, .2])
    col = np.array([0.82, 0.78, 0.64])[None, None] * (0.88 + 0.14 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    d.rectangle([20, 70, size - 20, size - 70], fill=(226, 218, 190), outline=(60, 54, 44), width=2)
    for k in range(4):
        d.line([32, 100 + k * 26, size - 32, 100 + k * 26], fill=(150, 150, 190), width=1)
    d.text((size / 2, 110), "Log tapes", font=font(SERIF, 34, 600), fill=(36, 40, 80), anchor="mm")
    img.save(path)
save_label(TEX["label"])

M_CASE = mat_image("PlasticCase", TEX["case"], 0.45)
M_FRONT = mat_image("FrontPanel", TEX["front"], 0.5)
M_LABEL = mat_image("TapeLabel", TEX["label"], 0.7)
M_BLACK = mat_plain("BlackPlastic", (0.025, 0.025, 0.025), 0.4, 0.0)
M_SILVER = mat_plain("Silver", (0.62, 0.62, 0.60), 0.3, 1.0)
M_GLASS = mat_glass("TapeWindow", (0.2, 0.22, 0.24), 0.35)
M_LAMP = mat_glow("RecordLamp", (1.0, 0.08, 0.04), 4.0)
M_TAPE = mat_plain("TapeShell", (0.10, 0.09, 0.08), 0.4, 0.0)

bm = bmesh.new(); box(bm, 0, H / 2, 0, W, H, D)
uv_box(bm, 3.0); finish("Body", bm, M_CASE, bevel=0.008)
bm = bmesh.new(); box(bm, 0, H / 2, D / 2 + 0.001, W - 0.01, H - 0.01, 0.002)
uv_planar(bm, W / 2, 0.5 * (H) * 1.0, 0.0, H / 2 - 0.0)
# front plate UVs: x -> u over W, y (height) -> v over the texture's vertical extent (H metres)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co; l[uv].uv = (p.x / W + 0.5, p.y / H)
finish("FrontPanel", bm, M_FRONT)
# Cassette window with a tape inside (spools).
bm = bmesh.new(); box(bm, 0.105, 0.062, D / 2 + 0.002, 0.15, 0.085, 0.004); finish("Window", bm, M_GLASS)
bm = bmesh.new(); box(bm, 0.105, 0.062, D / 2 - 0.004, 0.14, 0.078, 0.006)
for sx in (0.075, 0.135):
    s = len(bm.verts)
    lathe(bm, [(0, 0), (0.016, 0), (0.016, 0.003), (0, 0.003)], 12)
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a + sx, b + 0.066, c + D / 2 - 0.0005)
finish("CassetteInside", bm, M_TAPE)
# Piano keys across the top deck (each its own node, pivot at the front edge), carry handle, record lamp.
labels = ["play", "rew", "ff", "stop", "rec"]
for i in range(5):
    x = -0.06 + i * 0.034
    bm = bmesh.new(); box(bm, x, H + 0.005, 0.05, 0.028, 0.012, 0.05)
    finish("Key%d" % (i + 1), bm, M_BLACK if i != 4 else mat_plain("KeyRed", (0.45, 0.05, 0.04), 0.5, 0.0), bevel=0.002, pivot=(x, H + 0.005, 0.075))
bm = bmesh.new(); tube(bm, [(-0.18, H, 0.0), (-0.17, H + 0.065, 0.0), (-0.12, H + 0.08, 0.0), (0.12, H + 0.08, 0.0), (0.17, H + 0.065, 0.0), (0.18, H, 0.0)], 0.0075, 6)
finish("Handle", bm, M_BLACK, smooth=True)
bm = bmesh.new(); lathe(bm, [(0, 0), (0.007, 0), (0.007, 0.004), (0, 0.005)], 8)
for v in bm.verts:
    a, b, c = v.co; v.co = (a + 0.17, b + 0.05, c + D / 2)
finish("RecordLamp", bm, M_LAMP, smooth=True)
# Telescopic aerial folded along the back.
bm = bmesh.new(); tube(bm, [(0.17, H, -0.1), (0.17, H + 0.004, -0.02)], 0.003, 4)
finish("Aerial", bm, M_SILVER)
# Three tapes: 0.1 x 0.016 x 0.064, stacked a little askew at +X like the factory ones.
for t in range(3):
    bm = bmesh.new()
    box(bm, 0.3, 0.008 + t * 0.017, 0.02 + t * 0.006, 0.1, 0.016, 0.064)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.3, 0.0, 0.02), matrix=Matrix.Rotation(0.08 * (t - 1), 3, "Y"))
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = ((l.vert.co.x - 0.3) / 0.1 + 0.5, (l.vert.co.z - 0.02 - t * 0.006) / 0.064 + 0.5)
    finish("Tape%d" % (t + 1), bm, M_LABEL if t != 1 else M_TAPE, bevel=0.001)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("cassette_player")
