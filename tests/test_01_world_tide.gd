extends "res://tests/test_case.gd"
## shared data, tide model, sky, terrain, radio, storm-day tables. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var tide: Node = t.shared.get("tide")
	var radio: Node = t.shared.get("radio")
	var state: Node = t.shared.get("state")
	print("== shared data")
	var root_dlg := FileAccess.get_file_as_string("res://dialogue/dialogue.json")
	var unity_copy := ProjectSettings.globalize_path("res://") + "unity/Assets/StreamingAssets/dialogue.json"
	ok(FileAccess.file_exists(unity_copy) and FileAccess.get_file_as_string(unity_copy) == root_dlg, "Unity's copy of dialogue.json is identical (run tools/sync_unity_data.sh if not)")

	print("== tide model")
	near(tide.water_height(1, 450.0), 0.2, 0.01, "day 1 low water 07:30")
	near(tide.water_height(1, 450.0 + 372.5), 4.2, 0.01, "high water half a cycle later")
	near(tide.low_minute_of_day(1), 450.0, 0.01, "day 1 first low")
	near(tide.low_minute_of_day(3) - tide.low_minute_of_day(2), 50.0, 5.0, "lows drift ~50 min/day")
	near(tide.water_height(5, tide.low_minute_of_day(5)), -0.4, 0.01, "day 5 spring low")
	var max_jump := 0.0
	for m in range(0, 1440 * 7):
		max_jump = maxf(max_jump, absf(tide.water_height_abs(m + 1.0) - tide.water_height_abs(m)))
	ok(max_jump < 0.05, "tide is continuous across all 7 days incl. midnights (max step %.4f m/min)" % max_jump)
	var mn := 99.0
	var mx := -99.0
	for m in range(0, 1440 * 7):
		var h: float = tide.water_height_abs(m)
		mn = minf(mn, h); mx = maxf(mx, h)
	near(mn, -0.4, 0.01, "week minimum is the day-5 spring low")
	near(mx, 4.2, 0.01, "week maximum is 4.2 m")
	ok(tide.depth_band(0.2) == "splash" and tide.depth_band(0.5) == "knee"
		and tide.depth_band(0.9) == "thigh" and tide.depth_band(1.0) == "swept", "depth bands")
	ok(tide.sandbars_open(2.1) and not tide.sandbars_open(2.11), "sandbar gate at 2.1 m")
	near(tide.speed_multiplier(0.5), 0.6, 0.001, "knee-deep speed x0.6")

	print("== sky (Atmosphere / SkyRig)")
	var atm := Atmosphere.new()
	ok(atm.sun_direction(700.0).y > 0.2 and atm.day_factor(700.0) > 0.99, "sun is well up at 11:40")
	ok(atm.day_factor(1200.0) < 0.01, "it is fully night at 20:00")
	ok(atm.sun_direction(430.0).x > 0.5 and atm.sun_direction(960.0).x < -0.5, "sun rises in the east (+x) and sets in the west (-x)")
	ok(atm.sun_direction(700.0).z > 0.5, "noon sun is in the south")
	ok(atm.moon_direction(1200.0).y > 0.2, "moon is up at night")
	var sky_jump := 0.0
	var prev: Dictionary = atm.sample(0.0)
	for m in range(1, 1440):
		var cur: Dictionary = atm.sample(float(m))
		for k in ["sky_top", "sky_horizon", "fog_color"]:
			var a: Color = prev[k]
			var bb: Color = cur[k]
			sky_jump = maxf(sky_jump, absf(a.r - bb.r) + absf(a.g - bb.g) + absf(a.b - bb.b))
		prev = cur
	ok(sky_jump < 0.06, "sky colours change smoothly through the whole day (max step %.4f)" % sky_jump)
	var noon: Dictionary = atm.sample(700.0)
	ok((noon["sky_top"] as Color).b - (noon["sky_top"] as Color).r > 0.2, "a noon sky is properly blue")
	ok(float(atm.sample(1200.0)["stars"]) > 0.9 and float(noon["stars"]) < 0.01, "stars at night, none at noon")
	ok(WeatherLook.preset("overcast").cloud_cover > 0.85 and WeatherLook.preset("clear").cloud_cover < 0.4, "overcast weather hides the sky; clear weather shows it")
	ok((atm.sample(430.0)["sky_horizon"] as Color).r > (atm.sample(430.0)["sky_horizon"] as Color).b, "dawn horizon is warm")
	# The key light hands over from sun to moon in each twilight: dir*fade and
	# colour*fade must stay continuous (no jump in shadows or colour).
	var key_jump := 0.0
	var key_prev := Vector3.ZERO
	var col_prev := Vector3.ZERO
	for m in range(0, 1440):
		var kl: Dictionary = atm.key_light(float(m))
		var c: Color = atm.sample(float(m))["sun_color"]
		var kv: Vector3 = (kl["dir"] as Vector3) * float(kl["fade"])
		var kc := Vector3(c.r, c.g, c.b) * float(kl["fade"])
		if m > 0:
			key_jump = maxf(key_jump, maxf(kv.distance_to(key_prev), kc.distance_to(col_prev)))
		key_prev = kv
		col_prev = kc
	ok(key_jump < 0.06, "key light is continuous across sunrise and sunset (max step %.4f)" % key_jump)
	var swap_m := atm.sunset_minute + 25.0
	ok(float(atm.key_light(swap_m)["fade"]) < 0.001 and float(atm.key_light(atm.sunrise_minute - 20.0)["fade"]) < 0.001, "key light is fully faded where sun and moon swap")
	ok(atm.key_light(swap_m - 1.0)["is_sun"] and not atm.key_light(swap_m + 1.0)["is_sun"], "the swap itself happens inside the dark band")

	print("== terrain")
	var Terr = load("res://world/terrain.gd")
	for x in [30.0, 45.0, 60.0]:
		var zc: float = 4.0 + sin((x - 25.0) * 0.07) * 3.5
		var h: float = Terr.height(x, zc)
		ok(h > 1.4 and h < 1.8, "east sandbar crest at x=%d is ~1.6 m (%.2f)" % [x, h])
	for x in [-30.0, -45.0, -60.0]:
		var zc2: float = -6.0 + cos((x + 25.0) * 0.08) * 3.0
		var h2: float = Terr.height(x, zc2)
		ok(h2 > 1.4 and h2 < 1.9, "west sandbar crest at x=%d is ~1.6 m (%.2f)" % [x, h2])
	near(Terr.height(0.0, -4.0), 10.2, 0.2, "summit plateau ~10.2 m")
	ok(Terr.height(0.0, 12.5) < Terr.PIER_TOP + 0.5 and Terr.height(0.0, 12.5) > Terr.PIER_TOP - 0.5, "pier meets hillside at z=12.5")
	ok(Terr.PIER_TOP > 4.2 + 0.28, "pier deck clears max high tide + wave height")
	ok(Terr.height(76.0, 6.0) > 4.0, "east stack stays above high tide")
	ok(Terr.height(-74.0, -8.0) > 4.0, "west stack stays above high tide")

	print("== radio")
	state.trust = 0
	radio.play(load("res://story/conversations.gd").get_conv("lighthouse"))
	ok(radio.active and radio.awaiting_choice, "conversation opens and awaits choice")
	radio.choose(1)
	ok(state.trust == 1, "choice applies trust delta")
	radio.dismiss()
	ok(not radio.active, "dismiss closes the radio")

	print("== tide: storm day + tables")
	var storm_min := 99.0
	var storm_max := -99.0
	for m in range(1440 * 3 + 240, 1440 * 4 - 1):
		var h: float = tide.water_height_abs(m)
		storm_min = minf(storm_min, h); storm_max = maxf(storm_max, h)
	ok(storm_min > tide.SANDBAR_CLOSED_AT, "storm day: low water stays above the bar gate (min %.2f)" % storm_min)
	ok(storm_max <= 4.2 and storm_max < 4.7 - 0.3, "storm day: highs stay under the pier deck (max %.2f)" % storm_max)
	var ex: Array = tide.extremes_for_day(1)
	var first_low: Array = ex.filter(func(e): return not e["high"])
	ok(ex.size() >= 3 and first_low.size() >= 1 and absf(first_low[0]["minute"] - 450.0) < 0.5, "tide table day 1 lists the 07:30 low")
	ok(ex[0]["minute"] < ex[1]["minute"], "tide table is sorted by time")
	var day_two_low: Array = tide.extremes_for_day(2).filter(func(e): return not e["high"])
	ok(day_two_low.size() >= 1 and absf(day_two_low[0]["minute"] - 500.0) < 5.0, "day 2 low is ~50 min later (%d)" % int(day_two_low[0]["minute"]))
	ok(load("res://story/days.gd").get_day(4).rain and load("res://story/days.gd").get_day(4).weather == "Storm", "day 4 data: storm with rain")
	for d in range(1, 8):
		ok(load("res://story/conversations.gd").get_conv("morning_d%d" % d).size() > 0 and load("res://story/conversations.gd").get_conv("evening_d%d" % d).size() > 0, "day %d has morning + evening conversations" % d)
	t.shared["Terr"] = Terr
	t.shared["radio"] = radio
	t.shared["state"] = state
	t.shared["tide"] = tide
