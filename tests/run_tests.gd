extends SceneTree
## Headless test runner (no addons).
##   godot --headless -s tests/run_tests.gd
## Exits non-zero on any failure.
##
## This file is only the harness: ok()/near(), the counters, the shared helpers
## and the summary. The tests live in tests/test_*.gd (one file per feature
## group). Each one extends tests/test_case.gd and overrides run(); the runner
## runs them in name order (the numeric prefix keeps the order explicit, and
## later files rely on game state left by earlier ones). Locals one file hands
## to the next go through `shared`. New tests: add or extend a tests/test_*.gd,
## never append to this file.

var failures := 0
var checks := 0
var shared := {}

func ok(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		failures += 1
		printerr("  FAIL: " + msg)
	else:
		print("  ok:   " + msg)

func near(a: float, b: float, tol: float, msg: String) -> void:
	ok(absf(a - b) <= tol, "%s (got %.3f, want %.3f)" % [msg, a, b])

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	shared = {
		"tide": root.get_node("TideSystem"),
		"clock": root.get_node("GameClock"),
		"radio": root.get_node("RadioSystem"),
		"state": root.get_node("GameState"),
	}

	for path in _test_files():
		var script = load(path)
		if script == null:
			ok(false, "test file loads: " + path)
			continue
		var tc = script.new()
		tc.t = self
		await tc.run()

	# Older stand-alone files with a static run(t); each prints its own section.
	print("== first-person hand (skeleton, poses, mirroring)")
	HandTests.run(self)

	print("== morning checklist clipboard")
	ClipboardTests.run(self)

	print("== authored props (GLB re-skin and highlight)")
	PropLoaderTests.run(self)

	print("== model library (tools/fetch_models)")
	ModelLibraryTests.run(self)

	print("\n%d checks, %d failures" % [checks, failures])
	quit(1 if failures > 0 else 0)

## tests/test_*.gd, sorted by name.
func _test_files() -> Array:
	var names: Array = []
	for f in DirAccess.get_files_at("res://tests"):
		if f.begins_with("test_") and f.ends_with(".gd") and f != "test_case.gd":
			names.append(f)
	names.sort()
	return names.map(func(f): return "res://tests/" + f)

## True when a visible string reads as shouting: a word of 5+ capitals, or a
## line of 6+ letters that is mostly capitals. Short key names and acronyms
## (W A S D, LB, LT, L3, MSAA, FXAA) are fine.
func _shouty(txt: String) -> bool:
	var letters := 0
	var upper := 0
	for i in txt.length():
		var ch := txt[i]
		if ch.to_upper() != ch.to_lower():
			letters += 1
			if ch == ch.to_upper():
				upper += 1
	if letters >= 6 and float(upper) / float(letters) >= 0.8:
		return true
	for w in txt.split(" ", false):
		var core := ""
		for i in w.length():
			if w[i].to_upper() != w[i].to_lower():
				core += w[i]
		if core.length() >= 5 and core == core.to_upper():
			return true
	return false

## Terrain heights sampled along a polyline of Vector2 points (every metre).
func _route_heights(Terr, pts: Array) -> Array:
	var out: Array = []
	for i in range(pts.size() - 1):
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var n := int(a.distance_to(b))
		for k in n + 1:
			var q: Vector2 = a.lerp(b, float(k) / maxf(n, 1))
			out.append(Terr.height(q.x, q.y))
	return out

func _route_min(Terr, pts: Array) -> float:
	var m := 99.0
	for q in pts:
		m = minf(m, Terr.height(q.x, q.y))
	return m

## A point on the east/west bar centre line.
func _bar(x: float, east: bool) -> Vector3:
	if east:
		return Vector3(x, 0, 4.0 + sin((x - 25.0) * 0.07) * 3.5)
	return Vector3(x, 0, -6.0 + cos((x + 25.0) * 0.08) * 3.0)

## Walk Arthur through waypoints with the real controller. Returns false if swept or stuck.
func _walk(main, pts: Array, max_s := 60.0) -> bool:
	var Terr = load("res://world/terrain.gd")
	var p = main.player
	var swept := [false]
	var cb := func(): swept[0] = true
	p.swept.connect(cb)
	var first: Vector3 = pts[0]
	root.get_node("TideSystem").refresh()      # the clock was just set; do not walk on last frame's water level
	main._place("outdoors", Vector3(first.x, Terr.height(first.x, first.z) + 0.2, first.z), 0.0)
	await _frames(10)
	var t_start := Time.get_ticks_msec()
	var reached := true
	for i in range(1, pts.size()):
		var target: Vector3 = pts[i]
		while true:
			var here := Vector2(p.global_position.x, p.global_position.z)
			var to := Vector2(target.x, target.z) - here
			if to.length() < 2.0:
				break
			if swept[0] or (Time.get_ticks_msec() - t_start) / 1000.0 > max_s:
				reached = false
				print("  (note: walk ended early: swept=%s pos=%s target=%s water=%.2f depth=%.2f t=%.1fs)" % [swept[0], p.global_position, target, root.get_node("TideSystem").current_height, p.water_depth, (Time.get_ticks_msec() - t_start) / 1000.0])
				break
			p.yaw = atan2(-to.x, -to.y)
			Input.action_press("move_forward")
			await process_frame
		if not reached:
			break
	Input.action_release("move_forward")
	p.swept.disconnect(cb)
	return reached

func _find_it(id: String):
	for n in get_nodes_in_group("interactable"):
		if n.id == id:
			return n
	return null

## ---- trust simulation (plays the real radio code day by day) ----
func _sim_play(policy: String) -> Dictionary:
	var state := root.get_node("GameState")
	var director := root.get_node("DayDirector")
	var Conv = load("res://story/conversations.gd")
	state.reset()
	var n := [0]
	var t6 := 0
	var offered: Array = []
	for day in range(1, 8):
		director.begin_day(day)
		for step in _sim_script(day):
			if step.has("give"): state.give_item(step["give"])
			if step.has("flag"): state.set_flag(step["flag"])
			if step.has("conv"):
				if step["conv"] == "evening_d6":
					t6 = state.trust
				if step["conv"] == "evening_d7":
					for o in Conv.get_conv("evening_d7")["options"]:
						offered.append(String(o["set"][0]) if o.has("set") else "?")
				await _sim_say(step["conv"], policy, n)
	var ending := ""
	for k in ["a", "b", "c"]:
		if state.has_flag("ending_" + k): ending = k
	return {"t6": t6, "t7": state.trust, "admitted": state.has_flag("clara_admitted"), "partial": state.has_flag("clara_partial"),
		"stone": state.has_flag("clara_stonewalled"), "offered": offered, "ending": ending}

func _sim_script(day: int) -> Array:
	match day:
		1: return [{"conv": "morning_d1"}, {"give": "canister"}, {"conv": "shipwreck"}, {"give": "tape_1"}, {"conv": "seacave"}, {"conv": "evening_d1"}]
		2: return [{"conv": "morning_d2"}, {"flag": "heard_tape_1"}, {"conv": "evening_d2"}]
		3: return [{"conv": "morning_d3"}, {"give": "cable_tag"}, {"conv": "cable"}, {"give": "tape_3"}, {"flag": "heard_tape_3"}, {"conv": "evening_d3"}]
		4: return [{"conv": "morning_d4"}, {"conv": "midday_d4"}, {"give": "tape_4"}, {"flag": "heard_tape_4"}, {"conv": "evening_d4"}]
		5: return [{"conv": "morning_d5"}, {"give": "tape_2"}, {"conv": "vault"}, {"flag": "heard_tape_2"}, {"conv": "evening_d5"}]
		6: return [{"give": "tape_5"}, {"flag": "heard_tape_5"}, {"give": "tape_6"}, {"flag": "heard_tape_6"}, {"conv": "morning_d6"}, {"conv": "evening_d6"}]
		_: return [{"conv": "morning_d7"}, {"conv": "evening_d7"}]

func _sim_say(id: String, policy: String, n: Array) -> void:
	var radio := root.get_node("RadioSystem")
	var Conv = load("res://story/conversations.gd")
	radio._queue.clear()
	radio._pending_next = ""
	if radio.active:
		radio.dismiss()
	radio._queue.clear()
	var conv: Dictionary = Conv.get_conv(id)
	if conv.is_empty():
		return
	radio.play(conv)
	for guard in 6:
		if not radio.active:
			break
		var opts: Array = radio.current.get("options", [])
		if opts.size() > 0 and radio.awaiting_choice:
			radio.choose(_sim_pick(opts, policy, n))
		radio.dismiss()
		await process_frame

func _sim_pick(opts: Array, policy: String, n: Array) -> int:
	n[0] += 1
	for i in opts.size():
		var sets: Array = opts[i].get("set", [])
		if sets.has("ending_a") or sets.has("ending_b") or sets.has("ending_c"):
			var want := "ending_b" if policy == "honest" else ("ending_c" if policy == "dishonest" else "ending_a")
			for j in opts.size():
				if opts[j].get("set", []).has(want):
					return j
			return 0
	var best := 0
	var worst := 0
	for i in opts.size():
		if int(opts[i].get("trust", 0)) > int(opts[best].get("trust", 0)): best = i
		if int(opts[i].get("trust", 0)) < int(opts[worst].get("trust", 0)): worst = i
	match policy:
		"honest": return best
		"dishonest": return worst
		"mixed3": return worst if n[0] % 3 == 0 else best
		_: return worst if n[0] % 2 == 0 else best

## Peak / RMS / NaN / loop-seam statistics for a 16-bit mono AudioStreamWAV.
func _audio_stats(stream) -> Dictionary:
	var data: PackedByteArray = stream.data
	var n := data.size() / 2
	var peak := 0.0
	var sum_sq := 0.0
	var step_sum := 0.0
	var prev := 0.0
	var first := 0.0
	var last := 0.0
	for i in n:
		var v := float(data.decode_s16(i * 2)) / 32768.0
		if i == 0:
			first = v
		else:
			step_sum += absf(v - prev)
		peak = maxf(peak, absf(v))
		sum_sq += v * v
		prev = v
		last = v
	return {"peak": peak, "rms": sqrt(sum_sq / maxf(n, 1)), "nan": is_nan(sum_sq), "seconds": float(n) / stream.mix_rate,
		"mean_step": step_sum / maxf(n - 1, 1), "wrap_jump": absf(first - last)}

## Wait out any sweep/respawn sequence so the next walk starts clean.
func _settle(main) -> void:
	for i in 400:
		if not main._sweeping and not main.player.locked and not main._busy:
			return
		await process_frame
	await process_frame

func _key_ev(code: int) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code as Key
	return e

const FPS_CAPS_IDX_60 := 2

func _reset_radio(radio) -> void:
	radio._queue.clear()
	radio._pending_next = ""
	for i in 4:
		if radio.active:
			radio.dismiss()
			radio._queue.clear()

## Walk Arthur to an interactable (by id) and use it: tap, or hold for `hold` seconds.
func _use(main: Node3D, id: String, hold := 0.0) -> void:
	var target = null
	for n in get_nodes_in_group("interactable"):
		if n.id == id:
			target = n
	if target == null:
		failures += 1
		printerr("  FAIL: no interactable '%s'" % id)
		return
	var p = main.player
	var base: Vector3 = target.global_position - Vector3(0, 1.1, 0)
	p.teleport(base + Vector3(0, 0.05, 0), p.yaw)
	p.face_point(target.focus_point())       # prompts follow where Arthur is looking
	await _frames(4)
	if hold > 0.0:
		Input.action_press("interact")
		await create_timer(hold).timeout
		Input.action_release("interact")
	else:
		_send_action("interact", true)
		await _frames(2)
		_send_action("interact", false)
	await _frames(3)

## Drives a drifting stick on `dev`, waits for the input to be processed, and returns
## [look_left strength, move_back strength] before releasing it.
func _pad_probe(dev: int) -> Array:
	_pad_drive(dev, true)
	await _frames(3)
	var r := [Input.get_action_strength("look_left"), Input.get_action_strength("move_back")]
	_pad_drive(dev, false)
	await _frames(3)
	return r

func _pad_button(dev: int, button: JoyButton, pressed: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.device = dev
	e.button_index = button
	e.pressed = pressed
	Input.parse_input_event(e)

## A drifting joystick on `dev`: right stick held left, left stick held down (or released).
func _pad_drive(dev: int, held: bool) -> void:
	var a := InputEventJoypadMotion.new()
	a.device = dev
	a.axis = JOY_AXIS_RIGHT_X
	a.axis_value = -1.0 if held else 0.0
	Input.parse_input_event(a)
	var b := InputEventJoypadMotion.new()
	b.device = dev
	b.axis = JOY_AXIS_LEFT_Y
	b.axis_value = 1.0 if held else 0.0
	Input.parse_input_event(b)

func _send_action(action: String, pressed: bool) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = pressed
	Input.parse_input_event(e)

func _frames(n: int) -> void:
	for i in n:
		await process_frame
