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
GRANITE = (0.15, 0.142, 0.14)       # linear; the painterly shader lifts it with the sky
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
    # One material (vertex colour does the work); remember which polygons were lichen.
    mats = [m.name for m in ob.data.materials]
    lichen_faces = {p.index for p in ob.data.polygons if "Green" in mats[p.material_index]}
    me = ob.data
    me.materials.clear()
    m = K.mat_plain("Granite", GRANITE, 0.92, 0.0)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    mx.inputs["A"].default_value = (*GRANITE, 1.0)
    nt.links.new(a.outputs["Color"], mx.inputs["B"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    me.materials.append(m)
    lay = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    height = (top - low) or 1.0
    loops = me.loops
    for p in me.polygons:
        lich = p.index in lichen_faces
        for li in p.loop_indices:
            v = me.vertices[loops[li].vertex_index].co
            h = ((ob.matrix_world @ v).z - (BASE_Y)) / (height if height > 0 else 1)      # 0 at the foot, 1 at the top
            c = Vector((1.0, 1.0, 1.0))
            ao = 0.60 + 0.40 * min(1.0, h / 0.35)                                       # contact darkening
            wet = 1.0 - min(1.0, max(0.0, (h - 0.10) / 0.18))                           # tide-wet foot
            bar = max(0.0, 1.0 - abs(h - 0.34) / 0.07)                                  # pale barnacle line
            c = c * (1 - wet) + Vector((0.45, 0.55, 0.65)) * wet
            c = c * (1 - 0.5 * bar) + Vector((2.0, 1.9, 1.7)) * 0.5 * bar
            warm = 0.92 + 0.14 * h                                                       # warm top, cool foot
            c = Vector((c.x * warm, c.y * (0.96 + 0.06 * h), c.z * (1.02 - 0.10 * h)))
            if lich:
                c = Vector((LICHEN[0] / GRANITE[0], LICHEN[1] / GRANITE[1], LICHEN[2] / GRANITE[2])) * 1.0
            lay.data[li].color = (min(c.x, 1.6) * ao, min(c.y, 1.6) * ao, min(c.z, 1.6) * ao, 1.0)
    me.color_attributes.active_color = lay
    for p in me.polygons: p.use_smooth = False
    bpy.ops.object.select_all(action="SELECT")
    K.export_glb(name)
