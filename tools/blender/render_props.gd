extends SceneTree
## Review render for a Blender-built prop: the factory model (left) beside the GLB (right),
## in warm morning light, on a floor or a wall. Run it, look at the PNGs, show the user.
##   VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --rendering-driver vulkan \
##     -s tools/blender/render_props.gd -- <outdir> <model.glb> <factory_name|-> [floor|wall|ground]
## <factory_name> is the generated model it replaces (assets/models/<name>.res); "-" shows the GLB alone.
## Writes <outdir>/review_front.png, review_three_quarter.png, review_close_glb.png (+ review_close_factory.png).
## Also prints triangle counts and the GLB's top-level node names.

func _initialize() -> void:
	_run.call_deferred()

func _tris(n: Node) -> int:
	var t := 0
	var all: Array = n.find_children("*", "MeshInstance3D", true, false)
	if n is MeshInstance3D:
		all.append(n)
	for mi in all:
		var m: Mesh = (mi as MeshInstance3D).mesh
		for s in m.get_surface_count():
			t += int((m.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3)
	return t

func _bounds(n: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (mi as MeshInstance3D).global_transform * (mi as MeshInstance3D).get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() < 3:
		push_error("usage: -- <outdir> <model.glb> <factory_name|-> [floor|wall]")
		quit(1)
		return
	var out: String = a[0]
	var wall: bool = a.size() > 3 and a[3] == "wall"
	root.size = Vector2i(1280, 720)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.20, 0.23, 0.27)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.45, 0.48, 0.62)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.82, 0.62); sun.light_energy = 2.2
	sun.rotation_degrees = Vector3(-30, 40, 0); sun.shadow_enabled = true
	root.add_child(sun)
	var fill := OmniLight3D.new(); fill.light_color = Color(0.5, 0.6, 1.0); fill.light_energy = 0.6
	fill.position = Vector3(-1.2, 0.8, 1.4); fill.omni_range = 6.0; root.add_child(fill)

	var doc := GLTFDocument.new(); var st := GLTFState.new()
	var err := doc.append_from_file(a[1], st)
	print("glb load err=", err)
	var node: Node3D = doc.generate_scene(st)
	root.add_child(node)
	var size := _bounds(node).size
	var spread := maxf(size.x, 0.3) * 0.75 + 0.1
	var lift := 0.4 if wall else (-_bounds(node).position.y if a.size() > 3 and a[3] == "ground" else 0.0)   # "ground": lowest point on the floor (rocks, plants)
	var has_fac: bool = a[2] != "-"
	node.position = Vector3(spread if has_fac else 0.0, lift, 0)
	var fac: MeshInstance3D = null
	if has_fac:
		fac = MeshInstance3D.new()
		fac.mesh = load("res://assets/models/%s.res" % a[2])
		fac.position = Vector3(-spread, lift if not wall else lift, 0)
		root.add_child(fac)
	var surf := MeshInstance3D.new()
	if wall:
		var q := QuadMesh.new(); q.size = Vector2(6, 4); surf.mesh = q
		surf.position = Vector3(0, 0.6, -0.002)
	else:
		var p := PlaneMesh.new(); p.size = Vector2(6, 6); surf.mesh = p
	var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.62, 0.58, 0.50) if wall else Color(0.30, 0.26, 0.22); sm.roughness = 0.95
	surf.material_override = sm; root.add_child(surf)

	var names := []
	for c in node.get_children(): names.append(c.name)
	print("glb tris=", _tris(node), " factory tris=", _tris(fac) if fac else -1)
	print("glb nodes: ", names)
	print("glb size (m): ", size)

	var b := _bounds(node)
	var ctr := b.get_center()
	var dim := maxf(size.x, size.y)
	var cam := Camera3D.new(); root.add_child(cam); cam.current = true; cam.fov = 38
	var d_close := (dim * 0.62) / tan(deg_to_rad(19.0)) + size.z
	var d_pair := (maxf(size.x * 2.0 + 0.3, size.y) * 0.62) / tan(deg_to_rad(19.0)) + size.z
	var mid := Vector3(ctr.x - (spread if has_fac else 0.0), ctr.y, ctr.z)   # centre between the pair
	var views := {
		"front": [mid + Vector3(0, 0, d_pair), mid],
		"three_quarter": [mid + Vector3(d_pair * 0.62, d_pair * 0.22, d_pair * 0.78), mid],
		"close_glb": [ctr + Vector3(0, size.y * 0.05, d_close), ctr],
	}
	if has_fac:
		var fc := Vector3(ctr.x - 2.0 * spread, ctr.y, ctr.z)
		views["close_factory"] = [fc + Vector3(0, size.y * 0.05, d_close), fc]
	for k in views:
		cam.position = views[k][0]; cam.look_at(views[k][1])
		for i in 6: await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/review_%s.png" % [out, k])
		print("saved ", k)
	quit(0)
