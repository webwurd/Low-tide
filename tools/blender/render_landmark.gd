extends SceneTree
## Review renders for large world-space models (pier, tower, wreck) from explicit cameras.
##   godot --rendering-driver vulkan -s tools/blender/render_landmark.gd -- <outdir> <model.glb> <factory|-> "<name>=px,py,pz>tx,ty,tz" ...
## The GLB and the factory model are both authored in world/scene coordinates, so each view is
## rendered twice (review_<name>_glb.png, review_<name>_factory.png) from the same camera.
## Optional env LM_SEA=<y> adds a dark sea plane at that height for context, LM_FOV sets the field of view.
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]
	root.size = Vector2i(1280, 720)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.45, 0.52, 0.58)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.58, 0.68)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.82, 0.62); sun.light_energy = 2.0
	sun.rotation_degrees = Vector3(-30, 40, 0); sun.shadow_enabled = true
	root.add_child(sun)
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	print("glb load err=", doc.append_from_file(a[1], st))
	var glb: Node3D = doc.generate_scene(st)
	root.add_child(glb)
	var fac: MeshInstance3D = null
	if a[2] != "-":
		fac = MeshInstance3D.new(); fac.mesh = load("res://assets/models/%s.res" % a[2]); root.add_child(fac)
	# Optional extra generated mesh drawn glowing in both passes (e.g. the lighthouse lens core, which the game lights by material).
	var extra := OS.get_environment("LM_EXTRA")
	if extra != "":
		var ex := MeshInstance3D.new(); ex.mesh = load("res://assets/models/%s.res" % extra)
		var em := StandardMaterial3D.new(); em.albedo_color = Color(1.0, 0.72, 0.4); em.emission_enabled = true
		em.emission = Color(1.0, 0.7, 0.35); em.emission_energy_multiplier = 2.0
		ex.material_override = em; root.add_child(ex)
	# Optional second GLB shown in both passes (e.g. the tower around the door).
	var extra_glb := OS.get_environment("LM_EXTRA_GLB")
	if extra_glb != "":
		var d2 := GLTFDocument.new(); var s2 := GLTFState.new()
		if d2.append_from_file(extra_glb, s2) == OK:
			root.add_child(d2.generate_scene(s2))
	var sea_y := OS.get_environment("LM_SEA")
	if sea_y != "":
		var p := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(400, 400); p.mesh = pm
		var m := StandardMaterial3D.new(); m.albedo_color = Color(0.10, 0.22, 0.27); m.roughness = 0.4
		p.material_override = m; p.position.y = float(sea_y); root.add_child(p)
	var cam := Camera3D.new(); root.add_child(cam); cam.current = true
	cam.fov = float(OS.get_environment("LM_FOV")) if OS.get_environment("LM_FOV") != "" else 50.0
	await process_frame
	for i in range(3, a.size()):
		var kv: PackedStringArray = a[i].split("=")
		var pts := kv[1].split(">")
		var f := pts[0].split_floats(","); var t := pts[1].split_floats(",")
		for which in ["glb", "factory"]:
			if which == "factory" and fac == null: continue
			glb.visible = which == "glb"
			if fac: fac.visible = which == "factory"
			cam.position = Vector3(f[0], f[1], f[2]); cam.look_at(Vector3(t[0], t[1], t[2]))
			for j in 6: await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/review_%s_%s.png" % [out, kv[0], which])
			print("saved ", kv[0], " ", which)
	quit(0)
