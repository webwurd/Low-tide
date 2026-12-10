"""Lighthouse watch-room shell (replaces the factory 'watch_room'): round tower base, inner radius 2.55, 3 m tall.

    python tools/blender/props/watch_room.py -- <outdir> [font.ttf]

Origin: centre of the floor (floor top at y 0), door wall on +Z, like the factory shell, so the door, stair,
weights, lights and the 16 wall colliders in interior_assets.gd stay where they are. What is new:
  - whitewashed rubble wall built stone by stone (each stone a bulged, hand-jittered pillow set in a recessed mortar
    wall), granite plinth, plaster cove
  - a deep splayed window opening (0.8 m wide) at the NW position (225 deg) with granite sill and head, a 12-light sash,
    and the game's own live sky behind it ("project_window_view", "project_glass", see PropLoader)
  - a dressed granite door surround (quoined jambs, lintel and keystone, threshold) on +Z around the door prop
  - flagstone floor laid flag by flag (slightly domed, grout joints), plank ceiling, three hewn beams along X at
    z = -1.2, 0, 1.2 resting on granite corbels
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

def streaks(size, cells_y, cells_x):
    """Soft horizontal trowel/brush streaks, 0..1."""
    a = rng.random((cells_y, cells_x)).astype(np.float32)
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0

def save_wash(path, size=1024):
    """Lime wash sampled by every stone (each stone takes its own patch). Image bottom = damp foot of the wall."""
    n = fbm(size, (2, 4, 8, 16, 32, 64), [1, .8, .6, .4, .3, .2])
    col = np.array([0.90, 0.88, 0.81])[None, None] * (0.88 + 0.16 * n)[..., None]
    st = streaks(size, 24, 6)
    col *= (0.94 + 0.10 * st)[..., None]
    patch = fbm(size, (3, 6), [1, .6])
    col *= (1 - 0.14 * np.clip((patch - 0.55) * 4, 0, 1))[..., None]          # old damp / smoke bloom
    sp = rng.random((size, size))
    chips = (sp > 0.9992)
    col[chips] = np.array([0.52, 0.5, 0.46])                                  # wash chipped to stone
    col[sp < 0.0006] = np.array([0.99, 0.98, 0.94])                           # salt crystals
    v = np.linspace(0, 1, size)[:, None]
    damp = np.clip((v - 0.78) / 0.22, 0, 1) ** 1.3                            # bottom 22% of the image
    col = col * (1 - 0.30 * damp[..., None]) * (1 - 0.1 * damp[..., None] * np.array([1.0, 0.2, 1.0]))
    # Right-hand strip (u > 0.82): wash weathered back to bare rubble, for the odd stone that has lost its coat.
    x0 = int(size * 0.82)
    rock = fbm(size, (3, 6, 12, 24, 64), [1, .8, .6, .4, .3])[:, x0:]
    stone = np.array([0.50, 0.47, 0.42])[None, None] * (0.75 + 0.5 * rock)[..., None]
    left = np.clip((fbm(size, (4, 9, 20), [1, .6, .4])[:, x0:] - 0.55) * 5, 0, 1)[..., None]
    col[:, x0:] = stone * (1 - left) + col[:, x0:] * left                           # patches of wash still clinging on
    col = np.asarray(Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), dtype=np.float32) / 255.0
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); dd = ImageDraw.Draw(im)
    for _ in range(14):                                                       # hairline cracks
        x0, y0 = rnd.randint(0, size - 1), rnd.randint(0, int(size * 0.7))
        pts = [(x0, y0)]
        for _k in range(rnd.randint(6, 14)):
            x0 += rnd.randint(-6, 6); y0 += rnd.randint(5, 14); pts.append((x0, y0))
        dd.line(pts, fill=(172, 166, 152), width=1)
    save_img(path, np.asarray(im, dtype=np.float32) / 255.0)

def save_flag(path, size=1024):
    """Cool blue-grey granite for flagstones and dressed stone: soft mottling, a little fine grain, no popcorn."""
    n = fbm(size, (2, 4, 8, 16, 32, 96), [1, .8, .6, .4, .3, .25])
    col = np.array([0.42, 0.42, 0.41])[None, None] + np.array([0.19, 0.18, 0.16])[None, None] * n[..., None]
    vein = fbm(size, (3, 7), [1, .5])
    col *= (1 - 0.10 * np.clip((vein - 0.6) * 4, 0, 1))[..., None]
    col *= (0.96 + 0.08 * streaks(size, 40, 40))[..., None]
    r = rng.random((size, size))
    col[r > 0.9975] = np.array([0.2, 0.2, 0.21])
    col[r < 0.0020] = np.array([0.66, 0.65, 0.64])
    col = np.asarray(Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32) / 255.0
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

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wash", "flag", "mortar", "ceiling", "beam", "paint", "plaster")}
save_wash(TEX["wash"]); save_flag(TEX["flag"]); save_planks(TEX["ceiling"])
K.tex_noise(TEX["mortar"], (0.46, 0.44, 0.40), (0.60, 0.58, 0.52), size=256, specks=0.01, speck_col=(0.3, 0.3, 0.28))
K.tex_wood(TEX["beam"], (0.20, 0.15, 0.11), (0.30, 0.23, 0.17), 5, scuff=0.08, worn=(0.40, 0.32, 0.24))
K.tex_noise(TEX["paint"], (0.80, 0.78, 0.72), (0.92, 0.90, 0.84))
K.tex_noise(TEX["plaster"], (0.84, 0.82, 0.76), (0.94, 0.92, 0.86), scales=(2, 4, 8, 16), weights=[1, .6, .4, .2])
M_WASH = mat_image("WhitewashedStone", TEX["wash"], 0.92)
M_MORTAR = mat_image("Mortar", TEX["mortar"], 0.95)
M_FLAG = mat_image("Flagstone", TEX["flag"], 0.8)
M_GRANITE = mat_image("DressedGranite", TEX["flag"], 0.8)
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

def solid_into(dst, builder):
    """Build a closed solid in a scratch bmesh with `builder`, map it to window space, copy it into dst."""
    b = bmesh.new(); builder(b); to_win(b)
    m = {v: dst.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        dst.faces.new([m[v] for v in f.verts])
    b.free()

def split_span(a_start, span, wmin, wmax):
    """Random widths in [wmin, wmax] filling `span` exactly -> [(a0, a1), ...]."""
    ws = []
    while sum(ws) < span:
        ws.append(rnd.uniform(wmin, wmax))
    if len(ws) > 1 and sum(ws) - span > ws[-1] * 0.6:
        ws.pop()
    k = span / sum(ws)
    out, a = [], a_start
    for w in ws:
        out.append((a, a + w * k)); a += w * k
    return out

# ---------------------------------------------------------------- wall: mortar wall + stone courses
WY0, WY1 = 1.15, 2.45                           # window opening at the room face
def split_h(y0, y1, n):
    w = [rnd.uniform(0.75, 1.3) for _ in range(n)]
    out, y = [y0], y0
    for x in w[:-1]:
        y += (y1 - y0) * x / sum(w); out.append(y)
    return out
COURSES = (split_h(PLINTH, WY0, 3) + [WY0 + i * (WY1 - WY0) / 5 for i in range(5)] + split_h(WY1, H - 0.18, 2) + [H - 0.18])
RB = R + 0.022                                   # mortar plane: stones stand proud of it
HOLE = (WK - 1, WK)

bm = bmesh.new()
COURSES = [0.0] + COURSES                         # mortar backs the plinth blocks too
JB, JT = COURSES.index(WY0), COURSES.index(WY1)
ring = [[bm.verts.new((RB * math.cos(2 * math.pi * k / NSEG), y, RB * math.sin(2 * math.pi * k / NSEG)))
         for y in COURSES] for k in range(NSEG)]
for k in range(NSEG):
    for j in range(len(COURSES) - 1):
        if k in HOLE and JB <= j < JT:
            continue
        a, b = ring[k][j], ring[(k + 1) % NSEG][j]
        c, d = ring[(k + 1) % NSEG][j + 1], ring[k][j + 1]
        u0, u1 = 6.0 * k / NSEG, 6.0 * (k + 1) / NSEG
        face(bm, [a, b, c, d], [(u0, COURSES[j]), (u1, COURSES[j]), (u1, COURSES[j + 1]), (u0, COURSES[j + 1])], (0, COURSES[j], 0))
ringco = [[tuple(v.co) for v in col] for col in ring]       # the bmesh is freed by finish_open
finish_open("Mortar", bm, M_MORTAR)

A_HOLE0 = 2 * math.pi * (WK - 1) / NSEG
A_HOLE1 = 2 * math.pi * (WK + 1) / NSEG
GAP = 0.009                                      # mortar joint half-width, metres

def add_stone(bm, a0, a1, y0, y1, relief, patch, base=RB, wavy=True):
    g = GAP / R
    a0 += g; a1 -= g; y0 += GAP; y1 -= GAP
    jy = [rnd.uniform(-0.012, 0.012) if wavy else 0.0 for _ in range(4)]       # uneven, hand-laid course lines
    am, ym = (a0 + a1) / 2, (y0 + y1) / 2
    am += rnd.uniform(-0.12, 0.12) * (a1 - a0); ym += rnd.uniform(-0.12, 0.12) * (y1 - y0)
    cols, rows = (a0, am, a1), (y0, ym, y1)
    vs = []
    for j, y in enumerate(rows):
        row = []
        for i, a in enumerate(cols):
            if i != 1 and j != 1:
                y = rows[j] + jy[(j // 2) * 2 + i // 2]
            if i == 1 and j == 1:   r = base - relief
            elif i == 1 or j == 1:  r = base - relief * rnd.uniform(0.38, 0.55)
            else:                   r = base - relief * rnd.uniform(0.0, 0.18)   # chipped, uneven corners
            row.append(bm.verts.new((r * math.cos(a), y, r * math.sin(a))))
        vs.append(row)
    u0, v0, du, dv = patch
    uvs = [[(u0 + du * i / 2, v0 + dv * j / 2) for i in range(3)] for j in range(3)]
    for j in range(2):
        for i in range(2):
            face(bm, [vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]],
                 [uvs[j][i], uvs[j][i + 1], uvs[j + 1][i + 1], uvs[j + 1][i]], (0, rows[0], 0))

sb = bmesh.new()
pb = bmesh.new()                                  # plinth: one course of big granite blocks, standing 0.05 proud
for (a0, a1) in split_span(rnd.uniform(0, 6.28), 2 * math.pi, 0.35 / R, 0.9 / R):
    add_stone(pb, a0, a1, 0.0, PLINTH, rnd.uniform(0.012, 0.03), (rnd.uniform(0, 0.75), rnd.uniform(0, 0.75), 0.2, 0.15), base=R - 0.03, wavy=False)
finish_open("Plinth", pb, M_GRANITE)
for j in range(1, len(COURSES) - 1):
    y0, y1 = COURSES[j], COURSES[j + 1]
    inside = JB <= j < JT
    if inside:
        runs = split_span(A_HOLE1, 2 * math.pi - (A_HOLE1 - A_HOLE0), 0.22 / R, 0.95 / R)
    else:
        runs = split_span(rnd.uniform(0, 6.28), 2 * math.pi, 0.22 / R, 0.95 / R)
    for (a0, a1) in runs:
        relief = rnd.uniform(0.02, 0.065) if (y1 - y0) > 0.2 else rnd.uniform(0.018, 0.04)
        at_hole = inside and (abs(a0 - A_HOLE1) < 1e-6 or abs(a1 - (A_HOLE0 + 2 * math.pi)) < 1e-6)
        if j == 1:   v0 = rnd.uniform(0.0, 0.1)                       # damp foot: bottom of the texture
        elif j == 2: v0 = rnd.uniform(0.1, 0.25)
        else:        v0 = rnd.uniform(0.3, 0.85)
        if j >= 3 and rnd.random() < 0.13:                               # wash gone, bare rubble showing
            patch = (0.83, rnd.uniform(0.35, 0.85), 0.16, 0.11)
        else:
            patch = (rnd.uniform(0.0, 0.62), v0, 0.18, 0.11)
        add_stone(sb, a0, a1, y0, y1, relief, patch, wavy=not at_hole)
finish_open("Stones", sb, M_WASH)

# Splayed reveal: from the mortar-plane hole edge back to a flat glazing plane (plaster).
DEPTH = 0.85                                     # a real tower wall is nearly a metre thick
BW, BY0, BY1 = 0.24, 1.30, 2.30
def yb(j):
    return BY0 + (COURSES[j] - WY0) / (WY1 - WY0) * (BY1 - BY0)
bm = bmesh.new()
rg = [[bm.verts.new(c) for c in ringco[k]] for k in (WK - 1, WK, WK + 1)]            # copies of the three edge columns
Lb = {j: bm.verts.new(wp(-BW, yb(j), DEPTH)) for j in range(JB, JT + 1)}
Rb = {j: bm.verts.new(wp(BW, yb(j), DEPTH)) for j in range(JB, JT + 1)}
Bm, Tm = bm.verts.new(wp(0, BY0, DEPTH)), bm.verts.new(wp(0, BY1, DEPTH))
TO = wp(0, 1.8, 0.1)
def rv(vs):
    face(bm, vs, [(0.30, 0.50), (0.34, 0.50), (0.34, 0.54), (0.30, 0.54)], TO)
for j in range(JB, JT):
    rv([rg[2][j], rg[2][j + 1], Lb[j + 1], Lb[j]])
    rv([rg[0][j], rg[0][j + 1], Rb[j + 1], Rb[j]])
rv([rg[0][JB], rg[1][JB], Bm, Rb[JB]]); rv([rg[1][JB], rg[2][JB], Lb[JB], Bm])
rv([rg[0][JT], rg[1][JT], Tm, Rb[JT]]); rv([rg[1][JT], rg[2][JT], Lb[JT], Tm])
finish_open("Reveal", bm, M_PLASTER)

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
    bmesh.ops.reverse_faces(b, faces=b.faces)
    finish_open(name, b, mat)

revolve_open("Cove", [(R, H - 0.18), (R - 0.02, H - 0.12), (R - 0.07, H - 0.05), (R - 0.10, H)], M_PLASTER, 1.0)

# ---------------------------------------------------------------- floor: grout disc + flags laid in running bond
bm = bmesh.new()
c = bm.verts.new((0, -0.014, 0))
rim = [bm.verts.new(((R + 0.02) * math.cos(2 * math.pi * k / NSEG), -0.014, (R + 0.02) * math.sin(2 * math.pi * k / NSEG))) for k in range(NSEG)]
for k in range(NSEG):
    pts = (c, rim[k], rim[(k + 1) % NSEG])
    face(bm, list(pts), [(0.5 + p.co.x * 0.4, 0.5 + p.co.z * 0.4) for p in pts], (0, 1, 0))
finish_open("Grout", bm, M_MORTAR)

fb = bmesh.new()
def clip(x, z):
    r = math.hypot(x, z)
    k = min(1.0, (R + 0.005) / r) if r > 0 else 1.0
    return x * k, z * k
y = -R - 0.2
while y < R + 0.2:
    hgt = rnd.uniform(0.40, 0.52)
    x = -R - rnd.uniform(0, 0.7)
    while x < R + 0.2:
        w = rnd.uniform(0.50, 0.80)
        cx, cz = x + w / 2, y + hgt / 2
        if math.hypot(cx, cz) < R + 0.12:
            x0, x1, z0, z1 = x + 0.012, x + w - 0.012, y + 0.012, y + hgt - 0.012
            xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
            dome = rnd.uniform(0.007, 0.014)
            tilt = rnd.uniform(-0.003, 0.003)
            vs = []
            for jj, zz in enumerate((z0, zm, z1)):
                row = []
                for ii, xx in enumerate((x0, xm, x1)):
                    h = -0.010 + (0.010 + dome if (ii == 1 and jj == 1) else (0.008 if (ii == 1 or jj == 1) else 0.0))
                    h += tilt * (ii - 1)
                    px, pz = clip(xx, zz)
                    row.append(fb.verts.new((px, h, pz)))
                vs.append(row)
            pu, pv = rnd.uniform(0, 0.78), rnd.uniform(0, 0.78)
            uvs = [[(pu + 0.22 * i / 2, pv + 0.22 * j / 2) for i in range(3)] for j in range(3)]
            for j in range(2):
                for i in range(2):
                    q = [vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]]
                    if len({tuple(v.co) for v in q}) == 4:
                        face(fb, q, [uvs[j][i], uvs[j][i + 1], uvs[j + 1][i + 1], uvs[j + 1][i]], (0, 5, 0))
        x += w
    y += hgt
finish_open("Flags", fb, M_FLAG)

# ---------------------------------------------------------------- ceiling disc with the stairwell opening
from mathutils.geometry import tessellate_polygon
SX, SZ, SR = 1.2, -1.0, 0.85                     # stair centre (as placed in WatchRoom.tscn) and opening radius
bm = bmesh.new()
outer = [((R - 0.1) * math.cos(2 * math.pi * k / NSEG), (R - 0.1) * math.sin(2 * math.pi * k / NSEG)) for k in range(NSEG)]
inner = [(SX + SR * math.cos(2 * math.pi * k / 24), SZ + SR * math.sin(2 * math.pi * k / 24)) for k in range(24)]
tris = tessellate_polygon([[Vector((x, z, 0)) for x, z in outer], [Vector((x, z, 0)) for x, z in inner]])
pts = outer + inner
vv = [bm.verts.new((x, H, z)) for x, z in pts]
for t in tris:
    face(bm, [vv[i] for i in t], [(pts[i][1] * 0.5 + 0.5, pts[i][0] * 0.25) for i in t], (0, 0, 0))
finish_open("Ceiling", bm, M_CEIL)

# the shaft above: a plaster-lined well with a dark cap, so the stair disappears into it
bm = bmesh.new()
rows = (H, H + 0.7)
sv = [[bm.verts.new((SX + SR * math.cos(2 * math.pi * k / 24), y, SZ + SR * math.sin(2 * math.pi * k / 24))) for k in range(24)] for y in rows]
for k in range(24):
    k2 = (k + 1) % 24
    face(bm, [sv[0][k], sv[0][k2], sv[1][k2], sv[1][k]], [(k / 6, 0), ((k + 1) / 6, 0), ((k + 1) / 6, 0.4), (k / 6, 0.4)], (SX, H + 0.3, SZ))
cap = [bm.verts.new((SX + SR * math.cos(2 * math.pi * k / 24), H + 0.7, SZ + SR * math.sin(2 * math.pi * k / 24))) for k in range(24)]
cc = bm.verts.new((SX, H + 0.7, SZ))
for k in range(24):
    face(bm, [cc, cap[k], cap[(k + 1) % 24]], [(0.5, 0.5)] * 3, (SX, H, SZ))
finish_open("Shaft", bm, M_PLASTER)

# ---------------------------------------------------------------- beams
bm = bmesh.new()
for bz in (-1.2, 0.0, 1.2):
    half = math.sqrt(max(0.0, (R - 0.1) ** 2 - bz ** 2))
    dz = SZ - bz
    if abs(dz) < SR:                                           # this beam crosses the stairwell: stop it at the opening
        gx = math.sqrt(SR ** 2 - dz ** 2)
        x0, x1 = SX - gx, SX + gx
        box(bm, (-half - 0.05 + x0) / 2, H - 0.11, bz, x0 + half + 0.05, 0.22, 0.17)
        box(bm, (x1 + half + 0.05) / 2, H - 0.11, bz, half + 0.05 - x1, 0.22, 0.17)
    else:
        box(bm, 0, H - 0.11, bz, 2 * half + 0.1, 0.22, 0.17)
uv_box(bm, 1.2)
finish("Beams", bm, M_BEAM, bevel=0.022)

# ---------------------------------------------------------------- granite: door surround, window sill and head, beam corbels
bm = bmesh.new()
DZ = 2.42
for sx in (-1, 1):
    for i in range(6):
        w = 0.27 if i % 2 == 0 else 0.44
        box(bm, sx * (0.70 + w / 2), 0.18 + i * 0.37, DZ, w - 0.012, 0.36, 0.26)
box(bm, 0, 2.30, DZ, 1.95, 0.30, 0.26)
box(bm, 0, 2.30 + 0.20, DZ + 0.02, 0.50, 0.20, 0.26)
box(bm, 0, 0.03, DZ, 1.6, 0.06, 0.60)
solid_into(bm, lambda b: box(b, 0, WY0 - 0.02, 0.32, 1.04, 0.10, 1.22))
solid_into(bm, lambda b: box(b, 0, WY1 + 0.08, 0.40, 1.0, 0.20, 1.0))
for bz in (-1.2, 0.0, 1.2):                      # corbels under each beam end
    ex = math.sqrt(max(0.0, (R - 0.1) ** 2 - bz ** 2))
    for sx in (-1, 1):
        box(bm, sx * (ex - 0.12), H - 0.30, bz, 0.30, 0.16, 0.26)
uv_box(bm, 1.2)
finish("Granite", bm, M_GRANITE, bevel=0.008)

# ---------------------------------------------------------------- window iron stanchions in the reveal
M_IRON = mat_plain("WroughtIron", (0.07, 0.07, 0.07), 0.6, 0.3)
bi = bmesh.new()
for u in (-0.17, 0.0, 0.17):
    solid_into(bi, lambda b, u=u: box(b, u, (WY0 + WY1) / 2, 0.18, 0.02, WY1 - WY0 + 0.1, 0.02))
solid_into(bi, lambda b: box(b, 0, WY0 + 0.45, 0.18, 0.56, 0.018, 0.018))          # one cross-bar
uv_box(bi, 1.0)
finish("Stanchions", bi, M_IRON)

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
    wbox(x, (BY0 + BY1) / 2, GD, 0.025, bh, 0.04)
for t in (0.25, 0.5, 0.75):
    wbox(0, BY0 + bh * t, GD, 2 * BW, 0.022, 0.04)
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
