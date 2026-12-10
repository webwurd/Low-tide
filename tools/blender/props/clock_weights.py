"""Lamp clockwork weight cabinet (replaces the factory 'clock_weights'): a painted pine case with a glazed door,
two cast-iron weights on cables over brass sheaves, a depth scale on the back board, a brass great wheel on top and
a winding crank on the right side.

    python tools/blender/props/clock_weights.py -- <outdir> [font.ttf]

Origin: centre of the base on the floor, glass front faces +Z, 0.62 x 0.62 m, 2.35 m to the top of the wheel (the factory
model was 0.95 m square, far too big for a weight case; the collider in interior_assets.gd is 0.65). Separate nodes so the game can move them:
WeightA, WeightB (pivot at the hanging eye), Wheel (pivot on its arbor), Crank (pivot on the winding shaft, turns
about X). A brass nameplate sits on the door.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Image, ImageDraw, ImageFont, ImageFilter, np, fbm, lathe, tube, box, cyl,
                      uv_box, finish, mat_image, mat_plain, mat_glass)

OUT, FONT = K.args()
if FONT is None:
    FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")
K.begin(OUT, FONT)
rng = K.rng

# ------------------------------------------------------------ textures
def save_scale(path, w=512, h=1024):
    """Whitewashed back board with a painted depth scale and a few drip stains."""
    n = fbm(w, (2, 4, 8, 16, 48), [1, .7, .5, .3, .2])[:h, :w] if h <= w else fbm(h, (2, 4, 8, 16, 48), [1, .7, .5, .3, .2])[:h, :w]
    col = np.array([0.78, 0.76, 0.68])[None, None] * (0.88 + 0.16 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    ink = (36, 32, 28)
    f = ImageFont.truetype(FONT, 34)
    for i in range(0, 41):                      # 0..40, every 0.05 of the case height from the top
        y = 60 + i * (h - 120) / 40.0
        long = i % 5 == 0
        d.line([w * 0.14, y, w * (0.34 if long else 0.24), y], fill=ink, width=3 if long else 2)
        if long:
            d.text((w * 0.40, y), str(i // 5 * 5), font=f, fill=ink, anchor="lm")
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(path)

def save_brass(path, size=256):
    n = fbm(size, (3, 6, 12, 24), [1, .7, .5, .3])
    col = np.array([0.46, 0.34, 0.15]) + np.array([0.30, 0.24, 0.12]) * n[..., None]
    t = fbm(size, (2, 5), [1, .5]) > 0.65
    col[t] *= np.array([0.7, 0.8, 0.62])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_iron(path, size=256):
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    col = np.array([0.06, 0.062, 0.066])[None, None] * (0.8 + 0.6 * n)[..., None]
    rust = fbm(size, (4, 9, 20), [1, .6, .4]) > 0.72
    col[rust] = col[rust] * 0.35 + np.array([0.22, 0.10, 0.05]) * 0.65
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("case", "scale", "brass", "iron", "plate")}
def save_case(path, size=512):
    """Sage-green painted pine: fine vertical brush marks, grime low down, chipped back to bare wood in places."""
    ys = np.linspace(0, 1, size)[:, None]
    a = rng.random((8, size // 2)).astype(np.float32)
    brush = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), dtype=np.float32) / 255.0
    n = fbm(size, (2, 4, 8, 16, 48), [1, .7, .5, .3, .2])
    col = np.array([0.30, 0.37, 0.31])[None, None] * (0.90 + 0.10 * n + 0.08 * (brush - 0.5))[..., None]
    col *= (1 - 0.18 * np.clip((ys - 0.7) / 0.3, 0, 1) ** 1.5)[..., None]             # grime at the foot (image bottom)
    chip = (fbm(size, (6, 14, 32, 64), [1, .8, .6, .4]) > 0.80) & (rng.random((size, size)) > 0.35)
    col[chip] = np.array([0.40, 0.30, 0.20]) * (0.8 + 0.4 * n[chip])[..., None]        # bare pine showing
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
save_case(TEX["case"])
save_scale(TEX["scale"]); save_brass(TEX["brass"]); save_iron(TEX["iron"])
# Nameplate: brass with stamped text.
pl = Image.open(TEX["brass"]).resize((256, 128)); dp = ImageDraw.Draw(pl)
dp.text((128, 64), "WATCH  WEIGHTS", font=ImageFont.truetype(FONT, 22), fill=(40, 28, 12), anchor="mm"); pl.save(TEX["plate"])

M_CASE = mat_image("CasePaint", TEX["case"], 0.7)
M_SCALE = mat_image("BackBoard", TEX["scale"], 0.85)
M_BRASS = mat_image("WornBrass", TEX["brass"], 0.4, 0.5)
M_IRON = mat_image("CastIron", TEX["iron"], 0.6, 0.2)
M_PLATE = mat_image("Nameplate", TEX["plate"], 0.4, 0.4)
M_GLASS = mat_glass("DoorGlass", (0.45, 0.62, 0.58), 0.05, 0.02)
M_KNOB = mat_image("HandleWood", TEX["case"], 0.55)

def up(bm, s=0):
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a, c, b)

# ------------------------------------------------------------ case
CX, CZ = 0.475, 0.475                  # half footprint
bm = bmesh.new()
box(bm, 0, 0.06, 0, 0.95, 0.12, 0.95)                    # plinth
box(bm, 0, 0.14, 0, 0.90, 0.04, 0.90)                    # skirting step
for sx in (-1, 1):
    box(bm, sx * 0.425, 1.12, 0, 0.10, 1.96, 0.90)          # side stiles + sides
    box(bm, sx * 0.425, 1.12, 0.395, 0.10, 1.96, 0.10)
box(bm, 0, 1.12, -0.425, 0.90, 1.96, 0.05)               # back
box(bm, 0, 2.15, 0, 0.99, 0.08, 0.99)                    # cornice slab
box(bm, 0, 2.10, 0, 0.94, 0.04, 0.94)                    # cove / fillet
box(bm, 0, 2.205, 0, 0.88, 0.03, 0.88)                   # crown step
uv_box(bm, 2.0)
finish("Case", bm, M_CASE, bevel=0.006)
# Raised side panels (fielded), proud of the sides.
bm = bmesh.new()
for sx in (-1, 1):
    for y0, y1 in ((0.30, 1.18), (1.26, 2.00)):
        box(bm, sx * 0.482, (y0 + y1) / 2, 0.0, 0.016, y1 - y0, 0.60)
uv_box(bm, 2.0)
finish("SidePanels", bm, M_CASE)

# back board with the depth scale (visible through the glass)
bm = bmesh.new()
c = [bm.verts.new(p) for p in ((-0.36, 0.20, -0.396), (0.36, 0.20, -0.396), (0.36, 2.04, -0.396), (-0.36, 2.04, -0.396))]
f = bm.faces.new(c)
uv = bm.loops.layers.uv.verify()
for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l[uv].uv = (u, v)
finish("BackBoard", bm, M_SCALE)

# ------------------------------------------------------------ door: frame, glass, mullion, hinges, handle, nameplate
bm = bmesh.new()
for sx in (-1, 1):
    box(bm, sx * 0.40, 1.07, 0.470, 0.065, 1.88, 0.05)      # stiles
box(bm, 0, 0.17, 0.470, 0.80, 0.07, 0.05)                  # rails
box(bm, 0, 1.99, 0.470, 0.80, 0.07, 0.05)
box(bm, 0, 1.07, 0.472, 0.04, 1.82, 0.04)                  # centre muntin
box(bm, 0, 1.35, 0.470, 0.80, 0.05, 0.04)                  # meeting rail across the weights
uv_box(bm, 2.0)
finish("DoorFrame", bm, M_CASE, bevel=0.004)
bm = bmesh.new()
box(bm, 0, 1.07, 0.462, 0.76, 1.80, 0.008)
finish("Glass", bm, M_GLASS)
bm = bmesh.new()
for y in (0.55, 1.65):
    box(bm, -0.40, y, 0.498, 0.05, 0.03, 0.012)             # hinge straps
    box(bm, -0.455, y, 0.485, 0.012, 0.03, 0.040)
cyl(bm, 0.37, 1.07, 0.495, 0.515, 0.018, 12)                # escutcheon
box(bm, 0.37, 1.045, 0.512, 0.008, 0.028, 0.006)            # keyhole
uv_box(bm, 3.0)
finish("DoorBrass", bm, M_BRASS)
bm = bmesh.new()
box(bm, 0, 1.82, 0.502, 0.22, 0.08, 0.008)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (0.5 + l.vert.co.x / 0.22 * (1 if f.normal.z > 0 else 1), 0.5 + (l.vert.co.y - 1.82) / 0.08)
finish("Nameplate", bm, M_PLATE)

# ------------------------------------------------------------ top works: sheaves, bracket, bed plate, pillars, shaft boss
def merge(dst, src, fn=None):
    m = {}
    for v in src.verts:
        m[v] = dst.verts.new(fn(v.co) if fn else v.co)
    for f in src.faces:
        dst.faces.new([m[v] for v in f.verts])
    src.free()

bm = bmesh.new()
for wx in (-0.18, 0.18):                                    # grooved sheave wheels, axle along z
    sh = bmesh.new()
    lathe(sh, [(0.0, -0.012), (0.045, -0.012), (0.045, -0.006), (0.032, 0.0), (0.045, 0.006), (0.045, 0.012), (0.0, 0.012)], 16)
    merge(bm, sh, lambda c, wx=wx: (c.x + wx, c.y + 2.00, c.z))
    box(bm, wx, 2.026, 0, 0.014, 0.075, 0.07)                # hanger
box(bm, 0, 2.060, 0, 0.5, 0.012, 0.08)                       # bracket bar under the top
box(bm, 0, 2.2475, 0, 0.50, 0.025, 0.50)                     # bed plate
for sx in (-1, 1):
    for sz in (-1, 1):
        pl = bmesh.new()
        cyl(pl, 0, 0, 0, 0.09, 0.018, 8)                     # built along z, stood up below
        merge(bm, pl, lambda c, sx=sx, sz=sz: (sx * 0.21 + c.x, 2.26 + c.z, sz * 0.21 + c.y))
bs = bmesh.new()                                             # winding-shaft boss on the right side, axis along x
lathe(bs, [(0, 0.0), (0.05, 0.0), (0.05, 0.010), (0.028, 0.016), (0, 0.016)], 16)
merge(bm, bs, lambda c: (0.482 + c.z, 1.3 + c.x, 0.2 + c.y))
uv_box(bm, 3.0)
finish("Brasswork", bm, M_BRASS)

# Great wheel: toothed rim, six spokes, hub. Pivot on its arbor so the game can spin it.
WY = 2.32
bm = bmesh.new()
teeth, outer, inner, hole, t = 24, 0.30, 0.27, 0.22, 0.02
pts = [((outer if i % 2 == 0 else inner) * math.cos(math.pi * i / teeth), (outer if i % 2 == 0 else inner) * math.sin(math.pi * i / teeth)) for i in range(teeth * 2)]
ins = [(hole * math.cos(math.pi * i / teeth), hole * math.sin(math.pi * i / teeth)) for i in range(teeth * 2)]
to = [bm.verts.new((x, WY, z)) for x, z in pts]; bo = [bm.verts.new((x, WY - 2 * t, z)) for x, z in pts]
ti = [bm.verts.new((x, WY, z)) for x, z in ins]; bi = [bm.verts.new((x, WY - 2 * t, z)) for x, z in ins]
n = len(pts)
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((to[i], to[j], ti[j], ti[i])); bm.faces.new((bo[j], bo[i], bi[i], bi[j]))
    bm.faces.new((to[j], to[i], bo[i], bo[j])); bm.faces.new((ti[i], ti[j], bi[j], bi[i]))
for i in range(6):                                           # spokes, each a flat bar from the hub to the rim
    a = math.pi * 2 * i / 6
    sp = bmesh.new()
    box(sp, 0, 0, 0, 0.23, 0.028, 0.026)
    ca, sa = math.cos(a), math.sin(a)
    merge(bm, sp, lambda c, ca=ca, sa=sa: ((0.125 + c.x) * ca - c.z * sa, WY - t + c.y, (0.125 + c.x) * sa + c.z * ca))
hub = bmesh.new()
lathe(hub, [(0, -0.06), (0.05, -0.06), (0.05, 0.02), (0, 0.02)], 16)
merge(bm, hub, lambda c: (c.x, WY - t + c.z, c.y))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
uv_box(bm, 2.0)
finish("Wheel", bm, M_BRASS, pivot=(0, WY - t, 0))

bm = bmesh.new()                                             # arbor and stud under the wheel
for x, z in ((0, 0),):
    ar = bmesh.new(); lathe(ar, [(0, 0.0), (0.016, 0.0), (0.016, 0.19), (0.010, 0.20), (0, 0.20)], 10)
    merge(bm, ar, lambda c: (c.x, 2.26 + c.z, c.y))
uv_box(bm, 3.0)
finish("Arbor", bm, M_IRON, smooth=True)

# ------------------------------------------------------------ weights, cables, crank
def weight(name, wx, y0):
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.085, 0.0), (0.098, 0.025), (0.100, 0.05), (0.092, 0.07), (0.100, 0.10), (0.100, 0.30),
            (0.092, 0.33), (0.098, 0.35), (0.085, 0.375), (0.04, 0.39), (0.0, 0.39)]
    prof = [(r * 1.35, z) for r, z in prof]                 # drums drawn fat: the case is slimmed 35% below
    w = bmesh.new(); lathe(w, prof, 16)
    merge(bm, w, lambda c: (c.x + wx, y0 + c.z, c.y))
    e = bmesh.new()
    from prop_kit import torus
    torus(e, 0.022, 0.006, 0.0, 14, 5)                       # hanging eye (torus in the xy plane at z = 0)
    merge(bm, e, lambda c: (c.x + wx, y0 + 0.415 + c.y, c.z))
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (math.atan2(l.vert.co.z, l.vert.co.x - wx) / (2 * math.pi) * 2.0, l.vert.co.y * 1.5)
    finish(name, bm, M_IRON, smooth=True, pivot=(wx, y0 + 0.43, 0))
weight("WeightA", -0.18, 0.62)
weight("WeightB", 0.18, 1.02)

bm = bmesh.new()
tube(bm, [(-0.18, 2.0, 0.0), (-0.18, 1.04, 0.0)], 0.0055, 4)
tube(bm, [(0.18, 2.0, 0.0), (0.18, 1.44, 0.0)], 0.0055, 4)
uv_box(bm, 3.0)
finish("Cables", bm, M_IRON)

bm = bmesh.new()
tube(bm, [(0.47, 1.3, 0.2), (0.60, 1.3, 0.2), (0.60, 1.1, 0.2), (0.70, 1.1, 0.2)], 0.015, 6)
uv_box(bm, 3.0)
finish("Crank", bm, M_IRON, smooth=True, pivot=(0.5, 1.3, 0.2))
bm = bmesh.new()
hd = bmesh.new()
lathe(hd, [(0, -0.07), (0.020, -0.07), (0.030, -0.03), (0.030, 0.04), (0.020, 0.07), (0, 0.07)], 12)
merge(bm, hd, lambda c: (0.76 + c.z, 1.1 + c.x, 0.2 + c.y))
uv_box(bm, 2.0)
finish("CrankHandle", bm, M_KNOB, smooth=True, pivot=(0.5, 1.3, 0.2))

# A real weight cabinet is slim: narrow the whole thing to 65% across (x and z), keep the height.
SLIM = 0.65
for o in bpy.data.objects:
    if o.type == "MESH":
        o.location.x *= SLIM; o.location.y *= SLIM        # Blender x/y are glTF x/z
        for v in o.data.vertices:
            v.co.x *= SLIM; v.co.y *= SLIM

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("clock_weights")
