"""Lighthouse watch-room shell (replaces the factory 'watch_room'): round tower base, inner radius 2.55, 3 m tall.

    python tools/blender/props/watch_room.py -- <outdir> [font.ttf]

Origin: centre of the floor (floor top at y 0), door wall on +Z, like the factory shell, so the door, stair,
weights, lights and the 16 wall colliders in interior_assets.gd stay where they are. What is new:
  - whitewashed rubble wall with hand-made relief (40 facets, hand-displaced), granite plinth, plaster cove
  - a deep splayed window opening (0.8 m wide) at the NW position (225 deg) with granite sill and head, a 12-light sash,
    and the game's own live sky behind it ("project_window_view", "project_glass", see PropLoader)
  - a dressed granite door surround (quoined jambs, lintel and keystone, threshold) on +Z around the door prop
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
R, H, NSEG = 2.55, 3.0, 40
PLINTH = 0.32
WIN_Y = 1.75

# ---------------------------------------------------------------- textures
def save_img(path, col):
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def save_wash(path, size=1024):
    """Fresh-looking lime wash over rubble: soft stone courses, brush streaks, damp at the foot. Tiles in u and v-safe."""
    W = size * 3                                                          # paint 3 tiles wide, blur, keep the middle: no seam
    img = Image.new("RGB", (W, size), (196, 192, 180))
    d = ImageDraw.Draw(img)
    y = 0
    while y < size:
        hgt = rnd.randint(80, 130)
        x = -rnd.randint(0, 140)
        while x < W:
            w = rnd.randint(130, 280)
            t = rnd.uniform(0.90, 1.05)
            tone = (int(228 * t), int(224 * t), int(212 * t))
            d.rounded_rectangle([x + 8, y + 8, x + w - 8, y + hgt - 8], radius=30, fill=tone)
            x += w
        y += hgt
    img = img.filter(ImageFilter.GaussianBlur(5)).crop((size, 0, 2 * size, size))
    col = np.asarray(img, dtype=np.float32) / 255.0
    n = fbm(size, (2, 4, 8, 16, 48, 96), [1, .7, .5, .3, .2, .15])
    col *= (0.93 + 0.10 * n)[..., None]
    brush = fbm(size, (1, 24), [1, .5])                                   # long diagonal-ish brush marks
    col *= (0.985 + 0.03 * brush)[..., None]
    v = np.linspace(0, 1, size)[:, None]                                  # row 0 is the top of the tile; glTF v=0 is the foot
    damp = np.clip((v - 0.62) / 0.38, 0, 1) ** 1.6                        # bottom rows of the image
    col = col * (1 - 0.16 * damp[..., None])
    col[..., 2] -= 0.015 * damp                                           # faint green-brown salt tide mark
    streak = fbm(size, (1, 14), [1, .6])
    col *= (1 - 0.07 * np.clip((streak - 0.6) * 3, 0, 1))[..., None]
    for _ in range(6):                                                    # hairline cracks
        x0, y0 = rnd.randint(0, size - 1), rnd.randint(0, size - 1)
        pts = [(x0, y0)]
        for _k in range(rnd.randint(8, 18)):
            x0 += rnd.randint(-8, 8); y0 += rnd.randint(6, 18); pts.append((x0 % size, min(y0, size - 1)))
        im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); dd = ImageDraw.Draw(im)
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) < 40:
                dd.line([a, b], fill=(176, 170, 158), width=1)
        col = np.asarray(im, dtype=np.float32) / 255.0
    save_img(path, col)

def save_granite(path, size=512):
    """Cool grey granite: mottled, fine dark/pink/white speckle, faint horizontal tool marks."""
    n = fbm(size, (3, 6, 12, 24, 64, 128), [1, .7, .5, .4, .3, .2])
    col = (np.array([0.40, 0.41, 0.42]) + np.array([0.24, 0.23, 0.22]) * n[..., None])
    r = rng.random((size, size))
    col[r > 0.985] = np.array([0.16, 0.16, 0.17])
    col[r < 0.010] = np.array([0.72, 0.70, 0.68])
    col[(r > 0.975) & (r <= 0.985)] = np.array([0.58, 0.47, 0.44])        # sparse feldspar pink, not a wash
    tool = fbm(size, (1, 48), [0.2, 1])
    col *= (0.96 + 0.08 * tool)[..., None]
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
            t = rnd.uniform(0.78, 1.1)
            tone = (int(110 * t), int(113 * t), int(116 * t))
            d.rounded_rectangle([x + 3, y + 3, x + w - 3, y + hgt - 3], radius=7, fill=tone)
            x += w
        y += hgt
    col = np.asarray(img.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    n = fbm(size, (3, 6, 12, 24, 64, 128), [1, .8, .6, .5, .4, .3])
    col *= (0.82 + 0.3 * n)[..., None]
    wear = fbm(size, (2, 5), [1, .6]) > 0.6
    col[wear] = col[wear] * 0.85 + 0.1
    col[rng.random((size, size)) > 0.9985] = np.array([0.35, 0.34, 0.33])
    save_img(path, col)

def save_planks(path, size=512, boards=10):
    """Tongue-and-groove ceiling boards: tone per board, dark groove between, grain, knots, butt joints."""
    bw = size // boards
    col = np.zeros((size, size, 3), np.float32)
    grain = fbm(size, (2, 3, 6), [1, .6, .3])
    fine = fbm(size, (64, 128, 256), [1, .6, .4])
    for b in range(boards):
        t = rnd.uniform(0.85, 1.12)
        base = np.array([0.30, 0.23, 0.17]) * t
        sl = slice(b * bw, (b + 1) * bw)
        g = (0.80 + 0.30 * fine[:, sl] + 0.12 * (grain[:, sl] - 0.5))[..., None]
        col[:, sl] = base * g
        col[:, b * bw:b * bw + 3] *= 0.35
        col[:, b * bw + 3:b * bw + 5] *= 1.15
        for _ in range(rnd.randint(0, 2)):
            cy, cx = rnd.randint(30, size - 30), b * bw + rnd.randint(14, bw - 14)
            yy, xx = np.ogrid[:size, :size]
            col[((yy - cy) ** 2 / 3.0 + (xx - cx) ** 2) < 30] *= 0.55
        jy = rnd.randint(60, size - 60)
        col[jy:jy + 3, sl] *= 0.4
    save_img(path, col)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wash", "floor", "granite", "ceiling", "beam", "paint", "plaster")}
save_wash(TEX["wash"]); save_floor(TEX["floor"]); save_granite(TEX["granite"]); save_planks(TEX["ceiling"])
K.tex_wood(TEX["beam"], (0.20, 0.15, 0.11), (0.30, 0.23, 0.17), 5, scuff=0.08, worn=(0.40, 0.32, 0.24))
K.tex_noise(TEX["paint"], (0.80, 0.78, 0.72), (0.92, 0.90, 0.84))
K.tex_noise(TEX["plaster"], (0.84, 0.82, 0.76), (0.94, 0.92, 0.86), scales=(2, 4, 8, 16), weights=[1, .6, .4, .2])
M_WASH = mat_image("WhitewashedRubble", TEX["wash"], 0.92)
M_FLOOR = mat_image("Flagstones", TEX["floor"], 0.8)
M_GRANITE = mat_image("DressedGranite", TEX["granite"], 0.8)
M_CEIL = mat_image("CeilingPlanks", TEX["ceiling"], 0.85)
M_BEAM = mat_image("HewnBeams", TEX["beam"], 0.8)
M_PAINT = mat_image("SashPaint", TEX["paint"], 0.65)
M_PLASTER = mat_image("Plaster", TEX["plaster"], 0.92)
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

WK = NSEG * 225 // 360                          # window vertex index (225 deg)
PHI = math.radians(225.0)
NO = (math.cos(PHI), math.sin(PHI))
U_AX = (math.sin(PHI), -math.cos(PHI))

def wp(u, y, d):
    """Window-local (u across, y up, d outward from the wall's tangent plane) -> room coordinates."""
    r = R + d
    return (NO[0] * r + U_AX[0] * u, y, NO[1] * r + U_AX[1] * u)

def to_win(bm):
    for v in bm.verts:
        v.co = Vector(wp(v.co.x, v.co.y, v.co.z))

def hash_noise(k, j, amp):
    h = math.sin(k * 127.1 + j * 311.7) * 43758.5453
    return (h - math.floor(h) - 0.5) * 2 * amp

def solid_into(dst, builder):
    """Build a closed solid in a scratch bmesh with `builder`, map it to window space, copy it into dst."""
    b = bmesh.new(); builder(b); to_win(b)
    m = {v: dst.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        dst.faces.new([m[v] for v in f.verts])
    b.free()

# ---------------------------------------------------------------- wall: one grid, window hole cut in it
WY0, WY1 = 1.15, 2.45                           # window opening at the room face
ROWS = [PLINTH, 0.62, 0.90, WY0, 1.45, 1.75, 2.05, WY1, 2.65, H - 0.18]
JB, JT = ROWS.index(WY0), ROWS.index(WY1)
HOLE = (WK - 1, WK)                             # facets cut out between rows JB..JT
def wall_vert(bm, k, j):
    kk = k % NSEG
    ang = 2 * math.pi * kk / NSEG
    quiet = j in (0, len(ROWS) - 1) or kk in (WK - 1, WK, WK + 1)
    r = R + (0 if quiet else hash_noise(kk, j, 0.014))
    return bm.verts.new((r * math.cos(ang), ROWS[j], r * math.sin(ang)))

bm = bmesh.new()
ring = [[wall_vert(bm, k, j) for j in range(len(ROWS))] for k in range(NSEG)]
for k in range(NSEG):
    for j in range(len(ROWS) - 1):
        if k in HOLE and JB <= j < JT:
            continue
        a, b = ring[k][j], ring[(k + 1) % NSEG][j]
        c, d = ring[(k + 1) % NSEG][j + 1], ring[k][j + 1]
        u0, u1 = 6.0 * k / NSEG, 6.0 * (k + 1) / NSEG                    # 6 whole tiles round the wall: no seam
        v0, v1 = (ROWS[j] - PLINTH) / 2.7, (ROWS[j + 1] - PLINTH) / 2.7
        face(bm, [a, b, c, d], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (0, ROWS[j], 0))

# Splayed reveal: from the room-face hole (verts WK-1..WK+1) back to a flat glazing plane.
DEPTH = 0.30
BW, BY0, BY1 = 0.26, 1.30, 2.30
def yb(j):                                                   # room-face row -> glazing row
    return BY0 + (ROWS[j] - WY0) / (WY1 - WY0) * (BY1 - BY0)
Lb = {j: bm.verts.new(wp(-BW, yb(j), DEPTH)) for j in range(JB, JT + 1)}
Rb = {j: bm.verts.new(wp(BW, yb(j), DEPTH)) for j in range(JB, JT + 1)}
Bm, Tm = bm.verts.new(wp(0, BY0, DEPTH)), bm.verts.new(wp(0, BY1, DEPTH))
TO = wp(0, 1.8, 0.1)
def rv(vs):
    face(bm, vs, [(0.30, 0.50), (0.34, 0.50), (0.34, 0.54), (0.30, 0.54)], TO)   # a small clean patch of wash
# NB: the window's "left" is the lower-index side (u negative runs towards smaller k via U_AX)
for j in range(JB, JT):
    rv([ring[WK + 1][j], ring[WK + 1][j + 1], Lb[j + 1], Lb[j]])
    rv([ring[WK - 1][j], ring[WK - 1][j + 1], Rb[j + 1], Rb[j]])
rv([ring[WK - 1][JB], ring[WK][JB], Bm, Rb[JB]]); rv([ring[WK][JB], ring[WK + 1][JB], Lb[JB], Bm])
rv([ring[WK - 1][JT], ring[WK][JT], Tm, Rb[JT]]); rv([ring[WK][JT], ring[WK + 1][JT], Lb[JT], Tm])
finish_open("Wall", bm, M_WASH)

# ---------------------------------------------------------------- plinth and cove
def revolve_open(name, prof, mat, vscale):
    b = bmesh.new()
    lathe(b, prof, NSEG)
    for v in b.verts:
        a, y, c = v.co; v.co = (a, c, y)
    uv = b.loops.layers.uv.verify()
    for f in b.faces:
        us = [math.atan2(l.vert.co.z, l.vert.co.x) / (2 * math.pi) + 0.5 for l in f.loops]
        ref = us[0]
        for l, u in zip(f.loops, us):
            while u - ref > 0.5: u -= 1
            while ref - u > 0.5: u += 1
            l[uv].uv = (u * 6.0, l.vert.co.y * vscale)
    bmesh.ops.reverse_faces(b, faces=b.faces)                           # lathe winds outwards; we look from inside
    finish_open(name, b, mat)

revolve_open("Plinth", [(R - 0.02, 0.0), (R - 0.05, 0.02), (R - 0.05, 0.27), (R - 0.02, 0.31), (R, PLINTH)], M_GRANITE, 1.5)
revolve_open("Cove", [(R, H - 0.18), (R - 0.02, H - 0.12), (R - 0.07, H - 0.05), (R - 0.10, H)], M_PLASTER, 1.0)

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

# ---------------------------------------------------------------- beams
bm = bmesh.new()
for bz in (-1.2, 0.0, 1.2):
    half = math.sqrt(max(0.0, (R - 0.1) ** 2 - bz ** 2))
    box(bm, 0, H - 0.11, bz, 2 * half + 0.1, 0.22, 0.17)
uv_box(bm, 1.2)
finish("Beams", bm, M_BEAM, bevel=0.012)

# ---------------------------------------------------------------- granite: door surround, window sill and head
bm = bmesh.new()
DZ = 2.42                                        # surround blocks stand proud of the wall (inner face z 2.29)
for sx in (-1, 1):
    for i in range(6):                           # alternating long and short quoin stones
        w = 0.27 if i % 2 == 0 else 0.44
        box(bm, sx * (0.70 + w / 2), 0.18 + i * 0.37, DZ, w - 0.012, 0.36, 0.26)
box(bm, 0, 2.30, DZ, 1.95, 0.30, 0.26)           # lintel
box(bm, 0, 2.30 + 0.20, DZ + 0.02, 0.50, 0.20, 0.26)   # keystone block
box(bm, 0, 0.03, DZ, 1.6, 0.06, 0.60)            # threshold
solid_into(bm, lambda b: box(b, 0, WY0 - 0.02, 0.07, 1.04, 0.10, 0.68))          # sill, proud 0.08 into the room
solid_into(bm, lambda b: box(b, 0, WY1 + 0.08, 0.06, 1.0, 0.20, 0.52))           # head
uv_box(bm, 1.2)
finish("Granite", bm, M_GRANITE, bevel=0.008)

# ---------------------------------------------------------------- window sash, glass and live view
bt = bmesh.new()
GD = DEPTH - 0.03
bh = BY1 - BY0
def wbox(cu, cy, cd, su, sy, sd):
    solid_into(bt, lambda b: box(b, cu, cy, cd, su, sy, sd))
wbox(0, BY0 + 0.02, GD, 2 * BW + 0.04, 0.045, 0.05)
wbox(0, BY1 - 0.02, GD, 2 * BW + 0.04, 0.045, 0.05)
wbox(-BW + 0.01, (BY0 + BY1) / 2, GD, 0.045, bh, 0.05)
wbox(BW - 0.01, (BY0 + BY1) / 2, GD, 0.045, bh, 0.05)
for x in (-BW / 3, BW / 3):
    wbox(x, (BY0 + BY1) / 2, GD, 0.025, bh, 0.04)                    # two mullions: three columns
for t in (0.25, 0.5, 0.75):
    wbox(0, BY0 + bh * t, GD, 2 * BW, 0.022, 0.04)                   # three rails: four rows
uv_box(bt, 1.5)
finish("Sash", bt, M_PAINT)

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
    return finish_open(name, b, mat)
sheet("WindowGlass", GD + 0.005, M_GLASS)
sheet("WindowView", DEPTH + 0.01, M_VIEW)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("watch_room")
