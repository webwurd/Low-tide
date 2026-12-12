"""Side table that holds the cassette player (replaces the factory 'side_table').

    python tools/blender/props/side_table.py -- <outdir> [font.ttf]

Origin: floor, centre of the 0.78 x 0.56 m footprint, top at y 0.80 (the player stands on it), a lower
shelf at y 0.22, like the factory table.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, lathe, box, uv_box, finish, mat_image, mat_plain

OUT, FONT = K.args()
K.begin(OUT, FONT)
TEX = os.path.join(OUT, "tex_wood.png")
K.tex_wood(TEX, (0.26, 0.21, 0.16), (0.38, 0.31, 0.24), 12, scuff=0.12, worn=(0.54, 0.45, 0.35))
M_WOOD = mat_image("SideTableWood", TEX, 0.65)
bm = bmesh.new(); box(bm, 0, 0.78, 0, 0.78, 0.04, 0.56); uv_box(bm, 1.4); finish("Top", bm, M_WOOD, bevel=0.006)
bm = bmesh.new()
for lx in (-0.34, 0.34):
    for lz in (-0.23, 0.23):
        s = len(bm.verts)
        lathe(bm, [(0, 0), (0.017, 0), (0.021, 0.03), (0.02, 0.4), (0.026, 0.5), (0.026, 0.58), (0.022, 0.74), (0, 0.76)], 8)
        for v in list(bm.verts)[s:]:
            a, b, c = v.co; v.co = (a + lx, c, b + lz)
uv_box(bm, 1.4); finish("Legs", bm, M_WOOD, smooth=True)
bm = bmesh.new()
box(bm, 0, 0.22, 0, 0.7, 0.025, 0.48)
box(bm, 0, 0.73, 0.255, 0.66, 0.05, 0.02); box(bm, 0, 0.73, -0.255, 0.66, 0.05, 0.02)
box(bm, -0.355, 0.73, 0, 0.02, 0.05, 0.46); box(bm, 0.355, 0.73, 0, 0.02, 0.05, 0.46)
uv_box(bm, 1.4); finish("Frame", bm, M_WOOD)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("side_table")
