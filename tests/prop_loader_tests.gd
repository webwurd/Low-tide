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
