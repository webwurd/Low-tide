class_name PropLoaderTests
## Authored (Blender) GLB props: PropLoader re-skins their materials with the
## painterly prop shader and the interaction highlight reaches the `_art` meshes.
## Called from tests/run_tests.gd.

static func run(t) -> void:
	# Material carry-over from a glTF-style StandardMaterial3D.
	var src := StandardMaterial3D.new()
	src.albedo_color = Color(0.8, 0.6, 0.4)
	src.metallic = 0.9
	src.roughness = 0.3
	src.emission_enabled = true
	src.emission = Color(1.0, 0.7, 0.3)
	src.emission_energy_multiplier = 2.5
	var m = PropLoader.painterly_from(src) as ShaderMaterial
	t.ok(m != null and m.shader.resource_path == "res://art/painterly_prop.gdshader", "GLB materials become painterly prop shader materials")
	var cap: float = PropLoader.prop_look["metal_cap"]
	t.ok(m != null and is_equal_approx(m.get_shader_parameter("metallic"), minf(0.9, cap)) and is_equal_approx(m.get_shader_parameter("roughness"), 0.3), "roughness carries over and metallic is capped (no reflection probe: full metal reads black)")
	var dull := StandardMaterial3D.new()
	dull.metallic = 0.2
	t.ok(is_equal_approx((PropLoader.painterly_from(dull) as ShaderMaterial).get_shader_parameter("metallic"), 0.2), "a low metallic value is left as authored")
	t.ok(m != null and (m.get_shader_parameter("albedo") as Color).is_equal_approx(Color(0.8, 0.6, 0.4)), "albedo colour carries over")
	t.ok(m != null and (m.get_shader_parameter("emission_color") as Color).is_equal_approx(Color(1.0, 0.7, 0.3)) and is_equal_approx(m.get_shader_parameter("emission_energy"), 2.5), "emission carries over (lit dials and lamps keep glowing)")
	var proj := StandardMaterial3D.new()
	proj.resource_name = "project_window_view"
	t.ok(PropLoader.painterly_from(proj) == load("res://assets/materials/window_view.tres"), "a GLB material named project_<name> becomes the game's own material (the live window view)")
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	t.ok(PropLoader.painterly_from(glass) == glass, "transparent materials are left alone")

	# The real barometer GLB, swapped in beside a generated mesh with a highlight path to it.
	var room := Node3D.new()
	var gen := MeshInstance3D.new()
	gen.name = "Barometer"
	gen.mesh = BoxMesh.new()
	gen.set_meta("prop", "barometer")
	room.add_child(gen)
	var it: Node3D = load("res://world/interactable.gd").new()   # loaded at run time: it needs the GameState autoload
	it.name = "It_barometer"
	room.add_child(it)
	var paths: Array[NodePath] = [it.get_path_to(gen)]
	it.highlight_paths = paths
	t.root.add_child(room)
	PropLoader.apply_overrides(room)
	var art := room.get_node_or_null("Barometer_art")
	t.ok(art != null and not gen.visible, "the barometer GLB replaces the generated mesh")
	if art == null:
		room.queue_free()
		return
	var meshes := art.find_children("*", "MeshInstance3D", true, false)
	var all_painterly := not meshes.is_empty()
	for mi in meshes:
		for s in (mi as MeshInstance3D).mesh.get_surface_count():
			var mat := (mi as MeshInstance3D).get_active_material(s) as ShaderMaterial
			all_painterly = all_painterly and mat != null and mat.shader.resource_path == "res://art/painterly_prop.gdshader"
	t.ok(all_painterly, "every barometer surface is re-skinned painterly (%d meshes)" % meshes.size())
	var dial := art.find_child("Dial", true, false) as MeshInstance3D
	t.ok(dial != null and (dial.get_active_material(0) as ShaderMaterial).get_shader_parameter("albedo_tex") is Texture2D, "the printed dial texture is carried over")
	t.ok(it.highlight_targets().size() >= meshes.size() + 1, "highlight targets include the generated mesh and every _art mesh")
	it.set_highlight(1.0)
	for i in 30:
		it._process(0.1)
	var lit := true
	for mi in meshes:
		lit = lit and float((mi as GeometryInstance3D).get_instance_shader_parameter("highlight")) > 0.4
	t.ok(lit, "looking at the barometer lights every part of the GLB")
	it.set_highlight(0.0)
	for i in 30:
		it._process(0.1)
	var dark := true
	for mi in meshes:
		dark = dark and float((mi as GeometryInstance3D).get_instance_shader_parameter("highlight")) < 0.01
	t.ok(dark, "and the glow fades out again")
	room.queue_free()
	_radio(t)
	_door(t)
	_adopted(t)
	_room(t)

## The Blender radio keeps its glowing dial and its separately turning parts.
static func _radio(t) -> void:
	var inst := (load("res://assets/models/radio.glb") as PackedScene).instantiate() as Node3D
	t.root.add_child(inst)
	PropLoader.reskin(inst)
	var dial := inst.find_child("Dial", true, false) as MeshInstance3D
	var mat := dial.get_active_material(0) as ShaderMaterial if dial else null
	t.ok(mat != null and mat.get_shader_parameter("use_emission_tex") == true and float(mat.get_shader_parameter("emission_energy")) > 0.0, "the radio dial stays emissive after the re-skin")
	var lamp := inst.find_child("PilotLamp", true, false) as MeshInstance3D
	t.ok(lamp != null and float((lamp.get_active_material(0) as ShaderMaterial).get_shader_parameter("emission_energy")) > 0.0, "the pilot lamp glows")
	var needle := inst.find_child("Needle", true, false) as Node3D
	t.ok(needle != null and needle.position.distance_to(Vector3(-0.135, 0.195, 0.1635)) < 0.002, "the tuning needle pivots on the dial centre (its own node)")
	t.ok(inst.find_child("KnobTune", true, false) != null and inst.find_child("Handset", true, false) != null, "knobs and handset are separate nodes")
	var box := AABB()
	var first := true
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (mi as MeshInstance3D).global_transform * (mi as MeshInstance3D).get_aabb()
		box = b if first else box.merge(b)
		first = false
	t.ok(box.position.y > -0.01 and absf(box.size.x - 0.67) < 0.05 and box.size.y < 0.45, "the radio sits on its base and keeps the factory footprint (%s)" % [box.size])
	inst.queue_free()

## The cottage door comes as hinged parts: Frame fixed, Leaf pivoting on the hinge edge, Knob on the Leaf.
static func _door(t) -> void:
	var inst := (load("res://assets/models/cottage_door.glb") as PackedScene).instantiate() as Node3D
	t.root.add_child(inst)
	PropLoader.reskin(inst)
	var leaf := inst.find_child("Leaf", true, false) as Node3D
	var knob := inst.find_child("Knob", true, false) as Node3D
	var frame := inst.find_child("Frame", true, false) as Node3D
	t.ok(leaf != null and knob != null and frame != null and knob.get_parent() == leaf and frame.get_parent() == inst, "door: Frame is fixed, Knob is a child of the Leaf")
	if leaf == null or knob == null:
		inst.queue_free()
		return
	t.ok(leaf.position.distance_to(Vector3(-0.5, 0.0, 2.58)) < 0.002, "door: the Leaf's origin is on the hinge edge (the walk-in rig's DOOR_HINGE)")
	var closed: Vector3 = knob.global_position
	t.ok(closed.distance_to(Vector3(0.36, 1.3, 2.627)) < 0.01, "door: the knob sits where the factory door's did (%s)" % [closed])
	leaf.rotation.y = -PI / 2.0
	var open: Vector3 = knob.global_position
	t.ok(absf(open.x - -0.5) < 0.2 and open.z > closed.z + 0.5, "door: turning the Leaf about Y swings the knob out on its arc (%s)" % [open])
	leaf.rotation.y = 0.0
	var lm := leaf as MeshInstance3D
	var lb: AABB = lm.global_transform * lm.get_aabb()   # the planks, not the iron or the knob
	t.ok(absf(lb.size.x - 1.0) < 0.06 and absf(lb.size.y - 2.0) < 0.08 and absf(lb.position.y - 0.33) < 0.03, "door: the Leaf is the factory door's 1.0 x 2.0 m at y 0.33 (%s)" % [lb])
	inst.queue_free()

## Every adopted Blender prop: loads, re-skins, keeps its footprint, has the nodes the game turns
## and the parts that must glow. name -> [max size, floor y, [required nodes], [glowing nodes]].
const ADOPTED := {
	"shelf_books": [Vector3(1.25, 1.0, 0.3), -99.0, ["Shelf", "Books"], []],
	"bookcase": [Vector3(1.1, 2.0, 0.45), 0.0, ["Case", "Books"], []],
	"cassette_player": [Vector3(0.6, 0.25, 0.25), 0.0, ["Body", "Window", "Handle", "Key1", "Tape1"], ["RecordLamp"]],
	"side_table": [Vector3(0.8, 0.85, 0.6), 0.0, ["Top", "Legs", "Frame"], []],
	"curtain": [Vector3(0.7, 1.3, 0.1), -99.0, ["Cloth", "Rod"], []],
	"cottage_room": [Vector3(8.7, 3.4, 6.7), -99.0, ["Floor", "Walls", "Wainscot", "RailSkirting", "Ceiling", "Beams", "WindowTrim", "Sashes", "WindowGlass", "WindowView"], []],
	"door": [Vector3(1.3, 2.2, 0.25), 0.0, ["Frame", "Leaf", "Ironwork", "Handle"], []],
	"crate": [Vector3(0.75, 0.5, 0.45), 0.0, ["Crate", "Logs", "RopeHandles"], []],
	"oilskin": [Vector3(0.65, 0.95, 0.35), -99.0, ["Coat", "Peg"], []],
	"rug": [Vector3(2.25, 0.05, 1.35), 0.0, ["Rug", "Fringe"], []],
	"mug": [Vector3(0.14, 0.1, 0.1), 0.0, ["Mug", "Handle", "Coffee"], []],
	"hand_lantern": [Vector3(0.25, 0.46, 0.22), 0.0, ["Body", "Globe", "Bail"], ["Flame"]],
	"table": [Vector3(1.15, 0.82, 0.8), 0.0, ["Top", "Legs", "Drawer"], []],
	"chair": [Vector3(0.5, 1.0, 0.5), 0.0, ["Frame", "Seat", "Legs"], []],
	"armchair": [Vector3(0.98, 1.15, 0.92), 0.0, ["Base", "SeatCushion", "Back", "ArmL", "ArmR", "Throw"], []],
	"bed": [Vector3(2.1, 1.3, 1.12), 0.0, ["Frame", "Mattress", "Pillow", "Quilt", "Blanket"], []],
	"logbook": [Vector3(0.78, 0.36, 0.4), 0.0, ["Cover", "PagesL", "PagesR", "Pencil", "Chimney"], ["Flame"]],
	"desk": [Vector3(1.55, 0.85, 0.75), 0.0, ["Top", "Frame", "Drawer1", "Drawer2", "Drawer3"], []],
	"tide_table": [Vector3(0.8, 1.35, 0.1), -99.0, ["Paper", "Board"], []],
	"stove": [Vector3(0.95, 3.1, 0.75), 0.0, ["Door", "Kettle", "CoffeePot", "Pipe", "Lids"], ["FireGlow"]],
	"acoustic_buoy": [Vector3(2.4, 5.0, 2.4), -99.0, ["Float", "Band", "Hatch", "Mast", "Cage", "Hydrophone"], []],
	"canister": [Vector3(0.9, 1.3, 0.8), -99.0, ["Body", "Lid", "Handle", "Latches"], []],
	"lighthouse_door": [Vector3(1.2, 2.3, 0.3), -99.0, ["Planks", "Battens", "Ironwork", "Knob"], []],
}

static func _adopted(t) -> void:
	for name in ADOPTED:
		var spec: Array = ADOPTED[name]
		var inst := (load("res://assets/models/%s.glb" % name) as PackedScene).instantiate() as Node3D
		t.root.add_child(inst)
		PropLoader.reskin(inst)
		var box := AABB()
		var first := true
		var tris := 0
		for mi in inst.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			var b: AABB = m.global_transform * m.get_aabb()
			box = b if first else box.merge(b)
			first = false
			for s in m.mesh.get_surface_count():
				tris += int((m.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3)
		var sz: Vector3 = spec[0]
		t.ok(box.size.x <= sz.x and box.size.y <= sz.y and box.size.z <= sz.z and (float(spec[1]) < -50.0 or absf(box.position.y - float(spec[1])) < 0.03), "%s: keeps its footprint and stands where the factory one did (%s)" % [name, box.size])
		t.ok(tris <= (12000 if name == "cottage_room" else 4500 if name == "acoustic_buoy" else 3300), "%s: within the hero triangle budget (%d)" % [name, tris])
		var missing := []
		for n in spec[2]:
			if inst.find_child(n, true, false) == null:
				missing.append(n)
		t.ok(missing.is_empty(), "%s: separate nodes for the moving parts %s %s" % [name, spec[2], missing])
		for g in spec[3]:
			var gm := inst.find_child(g, true, false) as MeshInstance3D
			var mat := gm.get_active_material(0) as ShaderMaterial if gm else null
			t.ok(mat != null and float(mat.get_shader_parameter("emission_energy")) > 0.0, "%s: %s still glows" % [name, g])
		inst.queue_free()

## The cottage room shell as the game uses it: swapped in for the generated Room, window panes show the
## game's own live window view, and nothing in the floor stands above y 0 (props rest on it).
static func _room(t) -> void:
	var cottage := (load("res://scenes/interiors/Cottage.tscn") as PackedScene).instantiate()
	t.root.add_child(cottage)
	PropLoader.apply_overrides(cottage)
	var art := cottage.get_node_or_null("Room_art")
	t.ok(art != null and not (cottage.get_node("Room") as Node3D).visible, "the cottage room is the Blender shell (Room_art), the generated one is hidden")
	if art != null:
		var view := art.find_child("WindowView", true, false) as MeshInstance3D
		t.ok(view != null and view.get_active_material(0) == load("res://assets/materials/window_view.tres"), "the window panes use the game's own window_view material, so the live sky still shows")
		var floor := art.find_child("Floor", true, false) as MeshInstance3D
		var fb: AABB = floor.global_transform * floor.get_aabb()
		t.ok(fb.end.y <= 0.001 and fb.end.y > -0.01, "the floorboards' tops sit at y 0 (%.4f) so every prop still rests on the floor" % fb.end.y)
		var walls := art.find_child("Walls", true, false) as MeshInstance3D
		var wb: AABB = walls.global_transform * walls.get_aabb()
		t.ok(absf(wb.position.x + 4.3) < 0.02 and absf(wb.end.x - 4.3) < 0.02 and wb.end.y > 2.99 and wb.end.y < 3.01, "the walls enclose the factory 8 x 3 x 6 interior (%s)" % [wb])
		t.ok(art.find_child("Sashes", true, false) != null and art.find_child("WindowTrim", true, false) != null, "windows have sashes and casings")
	cottage.queue_free()
