"""Lighthouse watch-room shell (replaces the factory 'watch_room'): round tower base, inner radius 2.55, 3 m tall.

    python tools/blender/props/watch_room.py -- <outdir> [font.ttf]

Origin: centre of the floor (floor top at y 0), door wall on +Z, like the factory shell, so the door, stair,
weights, lights and the 16 wall colliders in interior_assets.gd stay where they are. What is new:
  - whitewashed rubble wall with hand-made relief (48 facets, hand-displaced), granite plinth, plaster cove
  - a deep splayed window opening at the NW position (225 deg) with granite sill and head, a 6-light sash,
    and the game's own live sky behind it ("project_window_view", "project_glass", see PropLoader)
  - a dressed granite door surround (jambs, lintel, threshold) on +Z around the door prop
  - flagstone floor, plank ceiling and three hewn beams along X at z = -1.2, 0, 1.2
Lighting is not touched here.
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm, lathe, box, uv_box,
                      finish, mat_image, mat_plain)
from mathutils import Vector

OUT, FONT = K.args()
K.begin(OUT, FONT)
rng = K.rng
rnd = random.Random(1998)
R, H, NSEG = 2.55, 3.0, 48
PLINTH = 0.32
WIN_Y = 1.75

# ---------------------------------------------------------------- textures
def save_img(path, col):
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_wash(path, size=1024):
    """Lime-washed rubble: stone courses ghosting through the wash, damp at the foot, salt streaks. Tiles in u."""
    img = Image.new("RGB", (size, size), (200, 196, 184))
    d = ImageDraw.Draw(img)
    y = 0
    while y < size:
        hgt = rnd.randint(70, 120)
        x = -rnd.randint(0, 140)
        while x < size:
            w = rnd.randint(120, 260)
            t = rnd.uniform(0.88, 1.06)
            tone = (int(205 * t), int(201 * t), int(190 * t))
            for dx in (0, -size, size):
                d.rounded_rectangle([x + dx + 4, y + 4, x + dx + w - 4, y + hgt - 4], radius=22, fill=tone)
            x += w
        y += hgt
    img = img.filter(ImageFilter.GaussianBlur(5))
    col = np.asarray(img, dtype=np.float32) / 255.0
    n = fbm(size, (2, 4, 8, 16, 32, 96), [1, .8, .6, .4, .3, .2])
    col *= (0.88 + 0.2 * n)[..., None]
    v = np.linspace(0, 1, size)[:, None]                                 # v=0 is the foot of the wall (flipped by glTF)
    damp = np.clip(1 - v / 0.4, 0, 1) ** 1.5
    col = col * (1 - 0.3 * damp[..., None]) * np.array([1.0, 1.0, 0.95]) + damp[..., None] * np.array([-0.02, 0.0, -0.03])
    streak = fbm(size, (1, 14), [1, .6])
    col *= (1 - 0.14 * np.clip((streak - 0.55) * 3, 0, 1))[..., None]
    save_img(path, col)

def save_floor(path, size=1024):
    """Granite flagstones (about 0.6 x 0.45 m), tinted, worn, grout dark. Planar over the 5.3 m disc."""
    img = Image.new("RGB", (size, size), (52, 54, 56))
    d = ImageDraw.Draw(img)
    px = size / 5.3
    y = 0.0
    while y < size:
        hgt = rnd.uniform(0.38, 0.52) * px
        x = -rnd.uniform(0, 0.5) * px
        while x < size:
            w = rnd.uniform(0.5, 0.75) * px
            t = rnd.uniform(0.75, 1.1)
            tone = (int(112 * t), int(114 * t), int(116 * t))
            d.rounded_rectangle([x + 3, y + 3, x + w - 3, y + hgt - 3], radius=7, fill=tone)
            x += w
        y += hgt
    col = np.asarray(img.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    n = fbm(size, (3, 6, 12, 24, 64, 128), [1, .8, .6, .5, .4, .3])
    col *= (0.82 + 0.3 * n)[..., None]
    wear = fbm(size, (2, 5), [1, .6]) > 0.6                              # salt-bleached and traffic patches
    col[wear] = col[wear] * 0.85 + 0.1
    col[rng.random((size, size)) > 0.9985] = np.array([0.35, 0.34, 0.33])
    save_img(path, col)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wash", "floor", "granite", "ceiling", "beam", "paint", "plaster")}
save_wash(TEX["wash"]); save_floor(TEX["floor"])
K.tex_noise(TEX["granite"], (0.38, 0.36, 0.35), (0.62, 0.58, 0.55), specks=0.01, speck_col=(0.2, 0.2, 0.22))
def save_planks(path, size=512, boards=10):
    """Tongue-and-groove ceiling boards: board runs down v, tone per board, dark groove between, grain and knots."""
    bw = size // boards
    col = np.zeros((size, size, 3), np.float32)
    grain = fbm(size, (2, 3, 6), [1, .6, .3])
    fine = fbm(size, (64, 128, 256), [1, .6, .4])
    xs = np.arange(size)
    for b in range(boards):
        t = rnd.uniform(0.85, 1.12)
        base = np.array([0.30, 0.23, 0.17]) * t
        sl = slice(b * bw, (b + 1) * bw)
        g = (0.80 + 0.30 * fine[:, sl] + 0.12 * (grain[:, sl] - 0.5))[..., None]
        col[:, sl] = base * g
        col[:, b * bw:b * bw + 3] *= 0.35                           # groove
        col[:, b * bw + 3:b * bw + 5] *= 1.15                       # bevel catches light
        for _ in range(rnd.randint(0, 2)):                            # knot
            cy, cx = rnd.randint(30, size - 30), b * bw + rnd.randint(14, bw - 14)
            yy, xx = np.ogrid[:size, :size]
            m = ((yy - cy) ** 2 / 3.0 + (xx - cx) ** 2) < 30
            col[m] *= 0.55
        jy = rnd.randint(60, size - 60)
        col[jy:jy + 3, sl] *= 0.4                                   # butt joint
    save_img(path, col)
save_planks(TEX["ceiling"])
K.tex_wood(TEX["beam"], (0.20, 0.15, 0.11), (0.30, 0.23, 0.17), 5, scuff=0.08, worn=(0.40, 0.32, 0.24))
K.tex_noise(TEX["paint"], (0.78, 0.76, 0.70), (0.90, 0.88, 0.82))
K.tex_noise(TEX["plaster"], (0.74, 0.72, 0.66), (0.88, 0.86, 0.80))
M_WASH = mat_image("WhitewashedRubble", TEX["wash"], 0.9)
M_FLOOR = mat_image("Flagstones", TEX["floor"], 0.8)
M_GRANITE = mat_image("DressedGranite", TEX["granite"], 0.75)
M_CEIL = mat_image("CeilingPlanks", TEX["ceiling"], 0.85)
M_BEAM = mat_image("HewnBeams", TEX["beam"], 0.8)
M_PAINT = mat_image("SashPaint", TEX["paint"], 0.65)
M_PLASTER = mat_image("Plaster", TEX["plaster"], 0.9)
M_GLASS = mat_plain("project_glass", (0.8, 0.85, 0.9), 0.1, 0.0)
M_VIEW = mat_plain("project_window_view", (0.5, 0.6, 0.7), 0.5, 0.0)

# ---------------------------------------------------------------- helpers
def face(bm, vs, uvs, toward):
    """Open-surface face turned to look at `toward`, with its own UVs (no seam smear)."""
    uv = bm.loops.layers.uv.verify()
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector(toward) - f.calc_center_median()) < 0:
        f.normal_flip()
    m = dict(zip(vs, uvs))
    for l in f.loops:
        l[uv].uv = m[l.vert]
    return f

def finish_open(name, bm, mat):
    """finish() without recalc_face_normals (open surfaces are already oriented)."""
    me = bpy.data.meshes.new(name)
    bm.transform(K.GL2BL)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return ob

PHI = math.radians(225.0)                       # window direction (x, z) = (cos, sin)
DM = R * math.cos(math.radians(360.0 / NSEG / 2))   # distance of the flat panel plane from the axis
HALF = R * math.sin(math.radians(360.0 / NSEG / 2)) # half chord of the panel
NO = (math.cos(PHI), math.sin(PHI))
U_AX = (math.sin(PHI), -math.cos(PHI))

def wp(u, y, d):
    """Window-local (u across, y up, d outward from the panel plane) -> room coordinates."""
    r = DM + d
    return (NO[0] * r + U_AX[0] * u, y, NO[1] * r + U_AX[1] * u)

def to_win(bm, start=0):
    for v in list(bm.verts)[start:]:
        v.co = Vector(wp(v.co.x, v.co.y, v.co.z))

def hash_noise(k, j, amp):
    h = math.sin(k * 127.1 + j * 311.7) * 43758.5453
    return (h - math.floor(h) - 0.5) * 2 * amp

# ---------------------------------------------------------------- wall (rubble relief, window facets reserved)
ROWS = [PLINTH + i * 0.3 for i in range(9)]                 # 0.32 .. 2.72
ROWS[-1] = H - 0.18                                         # meets the cove
PANEL = (29, 30)                                            # facets replaced by the flat window panel
def wall_vert(bm, k, j):
    ang = 2 * math.pi * (k % NSEG) / NSEG
    r = R + (0 if k % NSEG in (29, 30, 31) or j in (0, len(ROWS) - 1) else hash_noise(k % NSEG, j, 0.012))
    return bm.verts.new((r * math.cos(ang), ROWS[j], r * math.sin(ang)))

bm = bmesh.new()
ring = [[wall_vert(bm, k, j) for j in range(len(ROWS))] for k in range(NSEG)]
arc = 2 * math.pi * R / NSEG
for k in range(NSEG):
    if k in PANEL:
        continue
    for j in range(len(ROWS) - 1):
        a, b = ring[k][j], ring[(k + 1) % NSEG][j]
        c, d = ring[(k + 1) % NSEG][j + 1], ring[k][j + 1]
        u0, u1 = k * arc / 2.7, (k + 1) * arc / 2.7
        v0, v1 = (ROWS[j] - PLINTH) / 2.7, (ROWS[j + 1] - PLINTH) / 2.7
        face(bm, [a, b, c, d], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (0, ROWS[j], 0))

# Window panel: flat plane between the two edge rings, with a splayed opening.
HW, HY0, HY1 = 0.27, 1.28, 2.20             # opening at the room face
BW, BY0, BY1 = 0.215, 1.36, 2.14            # opening at the glazing plane
DEPTH = 0.38
y0, y1 = ROWS[0], ROWS[-1]
def pv(u, y, d=0.0):
    return bm.verts.new(wp(u, y, d))
def uvp(u, y):
    return ((u + 0.5) / 2.7 + 0.37, (y - PLINTH) / 2.7)
# corner vertices shared with the neighbouring facets (rings at k = 29 and 31)
L_lo, L_hi = ring[29][0], ring[29][-1]
R_lo, R_hi = ring[31][0], ring[31][-1]
oh = [pv(-HW, HY0), pv(HW, HY0), pv(HW, HY1), pv(-HW, HY1)]
tgt = (0, 1.7, 0)
def quad_u(vs, pts):                                  # vs: 4 verts; pts: their (u, y) for UVs
    face(bm, vs, [uvp(*p) for p in pts], tgt)
# surround: left, right strips full height; below and above the opening
uL, uR = -HALF, HALF
# left/right strips need all rows (edge vertices live on the facet rings), so build them per row
for j in range(len(ROWS) - 1):
    ya, yb = ROWS[j], ROWS[j + 1]
    # intermediate points on the strip's inner edge at the opening columns
    pass
def mid(u, y): return pv(u, y)
# simple, robust layout: rectangle fans around the opening using fresh verts on the outer edge rows
lo = [pv(uL, y0), pv(uR, y0)]; hi = [pv(uL, y1), pv(uR, y1)]
quad_u([lo[0], lo[1], pv(HW, HY0), pv(-HW, HY0)], [(uL, y0), (uR, y0), (HW, HY0), (-HW, HY0)])
quad_u([hi[1], hi[0], pv(-HW, HY1), pv(HW, HY1)], [(uR, y1), (uL, y1), (-HW, HY1), (HW, HY1)])
quad_u([lo[0], pv(-HW, HY0), pv(-HW, HY1), hi[0]], [(uL, y0), (-HW, HY0), (-HW, HY1), (uL, y1)])
quad_u([pv(HW, HY0), lo[1], hi[1], pv(HW, HY1)], [(HW, HY0), (uR, y0), (uR, y1), (HW, HY1)])
# Reveal: four splayed faces from the room-side opening to the glazing opening.
def rev(a, b, pa, pb):
    qa = [pv(*a, 0.0), pv(*b, 0.0), pv(*pb, DEPTH), pv(*pa, DEPTH)]
    face(bm, qa, [(0, 0), (1, 0), (1, 1), (0, 1)], wp(0, 1.75, 0.2))
rev((-HW, HY0), (HW, HY0), (-BW, BY0), (BW, BY0))
rev((HW, HY0), (HW, HY1), (BW, BY0), (BW, BY1))
rev((HW, HY1), (-HW, HY1), (BW, BY1), (-BW, BY1))
rev((-HW, HY1), (-HW, HY0), (-BW, BY1), (-BW, BY0))
# seal the facet-ring edges to the panel edge (the panel is flush with ring 29 and 31 verts)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0005)
finish_open("Wall", bm, M_WASH)

# Panel edge: the two facets either side of the panel meet it exactly at ring 29 and 31, so tie them in.
# (Done above through remove_doubles: lo/hi corner verts coincide with the ring verts.)

# ---------------------------------------------------------------- plinth and cove
bm = bmesh.new()
lathe(bm, [(R - 0.02, 0.0), (R - 0.05, 0.02), (R - 0.05, 0.27), (R - 0.02, 0.31), (R + 0.0, PLINTH)], NSEG)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c, b)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (math.atan2(l.vert.co.z, l.vert.co.x) / (2 * math.pi) * 6.0 % 6.0, l.vert.co.y * 1.5)
# lathe winds for outward faces; the room looks at this from inside
bmesh.ops.reverse_faces(bm, faces=bm.faces)
finish_open("Plinth", bm, M_GRANITE)

bm = bmesh.new()
lathe(bm, [(R, H - 0.18), (R - 0.02, H - 0.12), (R - 0.07, H - 0.05), (R - 0.10, H)], NSEG)
for v in bm.verts:
    a, b, c = v.co; v.co = (a, c, b)
bmesh.ops.reverse_faces(bm, faces=bm.faces)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (math.atan2(l.vert.co.z, l.vert.co.x) / (2 * math.pi) * 6.0 % 6.0, l.vert.co.y * 1.0)
finish_open("Cove", bm, M_PLASTER)

# ---------------------------------------------------------------- floor and ceiling discs
bm = bmesh.new()
c = bm.verts.new((0, 0, 0))
rim = [bm.verts.new(((R + 0.02) * math.cos(2 * math.pi * k / NSEG), 0, (R + 0.02) * math.sin(2 * math.pi * k / NSEG))) for k in range(NSEG)]
S = 2 * (R + 0.02)
for k in range(NSEG):
    pts = (c, rim[k], rim[(k + 1) % NSEG])
    face(bm, list(pts), [(p.co.x / S + 0.5, p.co.z / S + 0.5) for p in pts], (0, 1, 0))
finish_open("Floor", bm, M_FLOOR)

bm = bmesh.new()
c = bm.verts.new((0, H, 0))
rim = [bm.verts.new(((R - 0.1) * math.cos(2 * math.pi * k / NSEG), H, (R - 0.1) * math.sin(2 * math.pi * k / NSEG))) for k in range(NSEG)]
for k in range(NSEG):
    pts = (c, rim[k], rim[(k + 1) % NSEG])
    face(bm, list(pts), [(p.co.z * 0.5 + 0.5, p.co.x * 0.25) for p in pts], (0, 0, 0))
finish_open("Ceiling", bm, M_CEIL)

# ---------------------------------------------------------------- beams (hewn, slightly irregular)
bm = bmesh.new()
for bz in (-1.2, 0.0, 1.2):
    half = math.sqrt(max(0.0, (R - 0.1) ** 2 - bz ** 2))
    box(bm, 0, H - 0.11, bz, 2 * half + 0.1, 0.22, 0.17)
uv_box(bm, 1.2)
finish("Beams", bm, M_BEAM, bevel=0.012)

# ---------------------------------------------------------------- granite: door surround and window sill / head
# jambs, lintel and threshold in room space; sill and head in window space
bm = bmesh.new()
for sx in (-1, 1):
    box(bm, sx * 0.83, 1.15, 2.42, 0.27, 2.3, 0.26)
box(bm, 0, 2.38, 2.42, 1.95, 0.32, 0.26)
box(bm, 0, 0.03, 2.42, 1.6, 0.06, 0.60)
b2 = bmesh.new()
box(b2, 0, HY0 - 0.04, 0.17, 0.74, 0.08, 0.62)
box(b2, 0, HY1 + 0.05, 0.14, 0.72, 0.12, 0.56)
to_win(b2)
m = {v: bm.verts.new(v.co) for v in b2.verts}
for f in b2.faces:
    bm.faces.new([m[v] for v in f.verts])
b2.free()
uv_box(bm, 1.2)
finish("Granite", bm, M_GRANITE, bevel=0.01)

# ---------------------------------------------------------------- window sash, glass and live view
bt = bmesh.new()
GD = DEPTH - 0.03
def wbox(cu, cy, cd, su, sy, sd):
    b = bmesh.new(); box(b, cu, cy, cd, su, sy, sd)
    mm = {v: bt.verts.new(Vector(wp(v.co.x, v.co.y, v.co.z))) for v in b.verts}
    for f in b.faces:
        bt.faces.new([mm[v] for v in f.verts])
    b.free()
bh = (BY1 - BY0)
wbox(0, BY0 + 0.02, GD, 2 * BW + 0.04, 0.045, 0.05)
wbox(0, BY1 - 0.02, GD, 2 * BW + 0.04, 0.045, 0.05)
wbox(-BW + 0.01, (BY0 + BY1) / 2, GD, 0.045, bh, 0.05)
wbox(BW - 0.01, (BY0 + BY1) / 2, GD, 0.045, bh, 0.05)
wbox(0, (BY0 + BY1) / 2, GD, 0.025, bh, 0.04)                      # centre mullion
for t in (1 / 3, 2 / 3):
    wbox(0, BY0 + bh * t, GD, 2 * BW, 0.022, 0.04)                 # two rails: three rows
uv_box(bt, 1.5)
finish("Sash", bt, M_PAINT, bevel=0.002)

def sheet(name, d, mat):
    b = bmesh.new()
    vs = [b.verts.new(wp(u, y, d)) for u, y in ((-BW, BY0), (BW, BY0), (BW, BY1), (-BW, BY1))]
    uvl = b.loops.layers.uv.verify()
    f = b.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector((-NO[0], 0, -NO[1]))) < 0:
        f.normal_flip()
    ps = {vs[0]: (0, 0), vs[1]: (1, 0), vs[2]: (1, 1), vs[3]: (0, 1)}
    for l in f.loops:
        l[uvl].uv = ps[l.vert]
    ob = finish_open(name, b, mat)
    return ob
sheet("WindowGlass", GD + 0.005, M_GLASS)
sheet("WindowView", DEPTH + 0.01, M_VIEW)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("watch_room")
