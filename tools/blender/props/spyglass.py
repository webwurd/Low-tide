"""Brass spyglass on a wooden tripod, the keeper's lookout glass: a leather-wrapped main tube, two brass draw tubes,
an objective bell with a lens cap, an eyepiece, a brass cradle head and three splayed turned legs.

    python tools/blender/props/spyglass.py -- <outdir> [font.ttf]

Origin: floor under the tripod head. The glass points along +Z (tilted up about 7 degrees) from a head at y = 1.2 m;
the tripod stands about 0.9 m across. Separate nodes: Tripod, Glass (pivot at the head), Brass.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, np, fbm, Image, lathe, tube, box, finish, mat_image, mat_plain, mat_glass
OUT, FONT = K.args(); K.begin(OUT, FONT)
rng = K.rng
TW, TB, TL = (os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "brass", "leather"))
K.tex_wood(TW, (0.26, 0.18, 0.12), (0.42, 0.31, 0.21), 8, scuff=0.15, worn=(0.55, 0.45, 0.33))
n = fbm(256, (3, 6, 12, 24), [1, .7, .5, .3])
c = np.array([0.46, 0.34, 0.15]) + np.array([0.30, 0.24, 0.12]) * n[..., None]
c[fbm(256, (2, 5), [1, .5]) > 0.65] *= np.array([0.7, 0.8, 0.62])
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TB)
n = fbm(256, (4, 8, 16, 48), [1, .6, .4, .3])
c = np.array([0.16, 0.10, 0.07]) * (0.7 + 0.7 * n[..., None]); c[rng.random((256, 256)) > 0.996] = np.array([0.4, 0.3, 0.22])
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(TL)
M_W = mat_image("TripodWood", TW, 0.7); M_B = mat_image("Brass", TB, 0.35, 0.55); M_L = mat_image("Leather", TL, 0.8)
M_G = mat_glass("ObjectiveGlass", (0.6, 0.75, 0.8), 0.35, 0.02)
HY = 1.2
TILT = math.radians(7)

def axial(bm, prof, z0):
    """Revolve a profile about the z axis (the glass's axis), starting at z0, around the head height."""
    n0 = len(bm.verts)
    lathe(bm, prof, 16)
    for v in list(bm.verts)[n0:]:
        v.co = (v.co.x, v.co.y + HY, v.co.z + z0)

def tilt(bm):
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, HY, 0), matrix=Matrix.Rotation(-TILT, 3, "X"))

bm = bmesh.new()
axial(bm, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.30), (0.0, 0.30)], -0.18)              # main tube (leather)
axial(bm, [(0.0, 0.0), (0.0305, 0.0), (0.0305, 0.012), (0.0, 0.012)], -0.18)
tilt(bm); finish("MainTube", bm, M_L, smooth=True)
bm = bmesh.new()
axial(bm, [(0.027, 0.0), (0.027, 0.26), (0.0, 0.26)][::1], 0.12)                         # second tube (brass)
axial(bm, [(0.022, 0.0), (0.022, 0.26), (0.0, 0.26)], 0.36)                              # third tube
axial(bm, [(0.034, 0.0), (0.030, 0.012), (0.022, 0.022), (0.022, 0.0)], 0.60)           # objective bell lip
axial(bm, [(0.019, 0.0), (0.019, 0.07), (0.013, 0.085), (0.0, 0.085)], -0.265)          # eyepiece
axial(bm, [(0.031, 0.0), (0.033, 0.004), (0.033, 0.010), (0.031, 0.014)], 0.10)         # collars at the joints
axial(bm, [(0.025, 0.0), (0.027, 0.004), (0.027, 0.010), (0.025, 0.014)], 0.34)
tilt(bm); finish("DrawTubes", bm, M_B, smooth=True)
bm = bmesh.new()
axial(bm, [(0.0, 0.0), (0.020, 0.0), (0.020, 0.004), (0.0, 0.004)], 0.603)
tilt(bm); finish("ObjectiveLens", bm, M_G)

# tripod head (cradle) and legs
bm = bmesh.new()
n0 = len(bm.verts)
lathe(bm, [(0, -0.05), (0.04, -0.05), (0.05, -0.02), (0.045, 0.02), (0.03, 0.04), (0, 0.04)], 14)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c + HY - 0.045, b)
box(bm, 0, HY - 0.0, 0.0, 0.14, 0.012, 0.04)                                              # yoke bar
for sx in (-1, 1):
    box(bm, sx * 0.07, HY + 0.012, 0.0, 0.012, 0.05, 0.03)
finish("Head", bm, M_B, smooth=True)
bm = bmesh.new()
for i in range(3):
    a = 2 * math.pi * i / 3 + 0.5
    tube(bm, [(0.45 * math.cos(a), 0.0, 0.45 * math.sin(a)), (0.25 * math.cos(a), 0.62, 0.25 * math.sin(a)), (0.05 * math.cos(a), HY - 0.06, 0.05 * math.sin(a))], 0.017, 7)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * 3, l.vert.co.y * 3)
finish("Legs", bm, M_W, smooth=True)
for o in bpy.data.objects: print("TRIS", o.name, len(o.data.polygons))
K.export_glb("spyglass")
