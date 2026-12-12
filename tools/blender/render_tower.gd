extends SceneTree
## Renders a lighthouse interior (WatchRoom or LanternRoom) with a Blender-built shell GLB swapped in for the
## factory Room mesh, from a handful of standing viewpoints. Form, scale and placement review only; lighting is
## the scene's own.
##   VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --rendering-driver vulkan \
##     -s tools/blender/render_tower.gd -- <outdir> <WatchRoom|LanternRoom> <shell.glb|-> [view ...]
## Writes <outdir>/tower_<view>.png.

const VIEWS := {
	"WatchRoom": {
		"door":   [Vector3(-0.3, 1.6, -1.9), Vector3(0.0, 1.3, 2.5)],
		"window": [Vector3(-0.3, 1.7, -0.1), Vector3(-1.9, 1.75, -1.9)],
		"stair":  [Vector3(-1.0, 1.6, 1.2), Vector3(1.2, 1.2, -1.0)],
		"up":     [Vector3(0.0, 0.4, 0.0), Vector3(0.0, 3.0, -1.0)],
		"top":    [Vector3(0.0, 8.0, 0.01), Vector3(0.0, 0.0, 0.0)],
		"lamp":   [Vector3(0.0, 1.7, 1.2), Vector3(0.0, 1.9, -2.5)],
		"east":   [Vector3(-0.9, 1.6, 0.2), Vector3(2.4, 0.9, 0.5)],
		"floor":  [Vector3(-1.2, 1.7, 2.0), Vector3(0.4, 0.2, -1.2)],
		"flags":  [Vector3(1.0, 1.7, -0.6), Vector3(-2.1, 2.2, 1.2)],
		"north":  [Vector3(0.6, 1.7, 0.8), Vector3(0.2, 1.8, -2.4)],
		"niche":  [Vector3(0.6, 1.7, 0.2), Vector3(-1.8, 1.75, -1.8)],
	},
	"LanternRoom": {
		"bench":  [Vector3(1.2, 1.6, -0.6), Vector3(-1.6, 1.0, 1.0)],
		"lens":   [Vector3(-1.5, 1.5, 1.4), Vector3(0.0, 1.1, 0.0)],
		"out":    [Vector3(0.8, 1.6, 0.8), Vector3(-2.0, 1.6, -1.0)],
		"up":     [Vector3(0.0, 0.5, 1.0), Vector3(0.0, 3.0, -0.5)],
		"stool":  [Vector3(-0.6, 1.6, 1.6), Vector3(1.3, 0.3, -0.7)],
	},
}

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]
	var scene_name: String = a[1]
	var glb: String = a[2]
	var views: Dictionary = VIEWS[scene_name]
	var want: Array = a.slice(3) if a.size() > 3 else views.keys()
	var lit: bool = want.has("lit")                     # "lit" among the views: light the lamp (mantle glows, glow light on)
	want = want.filter(func(v): return v != "lit")
	root.size = Vector2i(1280, 720)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.05, 0.06, 0.08)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.58, 0.70)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var room: Node3D = (load("res://scenes/interiors/%s.tscn" % scene_name) as PackedScene).instantiate()
	root.add_child(room)
	PropLoader.apply_overrides(room)
	if glb != "-":
		var doc := GLTFDocument.new(); var st := GLTFState.new()
		print("glb load err=", doc.append_from_file(glb, st))
		var shell: Node3D = doc.generate_scene(st)
		shell.name = "Room_review"
		for n in ["Room", "Room_art"]:
			var old := room.get_node_or_null(n)
			if old:
				(old as Node3D).visible = false
		room.add_child(shell)
	if lit:
		var on: Material = load("res://assets/materials/lamp_lit.tres")
		var off: Material = load("res://assets/materials/lamp_off.tres")
		for mi in room.find_children("*", "MeshInstance3D", true, false):
			var inst := mi as MeshInstance3D
			if inst.mesh == null:
				continue
			for i in inst.mesh.get_surface_count():
				if inst.get_surface_override_material(i) == off:
					inst.set_surface_override_material(i, on)
		var glow := room.get_node_or_null("LampGlow") as OmniLight3D
		if glow:
			glow.light_energy = 2.6
	var cam := Camera3D.new(); root.add_child(cam); cam.current = true
	for v in want:
		if not views.has(v):
			continue
		var p: Array = views[v]
		cam.fov = 40 if v == "top" else 74
		for n in ["ClockWeights", "ClockWeights_art"]:               # the weights case stands in front of the window
			var cw := room.find_child(n, true, false)
			if cw:
				(cw as Node3D).visible = v != "window" and not (n == "ClockWeights" and room.find_child("ClockWeights_art", true, false) != null)
		cam.global_position = p[0]
		cam.look_at(p[1], Vector3.UP if v != "top" else Vector3(0, 0, -1))
		for i in 4: await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/tower_%s.png" % [out, v])
		print("saved ", v)
	quit(0)
