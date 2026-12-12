"""Three-legged keeper's stool: a worn round seat with a dished top, splayed turned legs and a ring stretcher.

    python tools/blender/props/stool.py -- <outdir> [font.ttf]

Origin: centre of the floor under the seat; 0.45 m high, 0.36 m across the seat.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, lathe, tube, torus, finish, mat_image
OUT, FONT = K.args(); K.begin(OUT, FONT)
TW = os.path.join(OUT, "tex_wood.png")
K.tex_wood(TW, (0.28, 0.20, 0.14), (0.45, 0.34, 0.24), 8, scuff=0.22, worn=(0.60, 0.50, 0.38))
M = mat_image("WornPine", TW, 0.75)
def up(bm):
    for v in bm.verts:
        a, b, c = v.co; v.co = (a, c, b)
bm = bmesh.new()
lathe(bm, [(0, 0.40), (0.17, 0.40), (0.18, 0.415), (0.18, 0.445), (0.165, 0.452), (0.10, 0.447), (0, 0.443)], 20)
up(bm)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * 2 + 0.5, l.vert.co.z * 2 + 0.5)
finish("Seat", bm, M, smooth=True)
bm = bmesh.new()
for i in range(3):
    a = 2 * math.pi * i / 3 + 0.4
    top = (0.12 * math.cos(a), 0.41, 0.12 * math.sin(a)); bot = (0.20 * math.cos(a), 0.0, 0.20 * math.sin(a))
    tube(bm, [bot, (0.164 * math.cos(a), 0.2, 0.164 * math.sin(a)), top], 0.021, 7)
ring = [(0.178 * math.cos(2 * math.pi * k / 18), 0.17, 0.178 * math.sin(2 * math.pi * k / 18)) for k in range(19)]
tube(bm, ring, 0.012, 5)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * 3, l.vert.co.y * 3)
finish("Legs", bm, M, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("stool")
