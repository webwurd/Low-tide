"""Keeper's desk: oak work desk with a three-drawer pedestal (replaces the factory desk).

    python tools/blender/props/desk.py -- <outdir> [font.ttf]

Used twice in the cottage (radio desk, log desk), so it stays unfussy. Origin: floor, centre of the
1.5 x 0.72 m footprint, front faces +Z, top surface at y 0.785 (the radio and logbook sit there).
Drawers are separate nodes pivoting at their own front-centre so the game could slide them.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TW, TD = 1.5, 0.72

def save_top(path, w=1024, h=512):
    n_low = fbm(1024, (2, 3, 5))[:h, :w]; n_hi = fbm(1024, (32, 64, 128), [1, .6, .35])[:h, :w]
    xs = np.linspace(0, 1, w, dtype=np.float32)[None, :].repeat(h, 0)
    g = np.sin((xs * 9.0 + n_low * 7.0) * math.pi) * 0.5 + 0.5 * 0 + 0.5
    g = g * 0.55 + n_hi * 0.45
    dark = np.array([0.24, 0.19, 0.15]); light = np.array([0.34, 0.27, 0.21])
    col = dark + (light - dark) * g[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    # Worn pale patch where the forearms rest, ink blot, a mug ring, scratches.
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rectangle([w * 0.25, h * 0.45, w * 0.72, h * 0.95], fill=(210, 180, 140, 46))
    od.ellipse([w * 0.78, h * 0.30, w * 0.78 + 80, h * 0.30 + 80], outline=(40, 26, 18, 120), width=7)
    od.ellipse([w * 0.12, h * 0.2, w * 0.12 + 30, h * 0.2 + 22], fill=(20, 22, 50, 170))
    for _ in range(40):
        x0, y0 = rng.random() * w, rng.random() * h; a = rng.random() * math.pi; ln = 30 + rng.random() * 120
        od.line([x0, y0, x0 + math.cos(a) * ln, y0 + math.sin(a) * ln], fill=(200, 170, 130, 60), width=1)
    ov = ov.filter(ImageFilter.GaussianBlur(3))
    img.paste(ov, (0, 0), ov); img.save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("top", "wood")}
save_top(TEX["top"])
K.tex_wood(TEX["wood"], (0.22, 0.18, 0.14), (0.31, 0.25, 0.20), 10, scuff=0.08, worn=(0.45, 0.37, 0.29))
M_TOP = mat_image("DeskTop", TEX["top"], 0.55)
M_WOOD = mat_image("DeskWood", TEX["wood"], 0.65)
M_BRASS = mat_plain("Brass", (0.66, 0.47, 0.20), 0.4, 1.0)

def uv_top(bm):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = (p.x / TW + 0.5, -p.z / TD + 0.5)       # glTF space: z is depth

# Top slab with a rounded front edge; the grain texture is mapped top-down.
bm = bmesh.new(); box(bm, 0, 0.76, 0, TW, 0.05, TD); uv_top(bm); finish("Top", bm, M_TOP, bevel=0.008)

# Frame: four legs (chamfered), aprons, a back panel, a low stretcher, and the pedestal carcase.
bm = bmesh.new()
for lx in (-0.70, 0.70):
    for lz in (-0.31, 0.31):
        box(bm, lx, 0.37, lz, 0.06, 0.74, 0.06)
box(bm, -0.22, 0.70, 0.325, 0.94, 0.07, 0.02)                        # front apron over the knee hole
box(bm, -0.22, 0.70, -0.325, 0.94, 0.07, 0.02)
box(bm, -0.70, 0.70, 0, 0.02, 0.07, 0.58)                             # left apron
box(bm, -0.22, 0.38, -0.31, 0.94, 0.34, 0.015)                        # modesty back panel
box(bm, -0.70, 0.17, 0.0, 0.03, 0.045, 0.56)                          # side stretcher between the legs
box(bm, 0.48, 0.50, 0, 0.50, 0.52, 0.66)                              # pedestal carcase y 0.24..0.76
box(bm, 0.48, 0.235, 0, 0.54, 0.04, 0.68)                             # plinth
uv_box(bm, 0.8); finish("Frame", bm, M_WOOD, bevel=0.004)

# Drawers: front panels (separate, own pivot) with bar pulls.
for i in range(3):
    y = 0.31 + i * 0.165
    pivot = (0.48, y, 0.345)
    bm = bmesh.new(); box(bm, 0.48, y, 0.345, 0.45, 0.145, 0.022)
    box(bm, 0.48, y, 0.355, 0.40, 0.095, 0.004)                      # raised panel on the face
    uv_box(bm, 0.9); finish("Drawer%d" % (i + 1), bm, M_WOOD, bevel=0.004, pivot=pivot)
    bm = bmesh.new()
    for px in (0.435, 0.525):
        box(bm, px, y, 0.366, 0.012, 0.012, 0.018)
    box(bm, 0.48, y, 0.376, 0.11, 0.012, 0.012)
    if i == 1:
        box(bm, 0.48, y + 0.045, 0.36, 0.022, 0.03, 0.004)           # escutcheon
    finish("DrawerPull%d" % (i + 1), bm, M_BRASS, pivot=pivot)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("desk")
