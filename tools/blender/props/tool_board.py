"""Keeper's tool board: a painted plank board on the wall with a hammer, adjustable wrench, hand saw, pliers and the
lamp-trimming scissors hung on pegs.

    python tools/blender/props/tool_board.py -- <outdir> [font.ttf]

Origin: centre of the board on the wall plane (z = 0), +Z into the room; 0.7 m wide, 0.5 m tall.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, np, fbm, Image, box, cyl, tube, uv_box, finish, mat_image, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT)
TW, TH = os.path.join(OUT, "tex_board.png"), os.path.join(OUT, "tex_handle.png")
K.tex_wood(TW, (0.27, 0.33, 0.28), (0.38, 0.44, 0.37), 10, scuff=0.12, worn=(0.55, 0.50, 0.38))   # sage-painted boards
K.tex_wood(TH, (0.30, 0.20, 0.13), (0.46, 0.33, 0.22), 14, scuff=0.1, worn=(0.55, 0.45, 0.32))
M_B = mat_image("BoardPaint", TW, 0.75); M_H = mat_image("ToolWood", TH, 0.7)
M_S = mat_plain("ToolSteel", (0.42, 0.42, 0.42), 0.4, 0.8)
M_D = mat_plain("Pegs", (0.08, 0.08, 0.08), 0.6, 0.4)
bm = bmesh.new()
for i in range(4):
    box(bm, -0.2625 + i * 0.175, 0.0, 0.012, 0.172, 0.50, 0.024)       # four boards
box(bm, 0, 0.215, 0.028, 0.70, 0.04, 0.016); box(bm, 0, -0.215, 0.028, 0.70, 0.04, 0.016)   # top and bottom battens
uv_box(bm, 2.0); finish("Board", bm, M_B, bevel=0.003)
def rot(bm, n0, ang, cx, cy):
    new = list(bm.verts)[n0:]
    bmesh.ops.rotate(bm, verts=new, cent=(cx, cy, 0.05), matrix=Matrix.Rotation(ang, 3, "Z"))
# hammer: wood haft + steel head
bm = bmesh.new(); n0 = len(bm.verts)
box(bm, -0.22, 0.02, 0.05, 0.025, 0.26, 0.022)
finish("HammerHaft", bm, M_H, bevel=0.003)
bm = bmesh.new(); box(bm, -0.22, 0.17, 0.05, 0.09, 0.04, 0.03); box(bm, -0.17, 0.17, 0.05, 0.02, 0.03, 0.025); finish("HammerHead", bm, M_S, bevel=0.002)
# adjustable wrench
bm = bmesh.new(); box(bm, -0.06, 0.02, 0.05, 0.03, 0.30, 0.012); box(bm, -0.06, 0.17, 0.05, 0.06, 0.05, 0.014); box(bm, -0.035, 0.18, 0.05, 0.02, 0.03, 0.014)
finish("Wrench", bm, M_S, bevel=0.002)
# saw: tapering steel blade + wood handle
bm = bmesh.new()
pts = [(0.10, -0.20, 0.05), (0.26, -0.20, 0.05), (0.26, -0.17, 0.05), (0.10, -0.12, 0.05)]
vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
vs2 = [bm.verts.new((p[0], p[1], 0.056)) for p in pts]; bm.faces.new(vs2[::-1])
for i in range(4):
    bm.faces.new((vs[i], vs[(i + 1) % 4], vs2[(i + 1) % 4], vs2[i]))
finish("SawBlade", bm, M_S)
bm = bmesh.new(); box(bm, 0.06, -0.165, 0.054, 0.09, 0.07, 0.016); finish("SawHandle", bm, M_H, bevel=0.003)
# pliers and scissors: simple crossed steel pairs
bm = bmesh.new()
for sgn in (-1, 1):
    n0 = len(bm.verts)
    box(bm, 0.19, 0.08, 0.05, 0.016, 0.20, 0.010)
    rot(bm, n0, sgn * 0.12, 0.19, 0.08)
finish("Pliers", bm, M_S, bevel=0.0015)
bm = bmesh.new()
for sgn in (-1, 1):
    n0 = len(bm.verts)
    box(bm, 0.19, -0.10, 0.05, 0.014, 0.16, 0.008)
    rot(bm, n0, sgn * 0.09, 0.19, -0.10)
finish("Scissors", bm, M_S, bevel=0.0015)
# pegs
bm = bmesh.new()
for x, y in ((-0.22, 0.19), (-0.06, 0.19), (0.07, -0.12), (0.19, 0.18), (0.19, -0.01)):
    n0 = len(bm.verts)
    cyl(bm, x, y, 0.03, 0.075, 0.007, 8)
finish("Pegs", bm, M_D)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("tool_board")
