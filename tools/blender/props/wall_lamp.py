"""Wall-mounted oil lamp for the watch room (the factory scene had a light with no fixture): a cast-iron back plate, a
bracket arm, a brass font and burner under a glass chimney, a tin reflector, and a small emissive flame.

    python tools/blender/props/wall_lamp.py -- <outdir> [font.ttf]

Origin: the mounting point on the wall plane (z = 0), +Z into the room, about 0.4 m tall (centre of the font at y = 0).
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, np, fbm, Image, lathe, tube, box, cyl, torus, finish, mat_image, mat_plain, mat_glass, mat_glow

OUT, FONT = K.args()
K.begin(OUT, FONT)
TB, TI = os.path.join(OUT, "tex_brass.png"), os.path.join(OUT, "tex_iron.png")
def img(path, base, var, size=256, tarnish=False):
    n = fbm(size, (3, 6, 12, 24), [1, .7, .5, .3])
    col = np.array(base) + np.array(var) * n[..., None]
    if tarnish:
        t = fbm(size, (2, 5), [1, .5]) > 0.62
        col[t] *= np.array([0.7, 0.8, 0.62])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
img(TB, (0.46, 0.34, 0.15), (0.30, 0.24, 0.12), tarnish=True); img(TI, (0.05, 0.055, 0.06), (0.07, 0.07, 0.07))
M_BRASS = mat_image("Brass", TB, 0.4, 0.5); M_IRON = mat_image("Iron", TI, 0.6, 0.2)
M_TIN = mat_plain("Tin", (0.45, 0.45, 0.43), 0.45, 0.5)
M_GLASS = mat_glass("Chimney", (0.85, 0.9, 0.88), 0.18, 0.03)
M_FLAME = mat_glow("Flame", (1.0, 0.62, 0.22), 4.0)

def up(bm, s=0):                          # lathe axis z -> y
    for v in list(bm.verts)[s:]:
        a, b, c = v.co; v.co = (a, c, b)
def at(bm, n0, dx, dy, dz):
    for v in list(bm.verts)[n0:]:
        v.co = (v.co.x + dx, v.co.y + dy, v.co.z + dz)

# back plate (a disc against the wall) and reflector
bm = bmesh.new()
lathe(bm, [(0, 0.0), (0.075, 0.0), (0.08, 0.006), (0.075, 0.014), (0, 0.016)], 20)       # disc, axis z already toward the room
finish("BackPlate", bm, M_IRON, smooth=True)
# reflector as a revolve about z, opening toward +z (toward the room), centred at y = 0.05
bm = bmesh.new(); lathe(bm, [(0.0, 0.020), (0.07, 0.040), (0.11, 0.085), (0.12, 0.100), (0.115, 0.100), (0.065, 0.050), (0.0, 0.034)], 20)
for v in bm.verts:
    v.co = (v.co.x, v.co.y + 0.05, v.co.z)
finish("Reflector", bm, M_TIN, smooth=True)

# arm: cast bracket from the plate out to the lamp seat (curved down at the end)
bm = bmesh.new()
tube(bm, [(0, -0.01, 0.01), (0, -0.01, 0.10), (0, -0.015, 0.17), (0, -0.04, 0.21)], 0.012, 6)
tube(bm, [(0, -0.075, 0.012), (0, -0.07, 0.10), (0, -0.04, 0.2)], 0.008, 5)              # brace
finish("Arm", bm, M_IRON, smooth=True)

# font (oil reservoir), burner collar, wick and flame, centred on the arm end
LZ = 0.21
bm = bmesh.new(); lathe(bm, [(0, -0.075), (0.045, -0.075), (0.06, -0.06), (0.062, -0.035), (0.05, -0.02), (0.03, -0.012), (0, -0.012)], 18)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c, b + LZ)        # axis z -> y, centred on the arm end
finish("Font", bm, M_BRASS, smooth=True)
bm = bmesh.new()
lathe(bm, [(0.022, 0.0), (0.03, 0.0), (0.034, 0.012), (0.034, 0.02), (0.026, 0.026), (0.012, 0.03), (0.012, 0.045), (0.006, 0.045), (0.006, 0.0)], 14)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c - 0.012, b + LZ)
finish("Burner", bm, M_BRASS, smooth=True)
bm = bmesh.new(); lathe(bm, [(0.0, 0.0), (0.015, 0.0), (0.012, 0.03), (0.004, 0.05), (0, 0.055)], 8)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c + 0.018, b + LZ)
finish("Flame", bm, M_FLAME)
# glass chimney: waisted tube
bm = bmesh.new(); lathe(bm, [(0.028, 0.0), (0.04, 0.03), (0.045, 0.07), (0.03, 0.13), (0.026, 0.19), (0.027, 0.19), (0.031, 0.13), (0.046, 0.07), (0.041, 0.03), (0.029, 0.0)], 16)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c - 0.005, b + LZ)
finish("Chimney", bm, M_GLASS, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("wall_lamp")
