"""Lighthouse lantern-room shell (replaces the factory 'lantern_room'): a 16-sided cast-iron lantern, paneled iron
wainscot, wide glazed panes (the game's live window_view behind astragals), heavy corner posts, a riveted iron floor
and a ribbed keeper-red roof.

    python tools/blender/props/lantern_room.py -- <outdir> [font.ttf]

Origin: centre of the floor (floor top y = 0), radius about 2.3 m, glazing to y = 2.35, roof apex at 3.25, like the
factory shell, so the lens, burner, hatch, bench, spawn marker and the colliders in interior_assets.gd stay valid.
The room has no door (the stair hatch is the way in).
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import bmesh, bpy, Matrix, np, fbm, Image, ImageDraw, ImageFilter, box, tube, lathe, uv_box, finish, mat_image, mat_plain
from mathutils import Vector

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
rnd = random.Random(1998)
NF = 16                                              # facets
RV = 2.34                                            # radius to the posts (vertices)
AP = RV * math.cos(math.pi / NF)                     # distance to the middle of each pane (apothem)
LOW, TOP = 0.90, 2.35                                # wainscot height, top of the glazing

# ------------------------------------------------------------ textures
def save_img(path, col):
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_iron(path, size=512):
    """Dark keeper-green enamel on cast iron, chipped to rust and bare metal, with rivet rows at the panel seams."""
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    col = np.array([0.065, 0.10, 0.085])[None, None] * (0.8 + 0.5 * n)[..., None]
    rust = fbm(size, (6, 12, 24, 48), [1, .7, .5, .3]) > 0.78
    col[rust] = col[rust] * 0.35 + np.array([0.26, 0.12, 0.06]) * 0.65
    r = rng.random((size, size))
    col[r > 0.9985] = np.array([0.36, 0.32, 0.28])
    save_img(path, col)

def save_floor(path, size=512):
    """Riveted iron deck plates (1 m tiles with a seam at the middle), scuffed bright where boots wear it."""
    n = fbm(size, (3, 6, 12, 24, 64), [1, .7, .5, .3, .2])
    col = np.array([0.075, 0.08, 0.085])[None, None] * (0.8 + 0.6 * n)[..., None]
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    seam = (abs((xx % (size / 2)) - 2) < 2.5) | (abs((yy % (size / 2)) - 2) < 2.5)
    col[seam] *= 0.5
    for gx in range(0, 16):
        for gy in (0, size // 2):
            px = int(gx * size / 16 + size / 32)
            col[max(gy - 4, 0):gy + 4, px - 4:px + 4] *= 1.7                       # rivet heads along the seams
    for gy in range(0, 16):
        for gx in (0, size // 2):
            py = int(gy * size / 16 + size / 32)
            col[py - 4:py + 4, max(gx - 4, 0):gx + 4] *= 1.7
    wear = fbm(size, (2, 5), [1, .6]) > 0.62
    col[wear] = col[wear] * 0.8 + 0.07
    rust = fbm(size, (6, 12, 24), [1, .6, .4]) > 0.76
    col[rust] = col[rust] * 0.4 + np.array([0.2, 0.1, 0.05]) * 0.6
    save_img(path, col)

def save_roof(path, size=512):
    """Keeper-red roof paint, flaking and water-stained."""
    n = fbm(size, (2, 4, 8, 16, 48), [1, .7, .5, .3, .2])
    col = np.array([0.50, 0.14, 0.12])[None, None] * (0.88 + 0.18 * n)[..., None]
    stain = np.clip((fbm(size, (2, 10), [1, .5]) - 0.55) * 3, 0, 1)
    col *= (1 - 0.18 * stain)[..., None]                                   # soft water staining, no hard blotches
    flake = (fbm(size, (24, 64, 128), [1, .7, .5]) > 0.88)
    col[flake] = np.array([0.24, 0.18, 0.15]) * (0.8 + 0.4 * n[flake])[..., None]   # small paint flakes
    save_img(path, col)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("iron", "floor", "roof")}
save_iron(TEX["iron"]); save_floor(TEX["floor"]); save_roof(TEX["roof"])
M_IRON = mat_image("LanternIron", TEX["iron"], 0.65, 0.2)
M_FLOOR = mat_image("DeckPlates", TEX["floor"], 0.7, 0.2)
M_ROOF = mat_image("RoofPaint", TEX["roof"], 0.75)
M_BRASS = mat_plain("Brass", (0.62, 0.45, 0.2), 0.4, 0.5)
M_VIEW = mat_plain("project_window_view", (0.5, 0.6, 0.7), 0.5, 0.0)

# ------------------------------------------------------------ helpers
def basis(phi):
    """Outward unit vector and the right-handed 'across' axis for a facet/post at angle phi (x,z plane)."""
    return (math.cos(phi), math.sin(phi)), (math.sin(phi), -math.cos(phi))

def to_world(phi, A, u, y, d):
    n, a = basis(phi)
    r = A + d
    return (n[0] * r + a[0] * u, y, n[1] * r + a[1] * u)

def local_box(dst, phi, A, u, y, d, su, sy, sd):
    """Closed box in facet space (u across, y up, d outward from the wall plane at distance A), copied into dst."""
    b = bmesh.new(); box(b, u, y, d, su, sy, sd)
    m = {v: dst.verts.new(to_world(phi, A, v.co.x, v.co.y, v.co.z)) for v in b.verts}
    for f in b.faces:
        dst.faces.new([m[v] for v in f.verts])
    b.free()

def face(bm, vs, uvs, toward):
    uv = bm.loops.layers.uv.verify()
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector(toward) - f.calc_center_median()) < 0:
        f.normal_flip()
    m = dict(zip(vs, uvs))
    for l in f.loops:
        l[uv].uv = m[l.vert]
    return f

def finish_open(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.transform(K.GL2BL)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    return ob

FACET = [(2 * math.pi * (k + 0.5) / NF) for k in range(NF)]     # facet (pane) centres
POST = [(2 * math.pi * k / NF) for k in range(NF)]              # posts at the vertices

# ------------------------------------------------------------ floor deck
bm = bmesh.new()
RF = RV + 0.12
c = bm.verts.new((0, 0, 0))
rim = [bm.verts.new((RF * math.cos(2 * math.pi * k / 32), 0, RF * math.sin(2 * math.pi * k / 32))) for k in range(32)]
for k in range(32):
    pts = (c, rim[k], rim[(k + 1) % 32])
    face(bm, list(pts), [(p.co.x * 0.5 + 0.5, p.co.z * 0.5 + 0.5) for p in pts], (0, 1, 0))
finish_open("Floor", bm, M_FLOOR, smooth=False)

# ------------------------------------------------------------ lens dais: a low iron drum with a brass edge band
def revolve_up(prof, name, mat, seg=32):
    b = bmesh.new()
    lathe(b, prof, seg)
    for v in b.verts:
        a, y, c = v.co; v.co = (a, c, y)
    uv = b.loops.layers.uv.verify()
    for f in b.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 0.5 + 0.5, l.vert.co.z * 0.5 + 0.5)
    finish(name, b, mat, smooth=True)
revolve_up([(0, 0.046), (0.76, 0.046), (0.80, 0.040), (0.80, 0.0), (0, 0.0)], "Dais", M_FLOOR)
revolve_up([(0.775, 0.0), (0.815, 0.0), (0.815, 0.050), (0.80, 0.055), (0.775, 0.052)], "DaisBand", M_BRASS)

# ------------------------------------------------------------ wainscot: panelled iron below the glazing
bm = bmesh.new()
for phi in FACET:
    # base wall surface with a recessed field and a raised, bevelled panel proud of it
    half = AP * math.tan(math.pi / NF)
    local_box(bm, phi, AP, 0, 0.04, -0.015, 2 * half, 0.08, 0.04)            # skirting
    local_box(bm, phi, AP, 0, LOW - 0.04, -0.03, 2 * half, 0.08, 0.06)       # cap rail
    local_box(bm, phi, AP, 0, 0.47, -0.012, 0.66, 0.60, 0.024)               # raised panel
    for s in (-1, 1):
        local_box(bm, phi, AP, s * 0.36, 0.47, -0.008, 0.045, 0.74, 0.016)    # stiles
    local_box(bm, phi, AP, 0, 0.47, -0.010, 0.020, 0.70, 0.018)              # centre rib
uv_box(bm, 1.2)
finish("Wainscot", bm, M_IRON)

# the wall plane itself behind the panels
bm = bmesh.new()
for phi in FACET:
    half = AP * math.tan(math.pi / NF)
    vs = [bm.verts.new(to_world(phi, AP, u, y, 0.0)) for u, y in ((-half, 0.0), (half, 0.0), (half, LOW), (-half, LOW))]
    face(bm, vs, [(0, 0), (1, 0), (1, 1), (0, 1)], (0, LOW / 2, 0))
finish_open("WallPlane", bm, M_IRON)

# ------------------------------------------------------------ frame: posts, rails, astragals
bm = bmesh.new()
for phi in POST:
    n, a = basis(phi)
    # a post is a vertical box at the vertex (its inner face toward the axis), with a base block and a capital
    local_box(bm, phi, RV, 0, (LOW + TOP) / 2, -0.04, 0.12, TOP - LOW + 0.1, 0.12)
    local_box(bm, phi, RV, 0, LOW + 0.02, -0.055, 0.15, 0.10, 0.15)
    local_box(bm, phi, RV, 0, TOP + 0.03, -0.055, 0.15, 0.09, 0.15)
for phi in FACET:
    half = AP * math.tan(math.pi / NF)
    local_box(bm, phi, AP, 0, TOP + 0.05, -0.035, 2 * half, 0.12, 0.10)       # head rail (carries the roof)
    local_box(bm, phi, AP, 0, LOW + 0.05, -0.020, 2 * half, 0.08, 0.06)       # cill rail
    local_box(bm, phi, AP, 0, 1.62, -0.020, 2 * half, 0.035, 0.040)           # transom
    local_box(bm, phi, AP, 0, (LOW + TOP) / 2, -0.020, 0.028, TOP - LOW, 0.040)   # astragal
uv_box(bm, 1.2)
finish("Frame", bm, M_IRON)

# ------------------------------------------------------------ glazing: the live window view, one pane per facet
bm = bmesh.new()
for phi in FACET:
    half = AP * math.tan(math.pi / NF)
    vs = [bm.verts.new(to_world(phi, AP, u, y, 0.05)) for u, y in ((-half, LOW + 0.1), (half, LOW + 0.1), (half, TOP), (-half, TOP))]
    face(bm, vs, [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 1.6, 0))
finish_open("WindowView", bm, M_VIEW, smooth=False)

# ------------------------------------------------------------ roof: red ribbed dome seen from inside, brass boss
PROFILE = [(RV + 0.08, TOP + 0.1), (2.10, 2.56), (1.62, 2.76), (1.05, 2.96), (0.52, 3.12), (0.16, 3.22), (0.0, 3.26)]
bm = bmesh.new()
rings = []
for r, y in PROFILE:
    rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / NF), y, r * math.sin(2 * math.pi * k / NF))) for k in range(NF)] if r > 0
                 else [bm.verts.new((0, y, 0))])
for ra, rb in zip(rings, rings[1:]):
    for k in range(NF):
        k2 = (k + 1) % NF
        if len(rb) == 1:
            vs, uvs = [ra[k], ra[k2], rb[0]], None
        else:
            vs = [ra[k], ra[k2], rb[k2], rb[k]]
        face(bm, vs, [(p.co.x * 0.4 + 0.5, p.co.z * 0.4 + 0.5) for p in vs], (0, 1.5, 0))
finish_open("Roof", bm, M_ROOF)

bm = bmesh.new()
for phi in POST:                                                   # one rib per post, following the roof
    pts = [(r * math.cos(phi), y - 0.03, r * math.sin(phi)) for r, y in PROFILE]
    pts = [(r * math.cos(phi), y - 0.045, r * math.sin(phi)) for r, y in PROFILE[:-1]]
    tube(bm, pts, 0.032, 4)
boss = bmesh.new()
lathe(boss, [(0, 0.0), (0.16, 0.0), (0.16, 0.03), (0.12, 0.05), (0.06, 0.08), (0, 0.10)], 16)
m = {v: bm.verts.new((v.co.x, 3.19 + v.co.z, v.co.y)) for v in boss.verts}
for f in boss.faces:
    bm.faces.new([m[v] for v in f.verts])
boss.free()
uv_box(bm, 1.2)
finish("Ribs", bm, M_IRON, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("lantern_room")
