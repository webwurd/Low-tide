extends "res://tests/test_case.gd"
## Atmosphere effects: settings keys, tier gating, reduce_motion.

func run() -> void:
	print("== atmosphere fx: light shafts and dust motes")
	var main = t.shared.get("main")
	var cfg = root.get_node("Settings")
	ok(cfg.DEFAULTS.has("light_shafts") and cfg.DEFAULTS.has("dust_motes"), "light_shafts and dust_motes settings exist")
	ok(bool(cfg.DEFAULTS["light_shafts"]) and bool(cfg.DEFAULTS["dust_motes"]), "shafts and dust default on")
	var old_preset = cfg.v("quality_preset")
	var old_shafts = cfg.v("light_shafts")
	cfg.set_v("quality_preset", 0)
	ok(not AtmosphereFx.shafts_on(), "no light shafts on the Low tier (no volumetric fog)")
	cfg.set_v("quality_preset", 1)
	ok(AtmosphereFx.shafts_on(), "light shafts on at Medium")
	cfg.set_v("light_shafts", false)
	ok(not AtmosphereFx.shafts_on(), "the light shafts toggle turns them off")
	cfg.set_v("light_shafts", old_shafts)
	ok(main != null and main.fx is AtmosphereFx and main.fx.dust is GPUParticles3D, "main owns an AtmosphereFx with dust motes")
	if main != null and main.fx != null:
		var fx: AtmosphereFx = main.fx
		cfg.set_v("quality_preset", 2)
		await _frames(2)
		var full: int = fx.dust.amount
		cfg.set_v("quality_preset", 0)
		await _frames(2)
		ok(fx.dust.amount < full, "Low tier uses fewer dust motes")
		cfg.set_v("reduce_motion", true)
		await _frames(2)
		ok(fx.dust.speed_scale < 0.5 and not fx._dust_mat.turbulence_enabled, "reduce_motion calms the dust")
		cfg.set_v("reduce_motion", false)
	cfg.set_v("quality_preset", old_preset)
	print("== atmosphere fx: lantern halo")
	if main != null:
		await _frames(2)
		ok(main.fx._halo != null and main.fx._halo.get_parent() == main.island.beam_pivot, "the lens halo hangs on the beam pivot")
		var sh: Shader = load("res://art/beam.gdshader")
		ok(sh.code.contains("core_glow") and sh.code.contains("shimmer"), "beam shader has core glow and shimmer")
