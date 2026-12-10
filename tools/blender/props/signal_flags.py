"""A line of international code flags (A to H) strung between two hooks: the station's signal bunting, faded and
salt-stiff. Each flag is a gently rippled cloth hanging from a toggle on a catenary cord.

    python tools/blender/props/signal_flags.py -- <outdir> [font.ttf]

Origin: centre of the line on the wall plane (z = 0) at the cord's hooks, +Z into the room; 1.5 m between hooks, the
flags hang about 0.17 m below the cord.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, ImageDraw, ImageFilter, tube, box, cyl, uv_box, finish, mat_image, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT); rng = K.rng
TF, TC = os.path.join(OUT, "tex_flags.png"), os.path.join(OUT, "tex_cord.png")
CW, CH = 256, 192
RED, BLUE, YEL, WHT = (176, 46, 40), (28, 62, 130), (222, 178, 42), (232, 226, 210)
def atlas(path):
    img = Image.new("RGB", (CW * 8, CH), WHT); d = ImageDraw.Draw(img)
    def cell(i): return i * CW
    x = cell(0); d.rectangle([x, 0, x + CW // 2, CH], fill=WHT); d.rectangle([x + CW // 2, 0, x + CW, CH], fill=BLUE)              # A
    x = cell(1); d.rectangle([x, 0, x + CW, CH], fill=RED)                                                                           # B
    x = cell(2)
    for k, col in enumerate((BLUE, WHT, RED, WHT, BLUE)): d.rectangle([x, k * CH // 5, x + CW, (k + 1) * CH // 5], fill=col)         # C
    x = cell(3)
    for k, col in enumerate((YEL, BLUE, YEL)): d.rectangle([x, k * CH // 3, x + CW, (k + 1) * CH // 3], fill=col)                      # D
    x = cell(4); d.rectangle([x, 0, x + CW, CH // 2], fill=BLUE); d.rectangle([x, CH // 2, x + CW, CH], fill=RED)                    # E
    x = cell(5); d.polygon([(x + CW // 2, 6), (x + CW - 8, CH // 2), (x + CW // 2, CH - 6), (x + 8, CH // 2)], fill=RED)             # F
    x = cell(6)
    for k, col in enumerate((YEL, BLUE, YEL, BLUE, YEL, BLUE)): d.rectangle([x + k * CW // 6, 0, x + (k + 1) * CW // 6, CH], fill=col)  # G
    x = cell(7); d.rectangle([x, 0, x + CW // 2, CH], fill=WHT); d.rectangle([x + CW // 2, 0, x + CW, CH], fill=RED)                 # H
    col = np.asarray(img, dtype=np.float32) / 255.0
    n = fbm(CW * 8, (4, 8, 24, 64), [1, .6, .4, .3])[:CH, :]
    col *= (0.80 + 0.28 * n)[..., None]                                     # faded, salt-stiff and dirty
    col *= (0.92 + 0.08 * np.sin(np.arange(CW * 8)[None, :] * 0.9))[..., None]
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(path)
atlas(TF)
K.tex_fabric(TC, (0.58, 0.50, 0.36), 90, 0.18)
M_F = mat_image("SignalCloth", TF, 0.95); M_C = mat_image("Cord", TC, 0.95); M_H = mat_plain("Hooks", (0.62, 0.45, 0.2), 0.4, 0.5)
SPAN, SAG, FW, FH = 1.50, 0.07, 0.165, 0.12
def cord_y(x): return -SAG * (1 - (2 * x / SPAN) ** 2)
bm = bmesh.new()
tube(bm, [(-SPAN / 2 + SPAN * i / 24, cord_y(-SPAN / 2 + SPAN * i / 24), 0.03) for i in range(25)], 0.004, 4)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x * 6, 0.5)
finish("Cord", bm, M_C)
bm = bmesh.new()
for sx in (-1, 1):
    tube(bm, [(sx * SPAN / 2, 0.0, 0.0), (sx * SPAN / 2, 0.0, 0.035), (sx * SPAN / 2, -0.012, 0.05)], 0.006, 5)
finish("Hooks", bm, M_H, smooth=True)
bm = bmesh.new()
uv = bm.loops.layers.uv.verify()
NX, NY = 4, 3
for i in range(8):
    cx = -SPAN / 2 + 0.115 + i * (SPAN - 0.23) / 7
    top = cord_y(cx) - 0.006
    grid = []
    for j in range(NY + 1):
        row = []
        for k in range(NX + 1):
            u = k / NX; v = j / NY
            x = cx - FW / 2 + u * FW
            ripple = 0.010 * math.sin(u * 5.5 + i * 1.7) * (0.3 + v)         # cloth hangs and ripples more towards the fly
            row.append(bm.verts.new((x, top - v * FH * (1 - 0.06 * math.sin(u * 3 + i)), 0.04 + ripple + 0.012 * v)))
        grid.append(row)
    for j in range(NY):
        for k in range(NX):
            f = bm.faces.new((grid[j][k], grid[j][k + 1], grid[j + 1][k + 1], grid[j + 1][k]))
            for l in f.loops:
                kk = [grid[j][k], grid[j][k + 1], grid[j + 1][k + 1], grid[j + 1][k]].index(l.vert)
                uu = (k + (1 if kk in (1, 2) else 0)) / NX; vv = 1 - (j + (1 if kk in (2, 3) else 0)) / NY
                l[uv].uv = ((i + uu) / 8.0, vv)
finish("Flags", bm, M_F, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("signal_flags")
