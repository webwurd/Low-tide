"""The keeper's cottage room shell (replaces the factory 'cottage_room').

    python tools/blender/props/cottage_room.py -- <outdir> [font.ttf]

Interior 8 x 3 x 6 m, floor top at y 0, centred on x and z, door wall on +Z, like the factory shell, so every
prop, light, spawn marker and collider in interior_assets.gd stays where it is. What is new:
  - plank floor running along X, boards with gaps, staggered butt joints, a little warp
  - 0.3 m walls with real window openings (deep plaster reveals) at the three window positions
  - 6-over-6 sash windows with casings, stools, aprons, sash locks; the live sky behind them
    is the game's own window_view material ("project_window_view", see PropLoader)
  - sage tongue-and-groove wainscot with a chair rail and skirting, plaster above
  - tongue-and-groove ceiling, hewn beams every 1.3 m, an iron flue collar over the stove
  - a framed chart above the radio desk and a framed print on the log-desk wall
Lighting is not touched here (another session owns the light pass).
"""
import math, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, ImageFont, np, fbm,
                      lathe, tube, box, cyl, torus, uv_box, finish, mat_image, mat_plain)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf"); SANS = os.path.join(ASSETS, "WorkSans.ttf")
K.begin(OUT, SERIF)
rng = K.rng
rnd = random.Random(1998)
HX, HZ, HH = 4.0, 3.0, 3.0           # half width, half depth, height
T = 0.30                             # wall thickness (outward)

def font(path, size, w=None):
    f = ImageFont.truetype(path, size)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f

# ---------------------------------------------------------------- textures (sRGB, tiled by UV)
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in
       ("floor", "plaster", "wainscot", "ceiling", "beam", "paint", "chart", "print", "frame")}
K.tex_wood(TEX["floor"], (0.24, 0.19, 0.14), (0.35, 0.28, 0.21), 11, scuff=0.035, worn=(0.44, 0.36, 0.27))

def save_plaster(path, size=1024):
    n = fbm(size, (2, 4, 8, 16, 48, 96), [1, .8, .6, .4, .3, .2])
    col = np.array([0.74, 0.70, 0.60])[None, None] * (0.90 + 0.14 * n)[..., None]
    streak = fbm(size, (2, 12), [1, .5])
    col *= (1 - 0.10 * np.clip((streak - 0.55) * 4, 0, 1))[..., None]                 # old damp streaks
    sp = (rng.random((size, size)) > 0.9992); col[sp] *= 0.7
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)
save_plaster(TEX["plaster"])

def save_wainscot(path, size=1024):
    """1.1 m of vertical tongue-and-groove (10 boards), sage paint worn to wood at the foot."""
    n = fbm(size, (3, 6, 12, 32, 64), [1, .7, .5, .4, .3])
    col = np.array([0.30, 0.37, 0.31])[None, None] * (0.86 + 0.2 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    bw = size // 10
    for k in range(11):
        x = k * bw
        d.line([x, 0, x, size], fill=(36, 44, 38), width=4)
        d.line([x + 6, 0, x + 6, size], fill=(150, 160, 140), width=1)            # bead highlight
    for k in range(10):
        d.line([k * bw + bw // 2, 0, k * bw + bw // 2, size], fill=(34, 42, 36), width=1)
    a = np.asarray(img, np.float32) / 255.0
    yy = np.linspace(0, 1, size)[:, None]
    wear = fbm(size, (24, 48, 96), [1, .8, .6])
    m = ((wear + 0.35 * np.clip((yy - 0.8) * 4, 0, 1)) > 1.02)[..., None]            # small chips, more of them low down
    a = np.where(m, np.array([0.42, 0.36, 0.28])[None, None], a)
    scuff = (fbm(size, (24, 48), [1, .6]) > 0.8) & (yy > 0.85)
    a[scuff] *= 0.82
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(path)
save_wainscot(TEX["wainscot"])

def save_ceiling(path, size=1024):
    n = fbm(size, (3, 6, 12, 32, 64), [1, .7, .5, .4, .3])
    col = np.array([0.66, 0.62, 0.50])[None, None] * (0.88 + 0.16 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for k in range(9):
        y = k * size // 8
        d.line([0, y, size, y], fill=(70, 62, 48), width=3)
    a = np.asarray(img, np.float32) / 255.0
    smoke = fbm(size, (2, 3), [1, .6]); a *= (1 - 0.18 * np.clip((smoke - 0.5) * 3, 0, 1))[..., None]    # lamp smoke
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(path)
save_ceiling(TEX["ceiling"])
K.tex_wood(TEX["beam"], (0.13, 0.10, 0.08), (0.22, 0.17, 0.13), 6, scuff=0.02, worn=(0.30, 0.24, 0.18))

def save_paint(path, size=512):
    n = fbm(size, (3, 6, 12, 24, 48), [1, .7, .5, .3, .2])
    paint = np.array([0.60, 0.57, 0.48])[None, None] * (0.82 + 0.28 * n)[..., None]
    wood = np.array([0.36, 0.33, 0.29])
    mask = (fbm(size, (8, 16, 32, 64), [1, .8, .5, .3]) > 0.84)[..., None]
    Image.fromarray((np.clip(np.where(mask, wood[None, None], paint), 0, 1) * 255).astype(np.uint8)).save(path)
save_paint(TEX["paint"])
K.tex_wood(TEX["frame"], (0.16, 0.11, 0.08), (0.24, 0.18, 0.13), 8)

def save_chart(path, w=1024, h=720):
    """A framed coastal chart: pale paper, hatched land, soundings, compass rose, a title block."""
    n = fbm(1024, (3, 6, 12, 24, 64), [1, .5, .4, .3, .2])[:h, :w]
    col = np.array([0.88, 0.85, 0.72])[None, None] * (0.9 + 0.12 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(img)
    ink = (52, 46, 40); blue = (60, 88, 120)
    d.rectangle([22, 22, w - 22, h - 22], outline=ink, width=3); d.rectangle([34, 34, w - 34, h - 34], outline=ink, width=1)
    # Water tinted, then land (hatched) as soft blobs.
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rectangle([36, 36, w - 36, h - 36], fill=(120, 150, 170, 40))
    coast = [(36, 120), (150, 150), (260, 120), (340, 210), (450, 250), (520, 330), (600, 360), (700, 440), (820, 470), (930, 560), (988, 580), (988, 684), (36, 684)]
    od.polygon(coast, fill=(214, 198, 160, 255))
    img.paste(ov, (0, 0), ov); d = ImageDraw.Draw(img)
    d.line(coast + [coast[0]], fill=ink, width=3)
    for k in range(60):                                                          # hatching along the shore
        x0, y0 = rnd.randint(40, 980), rnd.randint(120, 680)
        d.line([x0, y0, x0 + 12, y0 + 12], fill=(120, 108, 90), width=1)
    d.ellipse([430, 180, 480, 212], fill=(214, 198, 160), outline=ink, width=2)    # the island
    d.text((455, 226), "Rock Light", font=font(SERIF, 26, 600), fill=ink, anchor="mm")
    for k in range(70):                                                          # soundings
        x0, y0 = rnd.randint(60, 960), rnd.randint(60, 420)
        d.text((x0, y0), str(rnd.randint(3, 38)), font=font(SANS, 14, 400), fill=blue, anchor="mm")
    cx, cy = 150, 560                                                              # compass rose
    for r_ in (62, 44):
        d.ellipse([cx - r_, cy - r_, cx + r_, cy + r_], outline=ink, width=2)
    for a_ in range(0, 360, 45):
        d.line([cx, cy, cx + 72 * math.sin(math.radians(a_)), cy - 72 * math.cos(math.radians(a_))], fill=ink, width=2 if a_ % 90 == 0 else 1)
    d.text((cx, cy - 86), "N", font=font(SERIF, 26, 700), fill=ink, anchor="mm")
    d.text((w - 240, 70), "APPROACHES TO THE ROCK", font=font(SERIF, 26, 700), fill=ink, anchor="mm")
    d.text((w - 240, 100), "soundings in fathoms at mean low water", font=font(SERIF, 20, 500), fill=ink, anchor="mm")
    img = img.filter(ImageFilter.GaussianBlur(0.4)); img.save(path)
save_chart(TEX["chart"])

def save_print(path, w=640, h=520):
    """A small framed engraving of a schooner in a swell."""
    n = fbm(1024, (3, 6, 12, 32), [1, .5, .4, .3])[:h, :w]
    col = np.array([0.84, 0.80, 0.66])[None, None] * (0.9 + 0.12 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(img)
    ink = (60, 52, 44)
    d.rectangle([40, 40, w - 40, h - 80], outline=ink, width=2)
    for y in range(300, h - 90, 9):                                             # sea hatching
        d.line([46, y, w - 46, y + rnd.randint(-3, 3)], fill=(110, 112, 110), width=1)
    d.polygon([(190, 350), (450, 350), (420, 392), (220, 392)], fill=ink)         # hull
    d.line([(320, 350), (320, 120)], fill=ink, width=4)                           # mast
    d.polygon([(326, 130), (326, 340), (440, 340)], fill=(222, 214, 190), outline=ink)   # mainsail
    d.polygon([(314, 150), (314, 340), (230, 340)], fill=(222, 214, 190), outline=ink)
    d.text((w / 2, h - 44), "The Schooner  \"Marigold\"  in a Heavy Sea", font=font(SERIF, 26, 600), fill=ink, anchor="mm")
    img = img.filter(ImageFilter.GaussianBlur(0.5)); img.save(path)
save_print(TEX["print"])

M_FLOOR = mat_image("FloorBoards", TEX["floor"], 0.6)
M_UNDER = mat_plain("Underfloor", (0.03, 0.025, 0.02), 0.95, 0.0)
M_PLASTER = mat_image("Plaster", TEX["plaster"], 0.95)
M_WAIN = mat_image("Wainscot", TEX["wainscot"], 0.6)
M_CEIL = mat_image("CeilingBoards", TEX["ceiling"], 0.9)
M_BEAM = mat_image("Beams", TEX["beam"], 0.8)
M_PAINT = mat_image("WhitePaint", TEX["paint"], 0.65)
M_RAIL = mat_image("RailWood", TEX["frame"], 0.6)
M_CHART = mat_image("Chart", TEX["chart"], 0.85)
M_PRINT = mat_image("Print", TEX["print"], 0.85)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.4, 1.0)
M_IRON = mat_plain("Iron", (0.06, 0.06, 0.06), 0.55, 0.5)
M_GLASS = mat_plain("project_glass", (0.8, 0.85, 0.9), 0.1, 0.0)
M_VIEW = mat_plain("project_window_view", (0.5, 0.6, 0.7), 0.5, 0.0)

# ---------------------------------------------------------------- wall frames
# Each wall: (u, y, d) -> world. u runs along the wall, d is depth: d = 0 on the inner face, + goes outwards.
def to_world(wall, u, y, d):
    if wall == "front": return (u, y, HZ + d)
    if wall == "back":  return (u, y, -HZ - d)
    if wall == "left":  return (-HX - d, y, u)
    return (HX + d, y, u)                                           # right

def wbox(bm, wall, u0, u1, y0, y1, d0, d1):
    a = to_world(wall, u0, y0, d0); b = to_world(wall, u1, y1, d1)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    s = (abs(b[0] - a[0]), abs(b[1] - a[1]), abs(b[2] - a[2]))
    return box(bm, c[0], c[1], c[2], *s)["verts"]

def slab(bm, wall, u0, u1, y0, y1, d0, d1):
    """A thin box whose UVs follow the wall (u along it, v up): glass, the window view, framed pictures."""
    verts = wbox(bm, wall, u0, u1, y0, y1, d0, d1)
    layer = bm.loops.layers.uv.verify()
    faces = {f for v in verts for f in v.link_faces}
    for f in faces:
        for l in f.loops:
            p = l.vert.co
            u = p.x if wall in ("front", "back") else p.z
            l[layer].uv = ((u - u0) / (u1 - u0), 1.0 - (p.y - y0) / (y1 - y0))

SPAN = {"front": (-HX, HX), "back": (-HX, HX), "left": (-HZ, HZ), "right": (-HZ, HZ)}
WINDOWS = {"front": [(-1.6, 1.65)], "back": [], "left": [(-1.2, 1.65)], "right": [(1.9, 1.65)]}   # (centre u, centre y)
WW, WH = 0.9, 1.1

def wall_plaster(bm, wall):
    """The plaster wall above the wainscot, cut round its windows (rectangles around each opening)."""
    u_lo, u_hi = SPAN[wall]
    wins = sorted(WINDOWS[wall])
    cuts = [u_lo]
    for (uc, yc) in wins:
        cuts += [uc - WW / 2, uc + WW / 2]
    cuts.append(u_hi)
    # Full-height strips between windows; above and below at the windows.
    for i in range(0, len(cuts), 2):
        a, b = cuts[i], cuts[i + 1]
        if b - a > 1e-6:
            wbox(bm, wall, a, b, 0.0, HH, 0.0, T)
    for k, (uc, yc) in enumerate(wins):
        a, b = uc - WW / 2, uc + WW / 2
        wbox(bm, wall, a, b, 0.0, yc - WH / 2, 0.0, T)             # below the sill
        wbox(bm, wall, a, b, yc + WH / 2, HH, 0.0, T)              # head

def window(bm_trim, bm_sash, bm_glass, bm_view, bm_brass, wall, uc, yc):
    w, h = WW, WH
    yb, yt = yc - h / 2, yc + h / 2
    ub, ut = uc - w / 2, uc + w / 2
    # Casings on the inside face.
    wbox(bm_trim, wall, ub - 0.12, ub, yb - 0.0, yt + 0.12, -0.025, 0.0)
    wbox(bm_trim, wall, ut, ut + 0.12, yb - 0.0, yt + 0.12, -0.025, 0.0)
    wbox(bm_trim, wall, ub - 0.14, ut + 0.14, yt, yt + 0.12, -0.03, 0.0)
    wbox(bm_trim, wall, ub - 0.05, ut + 0.05, yt + 0.12, yt + 0.145, -0.05, 0.0)        # little cornice over the head
    # Stool (sill shelf) and apron below it.
    wbox(bm_trim, wall, ub - 0.14, ut + 0.14, yb - 0.035, yb, -0.085, 0.02)
    wbox(bm_trim, wall, ub - 0.08, ut + 0.08, yb - 0.125, yb - 0.035, -0.02, 0.0)
    # Sashes in the middle of the reveal, 6 over 6 with thin muntins and a sash lock.
    d0, d1 = 0.10, 0.145
    st = 0.045
    for (s0, s1) in ((yb, yb + h / 2 + 0.02), (yb + h / 2 - 0.02, yt)):
        wbox(bm_sash, wall, ub, ut, s0, s0 + st, d0, d1); wbox(bm_sash, wall, ub, ut, s1 - st, s1, d0, d1)
        wbox(bm_sash, wall, ub, ub + st, s0, s1, d0, d1); wbox(bm_sash, wall, ut - st, ut, s0, s1, d0, d1)
        mid = (ub + ut) / 2
        wbox(bm_sash, wall, mid - 0.009, mid + 0.009, s0, s1, d0 + 0.008, d1 - 0.008)
        for k in (1, 2):
            yy = s0 + (s1 - s0) * k / 3
            wbox(bm_sash, wall, ub, ut, yy - 0.009, yy + 0.009, d0 + 0.008, d1 - 0.008)
    wbox(bm_brass, wall, uc - 0.04, uc + 0.04, yc - 0.0, yc + 0.012, d0 - 0.02, d0)       # sash lock
    # Glass: one pane for the whole opening; view picture at the outer face of the wall.
    slab(bm_glass, wall, ub, ut, yb, yt, 0.12, 0.124)
    slab(bm_view, wall, ub, ut, yb, yt, T - 0.012, T - 0.008)

def quad(bm, pts, uv=False):
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    if uv:
        layer = bm.loops.layers.uv.verify()
        for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l[layer].uv = (u, v)
    return f

# ---------------------------------------------------------------- build
# Floor: boards along X, 0.18 m, staggered butt joints, tops at y 0 (a little warped, never above 0).
bm = bmesh.new()
BW = 0.18
nb = int(round(2 * HZ / BW))
for i in range(nb):
    z = -HZ + (i + 0.5) * (2 * HZ / nb)
    x = -HX
    cuts = [x]
    while cuts[-1] < HX - 0.6:
        cuts.append(cuts[-1] + rnd.uniform(1.8, 3.2))
    cuts[-1] = min(cuts[-1], HX); cuts.append(HX)
    cuts = sorted(set(round(c, 4) for c in cuts))
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 0.2: continue
        top = -rnd.uniform(0.0, 0.003)
        w = 2 * HZ / nb - 0.005
        s = len(bm.verts)
        box(bm, (a + b) / 2, top - 0.03, z, b - a - 0.004, 0.06, w)
        off = rnd.random()
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            if all(v.index >= s for v in [l.vert for l in f.loops]):
                for l in f.loops:
                    p = l.vert.co; l[uv].uv = ((p.x * 0.4 + off), (p.z * 0.4 + off * 0.7))
finish("Floor", bm, M_FLOOR)
bm = bmesh.new(); box(bm, 0, -0.14, 0, 2 * HX + 0.2, 0.18, 2 * HZ + 0.2); finish("Underfloor", bm, M_UNDER)

# Walls (plaster), wainscot, rail, skirting.
bm = bmesh.new()
for wall in ("front", "back", "left", "right"):
    wall_plaster(bm, wall)
uv_box(bm, 0.45); finish("Walls", bm, M_PLASTER)

bm = bmesh.new()
for wall in ("front", "back", "left", "right"):
    u0, u1 = SPAN[wall]
    wbox(bm, wall, u0, u1, 0.14, 1.0, -0.03, 0.0)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co
        u = p.x if abs(f.normal.z) > 0.5 else p.z
        l[uv].uv = (u / 1.1, 1.0 - (p.y - 0.14) / 0.86)
finish("Wainscot", bm, M_WAIN)

bm = bmesh.new()
for wall in ("front", "back", "left", "right"):
    u0, u1 = SPAN[wall]
    wbox(bm, wall, u0, u1, 1.0, 1.06, -0.065, 0.0)                  # chair rail
    wbox(bm, wall, u0, u1, 0.0, 0.14, -0.045, 0.0)                  # skirting
uv_box(bm, 1.5); finish("RailSkirting", bm, M_RAIL, bevel=0.004)

# Ceiling boards and beams.
bm = bmesh.new(); box(bm, 0, HH + 0.03, 0, 2 * HX, 0.06, 2 * HZ)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co; l[uv].uv = (p.x / 2.2, p.z / 2.2)
finish("Ceiling", bm, M_CEIL)
bm = bmesh.new()
bx = -HX + 0.6
while bx < HX:
    box(bm, bx, HH - 0.1, 0.0, 0.16, 0.2, 2 * HZ)
    bx += 1.3
uv_box(bm, 1.0); finish("Beams", bm, M_BEAM, bevel=0.012)
bm = bmesh.new()                                                  # iron collar where the flue meets the ceiling over the stove
s = len(bm.verts)
lathe(bm, [(0.115, 0.0), (0.17, 0.0), (0.17, 0.012), (0.12, 0.02), (0.1, 0.05), (0.1, 0.0)], 16)
for v in list(bm.verts)[s:]:
    a, b, c = v.co; v.co = (a - 3.3, HH - c, b - 2.35)
finish("FlueCollar", bm, M_IRON, smooth=True)

# Windows.
bt, bs, bg, bv, bb = (bmesh.new() for _ in range(5))
for wall, lst in WINDOWS.items():
    for (uc, yc) in lst:
        window(bt, bs, bg, bv, bb, wall, uc, yc)
uv_box(bt, 1.0); finish("WindowTrim", bt, M_PAINT, bevel=0.003)
uv_box(bs, 1.0); finish("Sashes", bs, M_PAINT)
finish("WindowGlass", bg, M_GLASS)
finish("WindowView", bv, M_VIEW)
finish("SashLocks", bb, M_BRASS)

# Wall dressing: chart above the radio desk, print above the log desk (frames with a card mount).
def framed(name, wall, uc, yc, w, h, mat, margin=0.045):
    bm = bmesh.new()
    wbox(bm, wall, uc - w / 2, uc + w / 2, yc + h / 2 - margin, yc + h / 2, -0.035, 0.0)
    wbox(bm, wall, uc - w / 2, uc + w / 2, yc - h / 2, yc - h / 2 + margin, -0.035, 0.0)
    wbox(bm, wall, uc - w / 2, uc - w / 2 + margin, yc - h / 2, yc + h / 2, -0.035, 0.0)
    wbox(bm, wall, uc + w / 2 - margin, uc + w / 2, yc - h / 2, yc + h / 2, -0.035, 0.0)
    uv_box(bm, 2.0); finish(name + "Frame", bm, M_RAIL, bevel=0.003)
    bm = bmesh.new()
    slab(bm, wall, uc - w / 2 + margin, uc + w / 2 - margin, yc - h / 2 + margin, yc + h / 2 - margin, -0.016, -0.011)
    finish(name, bm, mat)
framed("Chart", "back", 2.7, 1.95, 1.05, 0.78, M_CHART)
framed("Print", "right", 0.4, 1.75, 0.55, 0.46, M_PRINT)


# ================================================================ lived-in clutter (static, no colliders)
from prop_kit import soft_box, uv_topdown, mat_glass
CT = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("news", "papers", "coir", "rubber", "chest", "canvas")}

def save_news(path, w=512, h=640):
    n = fbm(1024, (3, 6, 12, 32, 64), [1, .5, .4, .3, .2])[:h, :w]
    col = np.array([0.80, 0.78, 0.70])[None, None] * (0.9 + 0.1 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(img)
    ink = (44, 42, 40)
    d.text((w / 2, 46), "The Coast Courier", font=font(SERIF, 52, 700), fill=ink, anchor="mm")
    d.line([20, 80, w - 20, 80], fill=ink, width=3)
    d.text((w / 2, 118), "GALE WARNING FOR THE GULF", font=font(SANS, 24, 700), fill=ink, anchor="mm")
    words = "tide wind supply boat harbour lobster catch fog horn weather schooner cove coast guard ferry storm light keeper island ledge".split()
    for col_i in range(3):
        x0 = 24 + col_i * 160
        for row in range(30):
            y = 150 + row * 15
            ln = " ".join(rnd.choice(words) for _ in range(rnd.randint(3, 5)))
            d.text((x0, y), ln, font=font(SANS, 11, 400), fill=(70, 68, 64))
    img = img.filter(ImageFilter.GaussianBlur(0.4)); img.save(path)
save_news(CT["news"])

def save_papers(path, w=512, h=640):
    n = fbm(1024, (3, 6, 12, 32), [1, .5, .4, .3])[:h, :w]
    col = np.array([0.86, 0.83, 0.72])[None, None] * (0.9 + 0.1 * n)[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(img)
    ink = (34, 40, 78)
    d.text((40, 44), "Radio check 09:00, ch. 16", font=font(SERIF, 38, 600), fill=ink)
    lines = ["Supply boat held at the quay till Thursday.", "Glass falling since dawn, 29.4.", "Lens cleaned. Weights wound 07:40.",
             "Need: lamp oil (2 gal), wicks, tea.", "Low water 07:30  0.2 m   High 13:42  4.2 m", "Mind the bar on the spring low."]
    for i, ln in enumerate(lines):
        d.text((40, 120 + i * 62), ln, font=font(SERIF, 32, 500), fill=ink)
        d.line([34, 154 + i * 62, w - 34, 154 + i * 62], fill=(190, 182, 150), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.4)); img.save(path)
save_papers(CT["papers"])
K.tex_noise(CT["coir"], (0.26, 0.20, 0.13), (0.42, 0.33, 0.21), (24, 48, 96, 128), [1, .8, .6, .4])
K.tex_noise(CT["rubber"], (0.06, 0.08, 0.07), (0.13, 0.15, 0.12), (3, 6, 12, 32, 64), [1, .6, .4, .3, .3], specks=0.004, speck_col=(0.28, 0.28, 0.24))
K.tex_wood(CT["chest"], (0.17, 0.12, 0.09), (0.26, 0.19, 0.14), 7, scuff=0.06, worn=(0.42, 0.34, 0.26))
K.tex_fabric(CT["canvas"], (0.45, 0.40, 0.28), 100, 0.14)
M_NEWS = mat_image("Newspaper", CT["news"], 0.9)
M_PAPERS = mat_image("Papers", CT["papers"], 0.9)
M_COIR = mat_image("Coir", CT["coir"], 0.98)
M_RUBBER = mat_image("BootRubber", CT["rubber"], 0.5)
M_CHEST = mat_image("ChestWood", CT["chest"], 0.7)
M_CANVAS = mat_image("Canvas", CT["canvas"], 0.97)
M_TIN = mat_plain("Tin", (0.30, 0.30, 0.28), 0.4, 0.8)
M_STEEL = mat_plain("Steel", (0.34, 0.34, 0.33), 0.45, 0.9)
M_HANDLE = mat_plain("AxeHandle", (0.30, 0.22, 0.14), 0.7, 0.0)
M_JAR = mat_glass("JarGlass", (0.75, 0.85, 0.8), 0.25)
M_SEAGLASS = mat_plain("SeaGlass", (0.25, 0.5, 0.42), 0.2, 0.0)
M_SEAGLASS2 = mat_plain("SeaGlassBlue", (0.2, 0.32, 0.55), 0.2, 0.0)
M_PENCIL2 = mat_plain("PencilYellow", (0.62, 0.52, 0.18), 0.6, 0.0)
M_ROPE = mat_plain("Rope", (0.36, 0.28, 0.17), 0.97, 0.0)
M_SOU = mat_plain("Souwester", (0.42, 0.36, 0.14), 0.45, 0.0)

def up(bm, s0, dx=0.0, dy=0.0, dz=0.0):
    """Stand a z-axis lathe up along y and place it."""
    for v in list(bm.verts)[s0:]:
        a, b, c = v.co; v.co = (a + dx, c + dy, b + dz)

def yaw(bm, s0, ang, cx, cz):
    for v in list(bm.verts)[s0:]:
        x, y, z = v.co.x - cx, v.co.y, v.co.z - cz
        v.co.x = cx + x * math.cos(ang) + z * math.sin(ang); v.co.z = cz - x * math.sin(ang) + z * math.cos(ang)

# Sea boots by the front door: one standing, one fallen over.
bm = bmesh.new()
def boot(cx, cz, ang, fallen=False):
    s = len(bm.verts)
    lathe(bm, [(0, 0.06), (0.052, 0.06), (0.056, 0.12), (0.052, 0.26), (0.06, 0.32), (0.066, 0.335), (0.052, 0.335), (0.0, 0.335)], 12)
    up(bm, s)
    s1 = len(bm.verts)
    soft_box_local(bm, 0.0, 0.035, 0.07, 0.115, 0.07, 0.27, 2, 0.03)
    box(bm, 0.0, 0.01, 0.065, 0.12, 0.02, 0.29)                                   # sole
    box(bm, 0.0, 0.015, -0.055, 0.12, 0.03, 0.06)                                 # heel
    for v in list(bm.verts)[s:]:
        v.co.x, v.co.z = v.co.x, v.co.z
    if fallen:
        bmesh.ops.rotate(bm, verts=list(bm.verts)[s:], cent=(0, 0.06, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Z"))
        bmesh.ops.translate(bm, verts=list(bm.verts)[s:], vec=(0, 0.062, 0))
    yaw(bm, s, ang, 0.0, 0.0)
    bmesh.ops.translate(bm, verts=list(bm.verts)[s:], vec=(cx, 0.0, cz))
def soft_box_local(bm_, cx, cy, cz, sx, sy, sz, cuts, r):
    b2 = bmesh.new(); soft_box(b2, cx, cy, cz, sx, sy, sz, cuts, r)
    me = bpy.data.meshes.new("tmp"); b2.to_mesh(me); b2.free(); bm_.from_mesh(me); bpy.data.meshes.remove(me)
boot(1.80, 2.62, 3.3)
boot(2.02, 2.70, 3.0, True)
uv_box(bm, 2.0); finish("SeaBoots", bm, M_RUBBER, smooth=True)

# Coir doormat inside the door.
bm = bmesh.new(); soft_box(bm, 2.4, 0.012, 2.28, 0.85, 0.024, 0.5, 3, 0.008, 0.002, 2)
uv_topdown(bm, 2.4, 2.28, 1.0, 1.0); finish("DoorMat", bm, M_COIR, smooth=True)

# Radio desk: a pile of notes, the pencil jar. Desk top y 0.785, desk centred x 2.7 z -2.58.
bm = bmesh.new()
for k, (dx, dz, a) in enumerate(((0.0, 0.0, 0.1), (0.015, 0.01, -0.25), (-0.01, -0.012, 0.5))):
    s = len(bm.verts)
    box(bm, 0, 0.0, 0, 0.21, 0.0022, 0.297)
    for v in list(bm.verts)[s:]:
        v.co.y += 0.7865 + k * 0.0026
    yaw(bm, s, a, 0.0, 0.0)
    bmesh.ops.translate(bm, verts=list(bm.verts)[s:], vec=(3.15 + dx, 0, -2.66 + dz))
layer = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p_ = l.vert.co; l[layer].uv = ((p_.x - 3.15) / 0.3 + 0.5, (p_.z + 2.66) / 0.4 + 0.5)
finish("Notes", bm, M_PAPERS)
bm = bmesh.new(); s = len(bm.verts)
lathe(bm, [(0.0, 0.0), (0.036, 0.0), (0.038, 0.002), (0.038, 0.09), (0.035, 0.09), (0.035, 0.004), (0, 0.004)], 14); up(bm, s, 3.32, 0.785, -2.8)
finish("PencilJar", bm, M_TIN, smooth=True)
bm = bmesh.new()
for k, (a, lean) in enumerate(((0.0, 0.1), (1.6, -0.14), (3.1, 0.2), (4.6, -0.05))):
    tube(bm, [(3.32 + 0.012 * math.cos(a), 0.80, -2.8 + 0.012 * math.sin(a)), (3.32 + 0.012 * math.cos(a) + lean * 0.12, 0.92, -2.8 + 0.012 * math.sin(a))], 0.0035, 6)
finish("Pencils", bm, M_PENCIL2)

# Newspaper on the table (top y 0.765), folded and a little askew; a tin plate with a bread crust.
bm = bmesh.new(); s = len(bm.verts)
box(bm, 0, 0.7665, 0, 0.30, 0.003, 0.40)
yaw(bm, s, 0.5, 0, 0); bmesh.ops.translate(bm, verts=list(bm.verts)[s:], vec=(0.66, 0, 0.62))
layer = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        p_ = l.vert.co; q = (p_.x - 0.66, p_.z - 0.62)
        l[layer].uv = ((q[0] * math.cos(0.5) - q[1] * math.sin(0.5)) / 0.30 + 0.5, (q[0] * math.sin(0.5) + q[1] * math.cos(0.5)) / 0.40 + 0.5)
finish("Newspaper", bm, M_NEWS)
bm = bmesh.new(); s = len(bm.verts)
lathe(bm, [(0, 0), (0.085, 0), (0.1, 0.014), (0.098, 0.016), (0.08, 0.006), (0, 0.004)], 16); up(bm, s, 0.3, 0.765, 0.3)
finish("TinPlate", bm, M_TIN, smooth=True)
bm = bmesh.new(); soft_box(bm, 0.3, 0.784, 0.3, 0.09, 0.03, 0.05, 2, 0.012, 0.004, 3)
finish("Crust", bm, mat_plain("Bread", (0.46, 0.30, 0.14), 0.9, 0.0), smooth=True)

# By the stove: an axe leaning on the wall, a coal scuttle, tools hung on a rail.
bm = bmesh.new()
s = len(bm.verts); tube(bm, [(0.0, 0.0, 0.0), (0.0, 0.5, 0.0), (0.0, 0.92, 0.0)], 0.017, 6)
bmesh.ops.rotate(bm, verts=list(bm.verts)[s:], cent=(0, 0, 0), matrix=Matrix.Rotation(0.2, 3, "Z"))
bmesh.ops.translate(bm, verts=list(bm.verts)[s:], vec=(-3.9, 0.0, -0.95))
finish("AxeHandle", bm, M_HANDLE, smooth=True)
bm = bmesh.new()
pts = [(0.0, 0.0), (0.12, -0.02), (0.15, 0.06), (0.12, 0.13), (0.0, 0.1)]
lo = [bm.verts.new((-3.9 + 0.185 * 0.0 + x * 0.0 + 0.19 - 0.02 + (px * 0.9), 0.84 + py, -0.95 - 0.014)) for (px, py) in pts]
hi = [bm.verts.new((-3.9 + 0.19 - 0.02 + (px * 0.9), 0.84 + py, -0.95 + 0.014)) for (px, py) in pts] if False else None
bm.free()
bm = bmesh.new()
poly = [(-0.05, 0.84), (0.08, 0.80), (0.12, 0.88), (0.08, 0.97), (-0.05, 0.93)]
A = [bm.verts.new((-3.9 + x, y, -0.95 - 0.012)) for x, y in poly]
B = [bm.verts.new((-3.9 + x, y, -0.95 + 0.012)) for x, y in poly]
bm.faces.new(B); bm.faces.new(A[::-1])
for i in range(5):
    bm.faces.new((A[i], A[(i + 1) % 5], B[(i + 1) % 5], B[i]))
finish("AxeHead", bm, M_STEEL)
bm = bmesh.new(); s = len(bm.verts)
lathe(bm, [(0, 0), (0.15, 0), (0.17, 0.03), (0.2, 0.3), (0.22, 0.32), (0.0, 0.32)], 14); up(bm, s, -2.45, 0.0, -2.58)
tube(bm, [(-2.65, 0.28, -2.58), (-2.45, 0.46, -2.58), (-2.25, 0.28, -2.58)], 0.008, 5)
finish("CoalScuttle", bm, M_TIN, smooth=True)
bm = bmesh.new()
box(bm, -2.2, 1.55, -HZ + 0.015, 0.8, 0.03, 0.03)                                   # rail
for k, x in enumerate((-2.5, -2.2, -1.9)):
    box(bm, x, 1.50, -HZ + 0.03, 0.012, 0.04, 0.03)                                    # hooks
tube(bm, [(-2.5, 1.48, -HZ + 0.045), (-2.5, 0.88, -HZ + 0.045)], 0.007, 5)             # poker
tube(bm, [(-2.2, 1.48, -HZ + 0.045), (-2.2, 0.90, -HZ + 0.045)], 0.007, 5)             # shovel shaft
box(bm, -2.2, 0.82, -HZ + 0.045, 0.1, 0.12, 0.006)                                      # shovel blade
tube(bm, [(-1.9, 1.48, -HZ + 0.045), (-1.93, 0.95, -HZ + 0.045)], 0.006, 5)
tube(bm, [(-1.9, 1.48, -HZ + 0.045), (-1.87, 0.95, -HZ + 0.045)], 0.006, 5)             # tongs
finish("FireTools", bm, M_IRON)

# A sea chest at the foot of the bed (long side along Z).
bm = bmesh.new()
box(bm, -1.62, 0.22, 0.0, 0.46, 0.34, 0.88)
s = len(bm.verts); soft_box(bm, 0, 0, 0, 0.1, 0.1, 0.1, 0, 0.01)
bm.free(); bm = bmesh.new()
box(bm, -1.62, 0.22, 0.0, 0.46, 0.34, 0.88)
box(bm, -1.62, 0.43, 0.0, 0.48, 0.07, 0.9)                                              # lid
for z in (-0.3, 0.3):
    box(bm, -1.62, 0.22, z, 0.485, 0.40, 0.05)                                          # iron-strapped bands drawn as wood battens
uv_box(bm, 1.3); finish("SeaChest", bm, M_CHEST, bevel=0.005)
bm = bmesh.new()
box(bm, -1.62 + 0.232, 0.22, -0.3, 0.012, 0.40, 0.04); box(bm, -1.62 + 0.232, 0.22, 0.3, 0.012, 0.40, 0.04)
box(bm, -1.62 + 0.241, 0.37, 0.0, 0.016, 0.06, 0.05)                                    # lock hasp
box(bm, -1.62, 0.465, -0.3, 0.50, 0.006, 0.04); box(bm, -1.62, 0.465, 0.3, 0.50, 0.006, 0.04)
finish("ChestIron", bm, M_IRON)
bm = bmesh.new()
for z in (-0.45, 0.45):
    tube(bm, [(-1.62, 0.34, z + (0.03 if z > 0 else -0.03)), (-1.62, 0.40, z * 1.03), (-1.62, 0.34, z - (0.03 if z > 0 else -0.03))], 0.0, 4) if False else None
tube(bm, [(-1.62 - 0.1, 0.4, 0.44), (-1.62, 0.46, 0.5), (-1.62 + 0.1, 0.4, 0.44)], 0.008, 5)
tube(bm, [(-1.62 - 0.1, 0.4, -0.44), (-1.62, 0.46, -0.5), (-1.62 + 0.1, 0.4, -0.44)], 0.008, 5)
finish("ChestHandles", bm, M_ROPE, smooth=True)

# Sea-glass jar on the left window's stool (top at y 1.10, window centred z -1.2 on the x = -4 wall).
bm = bmesh.new(); s = len(bm.verts)
lathe(bm, [(0.0, 0.0), (0.04, 0.0), (0.043, 0.01), (0.043, 0.11), (0.032, 0.125), (0.032, 0.14), (0.028, 0.14), (0.028, 0.124), (0.0, 0.124)], 14)
up(bm, s, -3.93, 1.10, -1.30)
finish("SeaGlassJar", bm, M_JAR, smooth=True)
bm = bmesh.new()
for k in range(14):
    a = rnd.uniform(0, 6.28); r_ = rnd.uniform(0, 0.025)
    box(bm, -3.93 + r_ * math.cos(a), 1.108 + rnd.uniform(0, 0.07), -1.30 + r_ * math.sin(a), rnd.uniform(0.012, 0.022), 0.008, rnd.uniform(0.012, 0.022))
finish("SeaGlass", bm, M_SEAGLASS)

# A sou'wester on a peg beside the oilskin (front wall, x 0.95).
bm = bmesh.new(); box(bm, 0.95, 1.85, HZ - 0.03, 0.03, 0.03, 0.06)
finish("HatPeg", bm, M_RAIL)
bm = bmesh.new(); s = len(bm.verts)
lathe(bm, [(0.0, 0.0), (0.06, 0.0), (0.075, 0.03), (0.085, 0.07), (0.12, 0.05), (0.155, 0.03), (0.155, 0.02), (0.12, 0.034), (0.08, 0.052), (0.0, 0.052)], 16)
up(bm, s, 0.95, 1.80, HZ - 0.10)
bmesh.ops.rotate(bm, verts=list(bm.verts)[s:], cent=(0.95, 1.80, HZ - 0.10), matrix=Matrix.Rotation(-math.pi / 2 + 0.35, 3, "X"))   # crown out into the room, brim drooping
finish("Souwester", bm, M_SOU, smooth=True)

for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("cottage_room")
