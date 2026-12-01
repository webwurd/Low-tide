extends RefCounted
## Base class for the per-feature test files (tests/test_*.gd). The runner
## (tests/run_tests.gd) sets `t` to itself, then awaits run(). A test file
## extends this, overrides run(), and uses ok() / near() and the helpers below
## as the old single-file suite did. Locals that a later file needs (main,
## player, cfg, ...) are handed over through the dictionary `t.shared`.

var t

var root: Window:
	get: return t.root
var paused: bool:
	get: return t.paused
	set(v): t.paused = v
var process_frame: Signal:
	get: return t.process_frame

const FPS_CAPS_IDX_60 := 2

func run() -> void:
	pass

func ok(cond: bool, msg: String) -> void:
	t.ok(cond, msg)

func near(a: float, b: float, tol: float, msg: String) -> void:
	t.near(a, b, tol, msg)

func create_timer(sec: float, process_always := true, process_in_physics := false, ignore_time_scale := false) -> SceneTreeTimer:
	return t.create_timer(sec, process_always, process_in_physics, ignore_time_scale)

func get_nodes_in_group(group: StringName) -> Array[Node]:
	return t.get_nodes_in_group(group)

# Helpers that live in the runner (tests/run_tests.gd).

func _shouty(txt: String) -> bool:
	return t._shouty(txt)

func _route_heights(Terr, pts: Array) -> Array:
	return t._route_heights(Terr, pts)

func _route_min(Terr, pts: Array) -> float:
	return t._route_min(Terr, pts)

func _bar(x: float, east: bool) -> Vector3:
	return t._bar(x, east)

func _walk(main, pts: Array, max_s := 60.0):
	return await t._walk(main, pts, max_s)

func _find_it(id: String):
	return t._find_it(id)

func _sim_play(policy: String):
	return await t._sim_play(policy)

func _sim_script(day: int) -> Array:
	return t._sim_script(day)

func _sim_say(id: String, policy: String, n: Array) -> void:
	await t._sim_say(id, policy, n)

func _sim_pick(opts: Array, policy: String, n: Array) -> int:
	return t._sim_pick(opts, policy, n)

func _audio_stats(stream) -> Dictionary:
	return t._audio_stats(stream)

func _settle(main) -> void:
	await t._settle(main)

func _key_ev(code: int) -> InputEventKey:
	return t._key_ev(code)

func _reset_radio(radio) -> void:
	t._reset_radio(radio)

func _use(main: Node3D, id: String, hold := 0.0) -> void:
	await t._use(main, id, hold)

func _pad_probe(dev: int):
	return await t._pad_probe(dev)

func _pad_button(dev: int, button: JoyButton, pressed: bool) -> void:
	t._pad_button(dev, button, pressed)

func _pad_drive(dev: int, held: bool) -> void:
	t._pad_drive(dev, held)

func _send_action(action: String, pressed: bool) -> void:
	t._send_action(action, pressed)

func _frames(n: int) -> void:
	await t._frames(n)
