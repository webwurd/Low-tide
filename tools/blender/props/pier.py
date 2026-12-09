"""The pier: weathered plank deck, tarred pilings with a tidal barnacle band, cap beams, bracing, rails, ladder, bollards, lamp post.

    python tools/blender/props/pier.py -- <outdir> [font.ttf]

Origin: the island world origin (the Pier scene sits at identity and the mesh is authored in world
coordinates, like the factory pier): deck x -1.85..1.85, z 12.5 (hillside end) .. 37.0 (head), deck top y 4.7.
Pilings run from y -4.5 to the underside of the deck. Rails are 1.0 m high (collision rails stand 1.4 m).
The tide-gauge numerals and the dock light are separate nodes in Pier.tscn, so the east pilings at the gauge
stations carry only the painted white bands. The lamp bulb is an emissive material ("Bulb").
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Vector, Image, ImageDraw, ImageFilter, np, fbm,
                      tube, box, finish, mat_image, mat_plain, mat_glow)

OUT, FONT = K.args()
K.begin(OUT, FONT)
r = random.Random(1884)

X = 1.85; Z0, Z1 = 12.5, 37.0; TOP = 4.7; LEN = Z1 - Z0; CZ = (Z0 + Z1) / 2
PLANK_T = 0.07

# ---------------------------------------------------------------- textures
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("deck", "post", "piling", "rust")}

def deck_atlas(path):
    """Four plank types side by side (each 256 px wide, grain runs down the image = along the plank).
    Nails at the three stringers are painted in: v = (x + 1.85) / 3.7."""
    tmp = []
    tones = [((0.22, 0.22, 0.21), (0.40, 0.39, 0.37)), ((0.20, 0.21, 0.21), (0.37, 0.38, 0.38)),
             ((0.25, 0.23, 0.20), (0.42, 0.39, 0.34)), ((0.19, 0.20, 0.20), (0.35, 0.37, 0.37))]
    for i, (d, l) in enumerate(tones):
        p = os.path.join(OUT, f"_p{i}.png")
        K.tex_wood(p, d, l, 14 + 4 * i, scuff=0.10, worn=(0.62, 0.6, 0.55))
        tmp.append(Image.open(p).convert("RGB").resize((256, 512), Image.BICUBIC))
    atlas = Image.new("RGB", (1024, 512))
    for i, im in enumerate(tmp):
        atlas.paste(im, (i * 256, 0))
    a = np.asarray(atlas, np.float32) / 255.0
    n = fbm(512, (3, 6, 12, 24), [1, .7, .5, .3])[:, :1] # not used directly, keep rng stream stable
    big = fbm(1024, (4, 8, 16, 32, 64), [1, .8, .6, .4, .2])[:512, :]
    a *= (0.88 + 0.22 * big)[..., None]
    # Dark grime in the seams (left/right edge of each plank) and at the ends.
    xs = (np.arange(1024) % 256) / 256.0
    edge = np.clip(np.minimum(xs, 1 - xs) / 0.07, 0, 1)
    a *= (0.62 + 0.38 * edge)[None, :, None]
    # Salt-white and green-grey wash toward the ends (splash) and rust bleed at nails.
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for slot in range(4):
        for vx in (-1.45, 0.0, 1.45):
            v = (vx + 1.85) / 3.7
            y = int((1 - v) * 512)
            for ux in (0.22, 0.78):
                cx = slot * 256 + int(ux * 256)
                d.ellipse((cx - 4, y - 4, cx + 4, y + 4), fill=(52, 44, 40))
                for k in range(26):        # rust streak running down the grain
                    t = k / 26.0
                    c = int(120 - 70 * t)
                    d.line((cx, y + 3 + k, cx, y + 4 + k), fill=(c, int(c * 0.55), int(c * 0.35)), width=2)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(path)

YB, YT = -4.5, 5.7
def piling_tex(path):
    """Mapped over y YB..YT (v 0 at the bottom). Dry silver wood above the tide, clumpy barnacle crust, then weed."""
    W, H = 512, 1024
    n_u = fbm(H, (2, 4, 8))[:, :W]
    grain = np.sin((np.linspace(0, 1, W)[None, :] * 22 + n_u * 2.0) * math.pi) * 0.5 + 0.5
    hi = fbm(H, (16, 32, 64, 128), [1, .8, .5, .3])[:, :W]
    y = np.linspace(YT, YB, H)[:, None] * np.ones((1, W))
    k = (0.5 * grain + 0.5 * hi)[..., None]
    dry = np.array([0.26, 0.26, 0.24]) + (np.array([0.44, 0.43, 0.40]) - np.array([0.26, 0.26, 0.24])) * k
    wet = np.array([0.11, 0.10, 0.09]) + (np.array([0.22, 0.20, 0.17]) - np.array([0.11, 0.10, 0.09])) * k
    t = np.clip((4.3 - y) / 0.7, 0, 1)[..., None]
    col = dry * (1 - t) + wet * t
    clump = fbm(H, (10, 20, 40, 80), [1, .8, .6, .4])[:, :W]
    crust = (clump > 0.60) & (y < 3.7) & (y > 0.3)
    shade = (0.75 + 0.25 * fbm(H, (64, 128), [1, .5])[:, :W])[..., None]
    col = np.where(crust[..., None], np.array([0.50, 0.50, 0.46]) * shade, col)
    wv = (0.6 + 0.8 * fbm(H, (8, 24, 64))[:, :W])[..., None]
    col = np.where((y < 0.5)[..., None], np.array([0.08, 0.14, 0.09]) * wv, col)
    col = col + (np.exp(-((y - 4.1) / 0.1) ** 2) * 0.05)[..., None]
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

deck_atlas(TEX["deck"])
piling_tex(TEX["piling"])
def timber_tex(path, dark, light, size=512):
    """Silvered timber: fine grain running down the image, pale salt streaks, a few dark weather checks."""
    n_low = fbm(size, (2, 3, 5)); n_hi = fbm(size, (48, 96, 192), [1, .6, .35])
    xs = np.linspace(0, 1, size, dtype=np.float32)[None, :].repeat(size, 0)
    g = np.sin((xs * 22.0 + n_low * 2.5) * math.pi) * 0.5 + 0.5
    g = g * 0.4 + n_hi * 0.6
    col = np.array(dark) + (np.array(light) - np.array(dark)) * g[..., None]
    salt = fbm(size, (4, 12, 40), [1, .6, .3])
    col = col * (0.85 + 0.3 * salt[..., None])
    checks = (fbm(size, (96, 192), [1, .6]) > 0.8) & (xs % 0.25 < 0.02)
    col[checks] *= 0.55
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
timber_tex(TEX["post"], (0.22, 0.22, 0.21), (0.40, 0.40, 0.38))
K.tex_noise(TEX["rust"], (0.13, 0.09, 0.07), (0.30, 0.18, 0.12), (4, 8, 24, 64), [1, .8, .5, .3], specks=0.01, speck_col=(0.08, 0.06, 0.05))

M_DECK = mat_image("Deck", TEX["deck"], 0.88)
M_PILING = mat_image("Piling", TEX["piling"], 0.92)
M_POST = mat_image("RailWood", TEX["post"], 0.88)
M_IRON = mat_image("RustedIron", TEX["rust"], 0.65, 0.35)
M_ROPE = mat_plain("Rope", (0.30, 0.25, 0.17), 0.97, 0.0)
M_GAUGE = mat_plain("GaugePaint", (0.78, 0.76, 0.68), 0.85, 0.0)
M_NEW = mat_plain("NewPlank", (0.33, 0.28, 0.22), 0.85, 0.0)
M_BULB = mat_glow("Bulb", (1.0, 0.81, 0.54), 4.0)
M_LAMP = mat_plain("LampBlack", (0.10, 0.10, 0.10), 0.5, 0.6)

# ---------------------------------------------------------------- helpers
def timber(bm, m, size):
    """Cube with transform m (unit cube -> member); UVs run the grain along the member's longest axis."""
    verts = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]
    inv = m.inverted()
    uv = bm.loops.layers.uv.verify()
    long_ax = max(range(3), key=lambda i: size[i])
    off = r.random()
    for f in {f for v in verts for f in v.link_faces}:
        for l in f.loops:
            c = inv @ l.vert.co
            ax = max(range(3), key=lambda i: abs((inv.to_3x3() @ f.normal)[i]))
            if ax == long_ax:                     # end grain: use the two short axes
                o = [i for i in range(3) if i != long_ax]
                l[uv].uv = (c[o[0]] * size[o[0]] * 2.5 + off, c[o[1]] * size[o[1]] * 2.5)
            else:
                o = [i for i in range(3) if i != long_ax and i != ax][0]
                l[uv].uv = (c[o] * size[o] * 2.5 + off, c[long_ax] * size[long_ax] * 0.9 + off)
    return verts

def rbox(bm, cx, cy, cz, sx, sy, sz, yaw=0.0, roll=0.0, pitch=0.0):
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(roll, 4, "Z") @ Matrix.Rotation(pitch, 4, "X") @ Matrix.Diagonal((sx, sy, sz, 1.0))
    return timber(bm, m, (sx, sy, sz))

def beam_between(bm, a, b, w, h):
    """Square beam from point a to b (used for bracing)."""
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    up = Vector((0, 0, 1)) if abs(d.normalized().z) < 0.9 else Vector((1, 0, 0))
    z = d.normalized(); x = up.cross(z).normalized(); y = z.cross(x)
    m = Matrix((x * w, y * h, z * L)).transposed().to_4x4()
    m.translation = (a + b) / 2
    timber(bm, m, (w, h, L))

def uv_plank(faces_verts, slot, flip):
    """Plank UVs: u across the plank within its atlas slot, v along its length (x), so nails line up."""
    uvl = bm.loops.layers.uv.verify()
    return uvl

def uv_world_box(bm, scale):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            u, v = (p.z, p.y) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
            l[uv].uv = (u * scale, v * scale)

# ---------------------------------------------------------------- deck planks
bm = bmesh.new()
bm_new = bmesh.new()
uvl = bm.loops.layers.uv.verify(); uvn = bm_new.loops.layers.uv.verify()
z = Z0 + 0.10
new_at = {r.randrange(8, 100) for _ in range(3)}
i = 0
while z < Z1 - 0.1:
    w = 0.21 + r.uniform(-0.015, 0.012)
    xj = r.uniform(-0.03, 0.03)
    L = 2 * X + r.uniform(-0.04, 0.06)
    use_new = i in new_at
    tgt, tl = (bm_new, uvn) if use_new else (bm, uvl)
    top = TOP - PLANK_T / 2 + r.uniform(-0.004, 0.004)
    verts = rbox(tgt, xj, top, z, L, PLANK_T, w, yaw=r.uniform(-0.012, 0.012), roll=r.uniform(-0.008, 0.008))
    slot = r.randrange(4); flip = r.random() < 0.5
    for f in {f for v in verts for f in v.link_faces}:
        for l in f.loops:
            p = l.vert.co
            vv = (p.x - xj + L / 2) / L if abs(f.normal.y) > 0.5 else (p.x - xj + L / 2) / L
            if flip: vv = 1 - vv
            uu = (p.z - (z - w / 2)) / w
            l[tl].uv = ((slot + min(max(uu, 0), 1)) / 4.0, vv)
    z += w + 0.032 + r.uniform(0, 0.008)
    i += 1
finish("Deck", bm, M_DECK)
finish("NewPlanks", bm_new, M_NEW)

# ---------------------------------------------------------------- substructure: stringers, rub rails, cap beams, bracing
bm = bmesh.new()
for sx in (-1.45, 0.0, 1.45):
    rbox(bm, sx, TOP - PLANK_T - 0.11, CZ, 0.14, 0.22, LEN + 0.06)
for sx in (-1, 1):      # rub rail along each edge
    rbox(bm, sx * (X + 0.02), TOP - 0.17, CZ, 0.05, 0.22, LEN + 0.08)
PZ = [Z0 + 3.0 + 3.6 * k for k in range(7) if Z0 + 3.0 + 3.6 * k <= Z1 - 0.05]
for pz in PZ:
    rbox(bm, 0, TOP - PLANK_T - 0.33, pz, 3.5, 0.18, 0.2)     # cap beam across the pilings
    for sgn in (1, -1):                                       # X-bracing under the beam
        beam_between(bm, (-1.5, TOP - 0.7, pz + sgn * 0.17), (1.5, TOP - 2.9, pz - sgn * 0.17), 0.09, 0.15)
finish("Frame", bm, M_POST)

# ---------------------------------------------------------------- pilings
def piling(bm, cx, cz, top_y, rad=0.2):
    """Octagonal hewn log: slight taper and wobble, flat top. Mapped over y -4.5..5 for the tidal texture."""
    ys = [YB, 0.0, 4.2, top_y]
    seg = 8
    rings = []
    ph = r.uniform(0, 6.28)
    for j, y in enumerate(ys):
        rr = rad * (1.05 - 0.07 * (y + 4.5) / 9.5) * (1 + r.uniform(-0.03, 0.03))
        ring = []
        for k in range(seg):
            a = ph + 2 * math.pi * k / seg
            ring.append(bm.verts.new((cx + rr * math.cos(a), y, cz + rr * math.sin(a))))
        rings.append(ring)
    uv = bm.loops.layers.uv.verify()
    for ja, jb in zip(range(len(rings)), range(1, len(rings))):
        for k in range(seg):
            k2 = (k + 1) % seg
            f = bm.faces.new((rings[ja][k], rings[jb][k], rings[jb][k2], rings[ja][k2]))
            us = (k * 2.0 / seg, k * 2.0 / seg, (k + 1) * 2.0 / seg, (k + 1) * 2.0 / seg)
            for l, u in zip(f.loops, us):
                l[uv].uv = (u, (l.vert.co.y - YB) / (YT - YB))
    top = bm.faces.new(rings[-1][::-1])
    for l in top.loops:
        l[uv].uv = (0.5, 1.0)

PX = 1.66          # outer piling / rail line
bm = bmesh.new()
for pz in PZ:
    for px in (-PX, PX):
        piling(bm, px + r.uniform(-0.015, 0.015), pz + r.uniform(-0.015, 0.015), TOP + 0.97)
finish("Pilings", bm, M_PILING)

# Painted tide-gauge bands on the east pilings at the gauge stations (z > Z0 + 12).
bm = bmesh.new()
for pz in PZ:
    if pz > Z0 + 12.0:
        for i in range(0, 10):
            hgt = i * 0.5; th = 0.05 if i % 2 == 1 else 0.09
            for k in range(8):
                a0 = 2 * math.pi * k / 8; a1 = 2 * math.pi * (k + 1) / 8
                rr = 0.208
                p = lambda a, y: bm.verts.new((PX + rr * math.cos(a), y, pz + rr * math.sin(a)))
                bm.faces.new((p(a0, hgt), p(a0, hgt + th), p(a1, hgt + th), p(a1, hgt)))
finish("GaugeBands", bm, M_GAUGE)

# ---------------------------------------------------------------- rails
bm = bmesh.new()
for pz in (Z0 + 0.3, Z0 + 1.65) + tuple(p + 1.8 for p in PZ[:-1]) + (Z1 - 0.06,) + ((PZ[-1] + 1.8,) if PZ[-1] + 1.8 < Z1 - 0.3 else ()):
    for sx in (-PX, PX):
        rbox(bm, sx + r.uniform(-0.01, 0.01), TOP + 0.5, pz, 0.11, 1.0, 0.11, roll=r.uniform(-0.015, 0.015), pitch=r.uniform(-0.01, 0.01))
for sx in (-PX, PX):
    rbox(bm, sx, TOP + 1.0, CZ, 0.12, 0.07, LEN - 0.1, roll=r.uniform(-0.01, 0.01))
    rbox(bm, sx, TOP + 0.55, CZ, 0.05, 0.05, LEN - 0.1)
rbox(bm, 0, TOP + 1.0, Z1 - 0.06, 2 * PX, 0.07, 0.1)
rbox(bm, 0, TOP + 0.55, Z1 - 0.06, 2 * PX, 0.05, 0.05)
finish("Rails", bm, M_POST)

# ---------------------------------------------------------------- ironwork: bollards, ladder, lamp
bm = bmesh.new()
def bollard(cx, cz):
    prof = [(0.17, 0.0), (0.14, 0.12), (0.12, 0.30), (0.19, 0.36), (0.20, 0.43), (0.12, 0.46)]
    seg = 12
    rings = [[bm.verts.new((cx + rr * math.cos(2 * math.pi * k / seg), TOP + y, cz + rr * math.sin(2 * math.pi * k / seg))) for k in range(seg)] for rr, y in prof]
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[k], b[(k + 1) % seg], b[k]) if False else (a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(rings[-1][::-1])
for bx in (-1.15, 1.15):
    bollard(bx, Z1 - 0.9)
# Ladder on the head, bolted to the east end of the deck face.
for lx in (0.55, 1.05):
    box(bm, lx, TOP - 2.45, Z1 + 0.13, 0.05, 5.3, 0.05)
for k in range(14):
    box(bm, 0.8, TOP - 0.25 - k * 0.37, Z1 + 0.13, 0.5, 0.04, 0.04)
# Lamp post: iron arm and shade, wooden post is in the frame group below.
box(bm, -1.62, TOP + 2.18, Z1 - 0.17, 0.05, 0.05, 0.42)
uv_world_box(bm, 2.0)
finish("Ironwork", bm, M_IRON)

bm = bmesh.new()
rbox(bm, -1.62, TOP + 1.15, Z1 - 0.35, 0.14, 2.3, 0.14)
finish("LampPost", bm, M_POST)
bm = bmesh.new()
seg = 8
for y0, y1, r0, r1 in ((TOP + 1.72, TOP + 2.06, 0.11, 0.13), (TOP + 2.06, TOP + 2.14, 0.13, 0.0)):
    ring0 = [bm.verts.new((-1.62 + r0 * math.cos(2 * math.pi * k / seg), y0, Z1 + 0.02 + r0 * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
    if r1 == 0:
        apex = bm.verts.new((-1.62, y1, Z1 + 0.02))
        for k in range(seg): bm.faces.new((ring0[k], ring0[(k + 1) % seg], apex))
    else:
        ring1 = [bm.verts.new((-1.62 + r1 * math.cos(2 * math.pi * k / seg), y1, Z1 + 0.02 + r1 * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
        for k in range(seg): bm.faces.new((ring0[k], ring0[(k + 1) % seg], ring1[(k + 1) % seg], ring1[k]))
finish("LampShade", bm, M_LAMP)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.08, matrix=Matrix.Translation((-1.62, TOP + 1.88, Z1 + 0.02)))
finish("LampBulb", bm, M_BULB, smooth=True)

# ---------------------------------------------------------------- rope coil
bm = bmesh.new()
pts = []
for k in range(100):
    a = k * 0.36; rr = 0.13 + k * 0.0032
    pts.append((0.75 + math.cos(a) * rr, TOP + 0.03 + (k // 33) * 0.045, Z1 - 2.2 + math.sin(a) * rr))
tube(bm, pts, 0.026, 5)
finish("RopeCoil", bm, M_ROPE, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("pier")
