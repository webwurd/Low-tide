"""Scrubbed-pine kitchen table with a small drawer (replaces the factory 'table').

    python tools/blender/props/table.py -- <outdir> [font.ttf]

Origin: floor, centre of the 1.1 x 0.75 m footprint, top surface at y 0.765 (the mug and the hand
lantern sit there), drawer on the +Z side.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TW, TD = 1.1, 0.75

def save_top(path, w=1024, h=700):
    n_low = fbm(1024, (2, 3, 5))[:h, :w]; n_hi = fbm(1024, (32, 64, 128), [1, .6, .35])[:h, :w]
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1)
    g = np.sin((ys * 22.0 + n_low * 8.0) * math.pi) * 0.5 + 0.5
    g = g * 0.5 + n_hi * 0.5
    dark = np.array([0.40, 0.34, 0.27]); light = np.array([0.56, 0.49, 0.39])
    col = dark + (light - dark) * g[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    for k in (1, 2):                                       # plank seams (grain runs along x)
        y = h * k / 3
        d.line([0, y, w, y], fill=(58, 46, 34), width=4)
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.ellipse([w * 0.62, h * 0.30, w * 0.62 + 90, h * 0.30 + 90], outline=(60, 44, 30, 130), width=7)   # mug ring
    od.ellipse([w * 0.30, h * 0.62, w * 0.30 + 40, h * 0.62 + 30], fill=(210, 200, 170, 120))           # candle wax
    od.ellipse([w * 0.18, h * 0.16, w * 0.18 + 34, h * 0.16 + 34], fill=(30, 22, 16, 170))              # scorch
    for _ in range(60):
        x0, y0 = rng.random() * w, rng.random() * h; a = rng.random() * math.pi; ln = 20 + rng.random() * 90
        od.line([x0, y0, x0 + math.cos(a) * ln, y0 + math.sin(a) * ln], fill=(66, 52, 38, 110), width=1)    # knife marks
    ov = ov.filter(ImageFilter.GaussianBlur(1.5)); img.paste(ov, (0, 0), ov); img.save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("top", "wood")}
save_top(TEX["top"])
K.tex_wood(TEX["wood"], (0.30, 0.25, 0.20), (0.45, 0.38, 0.30), 12, scuff=0.12, worn=(0.6, 0.52, 0.42))
M_TOP = mat_image("TableTop", TEX["top"], 0.7)
M_WOOD = mat_image("TableWood", TEX["wood"], 0.7)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)

bm = bmesh.new(); box(bm, 0, 0.74, 0, TW, 0.05, TD)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co; l[uv].uv = (p.x / TW + 0.5, -p.z / TD + 0.5)
finish("Top", bm, M_TOP, bevel=0.007)

bm = bmesh.new()
for lx in (-0.48, 0.48):
    for lz in (-0.30, 0.30):
        s = len(bm.verts)
        lathe(bm, [(0, 0), (0.026, 0), (0.03, 0.02), (0.026, 0.12), (0.03, 0.2), (0.024, 0.3), (0.034, 0.36), (0.034, 0.44), (0.03, 0.5),
                   (0.034, 0.55), (0.034, 0.715), (0, 0.715)], 10)
        for v in list(bm.verts)[s:]:
            a, b, c = v.co; v.co = (a + lx, c, b + lz)
uv_box(bm, 1.2); finish("Legs", bm, M_WOOD, smooth=True)
bm = bmesh.new()
box(bm, 0, 0.68, 0.33, 0.9, 0.07, 0.025); box(bm, 0, 0.68, -0.33, 0.9, 0.07, 0.025)
box(bm, -0.48, 0.68, 0, 0.025, 0.07, 0.56); box(bm, 0.48, 0.68, 0, 0.025, 0.07, 0.56)
for lz in (-0.30, 0.30):
    box(bm, 0, 0.16, lz, 0.94, 0.025, 0.025)                                  # low stretchers
box(bm, -0.48, 0.16, 0, 0.025, 0.025, 0.58); box(bm, 0.48, 0.16, 0, 0.025, 0.025, 0.58)
uv_box(bm, 1.2); finish("Base", bm, M_WOOD)

pivot = (0.0, 0.675, 0.345)
bm = bmesh.new(); box(bm, 0, 0.675, 0.345, 0.36, 0.085, 0.022); uv_box(bm, 1.2); finish("Drawer", bm, M_WOOD, bevel=0.003, pivot=pivot)
bm = bmesh.new(); lathe(bm, [(0, 0), (0.014, 0), (0.016, 0.008), (0.022, 0.018), (0.022, 0.026), (0, 0.028)], 10)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, b + 0.675, c + 0.356)
finish("DrawerKnob", bm, M_BRASS, smooth=True, pivot=pivot)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("table")
