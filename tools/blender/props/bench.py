"""Lantern-room watch bench (replaces the factory 'bench'): a plank seat on trestle ends with a stretcher, a worn
dished seat, and a folded red wool blanket.

    python tools/blender/props/bench.py -- <outdir> [font.ttf]

Origin: centre of the floor under the seat. 0.42 m wide (x) x 1.3 m long (z), seat top 0.49 m, like the factory bench.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, Matrix, bpy, np, fbm, Image, box, uv_box, soft_box, finish, mat_image, mat_plain

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TW, TB = os.path.join(OUT, "tex_wood.png"), os.path.join(OUT, "tex_wool.png")
K.tex_wood(TW, (0.30, 0.22, 0.15), (0.46, 0.35, 0.25), 8, scuff=0.20, worn=(0.60, 0.50, 0.38))
K.tex_fabric(TB, (0.46, 0.14, 0.11), 80, 0.16, stripe=((0.16, 0.13, 0.10), 96, 10))
M_WOOD = mat_image("WornPine", TW, 0.75)
M_WOOL = mat_image("RedWool", TB, 0.95)
M_IRON = mat_plain("Bolts", (0.06, 0.06, 0.06), 0.55, 0.4)

def slanted(bm, x0, y0, x1, y1, z, t=0.05, d=0.05):
    """A square leg from (x0, y0) to (x1, y1) in the xy plane at depth z."""
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.atan2(x1 - x0, y1 - y0)
    n0 = len(bm.verts)
    box(bm, 0, 0, 0, t, L, d)
    new = list(bm.verts)[n0:]
    bmesh.ops.rotate(bm, verts=new, cent=(0, 0, 0), matrix=Matrix.Rotation(-ang, 3, "Z"))
    bmesh.ops.translate(bm, verts=new, vec=((x0 + x1) / 2, (y0 + y1) / 2, z))

# seat: two planks with a gap, slightly dished by lowering the middle ring of verts
bm = bmesh.new()
for sx in (-0.105, 0.105):
    box(bm, sx, 0.4675, 0, 0.205, 0.045, 1.3)
for v in bm.verts:
    if v.co.y > 0.47:
        v.co.y -= 0.006 * (1 - (v.co.z / 0.65) ** 2) * (1 - abs(abs(v.co.x) - 0.105) / 0.105 * 0.6)
uv_box(bm, 1.5)
finish("Seat", bm, M_WOOD, bevel=0.007)

# trestle ends: splayed legs + a foot batten each, long stretcher between
bm = bmesh.new()
for z in (-0.55, 0.55):
    for sx in (-1, 1):
        slanted(bm, sx * 0.20, 0.0, sx * 0.13, 0.445, z, 0.055, 0.055)
    box(bm, 0, 0.03, z, 0.46, 0.05, 0.08)                      # foot batten across the end
    box(bm, 0, 0.40, z, 0.30, 0.05, 0.07)                      # cleat under the seat
box(bm, 0, 0.17, 0, 0.05, 0.06, 1.1)                          # stretcher
uv_box(bm, 1.5)
finish("Trestles", bm, M_WOOD, bevel=0.005)

bm = bmesh.new()                                              # bolt heads where the stretcher meets the cleats
for z in (-0.55, 0.55):
    box(bm, 0.0, 0.17, z + (-0.028 if z < 0 else 0.028), 0.018, 0.018, 0.012)
finish("Bolts", bm, M_IRON)

# folded blanket: thick wool bundle with soft lumps, laid at a slight angle on the seat
bm = bmesh.new()
soft_box(bm, 0, 0, 0, 0.34, 0.06, 0.30, 4, 0.025, 0.010, 5)
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(0.3, 3, "Y"))
bmesh.ops.translate(bm, verts=bm.verts, vec=(0.02, 0.49 + 0.03, 0.25))
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * 2.2, l.vert.co.z * 2.2)
finish("Blanket", bm, M_WOOL, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("bench")
