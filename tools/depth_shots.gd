extends SceneTree
## Material-depth review renders of one interior with the game's indoor environment (SkyRig._apply_indoor values).
##   VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --rendering-driver vulkan \
##     -s tools/depth_shots.gd -- <outdir> <label> [scene=Cottage] [view ...]
## Writes <outdir>/<scene>_<view>_<label>.png. Views come from tools/blender/render_room.gd (Cottage).

const VIEWS := {
	"door": [Vector3(3.3, 1.6, 2.5), Vector3(-1.0, 1.0, -1.0)],
	"desk": [Vector3(0.8, 1.5, 1.6), Vector3(3.0, 1.0, -2.6)],
	"floor": [Vector3(0.2, 1.1, 1.4), Vector3(-0.6, 0.0, -0.4)],
	"wall": [Vector3(2.4, 1.5, -1.0), Vector3(2.9, 1.2, -2.9)],
	"bed": [Vector3(0.8, 1.6, 0.6), Vector3(-3.2, 0.8, 0.5)],
}

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]
	var label: String = a[1]
	var scene: String = a[2] if a.size() > 2 else "Cottage"
	var want: Array = a.slice(3) if a.size() > 3 else VIEWS.keys()
	root.size = Vector2i(1280, 720)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("625b6c")
	env.ambient_light_energy = 0.35
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 6.0
	# The game keeps reflected_light_source = SKY indoors: the outdoor sky leaks into reflections.
	var sky := Sky.new(); sky.sky_material = ProceduralSkyMaterial.new(); env.sky = sky
	# NOPROBE=1 reproduces the old game: no probes, outdoor sky in every reflection.
	var old := OS.get_environment("NOPROBE") == "1"
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY if old else Environment.REFLECTION_SOURCE_DISABLED
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.05
	env.adjustment_saturation = 1.08
	SsrTuning.apply(env, 0 if OS.get_environment("NOSSR") == "1" else 2, true)
	RenderingServer.global_shader_parameter_set("shadow_tint", Color("2e3050"))
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var room: Node3D = (load("res://scenes/interiors/%s.tscn" % scene) as PackedScene).instantiate()
	root.add_child(room)
	PropLoader.apply_overrides(room)
	if OS.get_environment("NOGI") == "1":
		for g in room.find_children("*", "VoxelGI", true, false):
			g.free()
	if old:
		for pr in room.find_children("*", "ReflectionProbe", true, false):
			pr.free()
	var cam := Camera3D.new(); root.add_child(cam); cam.current = true; cam.fov = 72
	for v in want:
		if not VIEWS.has(v):
			continue
		var p: Array = VIEWS[v]
		cam.global_position = p[0]
		cam.look_at(p[1], Vector3.UP)
		for i in 6: await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s_%s_%s.png" % [out, scene, v, label])
		print("saved ", v)
	quit(0)
