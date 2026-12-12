#!/usr/bin/env python3
"""Painterly tileable texture generator for Low Tide (numpy + Pillow only).

Writes <name>_albedo.png, <name>_normal.png and <name>_orm.png into an output
directory. Everything is built from FFT spectral noise (seamless by
construction) and wrap-around warps, so every output tiles.

Conventions (same as tools/texture_kit.gd):
  * albedo is a MULTIPLIER centred on ~0.5 (the painterly shader doubles it),
    authored here at its final contrast (luminance std ~0.06-0.10) so the
    shader's detail_gain should be 1.0 for these maps;
  * normal is tangent space, OpenGL (Y+);
  * orm (linear): R = roughness variation centred 0.5, G = cavity (1 = open),
    B = edge wear / scuff mask 0..1.

Usage (run isolated, from the repo root):
    python3 -I tools/texture_paint.py OUTDIR [--size 1024] [name ...]
Needs: numpy, Pillow (python3 -m venv /tmp/tex-venv && pip install numpy pillow).
"""
import os
import sys
import numpy as np
from PIL import Image

N = 1024


# --- primitives ----------------------------------------------------------------

def fnoise(seed, slope=2.0, fmin=1.0, fmax=None, ax=1.0, ay=1.0):
    """Seamless band-limited noise in [0,1]. slope: spectral falloff (2 = cloudy,
    1 = rough). ax > 1 elongates features along x, ay > 1 along y."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(N) * N
    fx, fy = np.meshgrid(f * ax, f * ay)
    fr = np.sqrt(fx ** 2 + fy ** 2)
    amp = np.zeros_like(fr)
    m = fr >= fmin
    amp[m] = fr[m] ** (-slope / 2.0)
    if fmax:
        amp *= 1.0 / (1.0 + (fr / fmax) ** 6)
    spec = amp * np.exp(2j * np.pi * r.random((N, N)))
    a = np.fft.ifft2(spec).real
    a -= a.mean()
    a /= (a.std() * 4.0 + 1e-9)
    return np.clip(a + 0.5, 0, 1)


def warp(a, dx, dy):
    """Wrap-around bilinear resample of `a` at (x + dx, y + dy)."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    x = (x + dx) % N
    y = (y + dy) % N
    x0 = np.floor(x).astype(int)
    y0 = np.floor(y).astype(int)
    fx = x - x0
    fy = y - y0
    x1 = (x0 + 1) % N
    y1 = (y0 + 1) % N
    return ((a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) +
            (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def brush(a, seed, length=24, ang=0.0, jitter=1.6):
    """Dry-brush smear: average along a stroke direction whose angle drifts."""
    r = fnoise(seed, 2.5, 1, 24)
    th = ang + (r - 0.5) * jitter
    acc = np.zeros_like(a)
    steps = 8
    for i in range(steps):
        t = (i / (steps - 1) - 0.5) * length
        acc += warp(a, np.cos(th) * t, np.sin(th) * t)
    return acc / steps


def hash1(*k):
    """Small deterministic hash -> [0,1)."""
    return np.random.default_rng(abs(hash(k)) % (2 ** 32) if False else
                                 int(sum((i + 1) * 7919 * (int(v) + 3) for i, v in enumerate(k)))).random()


def grid():
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    return x, y


def to_normal(h, strength):
    s = strength * N / 512.0
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    n = np.stack([-dx * s, dy * s, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)


def to_u8(c):
    return (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)


def tint(v, t=(1.0, 1.0, 1.0)):
    return np.stack([v * t[0], v * t[1], v * t[2]], -1)


# --- textures --------------------------------------------------------------------
# Each returns (albedo HxWx3 in 0..1, height HxW, normal strength, orm HxWx3).

def plaster():
    sweeps = np.zeros((N, N))
    for k, ang in enumerate([0.3, 1.9, -0.8]):
        sweeps += brush(fnoise(10 + k, 2.2, 1, 40), 20 + k, 90, ang) - 0.5
    sweeps /= 3
    mid = fnoise(30, 2.0, 3, 90)
    fine = fnoise(31, 1.2, 40, 300)
    pores = smooth(0.80, 0.90, fnoise(32, 0.8, 60, 400))
    scuff = smooth(0.70, 0.9, brush(fnoise(33, 1.6, 4, 120), 34, 70, 0.6))
    stain = smooth(0.55, 0.85, fnoise(35, 2.4, 1, 6, ax=1.0, ay=0.35))  # vertical damp streaks
    h = 0.5 + sweeps * 0.9 + (mid - 0.5) * 0.4 + (fine - 0.5) * 0.12 - pores * 0.35
    trowel = fnoise(36, 1.6, 8, 70)
    v = (0.5 + sweeps * 0.20 + (mid - 0.5) * 0.05 + (trowel - 0.5) * 0.11 + (fine - 0.5) * 0.12
         - pores * 0.07 + scuff * 0.035 - stain * 0.03)
    rough = 0.5 + (fine - 0.5) * 0.3 + scuff * 0.2 - pores * 0.1
    cav = 1 - pores * 0.7
    return tint(v, (1.0, 0.99, 0.97)), h, 1.6, np.stack([rough, cav, scuff], -1)


def _grain(seed, s_ax=25, warp_amt=10):
    wy = fnoise(seed, 2.4, 1, 6) - 0.5
    wx = fnoise(seed + 1, 2.4, 1, 6) - 0.5
    s = warp(fnoise(seed + 2, 1.4, 1, 400, ax=s_ax), wx * warp_amt, wy * warp_amt)
    s2 = warp(fnoise(seed + 3, 1.8, 1, 200, ax=s_ax * 0.56), wx * warp_amt * 1.4, wy * warp_amt * 1.4)
    return s, s2


def wood():
    x, y = grid()
    s, s2 = _grain(40)
    drift = fnoise(44, 2.6, 1, 8) - 0.5
    ring = smooth(0.15, 0.85, np.sin((y + drift * 40 + (s2 - 0.5) * 10) * 2 * np.pi * 9 / N) * 0.5 + 0.5)
    pores = smooth(0.78, 0.9, fnoise(45, 0.7, 80, 480, ax=6.7))
    ck = smooth(0.9, 0.97, fnoise(46, 1.2, 2, 300, ax=50))
    blot = fnoise(47, 2.2, 1, 6)
    h = 0.5 + (s - 0.5) * 0.5 + (ring - 0.5) * 0.25 - pores * 0.45 - ck * 0.5
    v = (0.5 + (s - 0.5) * 0.24 + (s2 - 0.5) * 0.14 + (ring - 0.5) * 0.12
         + (blot - 0.5) * 0.10 - pores * 0.10 - ck * 0.12)
    rough = 0.5 + (s - 0.5) * 0.3 + pores * 0.2
    cav = 1 - np.clip(pores * 0.8 + ck * 0.9, 0, 1)
    wear = smooth(0.6, 0.85, s2) * 0.6
    return tint(v, (1.02, 1.0, 0.97)), h, 2.4, np.stack([rough, cav, wear], -1)


def clapboard():
    """8 lapped boards per tile; grain along x, drip shadow under each lap,
    butt joints, paint wear on the lower edge."""
    x, y = grid()
    boards = 8
    rh = N / boards
    edge_warp = (fnoise(50, 2.6, 1, 5) - 0.5) * 7.0
    yy = (y + edge_warp) % N
    board = np.floor(yy / rh).astype(int)
    t = (yy % rh) / rh
    s, s2 = _grain(51, 28, 6)
    tone = np.array([(np.random.default_rng(900 + b).random() - 0.5) for b in range(boards)])[board]
    lap = smooth(0.86, 1.0, t)
    lip = smooth(0.08, 0.0, t) * 0.5            # lit top edge
    joint = np.zeros((N, N))
    for b in range(boards):
        jx = int(np.random.default_rng(700 + b).random() * N)
        jm = (np.abs(((x - jx + N / 2) % N) - N / 2) < 1.6) & (board == b)
        joint[jm] = 1.0
    wear = smooth(0.55, 0.85, fnoise(52, 1.8, 2, 80, ax=3.0)) * smooth(0.55, 1.0, t)
    pores = smooth(0.8, 0.9, fnoise(53, 0.7, 80, 480, ax=6.7))
    v = (0.52 - t * 0.07 + (s - 0.5) * 0.20 + (s2 - 0.5) * 0.08 + tone * 0.10
         - lap * 0.30 + lip * 0.06 - joint * 0.12 - pores * 0.06 + wear * 0.05)
    h = t * (1 - lap) * 0.9 + (s - 0.5) * 0.15 - joint * 0.4 - pores * 0.2
    rough = 0.5 + (s - 0.5) * 0.2 + wear * 0.3
    cav = 1 - np.clip(lap * 0.9 + joint * 0.7 + pores * 0.5, 0, 1)
    return tint(v, (0.99, 1.0, 1.01)), h, 3.0, np.stack([rough, cav, wear], -1)


def stone_courses():
    """Whitewashed stone: 8 courses per tile, 4-ish irregular blocks per course,
    hand-cut wobbly mortar joints, per-block tone, rain streaks from each course."""
    x, y = grid()
    rows = 8
    rh = N / rows
    wy = (fnoise(60, 2.6, 1, 6) - 0.5) * 9.0
    wx = (fnoise(61, 2.6, 1, 6) - 0.5) * 9.0
    xx = (x + wx) % N
    yy = (y + wy) % N
    row = np.floor(yy / rh).astype(int)
    ty = (yy % rh) / rh
    blockid = np.zeros((N, N), dtype=int)
    tx = np.zeros((N, N))
    bw = np.zeros((N, N))
    for r in range(rows):
        rg = np.random.default_rng(300 + r)
        ws = rg.uniform(0.7, 1.3, 4)
        ws = ws / ws.sum() * N
        off = rg.uniform(0, N)
        edges = (np.concatenate([[0], np.cumsum(ws)]) + off)
        m = row == r
        xs = (xx[m] - off) % N
        bounds = np.concatenate([[0], np.cumsum(ws)])
        idx = np.clip(np.searchsorted(bounds, xs, side='right') - 1, 0, 3)
        blockid[m] = r * 10 + idx
        tx[m] = (xs - bounds[idx]) / ws[idx]
        bw[m] = ws[idx]
    edge = np.minimum(np.minimum(tx * bw, (1 - tx) * bw), np.minimum(ty, 1 - ty) * rh)
    mortar = 1.0 - smooth(1.5, 9.0, edge)
    chip = smooth(0.62, 0.8, fnoise(62, 1.2, 4, 160)) * smooth(10.0, 2.0, edge) * 0.8
    blocktone = np.vectorize(lambda b: np.random.default_rng(int(b) + 4000).random() - 0.5)(blockid) if False else \
        np.array([np.random.default_rng(i + 4000).random() - 0.5 for i in range(rows * 10)])[blockid]
    face = fnoise(63, 2.0, 2, 120)
    blotch = fnoise(64, 2.4, 1, 8)
    streak = fnoise(65, 1.6, 2, 60, ax=1.0, ay=0.12)       # long vertical rain runs
    streak = smooth(0.52, 0.8, streak) * (1 - ty)
    pores = smooth(0.8, 0.9, fnoise(66, 0.7, 60, 420))
    v = (0.53 + blocktone * 0.07 + (face - 0.5) * 0.09 + (blotch - 0.5) * 0.06
         - streak * 0.04 - mortar * 0.10 - chip * 0.04 - pores * 0.04)
    h = (1 - mortar) * 0.8 + (face - 0.5) * 0.25 - chip * 0.2 - pores * 0.15
    rough = 0.5 + (face - 0.5) * 0.3 + mortar * 0.2 - streak * 0.15
    cav = 1 - np.clip(mortar * 0.9 + pores * 0.5, 0, 1)
    return tint(v, (1.0, 0.985, 0.96)), h, 2.2, np.stack([rough, cav, chip], -1)


def rust():
    """Painted metal: fine brushed base, baked orange rust blooms with vertical
    rust runs, paint chips along the edges of the blooms."""
    brushd = warp(fnoise(70, 1.0, 2, 500, ax=30), np.zeros((N, N)), np.zeros((N, N)))
    bloom_n = fnoise(71, 2.0, 3, 30)
    bloom = smooth(0.52, 0.78, bloom_n) ** 1.3
    runs = smooth(0.55, 0.85, fnoise(72, 1.4, 2, 120, ay=0.1)) * smooth(0.40, 0.70, fnoise(73, 2.2, 1, 8)) * 1.0
    chip = smooth(0.70, 0.78, fnoise(74, 1.3, 4, 220)) * (0.2 + bloom * 0.5)
    base = 0.5 + (brushd - 0.5) * 0.12 + (fnoise(75, 2.2, 1, 12) - 0.5) * 0.10
    rustc = np.array([0.60, 0.40, 0.29]) * (0.88 + bloom_n[..., None] * 0.28)
    paint = np.stack([base, base, base * 1.01], -1)
    r = np.clip(bloom + runs * (1 - bloom), 0, 1)[..., None]
    col = paint * (1 - r * 0.8) + rustc * r * 0.8
    col = col * (1 - chip[..., None] * 0.7) + np.array([0.34, 0.32, 0.31]) * chip[..., None] * 0.7
    h = 0.5 + r[..., 0] * 0.3 - chip * 0.35 + (brushd - 0.5) * 0.08
    rough = 0.5 + r[..., 0] * 0.35 - chip * 0.2 + (brushd - 0.5) * 0.1
    cav = 1 - np.clip(chip * 0.8, 0, 1)
    return col, h, 2.0, np.stack([rough, cav, chip], -1)


def granite():
    """Weathered granite: soft strata, mottled pink/grey mineral variation, sparse
    hairline cracks, ragged lichen patches. No crackle cells (they read as a tile)."""
    x, y = grid()
    wob = fnoise(80, 2.4, 1, 6) - 0.5
    ang = -0.45
    u = (x * np.cos(ang) + y * np.sin(ang)) / N
    strata = np.sin((u * 7.0 + wob * 0.9) * 2 * np.pi) * 0.5 + 0.5
    mott = fnoise(81, 2.0, 2, 40)
    mott2 = fnoise(82, 1.6, 6, 120)
    grain = fnoise(83, 0.9, 40, 260)
    rid = np.abs(fnoise(84, 2.2, 2, 30) - 0.5)
    crack = np.zeros((N, N))  # hairline cracks as ridge contours read as loops; left out
    lich = smooth(0.62, 0.72, fnoise(86, 1.8, 6, 90)) * smooth(0.45, 0.65, fnoise(87, 2.2, 1, 7))
    warm = (mott - 0.5)
    v = (0.5 + (mott - 0.5) * 0.14 + (mott2 - 0.5) * 0.10 + (strata - 0.5) * 0.06
         + (grain - 0.5) * 0.08 - crack * 0.0 + lich * 0.07)
    alb = np.stack([v * (1.0 + warm * 0.10), v, v * (1.0 - warm * 0.07) - lich * 0.01], -1)
    h = 0.5 + (mott2 - 0.5) * 0.5 + (grain - 0.5) * 0.25 - crack * 0.7 + lich * 0.1
    rough = 0.5 + (mott2 - 0.5) * 0.2 + lich * 0.3
    cav = 1 - np.clip(crack * 0.9, 0, 1)
    return alb, h, 2.4, np.stack([rough, cav, lich], -1)


def sand():
    """Wind-rippled dry sand: soft warped ripples, gentle drifts, fine grain."""
    x, y = grid()
    w = fnoise(90, 2.4, 1, 6) - 0.5
    w2 = fnoise(91, 2.0, 2, 20) - 0.5
    rip = np.sin((y + w * 120 + w2 * 30) * 2 * np.pi * 11 / N) * 0.5 + 0.5
    rip = smooth(0.0, 1.0, rip)
    drift = fnoise(92, 2.4, 1, 8)
    grain = fnoise(93, 0.8, 60, 400)
    patch = fnoise(94, 2.0, 2, 30)
    v = 0.5 + (rip - 0.5) * 0.05 + (drift - 0.5) * 0.10 + (grain - 0.5) * 0.08 + (patch - 0.5) * 0.06
    h = 0.5 + (rip - 0.5) * 0.7 + (grain - 0.5) * 0.1
    return tint(v, (1.0, 0.99, 0.95)), h, 1.6, np.stack([0.5 + (grain - 0.5) * 0.2, 1 - (1 - rip) * 0.2, rip * 0.0], -1)


def moss():
    """Soft rounded cushion clumps: lit tops, shaded gaps, hue drift."""
    clump = fnoise(100, 1.2, 14, 90)
    cl = smooth(0.15, 0.85, clump)
    fine = fnoise(101, 1.0, 50, 300)
    mott = fnoise(102, 2.2, 1, 14)
    hue = fnoise(103, 2.4, 1, 6)
    v = 0.5 + (cl - 0.5) * 0.10 + (fine - 0.5) * 0.10 + (mott - 0.5) * 0.12
    alb = np.stack([v * (0.96 + hue * 0.08), v * 1.03, v * (0.93 + (1 - hue) * 0.06)], -1)
    h = 0.5 + cl * 0.6 + (fine - 0.5) * 0.25
    return alb, h, 2.0, np.stack([0.5 + (fine - 0.5) * 0.2, 1 - (1 - cl) * 0.5, np.zeros((N, N))], -1)


def grass():
    """Winter grass from above: dry-brush blade strokes at drifting angles, mixed
    tan and olive."""
    base = fnoise(110, 0.8, 30, 330)
    blades = np.zeros((N, N))
    for k, ang in enumerate([1.2, 1.7, 2.1, 0.7]):
        blades += brush(base, 111 + k, 60, ang, 1.4) - 0.5
    blades = blades / 4 * 3.0 + 0.5
    clump = fnoise(115, 2.0, 3, 50)
    patch = fnoise(116, 2.4, 1, 6)
    v = 0.5 + (blades - 0.5) * 0.34 + (clump - 0.5) * 0.14
    t_a = np.array([1.06, 1.0, 0.84])
    t_b = np.array([0.90, 1.04, 0.92])
    t = t_a * (1 - patch[..., None]) + t_b * patch[..., None]
    alb = v[..., None] * t
    h = 0.5 + (blades - 0.5) * 0.8 + (clump - 0.5) * 0.2
    return alb, h, 2.0, np.stack([0.5 + (blades - 0.5) * 0.15, 1 - np.clip((0.5 - blades) * 0.8, 0, 1), np.zeros((N, N))], -1)


TEXTURES = {'plaster': plaster, 'wood': wood, 'clapboard': clapboard,
            'stone_courses': stone_courses, 'rust': rust,
            'granite': granite, 'sand': sand, 'moss': moss, 'grass': grass}


def main(argv):
    global N
    args = [a for a in argv if not a.startswith('--')]
    if '--size' in argv:
        N = int(argv[argv.index('--size') + 1])
        args = [a for a in args if a != str(N)]
    if not args:
        print(__doc__)
        return 1
    out = args[0]
    names = args[1:] or list(TEXTURES)
    os.makedirs(out, exist_ok=True)
    for name in names:
        alb, h, st, orm = TEXTURES[name]()
        Image.fromarray(to_u8(alb)).save(os.path.join(out, name + '_albedo.png'), optimize=True)
        Image.fromarray(to_normal(h, st)).save(os.path.join(out, name + '_normal.png'), optimize=True)
        Image.fromarray(to_u8(orm)).save(os.path.join(out, name + '_orm.png'), optimize=True)
        lum = alb.mean(-1)
        print('%-14s albedo mean %.3f std %.3f' % (name, lum.mean(), lum.std()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
