"""Lamp-oil can (replaces the factory 'oil_can'): a square tin with a sloped shoulder, long spout with a cap, a bail
handle, red paint worn to bare tin at the corners, and a paper label.

    python tools/blender/props/oil_can.py -- <outdir> [font.ttf]

Origin: centre of the base on the floor, about 0.28 m tall (spout on +X side), like the factory can.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, np, fbm, Image, ImageDraw, ImageFont, box, cyl, tube, uv_box, finish, mat_image, mat_plain

OUT, FONT = K.args()
if FONT is None:
    FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts", "WorkSans.ttf")
K.begin(OUT, FONT)
rng = K.rng

def save_red(path, size=512):
    n = fbm(size, (3, 6, 12, 24, 64), [1, .7, .5, .3, .2])
    col = np.array([0.50, 0.13, 0.11])[None, None] * (0.85 + 0.25 * n)[..., None]
    scuff = (fbm(size, (8, 16, 40), [1, .7, .5]) > 0.82) & (rng.random((size, size)) > 0.3)
    col[scuff] = np.array([0.55, 0.55, 0.52]) * (0.8 + 0.3 * n[scuff])[..., None]        # tin showing through
    drip = fbm(size, (2, 24), [1, .3]) > 0.7
    col[drip] *= 0.8
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_label(path, w=256, h=192):
    img = Image.new("RGB", (w, h), (214, 200, 160))
    d = ImageDraw.Draw(img)
    ink = (40, 30, 24)
    d.rectangle([6, 6, w - 7, h - 7], outline=ink, width=3)
    d.text((w // 2, 52), "LAMP OIL", font=ImageFont.truetype(FONT, 34), fill=(120, 30, 24), anchor="mm")
    d.text((w // 2, 100), "KEROSENE", font=ImageFont.truetype(FONT, 22), fill=ink, anchor="mm")
    d.text((w // 2, 150), "1 GALLON  -  NO SMOKING", font=ImageFont.truetype(FONT, 16), fill=ink, anchor="mm")
    img.save(path)

TR, TL = os.path.join(OUT, "tex_red.png"), os.path.join(OUT, "tex_label.png")
save_red(TR); save_label(TL)
M_RED = mat_image("WornRedPaint", TR, 0.55, 0.15)
M_LABEL = mat_image("Label", TL, 0.8)
M_TIN = mat_plain("Tin", (0.50, 0.50, 0.48), 0.4, 0.55)

# body: 0.19 x 0.21 x 0.12 tin with a sloped shoulder
bm = bmesh.new()
box(bm, 0, 0.105, 0, 0.19, 0.21, 0.12)
shoulder = bmesh.new()
for sx in (-1, 1):
    pass
# slope: a wedge from the body top up to the neck plate
top = [(-0.095, 0.21, -0.06), (0.095, 0.21, -0.06), (0.095, 0.21, 0.06), (-0.095, 0.21, 0.06)]
nk = [(-0.06, 0.25, -0.04), (0.06, 0.25, -0.04), (0.06, 0.25, 0.04), (-0.06, 0.25, 0.04)]
vt = [bm.verts.new(p) for p in top]; vn = [bm.verts.new(p) for p in nk]
for i in range(4):
    bm.faces.new((vt[i], vt[(i + 1) % 4], vn[(i + 1) % 4], vn[i]))
bm.faces.new(vn[::-1])
shoulder.free()
uv_box(bm, 3.0)
finish("Body", bm, M_RED, bevel=0.005)

# spout: angled tube from the shoulder, with a collar and a cap
bm = bmesh.new()
tube(bm, [(0.05, 0.245, 0.0), (0.095, 0.30, 0.0), (0.135, 0.355, 0.0)], 0.011, 6)
cap = bmesh.new(); cyl(cap, 0, 0, 0, 0.03, 0.017, 8)
m = {v: bm.verts.new((0.135 + v.co.x, 0.355 + v.co.z, v.co.y)) for v in cap.verts}
for f in cap.faces:
    bm.faces.new([m[v] for v in f.verts])
cap.free()
uv_box(bm, 3.0)
finish("Spout", bm, M_TIN, smooth=True)

# bail handle over the top
bm = bmesh.new()
arc = []
for i in range(13):
    t = math.pi * i / 12.0
    arc.append((-0.03 - math.cos(t) * 0.075, 0.25 + math.sin(t) * 0.075, 0.0))
tube(bm, arc, 0.007, 5)
uv_box(bm, 3.0)
finish("Handle", bm, M_TIN, smooth=True)

# label on the +Z face
bm = bmesh.new()
vs = [bm.verts.new(p) for p in ((-0.07, 0.05, 0.0605), (0.07, 0.05, 0.0605), (0.07, 0.17, 0.0605), (-0.07, 0.17, 0.0605))]
f = bm.faces.new(vs)
uv = bm.loops.layers.uv.verify()
for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l[uv].uv = (u, v)
finish("Label", bm, M_LABEL)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("oil_can")
