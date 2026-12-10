"""Wall shelf with books (replaces the factory 'shelf_books'): two plank shelves on timber brackets.

    python tools/blender/props/shelf_books.py -- <outdir> [font.ttf]

Origin: bottom shelf's back edge on the wall plane (z = 0), centred on x, faces +Z, 1.2 m wide,
shelves 0.42 m apart and 0.26 m deep like the factory shelf. Used twice (front wall and side wall).
Books are nautical manuals with printed spines in the project serif; the mug that sits on it is its own prop.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
from prop_kit import (bmesh, bpy, Matrix, np, fbm, lathe, tube, box, cyl, uv_box, finish, mat_image, mat_plain,
                      save_book_atlas, add_book)

OUT, FONT = K.args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "fonts")
SERIF = FONT or os.path.join(ASSETS, "CormorantGaramond.ttf")
K.begin(OUT, SERIF)
rng = K.rng
import random
rnd = random.Random(11)
TEX = {k: os.path.join(OUT, f"tex_{k}.png") for k in ("wood", "books")}
K.tex_wood(TEX["wood"], (0.24, 0.19, 0.14), (0.36, 0.29, 0.22), 14, scuff=0.12, worn=(0.52, 0.43, 0.33))
save_book_atlas(TEX["books"], SERIF)
M_WOOD = mat_image("ShelfWood", TEX["wood"], 0.7)
M_BOOKS = mat_image("Books", TEX["books"], 0.85)
M_IRON = mat_plain("Iron", (0.06, 0.06, 0.06), 0.55, 0.5)
M_BRASS = mat_plain("Brass", (0.62, 0.44, 0.19), 0.45, 1.0)

bm = bmesh.new()
box(bm, 0, 0, 0.13, 1.2, 0.03, 0.26); box(bm, 0, 0.42, 0.13, 1.2, 0.03, 0.26)
for sx in (-0.58, 0.58):
    box(bm, sx, 0.21, 0.13, 0.03, 0.45, 0.26)
box(bm, 0, 0.215, 0.006, 1.14, 0.40, 0.012)                    # back board
box(bm, 0, 0.045, 0.254, 1.14, 0.06, 0.012)                    # front lip on the lower shelf (keeps books from sliding)
uv_box(bm, 1.2); finish("Shelf", bm, M_WOOD, bevel=0.004)
bm = bmesh.new()
for sx in (-0.45, 0.45):                                       # shaped brackets under the lower shelf
    box(bm, sx, -0.09, 0.05, 0.04, 0.14, 0.04)
    s = len(bm.verts)
    box(bm, sx, -0.12, 0.13, 0.04, 0.03, 0.20)
    box(bm, sx, -0.07, 0.19, 0.04, 0.03, 0.14)
uv_box(bm, 1.2); finish("Brackets", bm, M_WOOD)

# Books on both shelves, leaning and stacked here and there; a gap at the left of the top shelf.
bm = bmesh.new()
for shelf in range(2):
    x = -0.55
    y0 = 0.015 + shelf * 0.42
    stop = 0.50 if shelf == 0 else 0.30
    while x < stop:
        w = rnd.uniform(0.025, 0.055)
        h = rnd.uniform(0.2, 0.3) if shelf == 0 else rnd.uniform(0.16, 0.26)
        lean = 0.0 if rnd.random() > 0.12 else rnd.uniform(-0.22, 0.22)
        add_book(bm, x + w / 2, y0, 0.12, w, h, rnd.uniform(0.15, 0.21), rnd.randrange(16), lean)
        x += w + 0.003 + (0.05 * abs(math.sin(lean * 4)) if lean else 0)
# A flat stack on the top shelf's right end, and a bookend.
for i, (w, h, d) in enumerate(((0.22, 0.04, 0.17), (0.20, 0.035, 0.15), (0.18, 0.03, 0.14))):
    add_book(bm, 0.45 + rnd.uniform(-0.01, 0.01), 0.435 + i * 0.04 + 0.0, 0.13, w, h, d, rnd.randrange(16), 0.0, math.pi / 2 + rnd.uniform(-0.1, 0.1))
finish("Books", bm, M_BOOKS)
bm = bmesh.new(); box(bm, 0.36, 0.0 + 0.1, 0.12, 0.006, 0.17, 0.12); box(bm, 0.36, 0.015 + 0.003, 0.12, 0.05, 0.006, 0.12)
finish("Bookend", bm, M_BRASS)
for o in sorted(bpy.data.objects, key=lambda o: -len(o.data.polygons)):
    print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
K.export_glb("shelf_books")
