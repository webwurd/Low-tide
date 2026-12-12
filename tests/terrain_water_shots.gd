extends SceneTree
## Dev tool: the few vantages used for the terrain / water / night before-after stills.
##   VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a -s "-screen 0 1280x720x24" \
##     godot --rendering-driver vulkan -s tests/terrain_water_shots.gd -- /out/dir [filter]

var main: Node3D
var out := "/tmp"
var filter := ""
var Terr = preload("res://world/terrain.gd")

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out = args[0]
	if args.size() > 1:
		filter = args[1]
	var sz := OS.get_environment("SHOT_W")
	root.size = Vector2i(int(sz), int(sz) * 9 / 16) if sz != "" else Vector2i(1280, 720)
	var clock := root.get_node("GameClock")
	var dd := root.get_node("DayDirector")
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	await _wait(40)
	main.hud._start_prologue()
	await _wait(10)
	main.hud.prologue._finish()
	await _wait(10)
	main.hud._tut_go(4)
	await _wait(10)
	main.hud.visible = false
	var pier: Vector3 = main.island.spawn_point
	# Terrain: hillside, path to the cottage, clear morning.
	clock.set_time(5, 560.0)
	await _shoot("tw1_terrain_hill", _ground(-0.9, 10.2), 0.0, -0.3)
	# Terrain: the cold, clear day's frost on the grass slopes below the cottage.
	clock.set_time(6, 560.0)
	await _shoot("tw5_terrain_frost", _ground(-4.0, 11.0), 0.45, -0.12)
	# Terrain: the sea-stack slope that read as a flat dark wedge.
	clock.set_time(7, 440.0)
	await _shoot("tw2_terrain_stack", _ground(-60.0, -4.0), 1.45, 0.0)
	# Water: the storm sea from the pier head.
	clock.set_time(4, 700.0)
	await _shoot("tw3_storm_sea", pier + Vector3(0, 0.3, 14.0), 0.0, -0.08)
	# Night: lantern lit, from the pier.
	dd.lamp_lit = true; dd.weights_wound = true
	main._apply_island_lamp()
	clock.set_time(5, 1080.0)
	await _shoot("tw4_night_beam", pier, 0.0, 0.3)
	quit()

func _ground(x: float, z: float) -> Vector3:
	return Vector3(x, Terr.height(x, z) + 0.05, z)

func _shoot(shot: String, pos: Vector3, yaw: float, pitch: float) -> void:
	if filter != "" and not shot.contains(filter):
		return
	main._place("outdoors", pos, yaw)
	var p = main.player
	p.locked = true
	p.pitch = pitch
	p.cam.rotation.x = pitch
	p.rotation.y = yaw
	main.started = true
	root.get_node("GameClock").paused = true
	await _wait(14)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [out, shot])
	print("saved ", shot)

func _wait(n: int) -> void:
	for i in n:
		await process_frame
