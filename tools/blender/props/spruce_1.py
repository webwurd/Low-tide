"""spruce_1: Quaternius "Textured Stylized Trees" Pine_1, CC0 (https://opengameart.org/content/lowpoly-textured-trees).

The user picked this library tree over our procedural spruce attempts. This script only converts it for
the game (it is not modelled here): imports the FBX, builds materials from the pack's textures (the FBX
has none linked), puts the trunk base at y = -0.3 like the factory spruce, and exports a GLB with the
leaf cards alpha-clipped. The in-game material swap (painterly bark, foliage shader for the leaf cards)
happens in tools/vegetation_assets.gd.

    LIB_PACK_DIR=<unzipped pack>  tools/blender/build_prop.sh spruce_1 ground
Default pack dir: assets/library/.cache/quaternius_textured_trees (unzip textured_stylized_trees_-_may_2020.zip).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K
import bpy

OUT, _ = K.args()
K.begin(OUT)
pack = os.environ.get("LIB_PACK_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "library", ".cache", "quaternius_textured_trees"))
bpy.ops.import_scene.fbx(filepath=os.path.join(pack, "FBX", "Pine_1.fbx"))
for m in bpy.data.materials:
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    leaves = "eaves" in m.name
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(pack, "Textures", "Pine_Leaves.png" if leaves else "Tree_Bark.jpg")); t.image.pack()
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    if leaves:
        m.node_tree.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        m.surface_render_method = "DITHERED"; m.use_backface_culling = False
# Trunk base to y = -0.3 (glTF up), like the factory spruce; centre the footprint on the trunk.
ob = [o for o in bpy.data.objects if o.type == "MESH"][0]
ob.name = "spruce_1"
low = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
ob.location.z -= low + 0.3
bpy.context.view_layer.update()
bpy.ops.object.select_all(action="SELECT")
K.export_glb("spruce_1")
