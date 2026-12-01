"""Keeper's bed: painted-wood frame, ticking mattress, pillow, patchwork quilt, wool blanket at the foot.

    python tools/blender/props/bed.py -- <outdir> [font.ttf]

Origin: floor, centre of the 1.9 x 1.04 m footprint. Headboard (tall, spindled) at -X, footboard at +X,
like the factory bed, so the interaction, spawn and collider stay put.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, uv_topdown, soft_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "ticking", "quilt", "wool", "pillow")}

K.tex_wood(TEX["wood"], (0.24, 0.17, 0.12), (0.36, 0.27, 0.19), 12, scuff=0.10, worn=(0.50, 0.40, 0.30))
K.tex_fabric(TEX["ticking"], (0.66, 0.62, 0.53), 120, 0.10, stripe=((0.36, 0.40, 0.48), 64, 8))
K.tex_fabric(TEX["wool"], (0.38, 0.12, 0.10), 80, 0.16)
K.tex_fabric(TEX["pillow"], (0.84, 0.82, 0.74), 110, 0.08)

def save_quilt(path, size=512):
    """Patchwork of faded squares, hand-stitched seams, a wine-dark border, a worn patch."""
    pal = [(0.20, 0.26, 0.34), (0.42, 0.20, 0.17), (0.60, 0.55, 0.45), (0.26, 0.33, 0.29), (0.48, 0.38, 0.22), (0.28, 0.23, 0.30)]
    n = fbm(size, (3, 6, 12, 24), [1, .6, .4, .3])
    img = Image.new("RGB", (size, size)); d = ImageDraw.Draw(img)
    cells = 8; cs = size / cells
    for i in range(cells):
        for j in range(cells):
            c = pal[int(rng.integers(0, len(pal)))]
            d.rectangle([i * cs, j * cs, (i + 1) * cs, (j + 1) * cs], fill=tuple(int(v * 255) for v in c))
            if rng.random() > 0.55:      # a half-square triangle
                c2 = pal[int(rng.integers(0, len(pal)))]
                d.polygon([(i * cs, j * cs), ((i + 1) * cs, j * cs), (i * cs, (j + 1) * cs)], fill=tuple(int(v * 255) for v in c2))
    for k in range(cells + 1):                                       # stitching lines
        d.line([k * cs, 0, k * cs, size], fill=(214, 204, 178), width=1)
        d.line([0, k * cs, size, k * cs], fill=(214, 204, 178), width=1)
    a = np.asarray(img, np.float32) / 255.0
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    weave = (np.sin(xx * 0.9) * np.sin(yy * 0.9)) * 0.04
    a = a * (0.86 + 0.2 * n)[..., None] + weave[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(path)
save_quilt(TEX["quilt"])

M_WOOD = mat_image("BedWood", TEX["wood"], 0.6)
M_TICK = mat_image("Ticking", TEX["ticking"], 0.95)
M_PILLOW = mat_image("Pillowcase", TEX["pillow"], 0.95)
M_QUILT = mat_image("Quilt", TEX["quilt"], 0.95)
M_WOOL = mat_image("WoolBlanket", TEX["wool"], 0.98)

HX, FX, ZW = -0.97, 0.97, 0.49

# ---- frame
bm = bmesh.new()
for z in (-ZW, ZW):
    box(bm, HX, 0.56, z, 0.075, 1.12, 0.075)                      # head posts
    box(bm, FX, 0.38, z, 0.075, 0.76, 0.075)                      # foot posts
    box(bm, 0.0, 0.31, z, 1.90, 0.15, 0.04)                       # side rails
box(bm, HX, 0.98, 0, 0.05, 0.10, 0.90)                            # head top rail
box(bm, HX, 0.58, 0, 0.05, 0.07, 0.90)                            # head mid rail
box(bm, HX, 0.28, 0, 0.05, 0.12, 0.90)                            # head bottom rail
box(bm, FX, 0.44, 0, 0.045, 0.40, 0.90)                           # solid foot panel
box(bm, FX, 0.70, 0, 0.06, 0.07, 0.92)                            # foot top rail
uv_box(bm, 1.2); finish("Frame", bm, M_WOOD, bevel=0.004)
bm = bmesh.new()
for k in range(7):
    box(bm, HX, 0.78, -0.36 + k * 0.12, 0.03, 0.40, 0.03)         # head spindles
for sx in (-0.62, -0.2, 0.2, 0.62):
    box(bm, sx, 0.25, 0, 0.06, 0.04, 0.96)                        # bed slats
uv_box(bm, 1.2); finish("Spindles", bm, M_WOOD)
# Turned finials on the head posts and ball caps on the foot posts.
bm = bmesh.new()
for z in (-ZW, ZW):
    for (x, y0, big) in ((HX, 1.12, True), (FX, 0.76, False)):
        s = len(bm.verts)
        r = 0.04 if big else 0.032
        lathe(bm, [(0, 0), (r * 0.7, 0), (r * 0.5, 0.012), (r * 0.9, 0.03), (r, 0.052), (r * 0.7, 0.078), (r * 0.25, 0.092), (0, 0.098)], 7)
        for v in list(bm.verts)[s:]:
            a, b, c = v.co; v.co = (a + x, c + y0, b + z)
finish("Finials", bm, M_WOOD, smooth=True)

# ---- bedding
bm = bmesh.new(); soft_box(bm, 0.0, 0.40, 0.0, 1.84, 0.20, 0.92, 4, 0.05, 0.0, 1)
uv_box(bm, 0.8); finish("Mattress", bm, M_TICK, smooth=True)
bm = bmesh.new(); soft_box(bm, -0.68, 0.545, 0.0, 0.40, 0.14, 0.70, 4, 0.06, 0.02, 2)
uv_box(bm, 1.6); finish("Pillow", bm, M_PILLOW, smooth=True)
bm = bmesh.new(); soft_box(bm, 0.18, 0.575, 0.0, 1.38, 0.07, 1.06, 5, 0.03, 0.012, 3)
uv_topdown(bm, 0.18, 0.0, 1.38, 1.06); finish("Quilt", bm, M_QUILT, smooth=True)
bm = bmesh.new(); soft_box(bm, 0.72, 0.62, 0.0, 0.40, 0.09, 1.04, 4, 0.035, 0.014, 4)
uv_box(bm, 1.4); finish("Blanket", bm, M_WOOL, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("bed")
