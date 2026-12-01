extends "res://tests/test_case.gd"
## M7d adaptive score, living sea and wind. Part of the headless suite (tests/run_tests.gd runs every
## tests/test_*.gd in name order; see CLAUDE.md, "Where to add tests").

func run() -> void:
	var radio: Node = t.shared.get("radio")
	var buoys = t.shared.get("buoys")
	var loops = t.shared.get("loops")
	var cfg = t.shared.get("cfg")
	var worst = t.shared.get("worst")
	print("== M7d: adaptive score")
	var mus := root.get_node("MusicDirector")
	var MD = load("res://autoload/music_director.gd")
	ok(MD.choose_mood({"started": false}) == "title", "the title screen has its theme")
	ok(MD.choose_mood({"started": true, "location": "cottage", "phase": 0, "minute": 400.0}) == "morning", "morning by the stove")
	ok(MD.choose_mood({"started": true, "location": "outdoors", "phase": 1, "minute": 700.0}) == "day", "outdoors: the day's own music")
	ok(MD.choose_mood({"started": true, "location": "outdoors", "phase": 1, "minute": 1000.0}) == "night", "after dusk: night music")
	ok(MD.choose_mood({"started": true, "location": "cottage", "phase": 2, "minute": 1100.0}) == "night", "evening phase indoors is night too")
	ok(MD.choose_mood({"started": true, "ending": "a", "location": "outdoors"}) == "silent", "endings belong to the stings")
	ok(MD.choose_mood({"started": false, "level": 0}) == "silent", "'Stings only' silences the score")
	ok(MD.danger_from(0.1, true) == 0.0 and MD.danger_from(0.95, true) == 1.0 and MD.danger_from(0.9, false) == 0.0, "undertow danger rises with depth, outdoors only")
	var keys := {}
	for d in range(1, 8):
		var pal: Dictionary = ScoreSynth.palette(d)
		keys["%s %s %s" % [pal["root"], pal["scale"], pal["bpm"]]] = true
	ok(keys.size() == 7, "each of the seven days has its own key, mode and tempo")
	var all_good := true
	for cue in ["title", "d1_day_0", "d3_day_0", "d4_night_1", "d5_morning_0", "d6_swell_open", "d7_swell_close"]:
		var ms := _audio_stats(mus.stream_now(cue))
		if not (ms["peak"] < 0.9 and ms["rms"] > 0.03 and ms["seconds"] > 8.0 and ms["seconds"] < 45.0 and not ms["nan"]):
			all_good = false
			printerr("  FAIL: score cue %s %s" % [cue, ms])
	ok(all_good, "score phrases render at a sane level and length")
	for cue in ["d2_pad", "d4_undertow"]:
		var st5 = mus.stream_now(cue)
		var ls := _audio_stats(st5)
		ok(st5.loop_mode == AudioStreamWAV.LOOP_FORWARD and ls["wrap_jump"] <= ls["mean_step"] * 6.0 + 0.002, "%s is a seamless loop" % cue)
	ok(mus._phrase.bus == "Music" and mus._pads[0].bus == "Music" and mus._undertow.bus == "Music", "the score plays on the Music bus")
	# Drive the director directly.
	mus.stream_now("d1_day_0"); mus.stream_now("d1_day_1"); mus.stream_now("d1_day_2"); mus.stream_now("d1_pad")
	mus.stream_now("d1_swell_open"); mus.stream_now("d1_undertow")
	var ctx := {"started": true, "location": "outdoors", "day": 1, "phase": 1, "minute": 700.0, "level": 2, "swell": 0.5}
	for i in 120:
		mus.tick(ctx, 0.1)
	ok(mus.mood == "day" and mus.playing_cue().begins_with("d1_day_"), "outdoors on day 1 a day-1 phrase plays (%s)" % mus.playing_cue())
	ok(mus.pad_playing(), "the swell pad breathes under it")
	var calm_db: float = mus._phrase.volume_db
	ctx["radio"] = true
	for i in 10:
		mus.tick(ctx, 0.1)
	ok(mus._phrase.volume_db < calm_db - 5.0, "music ducks under Clara's lines")
	ctx["radio"] = false
	ctx["sting"] = true
	for i in 10:
		mus.tick(ctx, 0.1)
	ok(mus._phrase.volume_db < -50.0, "and falls silent under a sting")
	ctx["sting"] = false
	mus._on_tide_turn(true)
	for i in 60:
		mus.tick(ctx, 0.1)
	ok(mus.playing_cue() == "d1_swell_open", "the bars opening brings a swell")
	ctx["depth"] = 0.9
	for i in 50:
		mus.tick(ctx, 0.1)
	ok(mus.danger > 0.8 and mus._undertow.playing and mus._undertow.volume_db > -15.0, "rising water brings the undertow (%.1f dB)" % mus._undertow.volume_db)
	ctx["depth"] = 0.0
	ctx["level"] = 0
	for i in 100:
		mus.tick(ctx, 0.1)
	ok(mus.mood == "silent" and not mus._undertow.playing and not mus.pad_playing(), "'Stings only' fades everything out")
	ok(cfg.DEFAULTS.has("music_score") and int(cfg.v("music_score")) == 2, "the full score is on by default")

	print("== living sea and wind")
	var ad := root.get_node("AudioDirector")
	var lens: Array = ad.BED_SECONDS.values()
	var distinct := true
	for i in lens.size():
		for j in lens.size():
			if i != j:
				var r: float = lens[i] / lens[j]
				if absf(r - roundf(r)) < 0.02:
					distinct = false
	ok(distinct, "bed loops have different lengths, none a multiple of another")
	ok(ad.catalog()["surf_bed"].get_length() > 6.0 and ad.catalog()["tape_hiss"].get_length() > 5.0, "no short beds left (surf %.1f s, tape hiss %.1f s)" % [ad.catalog()["surf_bed"].get_length(), ad.catalog()["tape_hiss"].get_length()])
	# Simulate ten minutes of an ordinary day.
	var sw = SeaWind.new(7)
	sw.set_weather(0.14, 0.0, 0.011, false)
	var series: Array = []
	var starts: Array = []
	var prev_n := 0
	var big := 0
	var gust_max := 0.0
	var gust_min := 1.0
	for i in 6000:
		sw.step(0.1)
		series.append(sw.mix()["wash"])
		if sw._waves.size() > prev_n:
			starts.append(i * 0.1)
			if sw._waves[sw._waves.size() - 1][1] > 0.8:
				big += 1
		prev_n = sw._waves.size()
		if i > 300:
			gust_max = maxf(gust_max, sw.mix()["wind"]); gust_min = minf(gust_min, sw.mix()["wind"])
	var gaps: Array = []
	for i in range(1, starts.size()):
		gaps.append(starts[i] - starts[i - 1])
	var gmin: float = gaps.min()
	var gmax: float = gaps.max()
	ok(starts.size() > 40 and gmax - gmin > 4.0, "waves arrive irregularly (%d waves in 10 min, gaps %.1f-%.1f s)" % [starts.size(), gmin, gmax])
	ok(big >= 3, "bigger sets roll in now and then (%d big waves)" % big)
	ok(gust_max - gust_min > 0.25, "the wind has gusts and lulls (%.2f..%.2f)" % [gust_min, gust_max])
	# No lag between 6 s (longer than one wave) and 2 minutes makes the sea repeat itself.
	var sn := series.size()
	var mean := 0.0
	for v in series: mean += v
	mean /= sn
	var var_sum := 0.0
	for v in series: var_sum += (v - mean) * (v - mean)
	var sim_worst := 0.0
	var sim_lag := 0
	for lag in range(60, 1200, 7):
		var c := 0.0
		for i in sn - lag:
			c += (series[i] - mean) * (series[i + lag] - mean)
		c /= var_sum * float(sn - lag) / sn
		if c > sim_worst:
			sim_worst = c; sim_lag = lag
	ok(sim_worst < 0.6, "the sea never repeats itself (worst self-similarity %.2f at %.1f s)" % [sim_worst, sim_lag * 0.1])
	# Weather.
	var storm_p: Dictionary = SeaWind.profile_for(0.45, 8.0, 0.017, true)
	var calm_p: Dictionary = SeaWind.profile_for(0.06, 0.0, 0.006, false)
	var fog_p: Dictionary = SeaWind.profile_for(0.14, 0.0, 0.040, false)
	var plain_p: Dictionary = SeaWind.profile_for(0.14, 0.0, 0.011, false)
	ok(storm_p["wave_max"] < plain_p["wave_min"] + 1.0 and storm_p["gust_every"] < 8.0 and storm_p["surf_db"] > 1.0, "storm: waves pound, gusts come fast, surf louder")
	ok(fog_p["cut_hi"] < plain_p["cut_hi"] * 0.7 and fog_p["surf_db"] < plain_p["surf_db"], "fog: softer and muffled")
	ok(calm_p["wave_min"] > plain_p["wave_min"] and calm_p["wind_base"] < 0.6 and calm_p["gust_depth"] < 0.2, "a still day: sparse waves, barely a breath of wind")
	var bstorm = SeaWind.new(3)
	bstorm.profile = storm_p
	var bcalm = SeaWind.new(3)
	bcalm.profile = calm_p
	var ws := 0
	var wc := 0
	for i in 3000:
		var a0: int = bstorm._waves.size()
		bstorm.step(0.1)
		if bstorm._waves.size() > a0: ws += 1
		var a1: int = bcalm._waves.size()
		bcalm.step(0.1)
		if bcalm._waves.size() > a1: wc += 1
	ok(ws > wc * 1.6, "more waves in a storm than on a still day (%d vs %d in 5 min)" % [ws, wc])
	# Live: volumes and filters move while Arthur stands still.
	ad.indoors = false
	var vols := {}
	var cuts := {}
	for i in 600:
		ad._update_beds(0.1)
		vols[snappedf(ad._surf.volume_db, 0.5)] = true
		cuts[snappedf(ad._sea_lp.cutoff_hz, 50.0)] = true
	ok(vols.size() > 6 and cuts.size() > 4, "standing still, the surf level and brightness keep changing (%d levels, %d filter settings)" % [vols.size(), cuts.size()])
	ad.indoors = true
	ad._update_beds(0.1)
	var in_cut: float = ad._sea_lp.cutoff_hz
	ad.indoors = false
	ad._update_beds(0.1)
	ok(in_cut < ad._sea_lp.cutoff_hz * 0.5, "indoors the sea is muffled by the filter as well as the volume")
	# Bell buoys: the count stays readable but the rhythm wanders.
	var bb = get_nodes_in_group("bell_buoy")[3]
	var pauses := {}
	for i in 10:       # ten random pauses: five or more distinct values is all but certain
		bb._rung = bb.strikes
		bb._clock = 100.0
		bb._process(0.0)
		pauses[snappedf(bb._group_pause, 0.1)] = true
	ok(pauses.size() >= 5 and bb._group_pause >= 4.5, "bell buoys ring irregularly between groups (never faster than the count can be read)")
	t.shared["cfg"] = cfg
	t.shared["keys"] = keys
	t.shared["radio"] = radio
	t.shared["starts"] = starts
