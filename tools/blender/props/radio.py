"""Marine shortwave set on the radio desk (replaces the factory radio).

    python tools/blender/props/radio.py -- <outdir> [font.ttf]

Origin: centre of the base on the desk top, front faces +Z, 0.62 x 0.34 x 0.34 m like the
factory radio. Dark stained cabinet, recessed olive-green painted front, cream dial in a
brass bezel (the dial face glows), red needle, two bakelite knobs, slotted speaker grille,
brass corner caps, carry handle, and a handset on a hook at the +X side with a coiled cord.
Needle, knobs and handset are separate nodes pivoting on their own origin.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, Matrix, Image, ImageDraw, ImageFont, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, uv_round, uv_planar, finish, mat_image, mat_plain, mat_glow)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf")
SANS = os.path.join(ASSETS, "WorkSans.ttf")
K.begin(OUT, SERIF)
rng = K.rng

W, H, D = 0.62, 0.34, 0.34          # cabinet
RAIL = 0.032                          # wood frame round the front panel
PZ = 0.153                            # front of the recessed panel
PANEL_W, PANEL_H, PANEL_CY = W - 2 * RAIL, H - 2 * RAIL, H / 2
DIAL = (-0.135, 0.195)               # dial centre on the panel (x, y)
DIAL_R = 0.072

def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f

# ---------------------------------------------------------------- textures
def save_cabinet(path, size=512):
    """Dark stained wood, desaturated: walnut gone near-black at the edges, pale where hands go."""
    n_low = fbm(size, (2, 3, 5)); n_hi = fbm(size, (32, 64, 128), [1, .6, .35])
    xs = np.linspace(0, 1, size, dtype=np.float32)[None, :].repeat(size, 0)
    g = np.sin((xs * 30.0 + n_low * 8.0) * math.pi) * 0.5 + 0.5
    g = g * 0.55 + n_hi * 0.45
    dark = np.array([0.022, 0.018, 0.015]); light = np.array([0.070, 0.054, 0.042])
    col = dark + (light - dark) * g[..., None]
    scuff = fbm(size, (6, 12, 24), [1, .7, .5]); col *= (0.85 + 0.35 * (scuff > 0.72))[..., None]
    img = (np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    Image.fromarray(img).save(path)

def save_panel(path, w=1024, h=512):
    """Olive-green painted steel front: flaked paint, scratches, a stain, labels, a masking-tape tag."""
    ppm = w / PANEL_W                                  # pixels per metre
    def px(x, y):                                      # panel metres (x, y on the set) -> image px
        return (x + PANEL_W / 2) * ppm, (PANEL_CY + PANEL_H / 2 - y) * ppm
    base = np.array([0.15, 0.18, 0.11])
    n = fbm(w, (3, 6, 12, 24, 48), [1, .8, .6, .4, .3])[:h]
    col = np.ones((h, w, 3), np.float32) * base
    col *= (0.82 + 0.3 * n)[..., None]
    # Oily grime band near the bottom and around the knobs.
    yy = np.linspace(0, 1, h)[:, None]
    col *= (1 - 0.18 * np.clip((yy - 0.55) * 2.0, 0, 1))[..., None]
    # Chipped paint edges show grey metal.
    chip = fbm(w, (24, 48, 96), [1, .7, .5])[:h]
    edge = np.minimum.reduce([np.arange(w)[None, :].repeat(h, 0), (w - 1 - np.arange(w))[None, :].repeat(h, 0),
                              np.arange(h)[:, None].repeat(w, 1), (h - 1 - np.arange(h))[:, None].repeat(w, 1)]) / 60.0
    mask = (chip > 0.70 + np.clip(edge, 0, 1) * 0.25)
    col[mask] = np.array([0.20, 0.20, 0.19])
    img = Image.fromarray((np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    ink = (226, 218, 190)
    # Scratches.
    for _ in range(26):
        x0, y0 = rng.random() * w, rng.random() * h
        a = rng.random() * math.pi; ln = 20 + rng.random() * 80
        d.line([x0, y0, x0 + math.cos(a) * ln, y0 + math.sin(a) * ln], fill=(150, 150, 140), width=1)
    # Maker's plate and printed labels.
    f_sm = font(SANS, 22, 500); f_md = font(SANS, 28, 600)
    d.text(px(0.145, 0.282), "HALYARD  MARINE RECEIVER", font=f_sm, fill=ink, anchor="mm")
    d.text(px(-0.135, 0.100), "TUNING", font=f_sm, fill=ink, anchor="mm")
    d.text(px(-0.01, 0.087), "VOLUME", font=f_sm, fill=ink, anchor="mm")
    d.text(px(0.065, 0.087), "BAND", font=f_sm, fill=ink, anchor="mm")
    d.text(px(0.165, 0.040), "Model 4B   2-4 MHz", font=f_sm, fill=ink, anchor="mm")
    # Printed ring and arrows for the knobs.
    for kx, ky in ((-0.01, 0.045), (0.065, 0.045)):
        cx, cy = px(kx, ky + 0.002); r = 0.030 * ppm
        d.arc([cx - r, cy - r, cx + r, cy + r], 150, 390, fill=ink, width=2)
    # Masking-tape tag along the lower edge, graphite scribble.
    tx, ty = px(0.165, 0.072); tw, th = 0.13 * ppm, 0.026 * ppm
    d.rectangle([tx - tw / 2, ty - th / 2, tx + tw / 2, ty + th / 2], fill=(196, 178, 134))
    f_hand = font(SERIF, 34, 500)
    d.text((tx, ty), "Clara  2182", font=f_hand, fill=(70, 62, 52), anchor="mm")
    img = img.filter(ImageFilter.GaussianBlur(0.5))
    img.save(path)

def dial_arcs(c, r_scale):
    return -70.0, 70.0

def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)

def mhz_deg(mhz):                      # 1.6 MHz at -70 deg, 4.0 MHz at +70 deg
    return -70.0 + (mhz - 1.6) / 2.4 * 140.0

def save_dial(path, emit=False, size=512):
    """Cream dial printed with a tuning scale. emit=True gives the warm backlight image."""
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
    if emit:
        base = np.array([1.0, 0.62, 0.26]); edge = np.array([0.55, 0.28, 0.10])
        t = np.clip(r, 0, 1) ** 1.6
        col = (base[None, None] * (1 - t[..., None]) + edge[None, None] * t[..., None]) * 0.62
        ink = (20, 8, 2)
    else:
        base = np.array([0.90, 0.85, 0.70]); edge = np.array([0.66, 0.58, 0.42])
        t = np.clip(r, 0, 1) ** 2.0
        col = base[None, None] * (1 - t[..., None]) + edge[None, None] * t[..., None]
        col *= (0.9 + 0.12 * fbm(size, (3, 6, 12, 24)))[..., None]
        ink = (40, 30, 22)
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    red = (60, 14, 4) if emit else (150, 38, 30)
    d.ellipse([c - 0.95 * c, c - 0.95 * c, c + 0.95 * c, c + 0.95 * c], outline=ink, width=4)
    d.ellipse([c - 0.52 * c, c - 0.52 * c, c + 0.52 * c, c + 0.52 * c], outline=ink, width=2)
    for i in range(0, 25):
        mhz = 1.6 + i * 0.1
        whole = abs(mhz - round(mhz)) < 0.01
        deg = mhz_deg(mhz)
        r0 = 0.93 * c; r1 = (0.76 if whole else 0.84) * c
        x0, y0 = polar(c, c, r0, deg); x1, y1 = polar(c, c, r1, deg)
        d.line([x0, y0, x1, y1], fill=ink, width=5 if whole else 2)
    f = font(SERIF, 54, 700)
    for m in (2, 3, 4):
        x, y = polar(c, c, 0.62 * c, mhz_deg(m))
        d.text((x, y), str(m), font=f, fill=ink, anchor="mm")
    # Distress frequency: a red wedge and 2182.
    x0, y0 = polar(c, c, 0.95 * c, mhz_deg(2.182)); x1, y1 = polar(c, c, 0.72 * c, mhz_deg(2.182))
    d.line([x0, y0, x1, y1], fill=red, width=7)
    f2 = font(SANS, 24, 600)
    d.text((c, c * 1.38), "MHz", font=f2, fill=ink, anchor="mm")
    d.text((c, c * 1.62), "2182 kc", font=font(SERIF, 30, 600), fill=red, anchor="mm")
    img = img.filter(ImageFilter.GaussianBlur(0.5))
    img.save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("cabinet", "panel", "dial", "dial_glow")}
save_cabinet(TEX["cabinet"]); save_panel(TEX["panel"]); save_dial(TEX["dial"]); save_dial(TEX["dial_glow"], emit=True)

M_WOOD = mat_image("DarkWood", TEX["cabinet"], 0.5)
M_PANEL = mat_image("OlivePaint", TEX["panel"], 0.55, 0.25)
M_DIAL = mat_image("DialGlass", TEX["dial"], 0.4, 0.0, emit_path=TEX["dial_glow"], emit_strength=1.0)
M_BRASS = mat_plain("Brass", (0.74, 0.54, 0.24), 0.35, 1.0)
M_BAKE = mat_plain("Bakelite", (0.03, 0.018, 0.013), 0.35, 0.0)
M_IRON = mat_plain("BlackIron", (0.04, 0.04, 0.038), 0.5, 0.6)
M_CLOTH = mat_plain("GrilleCloth", (0.06, 0.05, 0.04), 0.95, 0.0)
M_RED = mat_plain("Needle", (0.55, 0.06, 0.04), 0.4, 0.0)
M_CREAM = mat_plain("KnobMark", (0.82, 0.76, 0.6), 0.6, 0.0)
M_LAMP = mat_glow("PilotLamp", (1.0, 0.45, 0.12), 3.0)
M_RUBBER = mat_plain("Rubber", (0.025, 0.025, 0.025), 0.8, 0.0)

# ---------------------------------------------------------------- parts
# Cabinet: carcase + four frame rails round a recessed front.
bm = bmesh.new()
box(bm, 0, H / 2, -0.01, W, H, D - 0.02)                                    # carcase, z -0.17 .. 0.15
box(bm, 0, H - RAIL / 2, 0.16, W, RAIL, 0.02); box(bm, 0, RAIL / 2, 0.16, W, RAIL, 0.02)
box(bm, -(W - RAIL) / 2, H / 2, 0.16, RAIL, H - 2 * RAIL, 0.02); box(bm, (W - RAIL) / 2, H / 2, 0.16, RAIL, H - 2 * RAIL, 0.02)
uv_box(bm, 1.6); finish("Cabinet", bm, M_WOOD, bevel=0.005)

# Front panel (olive paint), planar UVs fit the texture.
bm = bmesh.new(); box(bm, 0, PANEL_CY, PZ, PANEL_W, PANEL_H, 0.006)
uv_planar(bm, PANEL_W / 2, PANEL_H / 2, 0.0, PANEL_CY); finish("Panel", bm, M_PANEL, bevel=0.001)

# Tuning dial: brass bezel, glowing printed face, red needle on a hub.
dx, dy = DIAL
bm = bmesh.new(); torus(bm, DIAL_R + 0.004, 0.0075, PZ + 0.012, 32, 5); bmesh.ops.translate(bm, verts=bm.verts, vec=(dx, dy, 0))
finish("DialBezel", bm, M_BRASS, smooth=True)
bm = bmesh.new()
cv = bm.verts.new((dx, dy, PZ + 0.0095))
rim = [bm.verts.new((dx + DIAL_R * math.cos(2 * math.pi * k / 48), dy + DIAL_R * math.sin(2 * math.pi * k / 48), PZ + 0.0095)) for k in range(48)]
for k in range(48):
    bm.faces.new((cv, rim[k], rim[(k + 1) % 48]))
uv_planar(bm, DIAL_R, DIAL_R, dx, dy); finish("Dial", bm, M_DIAL)
bm = bmesh.new(); lathe(bm, [(0, 0), (0.007, 0), (0.007, 0.004), (0.004, 0.007), (0, 0.008)], 14)
bmesh.ops.translate(bm, verts=bm.verts, vec=(dx, dy, PZ + 0.0125)); finish("DialHub", bm, M_BRASS, pivot=(dx, dy, PZ + 0.0125))

def needle(angle_deg):
    bm = bmesh.new()
    pts = [(-0.0016, -0.014), (0.0016, -0.014), (0.0008, 0.066), (-0.0008, 0.066)]
    z = PZ + 0.0105
    lo = [bm.verts.new((dx + x, dy + y, z)) for x, y in pts]; hi = [bm.verts.new((dx + x, dy + y, z + 0.0016)) for x, y in pts]
    bm.faces.new(hi); bm.faces.new(lo[::-1])
    for i in range(4):
        bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(dx, dy, z), matrix=Matrix.Rotation(-math.radians(angle_deg), 3, "Z"))
    finish("Needle", bm, M_RED, pivot=(dx, dy, z))
needle(mhz_deg(2.45))

# Speaker grille: dark cloth with horizontal olive slats (same paint texture as the panel).
gx, gy, gw, gh = 0.145, 0.185, 0.20, 0.145
bm = bmesh.new(); box(bm, gx, gy, PZ + 0.002, gw + 0.012, gh + 0.012, 0.004); uv_planar(bm, PANEL_W / 2, PANEL_H / 2, 0, PANEL_CY)
finish("GrilleFrame", bm, M_PANEL, bevel=0.001)
bm = bmesh.new(); box(bm, gx, gy, PZ + 0.0045, gw, gh, 0.002); finish("GrilleCloth", bm, M_CLOTH)
bm = bmesh.new()
n_slat = 8
for i in range(n_slat):
    y = gy - gh / 2 + (i + 0.5) * gh / n_slat
    box(bm, gx, y, PZ + 0.0075, gw, gh / n_slat * 0.52, 0.006)
uv_planar(bm, PANEL_W / 2, PANEL_H / 2, 0, PANEL_CY); finish("GrilleSlats", bm, M_PANEL)

# Pilot lamp: brass collar and a dim amber jewel.
lx, ly = 0.02, 0.175
bm = bmesh.new(); torus(bm, 0.0085, 0.0028, PZ + 0.004, 20, 5); bmesh.ops.translate(bm, verts=bm.verts, vec=(lx, ly, 0)); finish("LampCollar", bm, M_BRASS, smooth=True)
bm = bmesh.new(); lathe(bm, [(0, 0), (0.0075, 0), (0.0075, 0.002), (0.005, 0.005), (0, 0.0062)], 14)
bmesh.ops.translate(bm, verts=bm.verts, vec=(lx, ly, PZ + 0.003)); finish("PilotLamp", bm, M_LAMP, smooth=True)

# Knobs: fluted bakelite with a cream pointer line. Each pivots on its own axis.
def knob(name, kx, ky, r, h, ang):
    z0 = PZ + 0.003
    bm = bmesh.new()
    prof = [(0, z0), (r, z0), (r * 1.04, z0 + h * 0.2), (r, z0 + h * 0.85), (r * 0.78, z0 + h), (0, z0 + h)]
    lathe(bm, prof, 16)
    for v in bm.verts:                                           # flutes: scallop the side rim
        a = math.atan2(v.co.y, v.co.x)
        rr = math.hypot(v.co.x, v.co.y)
        if rr > r * 0.9:
            f = 1 + 0.035 * math.cos(a * 8)
            v.co.x *= f; v.co.y *= f
    bmesh.ops.translate(bm, verts=bm.verts, vec=(kx, ky, 0))
    finish(name, bm, M_BAKE, smooth=True, pivot=(kx, ky, z0))
    bm = bmesh.new()
    box(bm, 0, r * 0.52, z0 + h + 0.0006, 0.0034, r * 0.8, 0.0012)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.radians(ang), 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(kx, ky, 0))
    finish(name + "Mark", bm, M_CREAM, pivot=(kx, ky, z0))
knob("KnobTune", DIAL[0], 0.130 - 0.07, 0.0225, 0.026, -30)   # under the dial
knob("KnobVolume", -0.01, 0.045, 0.021, 0.024, 40)
knob("KnobBand", 0.065, 0.045, 0.021, 0.024, -60)

# Brass corner caps on the front frame, a leather carry handle, binding posts, feet.
bm = bmesh.new()
for sx in (-1, 1):
    for sy in (0, 1):
        cx = sx * (W / 2 - 0.0215); cy = (H - 0.0215) if sy else 0.0215
        box(bm, cx, cy, 0.1695, 0.043, 0.0042, 0.004)
        box(bm, sx * (W / 2 - 0.0021), cy, 0.1695, 0.0042, 0.043, 0.004)
finish("CornerCaps", bm, M_BRASS)
bm = bmesh.new()
for sx in (-1, 1):
    box(bm, sx * 0.16, H + 0.004, 0.0, 0.03, 0.012, 0.03)
finish("HandleBrackets", bm, M_IRON)
bm = bmesh.new()
tube(bm, [(-0.16 + 0.32 * t / 12.0, H + 0.016 + 0.04 * math.sin(math.pi * t / 12.0), 0.0) for t in range(13)], 0.0075, 8)
finish("CarryHandle", bm, mat_plain("Leather", (0.11, 0.065, 0.04), 0.65, 0.0), smooth=True)
bm = bmesh.new()
for sx in (0.215, 0.255):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.0085, radius2=0.0085, depth=0.014,
                          matrix=Matrix.Translation((sx, H + 0.007, -0.1)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
finish("BindingPosts", bm, M_BRASS, smooth=True)
bm = bmesh.new()
for sx in (-0.27, 0.27):
    for sz in (-0.13, 0.13):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.017, radius2=0.015, depth=0.008,
                              matrix=Matrix.Translation((sx, -0.0, sz)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
finish("Feet", bm, M_RUBBER, smooth=True)

# Handset on a hook on the +X side: bakelite handle with ear and mouth caps, hooked over an iron bracket.
hx0 = W / 2
bm = bmesh.new()
box(bm, hx0 + 0.006, 0.22, 0.02, 0.012, 0.07, 0.05)                         # bracket plate on the side
box(bm, hx0 + 0.026, 0.248, 0.02, 0.04, 0.012, 0.016)                        # hook arm
finish("HandsetHook", bm, M_IRON)
hs_pivot = (hx0 + 0.036, 0.252, 0.02)
bm = bmesh.new()
def rod(x, y, z, sx, sy, sz): box(bm, x, y, z, sx, sy, sz)
bx = hs_pivot[0]
rod(bx, 0.17, 0.02, 0.022, 0.150, 0.026)                                     # handle
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.036, radius2=0.034, depth=0.026,
                      matrix=Matrix.Translation((bx, 0.075, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))   # mouth cap
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.034, radius2=0.032, depth=0.026,
                      matrix=Matrix.Translation((bx, 0.268, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))   # ear cap
rod(bx, 0.258, 0.02, 0.012, 0.024, 0.012)                                    # hook loop block
finish("Handset", bm, M_BAKE, smooth=True, pivot=hs_pivot)
# Coiled cord from the handset's foot down and round to the back of the cabinet.
pts = []
n = 34
for i in range(n + 1):
    t = i / n
    cx = hx0 + 0.036 - 0.07 * t - 0.02 * math.sin(math.pi * t)
    cy = 0.09 - 0.07 * t + 0.0 * t
    cz = 0.02 - 0.20 * t
    a = i * 0.9
    pts.append((cx + math.cos(a) * 0.010, cy + math.sin(a) * 0.010, cz))
bm = bmesh.new(); tube(bm, pts, 0.0032, 4); finish("Cord", bm, M_BAKE, smooth=True)

import bpy
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("radio")
