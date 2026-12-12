"""Island boulders from the Quaternius "Ultimate Nature Pack" (CC0, https://opengameart.org/content/low-poly-nature-pack-1).

Not modelled here: converted for the game. The pack's rocks are 70-130 triangle faceted forms with big clean planes, which
read better than anything we generated. The conversion keeps the faceting and adds what the painterly shader does not know:
a granite palette (pink-grey, warm top / cool foot), a vertex-colour foot that is dark and wet-blue where the tide reaches
and a pale barnacle line above it, lichen on the Moss variants. Scaled so the longest horizontal side is 2.0 m with the
foot flat at y = -0.32, the same box as the factory rock, so Rocks.tscn (which scales each instance 1.7-4x) takes it
unchanged through PropLoader.

    LIB_NATURE_DIR=<unzipped FBX folder>  tools/blender/build_prop.sh rock_0 ground
Default: assets/library/.cache/quaternius_nature_pack/FBX (from ultimate_nature_pack_by_quaternius_1.zip).
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
import bpy, bmesh
from mathutils import Vector

BASE_Y = -0.32
GRANITE = (0.20, 0.19, 0.18)       # linear; the painterly shader lifts it with the sky
LICHEN = (0.20, 0.25, 0.13)

def build(name, fbx, size=2.0, spin=0.0):
    out, _ = K.args()
    K.begin(out)
    src = os.environ.get("LIB_NATURE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "library", ".cache", "quaternius_nature_pack", "FBX"))
    bpy.ops.import_scene.fbx(filepath=os.path.join(src, fbx + ".fbx"))
    ob = [o for o in bpy.data.objects if o.type == "MESH"][0]
    ob.name = name
    ob.rotation_euler.rotate_axis("Z", spin); bpy.context.view_layer.update()
    # Footprint to `size`, centre on x/y, foot to BASE_Y (Blender z is up here, glTF y after export).
    f = size / max(ob.dimensions.x, ob.dimensions.y)
    ob.scale = (f, f, f); bpy.context.view_layer.update()
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2; cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    low = min(p.z for p in pts); top = max(p.z for p in pts)
    ob.location += Vector((-cx, -cy, BASE_Y - low)); bpy.context.view_layer.update()
    # Chiselled, not faceted: bevel every edge so it catches the light and wear reads (the material-depth shader works from
    # normals), chip the surface a little, then smooth-shade with hard edges only where faces really turn.
    mod = ob.modifiers.new("bevel", "BEVEL"); mod.width = 0.07; mod.segments = 3; mod.limit_method = "ANGLE"; mod.angle_limit = math.radians(20)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="bevel")
    import numpy as np
    co = np.array([v.co[:] for v in ob.data.vertices])
    co += 0.010 * np.stack([K.noise3(co, 1.6, 11), K.noise3(co, 1.6, 12), K.noise3(co, 1.6, 13)], 1)
    for v, c in zip(ob.data.vertices, co): v.co = c.tolist()
    # keep the foot flat after the chipping
    zlow = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
    for v in ob.data.vertices:
        w = ob.matrix_world @ v.co
        if w.z < BASE_Y + 0.02: v.co.z += (BASE_Y - w.z) / max(ob.scale.z, 1e-6)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for e in bm.edges:
        if len(e.link_faces) == 2: e.smooth = e.calc_face_angle(0.0) < math.radians(38)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(ob.data); bm.free()
    # One material (vertex colour does the work); remember which polygons were lichen.
    mats = [m.name for m in ob.data.materials]
    lichen_faces = {p.index for p in ob.data.polygons if "Green" in mats[p.material_index]}
    me = ob.data
    me.materials.clear()
    # The project's own tileable granite albedo (assets/textures/granite_albedo.png), box-projected, so the rocks share the
    # breakup of the sea stacks and terrain rocks. All the large-scale colour (wet foot, barnacle line, lichen) is vertex colour.
    from PIL import Image
    tex = os.path.join(K.OUT, "granite_albedo.png")
    Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "textures", "granite_albedo.png")).convert("RGB").resize((256, 256), Image.LANCZOS).save(tex, optimize=True)   # 256 px keeps the six GLBs small
    m = K.mat_image("Granite", tex, rough=0.92, vcol="Col")
    uvl = me.uv_layers.new(name="UV0")
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            w = ob.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            u, v = ((w.y, w.z) if ax == 0 else (w.x, w.z) if ax == 1 else (w.x, w.y))
            uvl.data[li].uv = (u * 0.5, v * 0.5)
    me.materials.append(m)
    lay = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    height = (top - low) or 1.0
    loops = me.loops
    for p in me.polygons:
        lich = p.index in lichen_faces
        for li in p.loop_indices:
            v = me.vertices[loops[li].vertex_index].co
            h = ((ob.matrix_world @ v).z - (BASE_Y)) / (height if height > 0 else 1)      # 0 at the foot, 1 at the top
            c = Vector((0.80, 0.78, 0.77))                                                # dry granite (multiplier, never above 1)
            ao = 0.62 + 0.38 * min(1.0, h / 0.35)                                       # contact darkening
            wet = 1.0 - min(1.0, max(0.0, (h - 0.10) / 0.18))                           # tide-wet foot
            bar = max(0.0, 1.0 - abs(h - 0.34) / 0.07)                                  # pale barnacle line
            c = c * (1 - wet) + Vector((0.40, 0.48, 0.58)) * wet
            c = c * (1 - 0.7 * bar) + Vector((1.0, 0.98, 0.92)) * 0.7 * bar
            c = Vector((c.x * (0.92 + 0.08 * h), c.y * (0.96 + 0.04 * h), c.z * (1.0 - 0.06 * h)))   # warm top, cool foot
            if lich:
                c = Vector((0.62, 0.82, 0.42))
            lay.data[li].color = (min(c.x, 1.0) * ao, min(c.y, 1.0) * ao, min(c.z, 1.0) * ao, 1.0)
    me.color_attributes.active_color = lay
    bpy.ops.object.select_all(action="SELECT")
    K.export_glb(name)
