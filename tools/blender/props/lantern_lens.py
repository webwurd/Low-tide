"""Lantern-room Fresnel lens (replaces the factory 'lantern_lens'): beehive lens on a cast-iron pedestal.

    python tools/blender/props/lantern_lens.py -- <outdir> [font.ttf]

Origin: centre of the pedestal base on the floor, lens ~1.93 m tall (same footprint as the factory model).
The burner is its own prop (lantern_burner) and is not part of this GLB. Parts: Pedestal, Prisms (glass),
Frame (brass astragals, rings, crown).
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, np, fbm, Image, lathe, torus, tube, box, cyl, uv_round, uv_box, finish, mat_image, mat_plain, mat_glass

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng

# ------------------------------------------------------------ textures
def save_brass(path, size=512):
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    a = np.array([0.45, 0.33, 0.15]); b = np.array([0.78, 0.60, 0.28])
    col = a + (b - a) * n[..., None]
    t = fbm(size, (2, 4, 8), [1, .6, .3]) > 0.62                      # green-brown salt tarnish
    col[t] = col[t] * np.array([0.7, 0.8, 0.62])
    col[rng.random((size, size)) > 0.997] = np.array([0.9, 0.78, 0.5])  # bright scuffs
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_iron(path, size=512):
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .25])
    col = np.array([0.07, 0.11, 0.095]) + np.array([0.05, 0.06, 0.05]) * n[..., None]
    rust = fbm(size, (6, 12, 24, 48), [1, .7, .5, .3]) > 0.78
    col[rust] = col[rust] * 0.35 + np.array([0.26, 0.12, 0.06]) * 0.65
    col[rng.random((size, size)) > 0.998] = np.array([0.35, 0.3, 0.25])   # bare-metal chips
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

TB = os.path.join(OUT, "tex_brass.png"); TI = os.path.join(OUT, "tex_iron.png")
save_brass(TB); save_iron(TI)
M_BRASS = mat_image("WornBrass", TB, 0.42, 0.5)
M_IRON = mat_image("PaintedIron", TI, 0.65, 0.15)
M_GLASS = mat_glass("PrismGlass", (0.45, 0.68, 0.62), 0.07, 0.02)

def up(bm):
    for v in bm.verts:
        a, b, c = v.co; v.co = (a, c, b)

SEG = 22
KR = 1.38                      # glass and frame are widened about 38%: a real lens is broad for its height

def wide(bm):
    for v in bm.verts:
        v.co.x *= KR; v.co.z *= KR

def uv_cyl(bm, per_m=1.4):
    """Wrap u round the Y axis, v up it, fixing the seam per face so nothing smears."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        us = [math.atan2(l.vert.co.z, l.vert.co.x) / (2 * math.pi) + 0.5 for l in f.loops]
        ref = us[0]
        for l, u in zip(f.loops, us):
            while u - ref > 0.5: u -= 1
            while ref - u > 0.5: u += 1
            l[uv].uv = (u * 2.0, l.vert.co.y * per_m)

# ------------------------------------------------------------ pedestal (cast iron)
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.58, 0.0), (0.58, 0.05), (0.54, 0.08), (0.54, 0.11), (0.38, 0.15), (0.28, 0.24),
           (0.25, 0.40), (0.30, 0.50), (0.38, 0.52), (0.38, 0.56), (0.57, 0.585), (0.57, 0.605), (0, 0.605)], SEG)
up(bm); uv_cyl(bm)
finish("Pedestal", bm, M_IRON, smooth=True)
# Bolt heads round the plinth.
bm = bmesh.new()
for i in range(8):
    a = 2 * math.pi * (i + 0.5) / 8
    cyl(bm, 0.52 * math.cos(a), 0.52 * math.sin(a), 0.605, 0.625, 0.016, 6)
up(bm); uv_cyl(bm)
finish("Bolts", bm, M_BRASS)

# ------------------------------------------------------------ prism glass
def zone(y0, y1, r0, r1, n, flip=False):
    """Sawtooth Fresnel steps rising from (r0, y0) to (r1, y1)."""
    pts = []
    for k in range(n):
        t0 = k / n; t1 = (k + 1) / n
        ra = r0 + (r1 - r0) * t0; ya = y0 + (y1 - y0) * t0
        rb = r0 + (r1 - r0) * t1; yb = y0 + (y1 - y0) * t1
        pts += [(ra, ya), (ra + 0.07, yb - 0.004)]
    return pts

lower = zone(0.62, 0.98, 0.34, 0.40, 7)
upper = [(r, 1.76 - (y - 0.62) + 0.62 - 0.02) for r, y in lower]       # mirror about the lens mid-height
upper = [(r, 2.38 - y - 0.02) for r, y in lower][::-1]
bull = []
for k in range(5):                                                      # central bullseye drum, gentle bulge
    t = k / 4
    bull.append((0.465 + 0.03 * math.sin(math.pi * t), 1.00 + 0.36 * t))
prof = lower + [(0.455, 0.99)] + bull + [(0.455, 1.37)] + upper
bm = bmesh.new()
lathe(bm, prof, SEG)
up(bm)
uv_cyl(bm)
wide(bm)
finish("Prisms", bm, M_GLASS, smooth=True)

# ------------------------------------------------------------ brass frame
bm = bmesh.new()
for y, r in ((0.625, 0.42), (0.995, 0.475), (1.375, 0.475), (1.745, 0.40)):
    n0 = len(bm.verts)
    torus(bm, r, 0.016, y, SEG, 4)
    for v in list(bm.verts)[n0:]:
        a, b, c = v.co; v.co = (a, c, b)
for i in range(8):                                                      # vertical astragals following the bulge
    a = 2 * math.pi * i / 8
    pts = []
    for y, r in ((0.625, 0.425), (0.82, 0.46), (1.0, 0.485), (1.18, 0.50), (1.37, 0.485), (1.56, 0.455), (1.745, 0.42)):
        pts.append((r * math.cos(a), y, r * math.sin(a)))
    tube(bm, pts, 0.014, 4)
# Beaded rings on every prism step and a cable bead round the bullseye: the brass work a keeper polishes.
for k in range(7):
    t = (k + 0.5) / 7
    r = (0.34 + 0.06 * t) + 0.07
    n0 = len(bm.verts)
    torus(bm, r + 0.012, 0.0055, 0.62 + 0.36 * t, SEG, 4)
    for v in list(bm.verts)[n0:]:
        a, b, c = v.co; v.co = (a, c, b)
    n0 = len(bm.verts)
    torus(bm, (0.34 + 0.06 * (1 - t)) + 0.07 + 0.012, 0.0055, 2.38 - (0.62 + 0.36 * t) - 0.02 + 0.0, SEG, 4)
    for v in list(bm.verts)[n0:]:
        a, b, c = v.co; v.co = (a, c, b)
# Crown: stepped brass dome, chimney collar and vent ball.
cb = bmesh.new()
lathe(cb, [(0.43, 1.74), (0.43, 1.78), (0.36, 1.82), (0.28, 1.86), (0.20, 1.89), (0.09, 1.91), (0.06, 1.95),
           (0.05, 1.99), (0.0, 2.0)], SEG)
up(cb)
bmesh.ops.recalc_face_normals(cb, faces=cb.faces)
# merge crown into the frame bmesh
me_verts = {}
for v in cb.verts:
    me_verts[v.index] = bm.verts.new(v.co)
for f in cb.faces:
    bm.faces.new([me_verts[v.index] for v in f.verts])
cb.free()
wide(bm)
uv_cyl(bm)
finish("Frame", bm, M_BRASS, smooth=True)

K.export_glb("lantern_lens")
