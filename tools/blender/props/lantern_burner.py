"""Lamp burner for the lens (replaces the factory 'lantern_burner'): an iron stem up from the pedestal, a brass oil
reservoir, a vaporiser pipe and coil, a burner head with a gallery, and the incandescent mantle that glows.

    python tools/blender/props/lantern_burner.py -- <outdir> [font.ttf]

Origin: same as the lens (centre of the pedestal on the floor): the mantle sits at about y = 1.2 m, the centre of the lens
bullseye. The glowing part uses the material named "project_lamp_off": PropLoader maps that name to the game's own
res://assets/materials/lamp_off.tres, and Interiors.set_lamp swaps that surface to lamp_lit.tres when the lamp is lit,
exactly as it used to swap the whole factory Burner mesh. Everything else is plain painterly-skinned brass and iron.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, lathe, tube, torus, finish, mat_image, mat_plain
OUT, FONT = K.args(); K.begin(OUT, FONT)
TB, TI = os.path.join(OUT, "tex_brass.png"), os.path.join(OUT, "tex_iron.png")
n = fbm(256, (3, 6, 12, 24), [1, .7, .5, .3])
c = np.array([0.46, 0.34, 0.15]) + np.array([0.30, 0.24, 0.12]) * n[..., None]
c[fbm(256, (2, 5), [1, .5]) > 0.64] *= np.array([0.7, 0.8, 0.62])
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TB)
n = fbm(256, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
c = np.array([0.06, 0.065, 0.07]) * (0.8 + 0.6 * n[..., None])
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TI)
M_BRASS = mat_image("Brass", TB, 0.4, 0.6); M_IRON = mat_image("Iron", TI, 0.6, 0.3)
M_MANTLE = mat_plain("project_lamp_off", (0.5, 0.45, 0.35), 0.8, 0.0)       # replaced by the game's lamp material at load
def up(bm):
    for v in bm.verts:
        a, b, c = v.co; v.co = (a, c, b)
bm = bmesh.new()                                                              # iron stem from the pedestal to the reservoir
lathe(bm, [(0, 0.58), (0.06, 0.58), (0.045, 0.64), (0.04, 0.80), (0.07, 0.86), (0, 0.86)], 14); up(bm)
finish("Stem", bm, M_IRON, smooth=True)
bm = bmesh.new()                                                              # oil reservoir: a squat brass drum with a filler cap
lathe(bm, [(0, 0.85), (0.10, 0.85), (0.15, 0.87), (0.16, 0.90), (0.15, 0.94), (0.09, 0.97), (0.035, 0.98), (0.035, 1.00), (0.0, 1.00)], 18); up(bm)
finish("Reservoir", bm, M_BRASS, smooth=True)
bm = bmesh.new()                                                              # vaporiser pipe and a coil of tube round it
lathe(bm, [(0.0, 0.97), (0.018, 0.97), (0.018, 1.13), (0.0, 1.13)], 8); up(bm)
pts = [(0.045 * math.cos(a), 1.00 + 0.11 * a / (4 * math.pi), 0.045 * math.sin(a)) for a in [i * 0.4 for i in range(32)]]
tube(bm, pts, 0.006, 4)
finish("Vaporiser", bm, M_BRASS, smooth=True)
bm = bmesh.new()                                                              # burner head and gallery ring
lathe(bm, [(0.018, 1.12), (0.055, 1.12), (0.06, 1.135), (0.055, 1.15), (0.03, 1.16), (0.03, 1.17), (0.0, 1.17)], 14); up(bm)
torus(bm, 0.075, 0.007, 1.15, 18, 4)
for v in list(bm.verts)[-18 * 4:]:
    a, b, c = v.co; v.co = (a, c, b)
finish("BurnerHead", bm, M_BRASS, smooth=True)
bm = bmesh.new()                                                              # the mantle: a tall egg-shaped hood
lathe(bm, [(0.0, 1.17), (0.045, 1.17), (0.07, 1.20), (0.078, 1.26), (0.065, 1.33), (0.04, 1.38), (0.0, 1.40)], 14); up(bm)
finish("Mantle", bm, M_MANTLE, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("lantern_burner")
