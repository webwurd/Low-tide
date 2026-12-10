"""Curtain panel (replaces the factory 'curtain'): pleated linen hanging from a rod, used twice at the front window.

    python tools/blender/props/curtain.py -- <outdir> [font.ttf]

Origin: top centre of the panel, hangs 1.2 m down (to y -1.2), 0.6 m wide, front faces +Z, like the factory
curtain. A short brass rod segment with rings at the top; the room's own rod is part of the shell.
Sun-faded at the top, stained at the hem, with a stripe woven in.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, np, fbm, torus, tube, box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
TEX = os.path.join(OUT, "tex_linen.png")
size = 512
n = fbm(size, (3, 6, 12, 24, 64), [1, .6, .4, .3, .2])
yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
weave = (np.sin(xx * 1.6) * np.sin(yy * 1.6)) * 0.5 + 0.5
col = np.array([0.78, 0.74, 0.62])[None, None] * (0.88 + 0.1 * n + 0.04 * weave)[..., None]
col[((xx % 128) < 5)] *= np.array([0.78, 0.82, 0.9])                     # a pale blue pinstripe
v = yy / size                                                               # v = 0 at the top
col *= (1.0 + 0.10 * np.clip(1 - v * 3, 0, 1))[..., None]                   # sun-bleached at the head
col *= (1.0 - 0.18 * np.clip((v - 0.8) * 5, 0, 1) * (0.5 + n))[..., None]  # grubby hem
col[(v > 0.955) & (v < 0.962)] *= 0.8                                      # hem stitch line
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(TEX)
M_LINEN = mat_image("Linen", TEX, 0.97)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)

W, Hh = 0.6, 1.2
NX, NY = 24, 10
def surface(thickness):
    bm = bmesh.new()
    rows = []
    for j in range(NY + 1):
        t = j / NY
        row = []
        for i in range(NX + 1):
            u = i / NX
            x = (u - 0.5) * W * (1.0 - 0.06 * t)                             # a touch narrower at the hem where it hangs
            pleat = 0.026 * (1 - 0.55 * t) * math.sin(u * 2 * math.pi * 4.5 + 0.5)
            wave = 0.004 * math.sin(t * 9 + u * 6)
            z = pleat + wave + thickness
            row.append(bm.verts.new((x, -t * Hh, z)))
        rows.append(row)
    for j in range(NY):
        for i in range(NX):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    return bm, rows
bm, rows = surface(0.0)
# Back layer so the cloth has body, joined at the edges.
back = []
for r in rows:
    back.append([bm.verts.new((v.co.x, v.co.y, v.co.z - 0.004)) for v in r])
for j in range(NY):
    for i in range(NX):
        bm.faces.new((back[j][i + 1], back[j][i], back[j + 1][i], back[j + 1][i + 1]))
for j in range(NY):
    bm.faces.new((rows[j][0], rows[j + 1][0], back[j + 1][0], back[j][0]))
    bm.faces.new((rows[j + 1][NX], rows[j][NX], back[j][NX], back[j + 1][NX]))
for i in range(NX):
    bm.faces.new((rows[0][i + 1], rows[0][i], back[0][i], back[0][i + 1]))
    bm.faces.new((rows[NY][i], rows[NY][i + 1], back[NY][i + 1], back[NY][i]))
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co; l[uv].uv = (p.x / W + 0.5, -p.y / Hh)
finish("Cloth", bm, M_LINEN, smooth=True)
bm = bmesh.new()
tube(bm, [(-0.33, 0.045, -0.01), (0.33, 0.045, -0.01)], 0.009, 8)
finish("Rod", bm, M_BRASS, smooth=True)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("curtain")
