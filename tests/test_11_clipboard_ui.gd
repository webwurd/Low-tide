extends "res://tests/test_case.gd"
## the morning list as a clipboard, UI overhaul checks. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var tide: Node = t.shared.get("tide")
	var clock: Node = t.shared.get("clock")
	var radio: Node = t.shared.get("radio")
	var state: Node = t.shared.get("state")
	var director = t.shared.get("director")
	var main: Node3D = t.shared.get("main")
	var entry: String = t.shared.get("entry")
	var outside = t.shared.get("outside")
	var cfg = t.shared.get("cfg")
	var cleared: Array = t.shared.get("cleared")
	var slip = t.shared.get("slip")
	print("== the morning list as a clipboard")
	var cv = main.checklist
	var csheet = cv.sheet
	state.reset()
	director.begin_day(1)
	main.hud.morning.set_active(true)
	cv._hold = 0.0
	cv._delay = 0.0
	cv.raise = 0.0
	cfg.reset_defaults(["morning_list_style", "toggle_watch", "reduce_motion"])
	await _frames(4)
	ok(InputMap.has_action("checklist") and cfg.binding_text("checklist", "kb").contains("C"), "the morning list has its own key (C) and is rebindable")
	ok(csheet.as_text() == main.hud.morning.as_text(), "the clipboard's page lists the same jobs, in the same words, as the slip")
	var held_paper = ClipboardProp.paper(cv.clip)
	var hung_node = main.interiors.get_child(0).get_node("MorningListHung")
	var hung_paper = ClipboardProp.paper(hung_node)
	var tex = cv.viewport.get_texture()
	ok(held_paper.get_surface_override_material(0).albedo_texture == tex and hung_paper.get_surface_override_material(0).albedo_texture == tex, "the held and the hung clipboard show the same live page")
	ok(csheet.get_child(1).position.y >= csheet.size.y * 0.17, "the writing starts below the clip and pen (v >= 0.17)")
	var bad := []
	for c in csheet.find_children("*", "Label", true, false):
		if c.get_theme_font_size("font_size") < 14:
			bad.append("small: " + c.text)
		if _shouty(c.text):
			bad.append("loud: " + c.text)
	ok(bad.is_empty(), "the page's text is at least 14 px and never all-caps %s" % [bad])
	ok(not cv.visible and cv.raise == 0.0, "the clipboard starts lowered")
	cv.pop(1.2, 0.0)
	await create_timer(0.8).timeout
	ok(cv.raise > 0.99 and cv.visible, "popping it raises the clipboard into view")
	await create_timer(1.3).timeout
	ok(cv.raise == 0.0 and not cv.visible, "...and it lowers again after its time")
	director.complete_ritual("stove")
	ok(cv._hold > 3.0, "finishing a job brings it up so the tick can be seen")
	cv._hold = 0.0
	cv._delay = 0.0
	await create_timer(0.9).timeout
	_send_action("checklist", true)
	await create_timer(0.8).timeout
	ok(cv.raise > 0.99, "holding the key reads the list")
	_send_action("checklist", false)
	await create_timer(0.8).timeout
	ok(cv.raise == 0.0, "...and letting go lowers it")
	cfg.set_v("toggle_watch", true)
	_send_action("checklist", true)
	await _frames(2)
	_send_action("checklist", false)
	await create_timer(0.8).timeout
	ok(cv.raise > 0.99, "in toggle mode a tap raises it and leaves it up")
	_send_action("checklist", true)
	await _frames(2)
	_send_action("checklist", false)
	await create_timer(0.8).timeout
	ok(cv.raise == 0.0, "...and a second tap puts it away")
	cfg.reset_defaults(["toggle_watch"])
	cv.pop(30.0, 0.0)
	await create_timer(0.8).timeout
	cfg.set_v("morning_list_style", 1)
	await create_timer(0.8).timeout
	ok(cv.raise == 0.0 and not cv.allowed() and main.hud.morning.should_show(), "choosing the on-screen slip puts the clipboard away and shows the slip")
	cfg.set_v("morning_list_style", 2)
	await create_timer(0.3).timeout
	ok(not cv.allowed() and not main.hud.morning.should_show(), "'Off' shows neither")
	cfg.set_v("morning_list_style", 0)
	await create_timer(0.8).timeout
	ok(cv.allowed() and cv.raise > 0.99 and not main.hud.morning.should_show(), "the clipboard is the default; the slip stays away")
	director.step_outside()
	await create_timer(0.8).timeout
	ok(cv.raise == 0.0 and not cv.allowed(), "stepping outside ends the morning and puts the clipboard away")
	director.begin_day(1)
	cv._hold = 0.0
	cv.raise = 0.0
	cfg.set_v("reduce_motion", true)
	cv.pop(5.0, 0.0)
	await create_timer(0.3).timeout
	ok(cv.raise > 0.99, "with reduce motion it appears almost at once")
	cfg.reset_defaults(["reduce_motion"])
	cv._hold = 0.0
	var read_it = main.interiors.its["checklist"]
	ok(read_it.get_title() == "Read the morning list" and read_it.is_available(), "the clipboard on the wall can be read")
	read_it.used.emit()
	ok(cv._hold >= 6.0, "reading it raises the one in hand")
	cv._hold = 0.0
	cv.raise = 0.0
	state.reset()
	director.begin_day(1)

	print("-- typography: standard capitalisation")
	var shouty: Array = []
	var seen := [0]    # lambdas capture ints by value, so count in an array
	var scan := func(txt: String, where: String) -> void:
		seen[0] += 1
		if _shouty(txt):
			shouty.append("%s: '%s'" % [where, txt.replace("\n", " / ")])
	var stack: Array = [main.hud, main.menus]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		stack.append_array(n.get_children())
		if n is Label or n is Button or n is CheckBox or n is OptionButton:
			scan.call(n.text, "%s.%s" % [n.get_class(), n.name])
		if n is OptionButton:
			for i in n.item_count:
				scan.call(n.get_item_text(i), "option %s" % n.name)
		if n is TabContainer:
			for i in n.get_tab_count():
				scan.call(n.get_tab_title(i), "tab")
	var ending_mod = load("res://story/endings.gd")
	for k in ["a", "b", "c"]:
		scan.call(ending_mod.ending_name(k), "ending " + k)
	for pg in load("res://ui/tutorial_data.gd").pages():
		scan.call(pg.title, "tutorial title")
		scan.call(pg.text, "tutorial text")
		for row in pg.rows:
			for cell in row:
				scan.call(cell, "tutorial row")
	for t in ["tape_1", "tape_2", "tape_3", "tape_4", "tape_5", "tape_6"]:
		scan.call(String(load("res://story/conversations.gd").tape(t).get("title", "")), t)
	scan.call(load("res://story/conversations.gd").SPEAKER, "speaker")
	scan.call(load("res://story/conversations.gd").SPEAKERS["arthur"], "speaker arthur")
	for lbl in ["Low tide", "High tide", "Rising", "Falling"]:
		scan.call(lbl, "tide label")
	scan.call(clock.hhmm(), "clock")
	scan.call(main._day_subtitle(), "day card subtitle")
	ok(seen[0] > 150, "capitalisation scan covers the whole UI (%d strings)" % seen[0])
	ok(shouty.is_empty(), "no all-caps UI text outside key names and acronyms: %s" % [shouty])
	ok(_shouty("LOW TIDE") and _shouty("NEW WATCH") and _shouty("Tape 1 - WALT JANUARY") and not _shouty("Low tide") and not _shouty("MSAA") and not _shouty("W A S D") and not _shouty("Hold LB / LT"), "the capitalisation guard flags shouting but allows key names")

	print("-- UI overhaul: one design system")
	ok(UiTheme.AMBER == UiTheme.ACCENT and UiTheme.TEXT == UiTheme.CREAM, "legacy amber/text names alias the one colour family")
	ok(UiTheme.text_size(9) == UiTheme.MIN_TEXT and UiTheme.text_size(30) == 30, "text_size() never goes below the 14 px floor")
	var small: Array = []
	var small_n := [0]
	var small_scan := func() -> void:
		var st: Array = [main.hud, main.menus]
		while not st.is_empty():
			var sn: Node = st.pop_back()
			st.append_array(sn.get_children())
			if sn is Label or sn is Button or sn is CheckBox or sn is OptionButton:
				small_n[0] += 1
				var fsz: int = sn.get_theme_font_size("font_size")
				if fsz < UiTheme.MIN_TEXT:
					small.append("%s.%s %dpx" % [sn.get_class(), sn.name, fsz])
	for sc_min in [1.0, 0.8]:
		cfg.set_v("subtitle_scale", sc_min)
		main.hud.apply_text_scale()
		small_scan.call()
	cfg.set_v("subtitle_scale", 1.0)
	main.hud.apply_text_scale()
	ok(small_n[0] > 150, "min-size scan covers the whole UI (%d controls)" % small_n[0])
	ok(small.is_empty(), "no UI text under %d px, even at the smallest subtitle size: %s" % [UiTheme.MIN_TEXT, small])
	var unfocusable: Array = []
	var menu_btns: Array = [main.hud.title_screen]
	while not menu_btns.is_empty():
		var mb: Node = menu_btns.pop_back()
		menu_btns.append_array(mb.get_children())
		if mb is Button and mb.focus_mode == Control.FOCUS_NONE and mb.get_parent() != main.hud._radio_opts:
			unfocusable.append(mb.name)
	ok(unfocusable.is_empty(), "every title-screen button can take keyboard / gamepad focus: %s" % [unfocusable])
	var title_btn: Button = main.hud.title_screen._new_btn
	var focus_sb: StyleBoxFlat = title_btn.get_theme_stylebox("focus")
	ok(focus_sb.border_color == UiTheme.ACCENT and focus_sb.border_width_left == 3, "focused title entry gets the amber left rule (amber is spent on focus)")
	var rm_node := ColorRect.new()
	main.hud.add_child(rm_node)
	cfg.set_v("reduce_motion", true)
	var rm_tween = UiTheme.fade_to(rm_node, 0.4, 1.0)
	ok(rm_tween == null and is_equal_approx(rm_node.modulate.a, 0.4), "Reduce motion: fade_to jumps to the end value with no tween")
	cfg.set_v("reduce_motion", false)
	rm_node.modulate.a = 1.0
	rm_tween = UiTheme.fade_to(rm_node, 0.4, 1.0)
	ok(rm_tween != null, "with motion allowed fade_to returns a tween")
	rm_tween.kill()
	rm_node.queue_free()
	# The pause dim fades in while the tree is paused (the menu layer keeps running).
	main.menus.open_pause()
	await create_timer(0.6, true).timeout
	ok(paused, "(the tree is paused behind the menu)")
	ok(main.menus._dim.modulate.a > 0.99, "the pause screen's dim fades in while the game is paused (alpha %.2f)" % main.menus._dim.modulate.a)
	main.menus.resume()
	# A newer fade replaces the older one on the same node.
	var fade_node := ColorRect.new()
	main.hud.add_child(fade_node)
	var fade1: Tween = UiTheme.fade_to(fade_node, 0.0, 5.0)
	var fade2: Tween = UiTheme.fade_to(fade_node, 1.0, 0.2)
	ok(fade1 != null and fade2 != null and not fade1.is_running() and fade2.is_running(), "a new fade on a node kills the previous one")
	fade2.kill()
	fade_node.queue_free()
	var rm_box = main.menus.settings_menu().controls["reduce_motion"]
	rm_box.button_pressed = true
	ok(rm_box.text == "On", "settings check boxes read On when set")
	rm_box.button_pressed = false
	ok(rm_box.text == "Off", "settings check boxes read Off when cleared")
	# A reset flips the setting without toggling the box: the text must follow the state.
	var sm_t = main.menus.settings_menu()
	sm_t.tabs.current_tab = 4
	cfg.set_v("reduce_motion", true)
	ok(rm_box.button_pressed and rm_box.text == "On", "the box follows a setting changed from elsewhere (On)")
	sm_t._reset_tab()
	ok(not rm_box.button_pressed and rm_box.text == "Off", "after 'Reset this tab' the check box reads Off again (state and text agree)")


	print("-- radio panel layout")
	var all_ok := true
	var worst := ""
	var longest: Dictionary = {}
	var conv_ids: Array = load("res://story/conversations.gd")._json.get("convs", {}).keys()
	for cid in conv_ids:
		for variant in load("res://story/conversations.gd")._json["convs"][cid]:
			if String(variant.get("text", "")).length() > String(longest.get("text", "")).length():
				longest = variant.duplicate()
				longest["id"] = cid
	ok(longest.has("text"), "found the longest radio line (%s, %d chars)" % [longest.get("id", ""), String(longest.get("text", "")).length()])
	var long_opts: Array = [{"text": "I will check the east bar before the water comes back up and then call you from the cottage"}, {"text": "Understood, I will stay inside until the tide has turned and the light is on"}]
	for sc in [1.0, 1.5, 1.8]:
		cfg.set_v("subtitle_scale", sc)
		main.hud.apply_text_scale()
		main.hud._on_line(load("res://story/conversations.gd").SPEAKER, longest.get("text", ""), long_opts)
		await _frames(4)
		# Headless runs use a stand-in text height (about 3x real), so measure width
		# exactly and estimate height from line counts. Screenshots check the real thing.
		var r: Rect2 = main.hud._radio.get_global_rect()
		var fs_text: float = main.hud.RADIO_TEXT_SIZE * sc
		var fs_opt: float = main.hud.RADIO_OPT_SIZE * sc
		var opt_w: float = main.hud._opt_buttons[0].size.x
		var opt_lines: float = 1.0
		for o in long_opts:
			opt_lines = maxf(opt_lines, ceilf((String(o["text"]).length() + 3) * fs_opt * 0.6 / maxf(opt_w - UiTheme.PAD_SMALL.x * 2.0 - 4.0, 1.0)))
		var est_h: float = main.hud.RADIO_PAD.y * 2.0 + main.hud.RADIO_SPEAKER_SIZE * sc * 1.4 + main.hud.RADIO_GAP * 2.0 \
			+ main.hud._radio_text.get_line_count() * fs_text * 1.45 + opt_lines * fs_opt * 1.6 + UiTheme.PAD_SMALL.y * 2.0
		var cx: float = r.position.x + r.size.x * 0.5
		var inside: bool = r.position.x >= 0.0 and r.end.x <= 1280.0 and absf(cx - 640.0) < 1.0 and est_h <= 720.0 - 60.0 - 40.0
		if not inside:
			all_ok = false
			worst = "scale %.1f -> %s, estimated height %.0f" % [sc, r, est_h]
	ok(all_ok, "the radio panel stays inside 1280x720 with the longest line at every subtitle size %s" % worst)
	cfg.reset_defaults()
	main.hud.apply_text_scale()
	main.hud._radio.visible = false
	t.shared["cfg"] = cfg
	t.shared["clock"] = clock
	t.shared["main"] = main
	t.shared["radio"] = radio
	t.shared["state"] = state
	t.shared["worst"] = worst
