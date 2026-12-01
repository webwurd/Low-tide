"""Printed tide table pinned to a board (replaces the factory tide_table).

    python tools/blender/props/tide_table.py -- <outdir> [font.ttf]

Origin: centre of the board on the wall plane (z = 0), faces +Z, 0.76 x 0.96 m like the factory one.
The printed times and heights are the game's own tide model (TideSystem): lows and highs
every 372.5 min from 07:30 on Day 1, low water 0.2 m, high 4.2 m, the day-5 spring low -0.4 m.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, Image, ImageDraw, ImageFilter, np, fbm,
                      lathe, torus, box, cyl, tube, uv_box, uv_planar, finish, mat_image, mat_plain)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf"); SANS = os.path.join(ASSETS, "WorkSans.ttf")
K.begin(OUT, SERIF)
rng = K.rng
from PIL import ImageFont
def font(path, size, w=None):
    f = ImageFont.truetype(path, size)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f

W, H = 0.76, 0.96
PW, PH = 0.64, 0.84

def extremes(day):
    out = []
    for k in range(-4, 34):
        t = 450.0 + 372.5 * k - (day - 1) * 1440.0
        if 0 <= t < 1440:
            low = k % 2 == 0
            ht = (-0.4 if day == 5 else 0.2) if low else 4.2
            out.append((t, low, ht))
    return out

def hhmm(t):
    h, m = int(t // 60), int(round(t % 60))
    if m == 60: h, m = h + 1, 0
    return "%02d:%02d" % (h, m)

def save_paper(path, w=640, h=840):
    n = fbm(1024, (3, 6, 12, 24, 64), [1, .5, .4, .3, .2])[:h, :w]
    base = np.array([0.90, 0.86, 0.72])
    col = base[None, None] * (0.88 + 0.14 * n)[..., None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / 40.0
    col *= (0.82 + 0.18 * np.clip(edge, 0, 1))[..., None]                  # browned edges
    ring = fbm(1024, (2, 4, 8), [1, .6, .4])[:h, :w]
    col *= (1 - 0.10 * (np.abs(ring - 0.55) < 0.015))[..., None]            # a coffee-mug ring
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    ink = (36, 30, 26); red = (140, 40, 32); pen = (40, 52, 110)
    d.text((w / 2, 52), "TIDE TABLE", font=font(SERIF, 62, 700), fill=ink, anchor="mm")
    d.text((w / 2, 100), "winter 1998  ·  heights in metres above datum", font=font(SERIF, 28, 500), fill=ink, anchor="mm")
    d.line([30, 124, w - 30, 124], fill=ink, width=3)
    cols = [30, 104, 214, 324, 434, 544]
    heads = ["Day", "Low", "High", "Low", "High", "Low"]
    for x, tx in zip(cols, heads):
        d.text((x + 8, 148), tx, font=font(SANS, 24, 600), fill=ink, anchor="lm")
    d.line([30, 166, w - 30, 166], fill=ink, width=1)
    f_t = font(SANS, 24, 500); f_h = font(SANS, 18, 400)
    for day in range(1, 8):
        y = 202 + (day - 1) * 84
        d.text((cols[0] + 8, y), str(day), font=font(SERIF, 44, 700), fill=ink, anchor="lm")
        ex = extremes(day)
        # slots: Low, High, Low, High, Low alternate in order; place by type sequence
        slot = 0 if ex[0][1] else 1
        for (t, low, ht) in ex:
            if slot > 4: break
            x = cols[1 + slot]
            d.text((x + 8, y - 12), hhmm(t), font=f_t, fill=red if (day == 5 and low) else ink, anchor="lm")
            d.text((x + 8, y + 16), "%.1f" % ht, font=f_h, fill=ink, anchor="lm")
            slot += 1
        d.line([30, y + 42, w - 30, y + 42], fill=(170, 160, 130), width=1)
    d.text((w / 2, h - 44), "Gale warning Day 4   ·   Day 5 spring low: mind the bar", font=font(SERIF, 25, 600), fill=pen, anchor="mm")   # a keeper's pencil note
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    img.save(path)

TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("paper", "board")}
save_paper(TEX["paper"])
K.tex_wood(TEX["board"], (0.18, 0.17, 0.15), (0.34, 0.32, 0.27), 20, scuff=0.12, worn=(0.5, 0.47, 0.4))
M_PAPER = mat_image("TidePaper", TEX["paper"], 0.9)
M_BOARD = mat_image("WeatheredBoard", TEX["board"], 0.8)
M_BRASS = mat_plain("Brass", (0.68, 0.48, 0.20), 0.4, 1.0)
M_ROPE = mat_plain("Tarred", (0.34, 0.26, 0.16), 0.95, 0.0)
M_TAPE = mat_plain("Tape", (0.72, 0.64, 0.44), 0.8, 0.0)
M_PENCIL = mat_plain("Pencil", (0.65, 0.25, 0.1), 0.7, 0.0)

# Board: two horizontal battens behind (an old plank, cleated) and a chamfered face.
bm = bmesh.new(); box(bm, 0, 0, 0.015, W, H, 0.03)
box(bm, 0, 0.30, -0.0, W - 0.1, 0.07, 0.01); box(bm, 0, -0.30, -0.0, W - 0.1, 0.07, 0.01)
uv_box(bm, 1.0); finish("Board", bm, M_BOARD, bevel=0.006)
# Paper, a hair proud of the board, slightly off-square, with a thin box so edges catch light.
bm = bmesh.new(); box(bm, 0.0, 0.0, 0.0335, PW, PH, 0.003)
uv_planar(bm, PW / 2, PH / 2, 0.0, 0.0)
finish("Paper", bm, M_PAPER)
bm = bmesh.new(); box(bm, 0.30, 0.41, 0.037, 0.07, 0.022, 0.002); box(bm, -0.30, -0.41, 0.037, 0.07, 0.022, 0.002)
finish("TapeStrips", bm, M_TAPE)
bm = bmesh.new()
for px in (-0.28, 0.28):
    s = len(bm.verts)
    lathe(bm, [(0, 0.0), (0.014, 0.0), (0.014, 0.006), (0.006, 0.01), (0, 0.011)], 10)
    for v in list(bm.verts)[s:]:
        v.co.x += px; v.co.y += 0.405; v.co.z += 0.0355
finish("Pins", bm, M_BRASS, smooth=True)
# Rope loop it hangs from, and a pencil on a string at the lower right.
bm = bmesh.new()
tube(bm, [(-0.30, 0.47, 0.02), (-0.15, 0.56, 0.02), (0, 0.60, 0.02), (0.15, 0.56, 0.02), (0.30, 0.47, 0.02)], 0.006, 5)
finish("Rope", bm, M_ROPE, smooth=True)
bm = bmesh.new()
tube(bm, [(0.33, -0.40, 0.037), (0.35, -0.47, 0.04), (0.33, -0.54, 0.042), (0.31, -0.60, 0.04)], 0.002, 4)
finish("PencilString", bm, M_ROPE)
bm = bmesh.new(); box(bm, 0.30, -0.62, 0.043, 0.008, 0.12, 0.008)
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.30, -0.62, 0.043), matrix=Matrix.Rotation(0.12, 3, "Z"))
finish("Pencil", bm, M_PENCIL)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("tide_table")
