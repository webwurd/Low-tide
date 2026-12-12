"""Shared helpers for building game props headless in Blender (bpy), exported as GLB.

Models are authored in glTF/Godot space (+Y up, front faces +Z, 1 unit = 1 m) and
rotated into Blender space only when the mesh is written, so coordinates in a prop
script can be read straight off the game's axes. See .claude/skills/blender-props.
"""
import math, os, sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = "."
FONT = None
rng = np.random.default_rng(7)
GL2BL = Matrix.Rotation(math.radians(90), 4, "X")      # (x, y, z) -> (x, -z, y)

def begin(out_dir, font=None, seed=7):
    """Empty scene, output folder, optional font (the project's Cormorant Garamond)."""
    global OUT, FONT, rng
    OUT = out_dir; FONT = font; rng = np.random.default_rng(seed)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

def args():
    """(out_dir, font_path) from the command line after `--`, or the first two arguments."""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return a[0], (a[1] if len(a) > 1 else None)

# ---------------------------------------------------------------- textures
def fbm(size, octaves=(4, 8, 16, 32, 64), weights=None):
    out = np.zeros((size, size), np.float32)
    weights = weights or [1.0 / (i + 1) for i in range(len(octaves))]
    for o, w in zip(octaves, weights):
        g = rng.random((o, o)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        out += w * np.asarray(im, np.float32) / 255.0
    out -= out.min(); out /= out.max()
    return out

def save_wood(path, size=512):
    n_low = fbm(size, (2, 3, 5))
    n_hi = fbm(size, (32, 64, 128), [1, .6, .35])
    xs = np.linspace(0, 1, size, dtype=np.float32)[None, :].repeat(size, 0)
    # Vertical grain: stripes across u, bent by low-frequency noise, stretched along v.
    g = np.sin((xs * 38.0 + n_low * 9.0) * math.pi) * 0.5 + 0.5
    g = g * 0.6 + n_hi * 0.4
    dark = np.array([0.105, 0.060, 0.038]); light = np.array([0.235, 0.140, 0.078])
    col = dark[None, None] + (light - dark)[None, None] * g[..., None]
    # Pores and a soft wear at the edges of the tile are left to the vertex light, not baked.
    img = (np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    Image.fromarray(img).save(path)


def _save_rgb(path, col):
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(path)

def tex_wood(path, dark, light, freq=30.0, size=512, scuff=0.0, worn=None):
    """Vertical-grain wood in sRGB colours dark..light. scuff: 0..1 pale wear flecks; worn: pale rub colour."""
    n_low = fbm(size, (2, 3, 5)); n_hi = fbm(size, (32, 64, 128), [1, .6, .35])
    xs = np.linspace(0, 1, size, dtype=np.float32)[None, :].repeat(size, 0)
    g = np.sin((xs * freq + n_low * 9.0) * math.pi) * 0.5 + 0.5
    g = g * 0.55 + n_hi * 0.45
    col = np.array(dark) + (np.array(light) - np.array(dark)) * g[..., None]
    if scuff > 0:
        w = fbm(size, (8, 16, 32, 64), [1, .8, .5, .3])
        col = np.where((w > 1 - scuff)[..., None], np.array(worn or light) * 1.1, col)
    _save_rgb(path, col)

def tex_noise(path, a, b, scales=(3, 6, 12, 24, 48), weights=None, size=512, specks=0.0, speck_col=None):
    """Mottled surface between two sRGB colours (plaster, enamel, stone, iron...)."""
    n = fbm(size, scales, weights)
    col = np.array(a) + (np.array(b) - np.array(a)) * n[..., None]
    if specks > 0:
        m = rng.random((size, size)) > 1 - specks
        col[m] = np.array(speck_col or b)
    _save_rgb(path, col)

def tex_fabric(path, rgb, weave=96, var=0.12, size=512, stripe=None):
    """Woven cloth: fine warp/weft ticks plus soft mottling. stripe=(rgb, period_px, width_px) for ticking."""
    n = fbm(size, (3, 6, 12, 24), [1, .6, .4, .3])
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    w = (np.sin(xx * weave / size * math.pi) * np.sin(yy * weave / size * math.pi)) * 0.5 + 0.5
    col = np.array(rgb)[None, None] * (1 - var + var * 2 * (0.5 * n + 0.5 * w))[..., None]
    if stripe:
        c2, per, wd = stripe
        m = ((xx % per) < wd)
        col[m] = np.array(c2)[None] * (0.9 + 0.2 * w[m])[..., None]
    _save_rgb(path, col)

def tex_paper(path, tint=(0.92, 0.88, 0.76), size=512):
    n = fbm(size, (3, 6, 12, 24, 64), [1, .5, .4, .3, .2])
    col = np.array(tint)[None, None] * (0.9 + 0.14 * n)[..., None]
    _save_rgb(path, col)

# ---------------------------------------------------------------- materials and geometry

def mat_image(name, path, rough=0.7, metal=0.0, emit_path=None, emit_strength=1.0, vcol=None):
    """Image-textured material. emit_path: a second image that glows (a lit dial); same UVs."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path); t.image.pack()
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if vcol:     # multiply the texture by a vertex colour layer: the glTF exporter then writes it as COLOR_0
        a = m.node_tree.nodes.new("ShaderNodeVertexColor"); a.layer_name = vcol
        mx = m.node_tree.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        m.node_tree.links.new(t.outputs["Color"], mx.inputs["A"]); m.node_tree.links.new(a.outputs["Color"], mx.inputs["B"])
        m.node_tree.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit_path:
        e = m.node_tree.nodes.new("ShaderNodeTexImage")
        e.image = bpy.data.images.load(emit_path); e.image.pack()
        m.node_tree.links.new(e.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit_strength
    return m

def mat_glow(name, rgb, strength=1.0, rough=0.5):
    """Plain emissive material (a pilot lamp, a hot coal)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb, 1.0)
    b.inputs["Emission Strength"].default_value = strength
    return m

def mat_glass(name, rgb=(0.8, 0.85, 0.9), alpha=0.22, rough=0.05):
    """Clear glass (lamp chimneys, windows). Alpha-blended, so PropLoader leaves it as authored."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    else:
        m.blend_method = "BLEND"
    return m

def tube(bm, pts, r, seg=5):
    """Round tube of radius r along a polyline of points (coiled cords, handles, wire)."""
    from mathutils import Vector
    pts = [Vector(p) for p in pts]
    rings = []
    u = None
    for i, p in enumerate(pts):
        a = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        a.normalize()
        if u is None:
            ref = Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))
            u = a.cross(ref).normalized()
        else:
            u = (u - a * u.dot(a)).normalized()          # parallel transport: no twist along the tube
        v = a.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])

def mat_plain(name, rgb, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m


def lathe(bm, profile, seg):
    """Revolve [(r, z), ...] about the z axis; first/last r == 0 closes the solid."""
    rings = []
    for r, z in profile:
        if r == 0:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))
                          for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[k2], b[k]))
            elif len(b) == 1:
                bm.faces.new((a[k], a[k2], b[0]))
            else:
                bm.faces.new((a[k], a[k2], b[k2], b[k]))

def torus(bm, major, minor, z, seg=40, tube=6):
    ring = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(tube):
            b = 2 * math.pi * j / tube
            rr = major + minor * math.cos(b)
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z + minor * math.sin(b))))
        ring.append(row)
    for i in range(seg):
        for j in range(tube):
            bm.faces.new((ring[i][j], ring[(i + 1) % seg][j], ring[(i + 1) % seg][(j + 1) % tube], ring[i][(j + 1) % tube]))

def box(bm, cx, cy, cz, sx, sy, sz):
    return bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))

def cyl(bm, cx, cy, z0, z1, r, seg):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=z1 - z0,
                          matrix=Matrix.Translation((cx, cy, (z0 + z1) / 2)))

def uv_box(bm, scale=2.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            u, v = (p.z, p.y) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
            l[uv].uv = (u * scale, v * scale)

def uv_round(bm, rad, scale=2.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            if abs(f.normal.z) > 0.7:
                l[uv].uv = (p.x * scale, p.y * scale)
            else:
                l[uv].uv = (math.atan2(p.y, p.x) / (2 * math.pi) * rad * 2 * math.pi * scale, p.z * scale)

def uv_planar(bm, half_w, half_h, cx=0.0, cy=0.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((p.x - cx) / (2 * half_w) + 0.5, (p.y - cy) / (2 * half_h) + 0.5)

def uv_topdown(bm, cx, cz, sx, sz):
    """Planar UVs looking straight down (x, z): rugs, quilts, desk tops. Side faces smear, which is fine."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((p.x - cx) / sx + 0.5, -(p.z - cz) / sz + 0.5)

def soft_box(bm, cx, cy, cz, sx, sy, sz, cuts=4, round_r=0.04, lump=0.0, seed=0):
    """A cushion/quilt/pillow: subdivided box with rounded edges and soft lumps on the upper surface."""
    import random
    rnd = random.Random(seed)
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    hx, hy, hz = sx / 2 - round_r, sy / 2 - round_r * 0.8, sz / 2 - round_r
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    for v in bm.verts:
        p = v.co.copy()
        inner = type(p)((max(-hx, min(hx, p.x)), max(-hy, min(hy, p.y)), max(-hz, min(hz, p.z))))
        d = p - inner
        if d.length > 1e-6:
            d.normalize(); v.co = inner + d * round_r
        if lump and v.co.y > 0:
            v.co.y += lump * (math.sin(v.co.x * 9 + ph[0]) * math.sin(v.co.z * 7 + ph[1]) * 0.6 + math.sin(v.co.x * 17 + ph[2] + v.co.z * 5) * 0.25)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, cz))

BOOK_TITLES = ["Coast Pilot", "Light List", "Tides and Currents", "Bowditch", "Seamanship", "Knots and Splices", "Lloyd's Register",
               "The Keeper's Manual", "Fog Signals", "Weather at Sea", "Marine Radio", "Maine Coast", "Log 1971", "Almanac"]
BOOK_COLS = 16

def save_book_atlas(path, font_path, w=1024, h=512):
    """A row of 16 worn book spines (muted cloth and leather, gilt bands, vertical titles) for add_book."""
    pal = [(0.30, 0.13, 0.11), (0.14, 0.22, 0.28), (0.24, 0.28, 0.16), (0.42, 0.32, 0.17), (0.17, 0.14, 0.13), (0.55, 0.50, 0.42),
           (0.20, 0.16, 0.26), (0.12, 0.26, 0.22)]
    cw = w // BOOK_COLS
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(font_path, 34)
    try: f.set_variation_by_axes([700])
    except Exception: pass
    n = fbm(1024, (3, 6, 12, 24, 64), [1, .6, .4, .3, .2])[:h, :w]
    for i in range(BOOK_COLS):
        c = pal[i % len(pal)]
        base = np.array(c) * (0.85 + 0.2 * rng.random())
        cell = np.ones((h, cw, 3), np.float32) * base
        cell *= (0.84 + 0.22 * n[:, i * cw:(i + 1) * cw])[..., None]
        im = Image.fromarray((np.clip(cell, 0, 1) * 255).astype(np.uint8))
        dd = ImageDraw.Draw(im)
        gold = (170, 140, 80) if sum(c) < 1.2 else (60, 50, 40)
        for y in (30, 46, h - 46, h - 30):
            dd.line([4, y, cw - 4, y], fill=gold, width=2)
        title = BOOK_TITLES[i % len(BOOK_TITLES)]
        layer = Image.new("RGBA", (h - 140, cw), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text(((h - 140) / 2, cw / 2), title, font=ImageFont.truetype(font_path, 30), fill=gold + (255,), anchor="mm")
        layer = layer.rotate(-90, expand=True)
        im.paste(layer, (0, 70), layer)
        img.paste(im, (i * cw, 0))
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    img.save(path)

def add_book(bm, cx, y0, cz, w, h, d, col, lean=0.0, yaw=0.0):
    """A book standing on y0 at (cx, cz), spine facing +Z (yaw turns it), leaning `lean` rad about Z.
    The spine takes atlas column `col`; the other faces take that cell's plain cloth."""
    cw = 1.0 / BOOK_COLS
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, h, d, 1.0)))
    faces = {f for v in res["verts"] for f in v.link_faces}
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        n = f.normal
        for l in f.loops:
            p = l.vert.co
            if n.z > 0.5:
                l[uv].uv = ((col + p.x / w + 0.5) * cw, p.y / h + 0.5)
            else:
                l[uv].uv = ((col + 0.5) * cw, 0.97)
    m = Matrix.Translation((cx, y0, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(lean, 4, "Z") @ Matrix.Translation((0, h / 2, 0))
    bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

def finish(name, bm, material, bevel=0.0, parent=None, pivot=None, smooth=None, recalc=True):
    """pivot: glTF-space point that becomes the object origin (needles, knobs, handsets turn about it)."""
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    if pivot is not None:
        bmesh.ops.translate(bm, verts=bm.verts, vec=(-pivot[0], -pivot[1], -pivot[2]))
    bm.transform(GL2BL)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    if pivot is not None:
        ob.location = GL2BL.to_3x3() @ Vector(pivot)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material)
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL"); m.width = bevel; m.segments = 2; m.limit_method = "ANGLE"
        m.angle_limit = math.radians(35)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="bevel")
    if smooth is None:
        smooth = bool(bevel) or name in ("Case", "Bezel", "Hub", "Finial")
    for p in me.polygons:
        p.use_smooth = smooth
    return ob


def export_glb(name):
    """Export every object in the scene to <OUT>/<name>.glb (materials and textures embedded)."""
    bpy.ops.object.select_all(action="SELECT")
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, export_yup=True,
                              export_materials="EXPORT", export_image_format="AUTO",
                              export_vertex_color="MATERIAL", export_active_vertex_color_when_no_material=False)
    tris = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            me = o.to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            o.to_mesh_clear()
    print("EXPORTED", path, os.path.getsize(path), "bytes,", tris, "triangles")
    return path


# ---------------------------------------------------------------- timber members (added for the exterior landmarks)
def timber(bm, m, size, rnd, tile=2.5):
    """Cube with transform m (unit cube -> member of dimensions `size`); the grain texture runs along
    the member's longest axis (texture: grain down the image, e.g. timber_tex). rnd: random.Random."""
    verts = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]
    inv = m.inverted()
    uv = bm.loops.layers.uv.verify()
    long_ax = max(range(3), key=lambda i: size[i])
    off = rnd.random()
    for f in {f for v in verts for f in v.link_faces}:
        nl = inv.to_3x3() @ f.normal
        ax = max(range(3), key=lambda i: abs(nl[i]))
        for l in f.loops:
            c = inv @ l.vert.co
            if ax == long_ax:                      # end grain
                o = [i for i in range(3) if i != long_ax]
                l[uv].uv = (c[o[0]] * size[o[0]] * tile + off, c[o[1]] * size[o[1]] * tile)
            else:
                o = [i for i in range(3) if i != long_ax and i != ax][0]
                l[uv].uv = (c[o] * size[o] * tile + off, c[long_ax] * size[long_ax] * 0.9 + off)
    return verts

def rbox(bm, cx, cy, cz, sx, sy, sz, rnd, yaw=0.0, roll=0.0, pitch=0.0, tile=2.5):
    """timber() from a centre, size and small rotations (radians)."""
    m = (Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(roll, 4, "Z")
         @ Matrix.Rotation(pitch, 4, "X") @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    return timber(bm, m, (sx, sy, sz), rnd, tile)

def beam_between(bm, a, b, w, h, rnd, tile=2.5):
    """Square member from point a to point b (braces, stays)."""
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    up = Vector((0, 0, 1)) if abs(d.normalized().z) < 0.9 else Vector((1, 0, 0))
    z = d.normalized(); x = up.cross(z).normalized(); y = z.cross(x)
    m = Matrix((x * w, y * h, z * L)).transposed().to_4x4()
    m.translation = (a + b) / 2
    timber(bm, m, (w, h, L), rnd, tile)

def timber_tex(path, dark, light, size=512, freq=22.0):
    """Silvered timber: fine grain down the image, pale salt streaks, a few dark weather checks."""
    n_low = fbm(size, (2, 3, 5)); n_hi = fbm(size, (48, 96, 192), [1, .6, .35])
    xs = np.linspace(0, 1, size, dtype=np.float32)[None, :].repeat(size, 0)
    g = np.sin((xs * freq + n_low * 2.5) * math.pi) * 0.5 + 0.5
    g = g * 0.4 + n_hi * 0.6
    col = np.array(dark) + (np.array(light) - np.array(dark)) * g[..., None]
    col = col * (0.85 + 0.3 * fbm(size, (4, 12, 40), [1, .6, .3])[..., None])
    checks = (fbm(size, (96, 192), [1, .6]) > 0.8) & (xs % 0.25 < 0.02)
    col[checks] *= 0.55
    _save_rgb(path, col)


# ---------------------------------------------------------------- hand-wound faces and wrapping textures (lighthouse)
class FaceBuilder:
    """bmesh wrapper that shares vertices and flips each face to point along a wanted direction,
    so open or revolved surfaces get correct normals without recalc_face_normals."""
    def __init__(self):
        self.bm = bmesh.new(); self.cache = {}; self.uv = self.bm.loops.layers.uv.verify()
    def v(self, p):
        k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if k not in self.cache: self.cache[k] = self.bm.verts.new(p)
        return self.cache[k]
    def face(self, pts, uvs, want):
        vs, us = [], []
        for p, u in zip(pts, uvs):
            vv = self.v(p)
            if vs and vs[-1] is vv: continue
            vs.append(vv); us.append(u)
        if len(vs) > 1 and vs[0] is vs[-1]: vs.pop(); us.pop()
        if len(set(vs)) < 3: return
        n = Vector((0, 0, 0))
        for i in range(len(vs)):
            a = vs[i].co; b = vs[(i + 1) % len(vs)].co
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if n.dot(Vector(want)) < 0:
            vs.reverse(); us.reverse()
        try: f = self.bm.faces.new(vs)
        except ValueError: return
        for l in f.loops:
            l[self.uv].uv = us[vs.index(l.vert)]

def wrap_x(a):
    """Make a 2-D array wrap seamlessly left-to-right (cross-fade with a half-rolled copy)."""
    n = a.shape[1]; x = np.linspace(0, 1, n)
    w = (1 - np.abs(2 * x - 1))[None, :]
    if a.ndim == 3: w = w[..., None]
    return a * w + np.roll(a, n // 2, 1) * (1 - w)

def wrap_xy(a):
    """Make a square array tile seamlessly in both directions."""
    n = a.shape[0]; t = 1 - np.abs(2 * np.linspace(0, 1, n) - 1)
    tx = t[None, :]; ty = t[:, None]
    if a.ndim == 3: tx = tx[..., None]; ty = ty[..., None]
    return (a * tx * ty + np.roll(a, n // 2, 1) * (1 - tx) * ty + np.roll(a, n // 2, 0) * tx * (1 - ty)
            + np.roll(np.roll(a, n // 2, 0), n // 2, 1) * (1 - tx) * (1 - ty))

def save_rgb(path, col):
    _save_rgb(path, col)


def ylathe(fb, profile, seg, uvfn):
    """Revolve profile [(r, y), ...] about the y axis into FaceBuilder `fb`, +Z at angle 0. Walk the profile with the outside on
    its right (up the wall, inward across a top). uvfn(k_frac, r, y) -> (u, v). Points are (r sin a, y, r cos a)."""
    P = lambda rr, y, a: (rr * math.sin(a), y, rr * math.cos(a))
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        dr, dy = r1 - r0, y1 - y0
        L = math.hypot(dr, dy)
        if L < 1e-6: continue
        nr, ny = dy / L, -dr / L
        for k in range(seg):
            a0, a1 = TAU_ * k / seg, TAU_ * (k + 1) / seg
            am = (a0 + a1) / 2
            fb.face([P(r0, y0, a0), P(r0, y0, a1), P(r1, y1, a1), P(r1, y1, a0)],
                    [uvfn(k / seg, r0, y0), uvfn((k + 1) / seg, r0, y0), uvfn((k + 1) / seg, r1, y1), uvfn(k / seg, r1, y1)],
                    (nr * math.sin(am), ny, nr * math.cos(am)))

TAU_ = 2 * math.pi


# ---------------------------------------------------------------- organic helpers (rocks, plants)
def noise3(pts, freq=1.0, seed=0):
    """Smooth 3D value noise in -1..1 for an (N, 3) array of points (lattice hash + smoothstep)."""
    p = np.asarray(pts, np.float64) * freq
    i = np.floor(p).astype(np.int64); f = p - i
    f = f * f * (3 - 2 * f)
    def h(ix, iy, iz):
        n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1.0
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out

def fbm3(pts, freq=1.0, octaves=4, seed=0):
    out = 0.0; amp = 1.0; tot = 0.0
    for o in range(octaves):
        out = out + amp * noise3(pts, freq * 2 ** o, seed + o * 17); tot += amp; amp *= 0.5
    return out / tot

def decimate(bm, ratio):
    """Collapse-decimate a bmesh through a temporary mesh object (keeps hard shapes, drops flat detail)."""
    me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE"); m.ratio = ratio
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="d")
    out = bmesh.new(); out.from_mesh(ob.data)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return out

def vcolors(bm, fn, name="Col"):
    """Write a vertex colour layer: fn(vertex, normal) -> (r, g, b) linear, 0..1."""
    lay = bm.loops.layers.float_color.get(name) or bm.loops.layers.float_color.new(name)
    for f in bm.faces:
        for l in f.loops:
            c = fn(l.vert, l.vert.normal)
            l[lay] = (c[0], c[1], c[2], 1.0)
