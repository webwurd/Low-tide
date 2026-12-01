extends "res://tests/test_case.gd"
## M5 island blockout and walking, A1 causeway lane, cove and vault, A2 audio catalog. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var tide: Node = t.shared.get("tide")
	var clock: Node = t.shared.get("clock")
	var radio: Node = t.shared.get("radio")
	var state: Node = t.shared.get("state")
	var Terr = t.shared.get("Terr")
	var director = t.shared.get("director")
	var main: Node3D = t.shared.get("main")
	var player = t.shared.get("player")
	var react = t.shared.get("react")
	var tapes = t.shared.get("tapes")
	print("== M5: island blockout, tides and surfaces")
	_reset_radio(radio)
	state.reset()
	director.begin_day(1)
	# crest heights along each route
	var north_h := _route_heights(Terr, [Terr.NORTH_A, Terr.NORTH_B, Terr.COVE_C])
	var south_h := _route_heights(Terr, [Terr.SOUTH_A, Terr.SOUTH_B, Terr.VAULT_C])
	ok(north_h.max() > 0.9 and north_h.max() < 1.5, "north cove shelf stands ~1.2 m (max %.2f)" % north_h.max())
	ok(south_h.min() > -1.15 and south_h.min() < -0.85, "south reef bar crest is ~-1.0 m (lowest on route %.2f)" % south_h.min())
	# tidal windows: deepest water over the route's highest-needed point = water - lowest ground on the route past the island shore
	var north_low: float = _route_min(Terr, [Terr.NORTH_B, Terr.COVE_C, Terr.NORTH_A.lerp(Terr.NORTH_B, 0.4)])
	ok(0.2 - north_low < 0.95, "north cove is walkable at an ordinary low (0.2 m)")
	ok(3.0 - north_low > 0.95, "north cove is cut off at 3.0 m")
	var south_min: float = south_h.min()
	ok(0.2 - south_min > tide.SWEPT_DEPTH, "south reef is NOT walkable at an ordinary low (depth %.2f)" % (0.2 - south_min))
	ok(-0.4 - south_min < tide.SWEPT_DEPTH, "south reef IS walkable at the day-5 spring low (depth %.2f)" % (-0.4 - south_min))
	# Walkable minutes (absolute) over the whole week: all must sit inside the day-5 spring lows.
	var open_mins: Array = []
	for m in range(0, 1440 * 7):
		if tide.water_height_abs(float(m)) - south_min < tide.SWEPT_DEPTH:
			open_mins.append(m)
	var outside := 0
	var daytime := 0
	for m in open_mins:
		var near_a: bool = absf(m - (1440 * 4 + tide.low_minute_of_day(5))) <= 80.0
		var near_b: bool = absf(m - (1440 * 4 + tide.low_minute_of_day(5) + 745.0)) <= 80.0
		if not (near_a or near_b):
			outside += 1
		if near_a:
			daytime += 1
	ok(open_mins.size() > 0 and outside == 0, "south reef opens only around the two day-5 spring lows (%d min total, %d stray)" % [open_mins.size(), outside])
	ok(daytime > 45 and daytime < 140, "daytime spring-low window is %d min" % daytime)

	ok(Terr.surface_at(0.0, 20.0, Terr.PIER_TOP) == "wood", "surface: pier is wood")
	ok(Terr.surface_at(Terr.VAULT_C.x, Terr.VAULT_C.y, 0.5) == "concrete", "surface: vault pad is concrete")
	ok(Terr.surface_at(Terr.COVE_C.x, Terr.COVE_C.y, 1.2) == "gravel", "surface: cove is gravel")
	ok(Terr.surface_at(45.0, 4.0, 1.6) == "sand", "surface: east bar is sand")
	ok(Terr.surface_at(10.0, 8.0, 1.8) == "wet", "surface: intertidal rock is wet (%s)" % Terr.surface_at(10.0, 8.0, 1.8))
	ok(Terr.surface_at(0.0, -4.0, 10.2) == "rock", "surface: summit is rock")
	ok(Terr.zone_at(Terr.VAULT_C.x, Terr.VAULT_C.y, 0.5) == "south_reef", "zone: south reef")
	ok(Terr.zone_at(15.0, 40.0, -1.0) == "south_bar", "zone: south bar")
	ok(Terr.zone_at(Terr.COVE_C.x, Terr.COVE_C.y, 1.2) == "north_cove", "zone: north cove")
	ok(Terr.zone_at(-10.0, -34.0, 0.9) == "north_bar", "zone: north bar")

	var buoys := get_nodes_in_group("bell_buoy")
	var strikes: Array = []
	var pitches: Dictionary = {}
	for b in buoys:
		strikes.append(b.strikes)
		pitches[b.pitch] = true
	strikes.sort()
	ok(buoys.size() == 4 and strikes == [1, 2, 3, 4] and pitches.size() == 4, "four bell buoys with 1-4 strikes and distinct pitches")
	var bearings_ok := true
	for b in buoys:
		var pos: Vector3 = b.global_position
		var want: Vector3 = [Vector3(0, 0, -1), Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)][b.strikes - 1]
		if pos.normalized().dot(want) < 0.6:
			bearings_ok = false
	ok(bearings_ok, "buoy strike counts match compass points (1 N, 2 E, 3 S, 4 W)")

	print("== M5: walking every route with the real physics")
	clock.set_time(1, 450.0)         # day 1, low water 0.2 m
	clock.time_scale = 0.0           # freeze the tide while walking
	Engine.time_scale = 4.0
	var east_ok: bool = await _walk(main, [Vector3(18, 0, 4), _bar(25, true), _bar(45, true), _bar(65, true), Vector3(74, 0, 8)])
	ok(east_ok, "walk: east bar to the wreck stack at low water")
	var west_ok: bool = await _walk(main, [Vector3(-18, 0, -4), _bar(-30, false), _bar(-50, false), _bar(-66, false), Vector3(-71, 0, -8)])
	ok(west_ok, "walk: west bar to the echo cave at low water")
	var cove_ok: bool = await _walk(main, [Vector3(Terr.NORTH_A.x, 0, Terr.NORTH_A.y), Vector3(-10, 0, -34), Vector3(Terr.NORTH_B.x, 0, Terr.NORTH_B.y), Vector3(Terr.COVE_C.x, 0, Terr.COVE_C.y + 3.0)])
	ok(cove_ok and state.zone == "north_cove", "walk: north bar to the cove at low water (zone %s)" % state.zone)
	_reset_radio(radio)

	clock.set_time(1, 450.0)         # ordinary low: vault must be out of reach
	var vault_low: bool = await _walk(main, [Vector3(Terr.SOUTH_A.x, 0, Terr.SOUTH_A.y), Vector3(15, 0, 38), Vector3(Terr.SOUTH_B.x, 0, Terr.SOUTH_B.y), Vector3(Terr.VAULT_C.x, 0, Terr.VAULT_C.y - 2.0)])
	ok(not vault_low, "walk: the vault is out of reach at an ordinary low (Arthur is swept)")
	await create_timer(1.2).timeout
	await create_timer(1.6).timeout
	_reset_radio(radio)
	clock.set_time(5, tide.low_minute_of_day(5))    # the spring low
	tide.refresh()
	var vault_spring: bool = await _walk(main, [Vector3(Terr.SOUTH_A.x, 0, Terr.SOUTH_A.y), Vector3(15, 0, 38), Vector3(Terr.SOUTH_B.x, 0, Terr.SOUTH_B.y), Vector3(Terr.VAULT_C.x, 0, Terr.VAULT_C.y - 2.0)], 90.0)
	ok(vault_spring and state.zone == "south_reef", "walk: the vault pad IS reachable at the day-5 spring low (zone %s)" % state.zone)
	Engine.time_scale = 1.0
	clock.time_scale = 1.0

	print("== A1: 2 m causeway lane + markers")
	var lane_a: Vector2 = Terr.SOUTH_A
	var lane_d: Vector2 = (Terr.SOUTH_B - lane_a).normalized()
	var lane_n := Vector2(lane_d.y, -lane_d.x)
	clock.time_scale = 0.0
	Engine.time_scale = 4.0
	for off in [1.8, -1.8]:
		_reset_radio(radio)
		clock.set_time(5, tide.low_minute_of_day(5))
		tide.refresh()
		var pts: Array = []
		for sdist in [0.0, 10.0, 20.0, 30.0, 36.0]:
			var q: Vector2 = lane_a + lane_d * sdist + lane_n * off
			pts.append(Vector3(q.x, 0, q.y))
		pts.append(Vector3(Terr.VAULT_C.x, 0, Terr.VAULT_C.y - 2.0))
		var lane_ok: bool = await _walk(main, pts, 90.0)
		ok(lane_ok, "walk: reef lane reachable at %.1f m off the centreline" % off)
		await _settle(main)
	_reset_radio(radio)
	clock.set_time(5, tide.low_minute_of_day(5))
	tide.refresh()
	var bad_pts: Array = []
	for sdist in [0.0, 10.0, 20.0, 30.0, 36.0]:
		var q2: Vector2 = lane_a + lane_d * sdist + lane_n * 3.0
		bad_pts.append(Vector3(q2.x, 0, q2.y))
	var lane_bad: bool = await _walk(main, bad_pts, 60.0)
	ok(not lane_bad, "walk: 3.0 m off the centreline Arthur is swept")
	await _settle(main)
	_reset_radio(radio)
	Engine.time_scale = 1.0
	clock.time_scale = 1.0
	var lane_mid: Vector2 = lane_a + lane_d * 20.0
	near(Terr.height(lane_mid.x, lane_mid.y), -1.0, 0.01, "lane centre is -1.0 m")
	var edge2: Vector2 = lane_mid + lane_n * 2.0
	near(Terr.height(edge2.x, edge2.y), -1.0, 0.01, "lane is still dead level at exactly 2.0 m")
	var edge24: Vector2 = lane_mid + lane_n * 2.45
	ok(-0.4 - Terr.height(edge24.x, edge24.y) > tide.SWEPT_DEPTH, "ground at 2.45 m is deep enough to sweep Arthur at the spring low")
	ok(get_nodes_in_group("reef_pole").size() == 14, "14 lane-edge poles are placed")
	ok(get_nodes_in_group("reef_sign_board").size() == 1, "the causeway sign is placed")
	var sign_top: float = get_nodes_in_group("reef_sign_board")[0].get_meta("board_y")
	ok(sign_top > 4.2 + 0.5, "sign board stays above the 4.2 m high tide")

	print("== M5: cove and vault content")
	_reset_radio(radio)
	state.reset()
	state.zone = "north_cove"
	main._place("outdoors", Vector3(Terr.COVE_C.x, Terr.height(Terr.COVE_C.x, Terr.COVE_C.y) + 0.1, Terr.COVE_C.y + 1.0), 0.0)
	await _frames(15)
	ok(react.tick() == "r_north_cove_first", "Clara greets the north cove")
	radio.dismiss()
	await _use(main, "cable")
	ok(state.has_item("cable_tag") and state.discovered.has("cable"), "the cable tag goes in the satchel")
	radio.choose(0)
	ok(state.has_flag("reported_cable"), "reporting the cable sets the flag")
	_reset_radio(radio)
	main._place("outdoors", Vector3(Terr.VAULT_C.x, Terr.height(Terr.VAULT_C.x, Terr.VAULT_C.y) + 0.1, Terr.VAULT_C.y - 2.0), 0.0)
	await _frames(15)
	await _use(main, "vault")
	ok(state.has_item("tape_2") and state.discovered.has("vault"), "June's cassette comes out of the vault")
	_reset_radio(radio)
	state.give_item("tape_1")
	tapes.speed = 150.0
	main._place("cottage", main.interiors.spawn["cottage"], 0.0)
	await _frames(10)
	await _use(main, "cassette_player")
	await _frames(3)
	ok(tapes.playing and tapes.current == "tape_1", "cassette player plays tape 1 first")
	await create_timer(2.5).timeout
	ok(state.has_flag("heard_tape_1"), "tape 1 marked heard")
	await _use(main, "cassette_player")
	await create_timer(2.5).timeout
	ok(state.has_flag("heard_tape_2"), "...then tape 2 (June's recording)")
	state.reset(); state.give_item("tape_2"); state.set_flag("reported_vault")
	var Conv2 = load("res://story/conversations.gd")
	ok(Conv2.get_conv("evening_d5")["text"].contains("You brought it up"), "evening_d5 reacts to a reported vault")

	print("== A2: audio catalog sanity")
	var catalog: Dictionary = root.get_node("AudioDirector").catalog()
	ok(catalog.size() >= 28, "audio catalog lists %d sounds" % catalog.size())
	var loops := ["surf_bed", "surf_deep", "surf_foam", "wind_bed", "wind_whistle", "tape_hiss", "boat_engine", "rain_bed", "stove_crackle", "radio_static", "watch_tick"]
	var all_sane := true
	for nm in catalog:
		var st := _audio_stats(catalog[nm])
		var sane: bool = st["rms"] > 0.003 and st["peak"] < 0.99 and not st["nan"] and st["seconds"] > 0.05
		if not sane:
			all_sane = false
			printerr("  FAIL: audio '%s' stats %s" % [nm, st])
	ok(all_sane, "every catalogued sound is audible, unclipped and finite")
	for nm in loops:
		var st2 := _audio_stats(catalog[nm])
		ok(catalog[nm].loop_mode == AudioStreamWAV.LOOP_FORWARD, "%s is a looping stream" % nm)
		ok(st2["wrap_jump"] <= st2["mean_step"] * 6.0 + 0.002, "%s loop seam has no click (jump %.4f vs mean step %.4f)" % [nm, st2["wrap_jump"], st2["mean_step"]])
	t.shared["Terr"] = Terr
	t.shared["buoys"] = buoys
	t.shared["clock"] = clock
	t.shared["director"] = director
	t.shared["loops"] = loops
	t.shared["main"] = main
	t.shared["outside"] = outside
	t.shared["player"] = player
	t.shared["radio"] = radio
	t.shared["react"] = react
	t.shared["state"] = state
	t.shared["tapes"] = tapes
	t.shared["tide"] = tide
