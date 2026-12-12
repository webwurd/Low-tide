"""Paints assets/textures/spruce_needles.png: one spruce branch spray on a transparent card (the leaf cards of the library
spruce meshes are UV-mapped to a single vertical frond: stem from bottom centre to top centre).

Painterly, not botanical: a flat-shaded twig with alternating side twigs that droop, each carrying dense short needles in
three close dark blue-greens, warm lighter tips and a darker underside, then a light blur so nothing is pixel-sharp.
Palette follows docs/art_direction.md (spruce #2c3d36). Run: /tmp/bpy-venv/bin/python -I tools/blender/spruce_card.py
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 512; SS = 3                      # draw at 2x, downsample for anti-aliasing
W = S * SS
rng = np.random.default_rng(1998)
img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
DARK, MID, LIGHT, TIP, BARK = (28, 46, 40), (44, 68, 58), (64, 94, 76), (112, 138, 92), (70, 56, 48)

def bez(p0, p1, p2, t):
    return tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t * t * p2[i] for i in (0, 1))

def needles(p, ang, length, col, n):
    """A fan of short needles along a twig segment."""
    for k in range(n):
        a = ang + rng.uniform(-0.55, 0.55)
        l = length * rng.uniform(0.65, 1.0)
        q = (p[0] + math.cos(a) * l, p[1] + math.sin(a) * l)
        d.line([p, q], fill=col + (255,), width=int(W * 0.0045))

# main stem: bottom centre to top centre with a slight S
stem = [bez((0.5 * W, 0.985 * W), (0.55 * W, 0.5 * W), (0.51 * W, 0.03 * W), t / 120) for t in range(121)]
side_twigs = []
for i in range(1, 36):
    t = i / 36
    base = stem[int(t * 120)]
    for sgn in (-1, 1):
        length = W * (0.46 * math.sin(math.pi * (0.12 + 0.86 * (1 - t) ** 0.8)) ** 0.9 + 0.03)
        ang = math.pi / 2 + sgn * (0.95 - 0.35 * (1 - t))            # swept up and out, drooping toward the base
        ang = -math.pi / 2 + sgn * (0.95 - 0.30 * t) + 0.0
        tip = (base[0] + math.cos(ang) * length, base[1] + math.sin(ang) * length + length * 0.22)   # droop
        ctrl = (base[0] + math.cos(ang) * length * 0.55, base[1] + math.sin(ang) * length * 0.55 - length * 0.05)
        side_twigs.append((base, ctrl, tip, t, sgn))
# twigs first (dark), then needles over them
for base, ctrl, tip, t, sgn in side_twigs:
    pts = [bez(base, ctrl, tip, u / 14) for u in range(15)]
    d.line(pts, fill=BARK + (255,), width=int(W * 0.004))
d.line(stem, fill=BARK + (255,), width=int(W * 0.011))
for layer in range(3):                           # dark underside, then body, then lit top
    for base, ctrl, tip, t, sgn in side_twigs:
        for u in range(1, 15):
            p = bez(base, ctrl, tip, u / 14); pp = bez(base, ctrl, tip, (u - 1) / 14)
            ang = math.atan2(p[1] - pp[1], p[0] - pp[0])
            tipness = u / 14
            col = [DARK, MID, lerp(LIGHT, TIP, tipness ** 2)][layer]
            needles(p, ang + (0.25 * sgn if layer == 0 else 0.0), W * (0.045 + 0.02 * (1 - tipness)), col, 3 if layer == 0 else 4)
img = img.resize((S, S), Image.LANCZOS)
# soften: a hint of blur on colour only, keep the alpha edge crisp enough to scissor
a = img.getchannel("A"); rgb = img.convert("RGB").filter(ImageFilter.GaussianBlur(0.8))
a = a.filter(ImageFilter.GaussianBlur(0.9)).point(lambda v: 255 if v > 110 else 0 if v < 40 else v)
out = Image.merge("RGBA", (*rgb.split(), a))
dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "spruce_needles.png")
out.save(dest, optimize=True); print("wrote", dest, os.path.getsize(dest), "bytes")
