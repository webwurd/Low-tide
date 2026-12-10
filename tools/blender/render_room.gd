extends SceneTree
## Renders the real cottage interior (res://scenes/interiors/Cottage.tscn) with every authored GLB prop swapped in,
## from a handful of standing viewpoints. A review tool for the cottage-interior art pass; lighting is the
## scene's own (another session owns the light pass), so this only checks form, scale and placement.
##   VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --rendering-driver vulkan \
##     -s tools/blender/render_room.gd -- <outdir> [view ...]
## Views: door, stove, desk, bed, window, top. Default: all. Writes <outdir>/room_<view>.png.

const VIEWS := {
	"door":   [Vector3(3.3, 1.6, 2.5), Vector3(-1.0, 1.0, -1.0)],      # from the front door looking across the room
	"stove":  [Vector3(-3.4, 1.55, 2.7), Vector3(1.0, 1.1, -1.8)],      # from the bed end toward the radio desk
	"desk":   [Vector3(0.8, 1.5, 1.6), Vector3(3.0, 1.0, -2.6)],        # the radio desk and chart
	"bed":    [Vector3(0.8, 1.6, 0.6), Vector3(-3.2, 0.8, 0.5)],        # bed, armchair and bookcase
	"window": [Vector3(-1.6, 1.5, -0.8), Vector3(-1.6, 1.6, 3.0)],      # the front window and curtains
	"top":    [Vector3(0.0, 8.5, 0.01), Vector3(0.0, 0.0, 0.0)],             # ceiling and beams hidden
	"ne":     [Vector3(3.7, 2.3, -2.7), Vector3(-2.0, 0.8, 1.6)],             # back corner by the radio desk, looking at the door wall and window
	"sw":     [Vector3(-3.7, 2.2, 2.7), Vector3(2.0, 0.9, -1.6)],
	"entry":  [Vector3(0.9, 1.5, 0.9), Vector3(2.0, 0.6, 2.7)],               # the door corner: boots, doormat, oilskin, sou'wester
}

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]
	var want: Array = a.slice(1) if a.size() > 1 else VIEWS.keys()
	root.size = Vector2i(1280, 720)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.05, 0.06, 0.08)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.58, 0.70)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var room: Node3D = (load("res://scenes/interiors/Cottage.tscn") as PackedScene).instantiate()
	root.add_child(room)
	PropLoader.apply_overrides(room)
	var cam := Camera3D.new(); root.add_child(cam); cam.current = true; cam.fov = 70
	for v in want:
		if not VIEWS.has(v):
			continue
		var p: Array = VIEWS[v]
		cam.fov = 40 if v == "top" else 72
		for n in ["Ceiling", "Beams"]:
			var g := room.find_child("Room_art", true, false)
			var node := g.find_child(n, true, false) if g else null
			if node:
				(node as Node3D).visible = v != "top"
		cam.global_position = p[0]
		cam.look_at(p[1], Vector3.UP if v != "top" else Vector3(0, 0, -1))
		for i in 4: await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/room_%s.png" % [out, v])
		print("saved ", v)
	quit(0)
