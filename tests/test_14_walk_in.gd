extends "res://tests/test_case.gd"
## walk-in start: a new game opens on the island. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var state: Node = t.shared.get("state")
	var director = t.shared.get("director")
	var cfg = t.shared.get("cfg")
	print("== walk-in start: the game opens on the island")
	var wsave := root.get_node("SaveSystem")
	wsave.path = "user://test_save.json"
	wsave.delete_save()
	var wclock := root.get_node("GameClock")
	var reactive := root.get_node("ReactiveDirector")
	cfg.reset_defaults(["reduce_motion"])
	var mw = load("res://main.tscn").instantiate()
	root.add_child(mw)
	await _frames(6)
	mw.hud.show_title(false)
	mw.hud.curtain(true, 0.0)       # as left by the tutorial's fade to black
	await _frames(2)
	mw.new_game()
	await _frames(20)
	ok(mw.hud._curtain.modulate.a < 0.99 or not mw.hud._curtain.visible, "the walk-in lifts the black curtain the tutorial left")
	ok(mw._arriving and mw.location == "outdoors", "a new game starts outdoors, on the island")
	ok(mw.player.global_position.distance_to(mw._door_pt(0.15, 0.0)) > 12.0, "Arthur starts well down the path from the cottage door")
	ok(mw.player.locked and wclock.paused and director.phase == 0 and director.rituals.is_empty(), "he is locked, the clock paused and the morning phase untouched while he walks in")
	ok(not reactive.enabled and not wsave.has_save() and not mw.hud.morning.active, "Clara stays quiet, nothing is saved and the list waits until he is inside")
	ok(mw.hud._fade_label.visible == false, "the walk-in fades show no swept-by-the-tide text")
	await create_timer(1.0).timeout
	_send_action("interact", true)
	await _frames(2)
	_send_action("interact", false)
	await create_timer(1.3).timeout
	ok(mw.location == "cottage" and not mw._arriving and not mw.player.locked, "pressing interact skips straight into the cottage and hands control back")
	ok(wsave.has_save() and director.phase == 0 and director.rituals.is_empty() and absf(wclock.minute_of_day - 390.0) < 0.01, "Day 1 then starts as usual: saved, still the morning, 06:30")
	ok(reactive.enabled and mw.hud.morning.active and mw.checklist.allowed(), "...with Clara's reactions back on and the morning list (the clipboard) available")
	var door_it = mw.island.cottage_door
	ok(door_it.get_node(door_it.highlight_paths[0]) == mw._arrive_door.panel, "the cottage door's glow still finds the door after it got a hinge")
	mw.queue_free()
	await _frames(3)

	# left to play: the whole sequence runs and ends inside
	wsave.delete_save()
	var mw2 = load("res://main.tscn").instantiate()
	root.add_child(mw2)
	await _frames(6)
	mw2.hud.show_title(false)
	Engine.time_scale = 8.0
	mw2.new_game()
	var widest := 0.0
	var wfrom := Time.get_ticks_msec()
	while Time.get_ticks_msec() - wfrom < 20000:
		await process_frame
		if mw2._arrive_door != null:
			widest = minf(widest, mw2._arrive_door.angle)
		if not mw2._arriving and mw2.location == "cottage":
			break
	Engine.time_scale = 1.0
	ok(mw2.location == "cottage" and widest < -1.6, "left to play, he opens the door wide and goes in (door angle %.2f)" % widest)
	ok(mw2._arrive_door.angle == 0.0 and mw2._arrive_hand == null and mw2._arrive_glow == null, "the door is closed behind him and the hand and doorway glow are gone")
	cfg.set_v("reduce_motion", true)
	ok(mw2._arrive_speed() < 1.0, "reduce motion shortens the walk-in")
	cfg.reset_defaults(["reduce_motion"])
	mw2.hud.fade_out(0.05, "hello")
	ok(mw2.hud._fade_label.visible and mw2.hud._fade_label.text == "hello", "a fade can still carry a message (swept)")
	mw2.hud.fade_out(0.05)
	ok(not mw2.hud._fade_label.visible, "...and an ordinary fade carries none")
	mw2.queue_free()
	await _frames(3)
	wsave.delete_save()
	state.reset()
	director.begin_day(1)
