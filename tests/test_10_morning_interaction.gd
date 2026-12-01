extends "res://tests/test_case.gd"
## morning objectives, interaction focus. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var tide: Node = t.shared.get("tide")
	var radio: Node = t.shared.get("radio")
	var state: Node = t.shared.get("state")
	var director = t.shared.get("director")
	var main: Node3D = t.shared.get("main")
	var player = t.shared.get("player")
	var outside = t.shared.get("outside")
	var cfg = t.shared.get("cfg")
	var other: Array = t.shared.get("other")
	var off: Array = t.shared.get("off")
	print("== morning objectives: say what the morning is for")
	state.reset()
	director.begin_day(1)
	ok(director.remaining() == ["stove", "barometer", "tide_table", "weights", "checkin"], "the morning's jobs are listed in the natural order")
	ok(director.opening_line() == "Start the day: make the coffee, check the barometer, read the tide table, wind the weights in the lighthouse, then radio Clara.", "Day 1 opens with a plain instruction")
	ok(director.still_to_do() == "Still to do: make the coffee, check the barometer, read the tide table, wind the weights in the lighthouse and radio Clara.", "the full list reads as a sentence")
	var all_words: String = director.opening_line() + director.still_to_do()
	for id in director.PHRASE:
		all_words += director.PHRASE[id] + director.WHERE[id]
	ok(not all_words.to_lower().contains("glass"), "nobody says 'glass' for the barometer")
	director.complete_ritual("stove")
	director.complete_ritual("barometer")
	ok(director.still_to_do(director.FIRST_FOUR) == "Still to do: read the tide table and wind the weights in the lighthouse.", "what is left before the radio is named")
	director.complete_ritual("tide_table")
	ok(director.still_to_do(director.FIRST_FOUR) == "Still to do: wind the weights in the lighthouse.", "one job left reads without 'and'")
	director.complete_ritual("weights")
	ok(director.still_to_do(director.FIRST_FOUR) == "", "nothing left before the radio")
	state.reset()
	director.begin_day(1)

	# the slip of paper in the corner
	var slip = main.hud.morning
	cfg.set_v("morning_list_style", 1)          # these checks are about the on-screen slip
	slip.set_active(true)
	await _frames(3)
	ok(slip.should_show() and slip._rows.size() == 5, "the morning list is up in the morning, with five jobs")
	ok(slip.as_text() == "[ ] Make the coffee\n[ ] Check the barometer\n[ ] Read the tide table\n[ ] Wind the weights in the lighthouse\n[ ] Radio Clara", "it lists the jobs in plain words")
	ok(slip._rows["weights"]["where"].visible and slip._rows["weights"]["where"].text.contains("lighthouse tower"), "on Day 1 it says where each job is")
	director.complete_ritual("weights")
	await create_timer(0.6).timeout
	ok(slip._rows["weights"]["done"] and slip._rows["weights"]["tick"].amount == 1.0 and not slip._rows["weights"]["where"].visible, "a finished job is ticked off and loses its location hint")
	ok(slip.as_text().contains("[x] Wind the weights in the lighthouse"), "...and shows as done in the text")
	for id in ["stove", "barometer", "tide_table", "checkin"]:
		director.complete_ritual(id)
	await create_timer(0.5).timeout
	ok(slip._foot.visible and slip._foot.text.contains("Step outside"), "when every job is done it says to step outside")
	director.begin_day(2)
	await _frames(3)
	ok(not slip._rows["stove"]["where"].visible and slip.should_show(), "from Day 2 the list is shorter (no locations)")
	director.step_outside()
	await create_timer(0.6).timeout
	ok(not slip.should_show() and not slip.visible, "the list goes away once Arthur steps outside")
	state.reset()
	director.begin_day(1)
	await _frames(3)
	var small_or_loud := []
	for c in slip.find_children("*", "Label", true, false):
		if c.get_theme_font_size("font_size") < 14:
			small_or_loud.append("small: " + c.text)
		if _shouty(c.text):
			small_or_loud.append("loud: " + c.text)
	ok(small_or_loud.is_empty(), "list text is at least 14 px and never all-caps %s" % [small_or_loud])

	# prompts and refusals say what to do
	var mits: Dictionary = main.interiors.its
	ok(mits["door_cottage_out"].get_title().contains("finish your morning list first"), "the door says why it will not open yet")
	ok(mits["radio_desk"].get_title().contains("after the rest of the list"), "the radio says to do it last")
	ok(not mits["stove"].get_title().contains("done"), "an undone job has a plain prompt")
	director.complete_ritual("stove")
	ok(mits["stove"].get_title().ends_with("(done)"), "a finished job's prompt says it is done")
	var said := []
	var said_cb := func(text: String): said.append(text)
	state.note_posted.connect(said_cb)
	main._on_cottage_exit()
	main._on_radio_desk()
	state.note_posted.disconnect(said_cb)
	ok(said.size() == 2 and String(said[0]).begins_with("Not yet. Still to do: check the barometer") and String(said[0]).ends_with("radio Clara."), "the door refusal lists what is left: %s" % [said])
	ok(String(said[1]).begins_with("Clara can wait a minute. Still to do: check the barometer") and not String(said[1]).contains("radio Clara"), "the radio refusal lists what is left before it")
	state.reset()
	director.begin_day(1)

	print("== interaction focus: the prompt and the glow follow where Arthur looks")
	var fits: Dictionary = main.interiors.its
	var baro: Node3D = fits["barometer"]
	var tide_it: Node3D = fits["tide_table"]
	cfg.reset_defaults(["highlight_mode"])
	main._place("cottage", main.interiors.spawn["cottage"], 0.0)
	player.locked = false
	player.ui_lock = false
	var spot := Vector3((baro.global_position.x + tide_it.global_position.x) * 0.5, 0.05, baro.global_position.z + 1.4)
	player.teleport(spot, 0.0)
	player.face_point(baro.focus_point())
	await _frames(4)
	ok(player.nearby == baro, "looking at the barometer targets it")
	ok(main.hud._prompt_box.visible and main.hud._prompt.text.contains("barometer"), "...and the prompt names it")
	ok(baro._glow_target == 1.0 and tide_it._glow_target == player.DIM_GLOW, "the focused item glows fully and the other nearby item dimly")
	player.face_point(player.cam.global_position + Vector3(0, 6, 0.2))
	await _frames(4)
	ok(player.nearby == null and not main.hud._prompt_box.visible, "looking at the ceiling targets nothing and shows no prompt")
	ok(baro._glow_target == player.DIM_GLOW and tide_it._glow_target == player.DIM_GLOW, "...and nothing is fully lit")
	player.face_point(tide_it.focus_point())
	await _frames(4)
	ok(player.nearby == tide_it and tide_it._glow_target == 1.0 and baro._glow_target == player.DIM_GLOW, "turning to the tide table moves the target and the glow")
	cfg.set_v("highlight_mode", 1)
	await _frames(3)
	ok(tide_it._glow_target == 1.0 and baro._glow_target == 0.0, "'Focused item only' lights just the target")
	cfg.set_v("highlight_mode", 2)
	await _frames(3)
	ok(tide_it._glow_target == 0.0 and baro._glow_target == 0.0 and player.nearby == tide_it, "'Off' removes every glow but the prompt still follows the look")
	cfg.reset_defaults(["highlight_mode"])
	var far_it: Node3D = fits["weights"]
	ok(far_it._glow_target == 0.0, "items out of reach are not lit")

	# two items close together: the one nearest the crosshair wins, with no flicker at the edge
	var ia = load("res://world/interactable.gd").new()
	ia.id = "t_a"; ia.title = "A"; ia.radius = 3.0
	var ib = load("res://world/interactable.gd").new()
	ib.id = "t_b"; ib.title = "B"; ib.radius = 3.0
	main.add_child(ia)
	main.add_child(ib)
	var org := Vector3(spot.x, 1.5, spot.z - 0.4)
	ia.global_position = org + Vector3(-0.25, 0, 0)
	ib.global_position = org + Vector3(0.25, 0, 0)
	player.teleport(Vector3(spot.x, 0.05, spot.z + 1.1), 0.0)
	var aim := func(x: float):
		player.face_point(Vector3(org.x + x, org.y, org.z))
	aim.call(-0.25)
	await _frames(4)
	ok(player.nearby == ia, "of two close items, the one under the crosshair is the target (A)")
	aim.call(0.25)
	await _frames(4)
	ok(player.nearby == ib, "...and the other when you look at it (B)")
	aim.call(-0.1)
	await _frames(4)
	ok(player.nearby == ib or player.nearby == ia, "(settling)")
	aim.call(-0.25)
	await _frames(4)
	aim.call(0.02)
	await _frames(4)
	ok(player.nearby == ia, "a slightly nearer rival does not steal the target (no flicker)")
	aim.call(0.25)
	await _frames(4)
	ok(player.nearby == ib, "...but a clearly better one does")
	ia.free()
	ib.free()
	cfg.reset_defaults(["highlight_mode"])
	ok(cfg.v("highlight_mode") == 0, "the highlight setting defaults to nearby dimly, focused brightly")

	cfg.reset_defaults(["morning_list_style"])
	t.shared["cfg"] = cfg
	t.shared["director"] = director
	t.shared["main"] = main
	t.shared["outside"] = outside
	t.shared["radio"] = radio
	t.shared["slip"] = slip
	t.shared["state"] = state
	t.shared["tide"] = tide
