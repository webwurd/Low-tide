extends "res://tests/test_case.gd"
## playtest 1 binoculars, setup tutorial, intro pass. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var clock: Node = t.shared.get("clock")
	var radio: Node = t.shared.get("radio")
	var state: Node = t.shared.get("state")
	var main: Node3D = t.shared.get("main")
	var cfg = t.shared.get("cfg")
	var stick = t.shared.get("stick")
	var keys = t.shared.get("keys")
	var starts: Array = t.shared.get("starts")
	print("== playtest 1: binoculars are unlocked by Clara's first check-in")
	var bino_day: int = clock.day
	var bino_flag: bool = state.has_flag("binoculars_ready")
	state.clear_flag("binoculars_ready")
	clock.day = 1
	main.hud.close_modal()
	main.player.locked = false
	main.player.ui_lock = false
	ok(not state.binoculars_ready(), "on Day 1 the binoculars are locked until the check-in")
	Input.action_press("binoculars")
	await _frames(6)
	ok(not main.player.binoculars, "holding the binoculars key does nothing before Clara mentions them")
	Input.action_release("binoculars")
	await _frames(3)
	main._unlock_binoculars()
	ok(state.has_flag("binoculars_ready") and state.binoculars_ready(), "the first check-in unlocks them")
	Input.action_press("binoculars")
	await _frames(6)
	ok(main.player.binoculars, "after the check-in the key raises them")
	Input.action_release("binoculars")
	await _frames(3)
	state.clear_flag("binoculars_ready")
	clock.day = 2
	ok(state.binoculars_ready(), "older saves (past Day 1) keep their binoculars")
	clock.day = bino_day
	if bino_flag:
		state.set_flag("binoculars_ready")
	var conv_lib = load("res://story/conversations.gd")      # loaded at runtime: it needs the autoloads
	ok(conv_lib.get_conv("morning_d1")["text"].contains("binoculars"), "Clara's first call mentions the binoculars")

	print("== playtest 1: setup tutorial")
	var hud = main.hud
	hud._open_tutorial()
	await _frames(2)
	ok(hud._tut.visible and hud._tut_idx == 0 and not hud._tut_next.visible, "tutorial opens on the 'how are you playing' choice")
	ok(TutorialData.pages_for("kb")[0]["rows"][1].size() == 2 and TutorialData.pages_for("pad")[0]["rows"][1].size() == 2, "per-device tutorial pages carry one controls column")
	hud._tut_pick("pad")
	await _frames(3)
	var tut_text := ""
	for ch in hud._tut_body.get_children():
		for l in ch.get_children():
			if l is Label:
				tut_text += (l as Label).text + "|"
	ok(hud._tut_idx == 1 and "Left stick" in tut_text and not ("W A S D" in tut_text), "gamepad choice shows only gamepad controls (%s)" % tut_text.left(60))
	ok(hud._tut_next.custom_minimum_size.x >= 240.0 and hud._tut_next.custom_minimum_size.y >= 48.0 and hud._tut_next.visible, "the Next button is large and visible")
	var tut_esc := InputEventAction.new()
	tut_esc.action = "ui_cancel"
	tut_esc.pressed = true
	hud._unhandled_input(tut_esc)
	ok(hud._tut_idx == 0, "Esc / B steps back to the choice, so there is always a way out")
	hud._tut_pick("kb")
	for _i in 2:
		hud._tut_go(hud._tut_idx + 1)
	await _frames(2)
	ok(hud._tut_next.text == "Step into the cottage" and hud._tut.visible, "the last tutorial page offers 'Step into the cottage'")
	hud._tut.visible = false
	hud._title.visible = false

	print("== intro pass: caption, cards, skip hint, transitions")
	var time_scale0 := Engine.time_scale
	Engine.time_scale = 1.0
	ok(is_equal_approx(UiTheme.contrast_ratio(Color.BLACK, Color.WHITE), 21.0) and is_equal_approx(UiTheme.contrast_ratio(Color("e9ab4f"), Color("e9ab4f")), 1.0), "contrast_ratio: black on white is 21, equal colours 1")
	var ipro = main.hud.prologue
	ok(ipro._caption.get_theme_font_size("font_size") >= 36, "the crossing caption is at least 36 px (%d)" % ipro._caption.get_theme_font_size("font_size"))
	ok(ipro.scrim_alpha_at(104.0) >= 0.7, "the scrim is at least 70%% opaque where the caption sits (%.2f)" % ipro.scrim_alpha_at(104.0))
	ok(ipro._lines.get_theme_font_size("font_size") >= 30, "typed cards are at least 30 px (%d)" % ipro._lines.get_theme_font_size("font_size"))
	# Beat 0 is a captioned shot: it starts on black and the caption is up within a second.
	ipro.play()
	ok(is_equal_approx(ipro._shade.color.a, 1.0), "the prologue starts on black (the cut from the title is a fade up)")
	await create_timer(1.1).timeout
	ok(ipro._caption.text != "" and ipro._caption.modulate.a > 0.99 and ipro._scrim.modulate.a > 0.99, "the caption and its scrim are fully up within 1.1 s of the shot starting (alpha %.2f)" % ipro._caption.modulate.a)
	# Next beat is a typed card: the dim is up before the first character types.
	ipro._shot_left = 0.001
	await create_timer(0.1).timeout
	await create_timer(0.45).timeout
	ok(ipro._lines.visible_characters == 0 and ipro._shade.color.a > 0.85, "a typed card: the dim is up (%.2f) before any character is typed" % ipro._shade.color.a)
	await create_timer(1.2).timeout
	ok(ipro._lines.visible_characters != 0 and ipro._shade.color.a >= 0.9, "...then the text types over a dim of at least 90%% (%.2f)" % ipro._shade.color.a)
	# The skip hint names the real bindings and fills while held.
	ok(ipro._skip.text.contains(cfg.binding_text("pause", cfg.KB).split(" / ")[0]) and ipro._skip.text.contains(cfg.binding_text("radio_dismiss", cfg.PAD).split(" / ")[0]), "the skip hint names the keys actually bound: '%s'" % ipro._skip.text)
	Input.action_press("pause")
	await create_timer(0.5).timeout
	ok(ipro._skip_bar.value > 0.3 and ipro._skip_bar.value < 1.0 and not ipro._done, "holding the skip key fills the hint's bar (%.2f)" % ipro._skip_bar.value)
	Input.action_release("pause")
	await _frames(3)
	ok(ipro._skip_bar.value == 0.0, "releasing the skip key empties the bar")
	# The prologue radio panel follows the subtitle size like the HUD radio.
	cfg.set_v("subtitle_scale", 1.5)
	ok(ipro._radio_line.get_theme_font_size("font_size") == int(main.hud.RADIO_TEXT_SIZE * 1.5), "the prologue radio text scales with the subtitle size")
	cfg.set_v("subtitle_scale", 1.0)
	ok(ipro._radio_line.get_theme_font_size("font_size") == main.hud.RADIO_TEXT_SIZE, "...and returns to the HUD radio size at 1.0")
	# Reduce motion: typing is instant and fades jump.
	cfg.set_v("reduce_motion", true)
	ipro._look(0.3, 1.0, 0.0, 0.0, 0.4)
	ok(is_equal_approx(ipro._shade.color.a, 0.3), "Reduce motion: the dim jumps to its value")
	ipro._show_text(ipro._beats[1])
	ok(ipro._typing == null and ipro._lines.visible_characters == -1, "Reduce motion: a typed card shows all its text at once")
	cfg.set_v("reduce_motion", false)
	# Holding the skip key ends the prologue.
	Input.action_press("pause")
	await create_timer(ipro.SKIP_HOLD + 0.4).timeout
	Input.action_release("pause")
	ok(ipro._done, "holding the skip key for a second ends the prologue")
	await create_timer(1.0).timeout
	main.hud._tut.visible = false
	main.hud._title.visible = false
	main.intro_hold = false
	# Transitions, on a fresh (title) main: the last crossing frame stays behind the tutorial,
	# and the tutorial fades to black before the game starts, then up from black on Day 1.
	var mi: Node3D = load("res://main.tscn").instantiate()
	root.add_child(mi)
	await _frames(6)
	ok(not mi.started and not mi.intro_hold and not mi.tender.visible, "title main: no intro hold, the dusk title drift shows")
	mi.hud.prologue.finished.emit()
	await _frames(4)
	ok(mi.intro_hold and mi.tender.visible, "after the prologue the crossing frame is held behind the tutorial (the tender stays in view)")
	mi.hud.tutorial_cancelled.emit()
	await _frames(4)
	ok(not mi.intro_hold and not mi.tender.visible, "backing out to the title menu returns to the title backdrop")
	mi.hud.prologue.finished.emit()
	mi.hud._open_tutorial()
	await _frames(2)
	mi.hud._tut_pick("kb")
	for _k in 3:
		await _frames(2)
		mi.hud._tut_go(mi.hud._tut_idx + 1)
	await _frames(2)
	ok(mi.hud._tut_next.text == "Step into the cottage" and mi.hud._tut_next.custom_minimum_size.x >= 300.0 and mi.hud._tut_next.custom_minimum_size.y >= 56.0, "the last tutorial page has a large 'Step into the cottage' button (%s)" % mi.hud._tut_next.custom_minimum_size)
	mi.hud._tut_go(mi.hud._tut_idx + 1)
	await create_timer(0.25).timeout
	ok(mi.hud._curtain.modulate.a > 0.2 and not mi.started, "stepping in fades to black first; the game has not started yet (curtain %.2f)" % mi.hud._curtain.modulate.a)
	await create_timer(0.8).timeout
	ok(mi.started and not mi.intro_hold, "then the game starts and the intro hold ends")
	ok(mi.hud._curtain.modulate.a < 0.99, "Day 1 comes up from black (curtain %.2f)" % mi.hud._curtain.modulate.a)
	await create_timer(1.2).timeout
	ok(mi.hud._curtain.modulate.a < 0.01, "...and the curtain is fully lifted")
	mi.queue_free()
	await _frames(2)
	Engine.time_scale = time_scale0
