extends "res://tests/test_case.gd"
## gamepad guard, title lock, title screen. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var clock: Node = t.shared.get("clock")
	var state: Node = t.shared.get("state")
	var save = t.shared.get("save")
	var director = t.shared.get("director")
	var main: Node3D = t.shared.get("main")
	var player = t.shared.get("player")
	var cfg = t.shared.get("cfg")
	var stick = t.shared.get("stick")
	var menus = t.shared.get("menus")
	print("== gamepad guard and title lock")
	# Nothing may turn or move Arthur before the game starts.
	var m3: Node3D = load("res://main.tscn").instantiate()
	root.add_child(m3)
	await _frames(5)
	ok(m3.player.locked and not m3.started, "the player is locked on the title screen")
	cfg.set_v("gamepad_input", 1)                 # any device, so the injected stick below reaches the actions
	var yaw0: float = m3.player.yaw
	var pos0: Vector3 = m3.player.global_position
	_pad_drive(7, true)
	_send_action("move_back", true)
	await create_timer(0.5).timeout
	var drifting: Vector2 = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var drift_look: Vector2 = Input.get_vector("look_left", "look_right", "look_up", "look_down")
	ok(drifting.y > 0.9 and drift_look.x < -0.9, "(the injected drifting stick really is held: backwards %.1f, look %.1f)" % [drifting.y, drift_look.x])
	ok(absf(m3.player.yaw - yaw0) < 0.0001 and m3.player.global_position.distance_to(pos0) < 0.001, "a drifting stick and held keys do not turn or move the player on the title screen")
	_pad_drive(7, false)
	_send_action("move_back", false)

	# The guard: only the chosen device drives the actions.
	cfg.set_v("gamepad_input", 0)
	cfg._pin_pads(3)
	await _frames(2)
	var other: Array = await _pad_probe(7)
	ok(other[0] == 0.0 and other[1] == 0.0, "a joystick that is not the chosen controller cannot look or move")
	await _frames(2)
	var chosen: Array = await _pad_probe(3)
	ok(chosen[0] > 0.9 and chosen[1] > 0.9, "the chosen controller still drives look and move")
	await _frames(2)
	cfg._pin_pads(Settings.ANY_PAD)
	var any_dev: Array = await _pad_probe(7)
	ok(any_dev[0] > 0.9, "'Any device' accepts every joystick")
	await _frames(2)
	cfg.set_v("gamepad_input", 2)
	var off: Array = await _pad_probe(3)
	ok(off[0] == 0.0 and off[1] == 0.0, "'Off' ignores every joystick")
	await _frames(2)
	cfg.set_v("gamepad_input", 0)
	var auto_pin: int = cfg._pad_active
	ok(auto_pin == Settings.NO_PAD, "with no recognised controller connected, nothing is pinned to a real device (%d)" % auto_pin)
	ok(cfg.pad_status().is_empty(), "no controllers are listed when none are connected")

	# Pinning survives rebinding and a reset.
	cfg._pin_pads(3)
	var yb := InputEventJoypadButton.new()
	yb.button_index = JOY_BUTTON_X
	cfg.rebind("watch", yb)
	var all_pinned := true
	for act in InputMap.get_actions():
		for ev in InputMap.action_get_events(act):
			if (ev is InputEventJoypadButton or ev is InputEventJoypadMotion) and ev.device != 3:
				all_pinned = false
	ok(all_pinned, "every joypad binding, including a new one, stays pinned to the chosen controller")
	cfg.reset_bindings()
	all_pinned = true
	for act in InputMap.get_actions():
		for ev in InputMap.action_get_events(act):
			if (ev is InputEventJoypadButton or ev is InputEventJoypadMotion) and ev.device != 3:
				all_pinned = false
	ok(all_pinned, "...and after resetting bindings")

	# The setting is saved, and the game starts unlocked.
	cfg.set_v("gamepad_input", 1)
	cfg.save_settings()
	cfg.set_v("gamepad_input", 0)
	cfg.load_settings()
	ok(cfg.v("gamepad_input") == 1, "the gamepad setting survives a save/load round trip")
	cfg.reset_defaults(["gamepad_input"])
	cfg.refresh_pads()
	m3.instant_start = true         # (the walk-in start has its own tests, test_14)
	m3.new_game()
	await _frames(3)
	ok(not m3.player.locked and m3.started, "starting the game unlocks the player")
	cfg.set_v("gamepad_input", 1)
	var yaw1: float = m3.player.yaw
	_pad_drive(7, true)
	await create_timer(0.5).timeout
	ok(absf(m3.player.yaw - yaw1) > 0.2, "(control) with the guard open a drifting stick does spin the player: %.2f rad" % (m3.player.yaw - yaw1))
	_pad_drive(7, false)
	cfg._pin_pads(3)
	var yaw2: float = m3.player.yaw
	_pad_drive(7, true)
	await create_timer(0.5).timeout
	ok(absf(m3.player.yaw - yaw2) < 0.0001, "with the guard on, the same drifting stick cannot spin the player")
	_pad_drive(7, false)
	cfg.reset_defaults(["gamepad_input"])
	cfg.refresh_pads()
	m3.queue_free()
	await _frames(2)

	print("== title screen: still without a save, alive with one")
	save.delete_save()
	ok(save.peek_day() == 0, "peek_day: 0 when there is no save")
	var mt: Node3D = load("res://main.tscn").instantiate()
	root.add_child(mt)
	await _frames(8)
	ok(not mt.title_is_live() and mt.title_day == 0, "no save: the title is not live")
	ok(not mt.island.beam_spinning and mt.ocean.time_scale == 0.0, "no save: the beam is still and the sea is frozen")
	var rot0: float = mt.island.beam_pivot.rotation.y
	await create_timer(0.4).timeout
	ok(is_equal_approx(mt.island.beam_pivot.rotation.y, rot0), "no save: the beam does not turn")
	var tp0: Vector3 = mt.title_cam.global_position
	ok(tp0.y >= Terrain.height(tp0.x, tp0.z) + 1.0 and tp0.y > 2.0, "the title camera is clear of the island (y %.1f over ground %.1f)" % [tp0.y, Terrain.height(tp0.x, tp0.z)])
	var drift_ok := true
	for i in 11:
		var dp: Vector3 = mt.get_script().title_cam_position(i / 10.0)
		if mt._title_cam_floor(dp) < Terrain.height(dp.x, dp.z) + 1.0 or mt._title_cam_floor(dp) < root.get_node("TideSystem").current_height + 1.0:
			drift_ok = false
	ok(drift_ok, "the whole camera drift stays above the ground and the sea")
	# A save makes it live, in the weather of the saved day. The file is written by hand:
	# moving the shared game clock would queue a sandbar swell in the music director.
	var fs := FileAccess.open(save.path, FileAccess.WRITE)
	fs.store_string(JSON.stringify({"version": 1, "location": "cottage", "clock": {"day": 4, "minute": 600.0}, "state": {}, "director": {}}))
	fs.close()
	var clock_day0: int = clock.day
	ok(save.peek_day() == 4, "peek_day: the saved day")
	ok(clock.day == clock_day0, "peek_day only reads: the running game's clock is untouched")
	mt._refresh_title_save()
	await _frames(4)
	ok(mt.title_is_live() and mt.title_day == 4, "a save: the title is live and reads its day")
	ok(mt.island.beam_spinning and mt.ocean.time_scale == 1.0, "a save: the beam sweeps and the sea flows")
	var rot1: float = mt.island.beam_pivot.rotation.y
	await create_timer(0.4).timeout
	ok(not is_equal_approx(mt.island.beam_pivot.rotation.y, rot1), "a save: the beam turns")
	var wh: float = (mt.ocean.material_override as ShaderMaterial).get_shader_parameter("wave_height")
	ok(is_equal_approx(wh, load("res://story/days.gd").get_day(4).wave_height), "a save: the swell is the saved day's (%.2f)" % wh)
	var fh := FileAccess.open(save.path, FileAccess.WRITE)
	fh.store_string("{ not json")
	fh.close()
	ok(save.peek_day() == 0, "peek_day: a damaged save counts as no save")
	save.delete_save()
	mt.queue_free()
	await _frames(2)
	# Showing the title on an already-started game (tests, screenshots) must not leave the camera at the origin.
	var mstart: Node3D = load("res://main.tscn").instantiate()
	mstart.autostart = true
	root.add_child(mstart)
	await _frames(8)
	mstart._set_title_mode(true)
	await _frames(3)
	var tp1: Vector3 = mstart.title_cam.global_position
	ok(mstart.started and tp1.y >= Terrain.height(tp1.x, tp1.z) + 1.0, "title shown on a started game: the camera is placed clear of the island (y %.1f)" % tp1.y)
	mstart._set_title_mode(false)
	ok(mstart.ocean.time_scale == 1.0, "leaving the title puts the sea back at full speed")
	mstart.queue_free()
	await _frames(2)


	print("== gamepad guard: menus stay reachable, hint, held actions")
	cfg.set_v("gamepad_input", 0)
	cfg._pads_fake = []
	cfg._pin_pads(Settings.NO_PAD)           # no usable controller (none recognised, or the setting is Off)
	await _frames(2)
	_pad_button(7, JOY_BUTTON_DPAD_DOWN, true)
	_pad_button(7, JOY_BUTTON_A, true)
	await _frames(3)
	ok(Input.is_action_pressed("ui_down") and not Input.is_action_pressed("interact"), "with no usable controller the D-pad still moves menu focus, but the game ignores the pad")
	_pad_button(7, JOY_BUTTON_DPAD_DOWN, false)
	_pad_button(7, JOY_BUTTON_A, false)
	await _frames(2)
	_pad_drive(7, true)
	await _frames(3)
	ok(Input.get_action_strength("ui_down") == 0.0 and Input.get_action_strength("ui_left") == 0.0, "a drifting stick cannot move menu focus")
	_pad_drive(7, false)
	await _frames(2)
	cfg._pin_pads(3)                          # a recognised controller on device 3
	await _frames(2)
	_pad_button(7, JOY_BUTTON_DPAD_DOWN, true)
	_pad_button(7, JOY_BUTTON_A, true)
	await _frames(3)
	ok(not Input.is_action_pressed("ui_down") and not Input.is_action_pressed("interact"), "with a recognised controller, other devices are ignored in the menus too")
	_pad_button(7, JOY_BUTTON_DPAD_DOWN, false)
	_pad_button(7, JOY_BUTTON_A, false)
	await _frames(2)
	_pad_button(3, JOY_BUTTON_DPAD_DOWN, true)
	_pad_button(3, JOY_BUTTON_A, true)
	await _frames(3)
	ok(Input.is_action_pressed("ui_down") and Input.is_action_pressed("interact"), "...and the recognised controller drives both menus and game")
	_pad_button(3, JOY_BUTTON_DPAD_DOWN, false)
	_pad_button(3, JOY_BUTTON_A, false)
	await _frames(2)
	cfg._pin_pads(Settings.ANY_PAD)
	await _frames(2)
	_pad_drive(7, true)
	await _frames(3)
	ok(Input.get_action_strength("ui_down") > 0.9, "'Any device' lets every stick move menu focus")
	_pad_drive(7, false)
	await _frames(2)

	# an unrecognised controller is ignored; say so once, and where to change it
	var notes := []
	var note_cb := func(text: String): notes.append(text)
	state.note_posted.connect(note_cb)
	cfg.set_v("gamepad_input", 0)
	cfg._hinted.clear()
	cfg._pads_fake = [{"id": 5, "name": "Generic Pad", "known": false}]
	cfg._unrecognised_hint()
	cfg._unrecognised_hint()
	ok(notes.size() == 1 and String(notes[0]).contains("Generic Pad") and String(notes[0]).contains("Any device"), "an unrecognised controller gets one hint that names it and the fix")
	cfg._hinted.clear(); notes.clear()
	cfg._pads_fake = [{"id": 5, "name": "Generic Pad", "known": false}, {"id": 6, "name": "Xbox", "known": true}]
	cfg._unrecognised_hint()
	ok(notes.is_empty(), "no hint when a recognised controller is in use")
	cfg._hinted.clear()
	cfg._pads_fake = [{"id": 5, "name": "Generic Pad", "known": false}]
	cfg.set_v("gamepad_input", 1)
	cfg._unrecognised_hint()
	cfg.set_v("gamepad_input", 2)
	cfg._unrecognised_hint()
	ok(notes.is_empty(), "no hint when the player already chose Any device or Off")
	state.note_posted.disconnect(note_cb)

	# retargeting must not leave anything held
	cfg.set_v("gamepad_input", 0)
	cfg._pads_fake = []
	cfg._pin_pads(Settings.ANY_PAD)
	await _frames(2)
	_pad_drive(7, true)
	await _frames(3)
	ok(Input.get_action_strength("move_back") > 0.9, "(a stick is held down, walking backwards)")
	cfg._pin_pads(3)
	ok(not Input.is_action_pressed("move_back") and not Input.is_action_pressed("look_left"), "when the controller changes, held pad actions are released (the engine clears them as the bindings are re-pinned)")
	_pad_drive(7, false)
	await _frames(2)
	cfg._pads_fake = null
	cfg.reset_defaults(["gamepad_input"])
	cfg.refresh_pads()
	t.shared["cfg"] = cfg
	t.shared["clock"] = clock
	t.shared["director"] = director
	t.shared["main"] = main
	t.shared["off"] = off
	t.shared["other"] = other
	t.shared["player"] = player
	t.shared["state"] = state
	t.shared["stick"] = stick
