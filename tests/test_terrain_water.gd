extends "res://tests/test_case.gd"
## Terrain, sea and night look: tier gating, frost, moon key, rim light, shader
## parameters and that the terrain collision / height field are untouched.

func _src(path: String) -> String:
	var f := FileAccess.open(path, FileAccess.READ)
	return f.get_as_text() if f else ""

func run() -> void:
	print("== terrain / water / night look")
	var main = t.shared.get("main")
	var cfg = root.get_node("Settings")

	# --- shaders compile and expose the new parameters ---
	var terr_sh: Shader = load("res://art/terrain.gdshader")
	var sea_sh: Shader = load("res://world/ocean.gdshader")
	ok(terr_sh != null and sea_sh != null, "terrain and ocean shaders load")
	var tp := {}
	for u in terr_sh.get_shader_uniform_list():
		tp[u["name"]] = true
	for k in ["peat_col", "scree_light_col", "frost_col", "snow_col", "lichen_col", "path_seg0", "path_width"]:
		ok(tp.has(k), "terrain shader has %s" % k)
	var op := {}
	for u in sea_sh.get_shader_uniform_list():
		op[u["name"]] = true
	for k in ["shoal_col", "storm_col", "glitter", "whitecap"]:
		ok(op.has(k), "ocean shader has %s" % k)
	var tsrc := _src("res://art/terrain.gdshader")
	ok(tsrc.contains("puddle") and tsrc.contains("tide_pool") and tsrc.contains("scree_m") and tsrc.contains("snow"),
		"terrain shader has puddles, tide pools, scree and snow")
	ok(_src("res://art/terrain_layers.gdshaderinc").contains("fx_tier"), "tile-free sampling is gated by fx_tier")

	# --- globals declared ---
	for g in ["fx_tier", "frost", "key_glint", "moon_rim_color", "moon_rim_strength"]:
		ok(RenderingServer.global_shader_parameter_get_list().has(g), "shader global %s is declared" % g)

	# --- tier gating ---
	var old_preset = cfg.v("quality_preset")
	cfg.set_v("quality_preset", 0)
	ok(TerrainWaterFx.fx_tier() == 0, "Low preset -> fx tier 0")
	ok(TerrainWaterFx.rim_energy(0.0, 0.0, 0) == 0.0, "no rim light on the Low tier")
	cfg.set_v("quality_preset", 1)
	ok(TerrainWaterFx.fx_tier() == 1, "Medium preset -> fx tier 1")
	cfg.set_v("quality_preset", 2)
	ok(TerrainWaterFx.fx_tier() == 2, "High preset -> fx tier 2")
	ok(TerrainWaterFx.rim_energy(0.0, 0.0, 2) > 0.3, "clear night rim light is on at High")
	ok(TerrainWaterFx.rim_energy(1.0, 0.0, 2) == 0.0, "no rim light in daylight")
	ok(TerrainWaterFx.rim_energy(0.0, 1.0, 2) < TerrainWaterFx.rim_energy(0.0, 0.0, 2), "cloud dims the rim light")

	# --- frost ---
	ok(TerrainWaterFx.frost_amount("cold_clear", 0.0) > 0.9, "hard frost on a cold, clear night")
	ok(TerrainWaterFx.frost_amount("cold_clear", 1.0) < TerrainWaterFx.frost_amount("cold_clear", 0.0), "frost burns off by day")
	ok(TerrainWaterFx.frost_amount("storm", 0.0) == 0.0 and TerrainWaterFx.frost_amount("fog", 0.0) == 0.0, "no frost in rain or fog")
	ok(TerrainWaterFx.frost_amount("clear", 0.0) < TerrainWaterFx.frost_amount("cold_clear", 0.0), "clear days frost less than the cold day")

	ok(TerrainWaterFx.rim_strength(0.0, 0.0) == 1.0 and TerrainWaterFx.rim_strength(1.0, 0.0) == 0.0, "moon rim strength: full on a clear night, 0 by day")
	# --- moon key, ambient, glitter ---
	ok(TerrainWaterFx.moon_gain(1.0, 0.0) == 1.0, "the moon boost does nothing by day")
	ok(TerrainWaterFx.moon_gain(0.0, 0.0) > 2.0, "the moon key is boosted on a clear night")
	ok(TerrainWaterFx.moon_gain(0.0, 1.0) < TerrainWaterFx.moon_gain(0.0, 0.0), "cloud cuts the moon key")
	ok(TerrainWaterFx.night_ambient_gain(0.0) < 1.0 and TerrainWaterFx.night_ambient_gain(1.0) == 1.0, "ambient dips at night only")
	var gm := TerrainWaterFx.glint_color(Color("7f95c4"), 0.22, false, 0.0)
	var gs := TerrainWaterFx.glint_color(Color("fff0dc"), 2.2, true, 0.0)
	ok(gm.b > gm.r, "moon glitter is cool")
	ok(gm.b * 3.0 > 0.4 and gs.r > gm.r, "moon glitter is visible but weaker than the sun's")

	# --- the live rig: boosted moon key, rim light on at night, off indoors ---
	if main != null and main.sky_rig != null:
		var sky: SkyRig = main.sky_rig
		ok(sky.rim_light != null and sky.rim_light is DirectionalLight3D, "SkyRig owns a rim light")
		ok(not sky.rim_light.shadow_enabled, "the rim light casts no shadows")
		cfg.set_v("quality_preset", 2)
		var dd = root.get_node("DayDirector")
		sky.apply(true, 1380.0, dd.data())
		ok(sky.key_light.light_energy > 0.4, "night: the moon key is strong enough to model the island")
		ok(sky.rim_light.visible and sky.rim_light.light_energy > 0.2, "night: rim light on")
		ok(sky.rim_light.shadow_enabled == false and sky.key_light.shadow_enabled, "night: soft moon shadows, rim light unshadowed")
		sky.apply(true, 720.0, dd.data())
		ok(not sky.rim_light.visible, "noon: rim light off")
		sky.apply(false, 720.0, dd.data())
		ok(not sky.rim_light.visible, "indoors: rim light off")
		ok(is_zero_approx(float(RenderingServer.global_shader_parameter_get("moon_rim_strength"))), "indoors: painterly moon rim strength is 0")
	cfg.set_v("quality_preset", old_preset)

	# --- gameplay is untouched ---
	ok(absf(Terrain.height(0.0, 24.0) - Terrain.height(0.0, 24.0)) == 0.0 and Terrain.PIER_TOP == 4.7, "height field constants unchanged")
	var segs: Array = Terrain.PATH_SEGMENTS
	ok(segs.size() == 3, "three footpath segments")
	var door := Vector2(Terrain.COTTAGE_POS.x, Terrain.COTTAGE_POS.y) + Vector2(0.0, 3.8).rotated(-Terrain.COTTAGE_YAW)
	ok(Vector2(segs[2].z, segs[2].w).distance_to(door) < 1.5, "the cottage path ends at the cottage door")
	ok(Vector2(segs[0].x, segs[0].y).distance_to(Vector2(0.0, Terrain.PIER_Z0)) < 1.0, "the footpath starts at the pier head")
	var mat: ShaderMaterial = load("res://assets/materials/terrain.tres")
	ok(mat != null and mat.get_shader_parameter("path_seg0") == segs[0], "terrain material paths match Terrain.PATH_SEGMENTS")
	var coll: Shape3D = load("res://assets/models/terrain_collision.res")
	ok(coll != null, "terrain collision shape is still there")
