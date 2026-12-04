extends "res://tests/test_case.gd"
## M7b music stings, M7c foley. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var tide: Node = t.shared.get("tide")
	var radio: Node = t.shared.get("radio")
	var state: Node = t.shared.get("state")
	var director = t.shared.get("director")
	var main: Node3D = t.shared.get("main")
	var tapes = t.shared.get("tapes")
	print("== M7b: music stings")
	var aud := root.get_node("AudioDirector")
	var cat2: Dictionary = aud.catalog()
	for nm in ["sting_end_a", "sting_end_b", "sting_end_c", "sting_confront", "sting_june", "sting_walt"]:
		var st3 := _audio_stats(cat2[nm])
		ok(cat2.has(nm) and st3["seconds"] > 5.0 and st3["seconds"] < 14.0 and st3["peak"] < 0.9 and st3["rms"] > 0.03 and cat2[nm].loop_mode == AudioStreamWAV.LOOP_DISABLED, "%s is a %.1f s unlooped sting at a sane level (rms %.3f)" % [nm, st3["seconds"], st3["rms"]])
		ok(absf(cat2[nm].data.decode_s16(0)) < 400 and absf(cat2[nm].data.decode_s16(cat2[nm].data.size() - 2)) < 400, "%s fades in and out (no click at the edges)" % nm)
	ok(aud._sting_player.bus == "Music", "stings play on the Music bus")
	aud.play_sting("sting_june")
	ok(aud.sting_playing() == "sting_june", "a sting can be played")
	aud._sting_player.stop()
	state.reset()
	tapes.finished.emit("tape_2")
	ok(aud.sting_playing() == "sting_june" and state.has_flag("sting_tape_2"), "finishing June's tape plays her sting")
	aud._sting_player.stop()
	tapes.finished.emit("tape_2")
	ok(aud.sting_playing() == "", "...but only once per run")
	tapes.finished.emit("tape_4")
	ok(aud.sting_playing() == "sting_walt", "Walt's last tape has its own sting")
	tapes.finished.emit("tape_1")
	aud._sting_player.stop()
	tapes.finished.emit("tape_1")
	ok(aud.sting_playing() == "", "ordinary tapes get no music")
	state.reset(); director.begin_day(6); state.trust = 13
	_reset_radio(radio)
	radio.play(load("res://story/conversations.gd").get_conv("evening_d6"))
	ok(aud.sting_playing() == "sting_confront", "Clara's Day 6 confrontation opens with a sting")
	aud._sting_player.stop()
	_reset_radio(radio)
	radio.play(load("res://story/conversations.gd").get_conv("evening_d6"))
	ok(aud.sting_playing() == "", "...once only")
	_reset_radio(radio)
	radio.play(load("res://story/conversations.gd").get_conv("morning_d1"))
	ok(aud.sting_playing() == "", "everyday calls have no music")
	_reset_radio(radio)
	for kind in ["a", "b", "c"]:
		aud._sting_player.stop()
		main._show_ending_card(kind)
		ok(aud.sting_playing() == "sting_end_" + kind, "ending %s has its own sting" % kind.to_upper())
	aud._sting_player.stop()
	if FileAccess.file_exists(root.get_node("SaveSystem").endings_path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(root.get_node("SaveSystem").endings_path))

	print("== M7c: foley")
	var fol: Dictionary = aud.catalog()
	for nm in ["door_open_0", "door_close_0", "stairs_0", "stove_0", "winding_0", "lamp_0", "chair_0", "bed_0",
			"page_0", "pen_0", "tap_0", "click_0", "thunder_0"]:
		var fs := _audio_stats(fol[nm]) if fol.has(nm) else {}
		ok(fol.has(nm) and fs["peak"] < 0.9 and fs["rms"] > 0.01 and fs["seconds"] < 8.0 and absf(fol[nm].data.decode_s16(fol[nm].data.size() - 2)) < 400,
			"foley %s: audible one-shot, no clip, no end click" % nm)
	aud.last_sfx = ""
	main._on_barometer()
	ok(aud.last_sfx == "tap", "the barometer gets a knuckle tap on the glass")
	main._on_tide_table()
	ok(aud.last_sfx == "page", "reading the tide table turns a page")
	main.hud.close_modal()
	director.begin_day(2)
	aud.last_sfx = ""
	main._on_stove()
	ok(aud.last_sfx == "stove" and director.rituals.has("stove"), "lighting the stove: clank, match, fire")
	aud.last_sfx = ""
	main._on_stove()
	ok(aud.last_sfx != "stove", "...but not a second time the same day")
	aud.last_sfx = ""
	main._on_weights()
	ok(aud.last_sfx == "winding", "winding the weights ratchets")
	aud.last_sfx = ""
	main._on_weights()
	ok(aud.last_sfx == "", "already-wound weights stay quiet")
	main.location = "cottage"
	main._process(0.016)
	ok(aud.stove_lit and aud.in_cottage, "the lit stove crackles in the cottage")
	for i in 30:
		aud._update_foley_loops(0.1)
	ok(aud._crackle.playing and aud._crackle.volume_db > -30.0, "stove crackle fades in (%.1f dB)" % aud._crackle.volume_db)
	aud.in_cottage = false
	for i in 40:
		aud._update_foley_loops(0.1)
	ok(not aud._crackle.playing, "...and stops when Arthur leaves")
	aud.raining = true
	aud.indoors = false
	for i in 80:
		aud._update_foley_loops(0.1)
	var rain_out: float = aud._rain.volume_db
	aud.indoors = true
	for i in 80:
		aud._update_foley_loops(0.1)
	ok(aud._rain.playing and rain_out > aud._rain.volume_db + 8.0, "rain plays, muffled indoors (%.1f vs %.1f dB)" % [rain_out, aud._rain.volume_db])
	aud.raining = false
	for i in 80:
		aud._update_foley_loops(0.1)
	ok(not aud._rain.playing, "rain stops on a dry day")
	aud.indoors = false
	aud.set_watch(true)
	ok(aud._tick.playing, "the pocket watch ticks while held up")
	aud.set_watch(false)
	ok(not aud._tick.playing, "...and stops when put away")
	aud.set_radio_static(true)
	ok(aud._static.playing and aud._static.bus == "Radio", "static sits under Clara's lines on the Radio bus")
	aud.set_radio_static(false)
	aud.last_sfx = ""
	aud.play_transition("tower_base", "tower_top")
	ok(aud.last_sfx == "stairs", "the tower stairs creak")
	aud.play_transition("cottage", "outdoors")
	ok(aud.last_sfx == "door_open", "doors open (and close behind)")
	await create_timer(0.7).timeout
	ok(aud.last_sfx == "door_close", "...the door swings shut")
	var btn := Button.new()
	root.add_child(btn)
	aud.last_sfx = ""
	btn.pressed.emit()
	ok(aud.last_sfx == "click", "buttons click")
	ok(aud._ui.process_mode == Node.PROCESS_MODE_ALWAYS, "menu clicks still sound while paused")
	btn.queue_free()
	t.shared["aud"] = aud
	t.shared["director"] = director
	t.shared["main"] = main
	t.shared["radio"] = radio
	t.shared["state"] = state
	t.shared["tapes"] = tapes
	t.shared["tide"] = tide
