"""Placement of the shore clutter (lobster traps, fish crates, rope, buoys, drums, dory) -> scenes/island/Clutter.tscn.

    python tools/blender/clutter_layout.py heights   # list the (x, z) points that need terrain heights -> build/clutter_points.json
    python tools/blender/clutter_layout.py build     # read build/clutter_heights.json (sampled by Godot) and write the scene

Every item is a MeshInstance3D tagged with metadata/prop = <model name>; PropLoader swaps in assets/models/<name>.glb at load time
(the placeholder is a 2 cm box). Solid items get a StaticBody3D box so the player cannot walk through them.
"""
import json, math, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
PIER_TOP = 4.7
COT = (-8.5, 8.0, 1.5, 0.45)            # cottage x, y, z, yaw
def cottage(lx, lz):
    x0, y0, z0, yaw = COT
    return (x0 + lx * math.cos(yaw) + lz * math.sin(yaw), z0 - lx * math.sin(yaw) + lz * math.cos(yaw)), yaw

# (name, kind, x, z, y or None (sample terrain), yaw, tilt_z (radians lying on its side), stack_index)
ITEMS = []
def add(name, x, z, y=None, yaw=0.0, lie=False, extra=0.0, solid=None):
    ITEMS.append(dict(name=name, x=x, z=z, y=y, yaw=yaw, lie=lie, extra=extra, solid=solid))
# --- pier head: traps, crates, a coil, buoys and a drum
for k in range(3): add("lobster_trap", -1.05, 30.2, PIER_TOP, 0.04 * k, extra=0.32 * k, solid=(0.95, 0.42, 0.56))
for k in range(2): add("lobster_trap", -1.05, 31.45, PIER_TOP, -0.05 + 0.03 * k, extra=0.32 * k, solid=(0.95, 0.42, 0.56))
add("lobster_trap", 1.0, 26.4, PIER_TOP, 0.55, solid=(0.95, 0.42, 0.56))
for k in range(3): add("fish_crate", 1.05, 29.0, PIER_TOP, 0.1 - 0.05 * k, extra=0.30 * k, solid=(0.7, 0.3, 0.42))
add("fish_crate", 0.9, 29.95, PIER_TOP, -0.2, solid=(0.7, 0.3, 0.42))
add("rope_coil", -0.4, 22.5, PIER_TOP, 0.8)
for k, (bx, bz) in enumerate(((-0.45, 30.7), (-0.2, 31.05), (-0.55, 31.3))): add("lobster_buoy", bx, bz, PIER_TOP + 0.07, 0.6 * k, lie=True)
add("oil_drum", -1.0, 35.9, PIER_TOP, 0.0, solid=(0.58, 0.88, 0.58))
# --- shore by the pier root: an upturned dory with traps
add("dory", 6.2, 11.0, None, 0.35, solid=(4.3, 0.62, 1.4))
for k in range(2): add("lobster_trap", 4.0, 14.5, None, 0.3, extra=0.32 * k, solid=(0.95, 0.42, 0.56))
add("rope_coil", 7.8, 14.0, None, 2.0)
# --- the cottage yard
for (nm, lx, lz, yaw, ex) in (("lobster_trap", -4.45, -1.2, 0.1, 0.0), ("lobster_trap", -4.45, -1.2, -0.08, 0.32), ("lobster_trap", -4.45, -1.2, 0.05, 0.64),
                              ("lobster_trap", -4.45, -0.1, 1.5, 0.0)):
    (x, z), cy = cottage(lx, lz); add(nm, x, z, None, cy + yaw, extra=ex, solid=(0.95, 0.42, 0.56))
for (nm, lx, lz, yaw) in (("fish_crate", 2.4, 3.6, 0.2), ("fish_crate", 3.1, 3.5, -0.1), ("oil_drum", -4.4, 2.6, 0.0)):
    (x, z), cy = cottage(lx, lz); add(nm, x, z, None, cy + yaw, solid=((0.7, 0.3, 0.42) if nm == "fish_crate" else (0.58, 0.88, 0.58)))
(x, z), cy = cottage(-4.4, -2.6); add("lobster_buoy", x, z, None, cy, lie=True, extra=0.07)
(x, z), cy = cottage(-4.15, -2.4); add("lobster_buoy", x, z, None, cy + 1.2, lie=True, extra=0.07)
# --- the working-station dressing: split firewood under a tarp against the east wall, a hose coiled by the porch, a hose on the pier
(x, z), cy = cottage(4.35, -0.9); add("woodpile", x, z, None, cy + math.pi / 2, solid=(0.5, 0.95, 1.55))
(x, z), cy = cottage(3.4, 3.9); add("hose_coil", x, z, None, cy + 0.6)
add("hose_coil", 0.6, 24.6, PIER_TOP, 2.4)
# --- north cove
add("net_rack", -16.2, -48.6, None, 0.15, solid=(2.5, 1.7, 0.4))
add("oil_drum", -15.2, -50.4, None, 0.0, solid=(0.58, 0.88, 0.58))
add("fish_crate", -14.4, -50.7, None, 0.6, solid=(0.7, 0.3, 0.42))
add("lobster_trap", -18.6, -51.2, None, 1.2, solid=(0.95, 0.42, 0.56))

def points():
    return [(i["x"], i["z"]) for i in ITEMS if i["y"] is None]

def tscn(heights):
    hk = {tuple(round(float(a), 3) for a in k.split(",")): v for k, v in heights.items()}
    subs = ['[sub_resource type="BoxMesh" id="BoxMesh_ph"]\nsize = Vector3(0.02, 0.02, 0.02)\n']
    shape_ids = {}
    def shape(sz):
        if sz not in shape_ids:
            shape_ids[sz] = f"BoxShape3D_{len(shape_ids)}"
            subs.append(f'[sub_resource type="BoxShape3D" id="{shape_ids[sz]}"]\nsize = Vector3({sz[0]}, {sz[1]}, {sz[2]})\n')
        return shape_ids[sz]
    nodes = ['[node name="Clutter" type="Node3D"]\n']
    for n, it in enumerate(ITEMS):
        y = it["y"] if it["y"] is not None else hk[(round(float(it["x"]), 3), round(float(it["z"]), 3))]
        y += it["extra"]
        c, s = math.cos(it["yaw"]), math.sin(it["yaw"])
        # basis = Ry(yaw) (optionally times Rz(90 deg) so the item lies on its side), row-major as the .tscn writes it
        if it["lie"]:
            Ry = [[c, 0, s], [0, 1, 0], [-s, 0, c]]; Rz = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
            b = [[sum(Ry[i][k] * Rz[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        else:
            b = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
        flat = ", ".join(f"{v:.5g}" for row in b for v in row)
        nm = f"{it['name']}_{n}"
        nodes.append(f'[node name="{nm}" type="MeshInstance3D" parent="."]\ntransform = Transform3D({flat}, {it["x"]}, {y:.3f}, {it["z"]})\nmesh = SubResource("BoxMesh_ph")\nmetadata/prop = "{it["name"]}"\n')
        if it["solid"]:
            sz = it["solid"]
            nodes.append(f'[node name="{nm}_body" type="StaticBody3D" parent="."]\ntransform = Transform3D({flat if not it["lie"] else "1, 0, 0, 0, 1, 0, 0, 0, 1"}, {it["x"]}, {y:.3f}, {it["z"]})\n')
            nodes.append(f'[node name="Shape" type="CollisionShape3D" parent="{nm}_body"]\ntransform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, {sz[1] / 2:.3f}, 0)\nshape = SubResource("{shape(sz)}")\n')
    head = f'[gd_scene load_steps={1 + len(subs)} format=3]\n\n'
    return head + "\n".join(subs) + "\n" + "\n".join(nodes)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "heights":
        os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
        json.dump(points(), open(os.path.join(ROOT, "build", "clutter_points.json"), "w"))
    else:
        h = json.load(open(os.path.join(ROOT, "build", "clutter_heights.json")))
        open(os.path.join(ROOT, "scenes", "island", "Clutter.tscn"), "w").write(tscn(h))
        print("wrote Clutter.tscn,", len(ITEMS), "items")
