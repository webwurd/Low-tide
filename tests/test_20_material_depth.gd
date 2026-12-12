extends "res://tests/test_case.gd"
## Material depth: surface response uniforms, per-interior reflection probes, indoor sky leak.

func run() -> void:
	print("== material depth: surface response shaders")
	for path in ["res://art/painterly.gdshader", "res://art/painterly_prop.gdshader"]:
		var sh: Shader = load(path)
		var names := []
		for u in sh.get_shader_uniform_list():
			names.append(str(u["name"]))
		for k in ["rough_contrast", "wear", "cavity", "damp_patch"]:
			ok(names.has(k), "%s exposes %s" % [path.get_file(), k])
	var floor_mat: ShaderMaterial = load("res://assets/materials/wood_floor.tres")
	ok(float(floor_mat.get_shader_parameter("rough_contrast")) > 0.8, "the floor has strong roughness variation")
	var fabric: ShaderMaterial = load("res://assets/materials/rug.tres")
	ok(float(fabric.get_shader_parameter("rough_contrast")) < 0.4, "fabric stays matte")

	print("== material depth: reflection probes")
	for room in ["Cottage", "WatchRoom", "LanternRoom"]:
		var inst: Node = (load("res://scenes/interiors/%s.tscn" % room) as PackedScene).instantiate()
		var probes := inst.find_children("*", "ReflectionProbe", true, false)
		ok(probes.size() == 1, "%s has one reflection probe" % room)
		if probes.size() == 1:
			var p: ReflectionProbe = probes[0]
			ok(p.box_projection and p.interior, "%s probe is box-projected and interior (no sky)" % room)
			ok(p.update_mode == ReflectionProbe.UPDATE_ONCE, "%s probe renders once" % room)
		inst.free()

	print("== material depth: baked interior GI")
	for room in ["Cottage", "WatchRoom", "LanternRoom"]:
		var inst: Node = (load("res://scenes/interiors/%s.tscn" % room) as PackedScene).instantiate()
		var gis := inst.find_children("*", "VoxelGI", true, false)
		ok(gis.size() == 1, "%s has one VoxelGI" % room)
		if gis.size() == 1:
			var g: VoxelGI = gis[0]
			ok(g.data != null, "%s VoxelGI carries baked data (run tools/bake_interior_gi.sh)" % room)
			ok(g.data != null and g.data.energy > 1.0, "%s GI carries the indoor ambient fill" % room)
		var path := "res://scenes/interiors/%s_gi.res" % room.to_snake_case()
		ok(FileAccess.get_file_as_bytes(path).size() < 10 * 1048576, "%s GI bake stays under 10 MB" % room)
		inst.free()

	print("== material depth: screen-space reflections, tier gated")
	var cfg = t.shared.get("cfg")
	ok(cfg.DEFAULTS.has("reflections") and bool(cfg.DEFAULTS["reflections"]), "Settings has a reflections toggle, on by default")
	var e := Environment.new()
	SsrTuning.apply(e, 0, true)
	ok(not e.ssr_enabled, "Low / Steam Deck never runs SSR, even with the toggle on")
	SsrTuning.apply(e, 1, true)
	ok(e.ssr_enabled and e.ssr_max_steps <= 48, "Medium runs short SSR rays")
	SsrTuning.apply(e, 2, true)
	ok(e.ssr_enabled and e.ssr_max_steps > 48, "High runs longer SSR rays")
	SsrTuning.apply(e, 2, false)
	ok(not e.ssr_enabled, "the toggle turns SSR off on High")
	var menus = t.shared.get("menus")
	var sm = menus.settings_menu() if menus != null else null
	ok(sm != null and sm.controls.has("reflections"), "the Graphics page has the reflections checkbox")

	print("== material depth: anti-aliasing defaults, moss, indoor tint")
	ok(int(cfg.DEFAULTS["msaa"]) == 2, "MSAA defaults to 4x (matches the High preset the game starts on)")
	ok(int(cfg.PRESETS[1]["msaa"]) == 1 and int(cfg.PRESETS[0]["msaa"]) == 0, "Medium preset uses 2x MSAA, Low stays off")
	var gm: ShaderMaterial = load("res://assets/materials/granite.tres")
	ok(float(gm.get_shader_parameter("moss")) > 0.3 and float(gm.get_shader_parameter("rough_floor")) >= 0.7, "rocks carry moss and a roughness floor")
	ok(float(PropLoader.prop_look["rough_floor"]) >= 0.6, "authored props keep a roughness floor (no wet-looking plastic)")
	var cot: Node = (load("res://scenes/interiors/Cottage.tscn") as PackedScene).instantiate()
	var fills := 0
	for l in cot.find_children("*Fill", "OmniLight3D", true, false):
		if l.is_in_group("window_light"):
			fills += 1
	ok(fills >= 2, "the cottage has cool window fill lights on the daylight scale")
	cot.free()

	print("== material depth: moon rim hook")
	var gl = ProjectSettings.get_setting("shader_globals/moon_rim_strength", null)
	ok(gl != null, "moon_rim_strength is a declared shader global")
	ok(ProjectSettings.get_setting("shader_globals/moon_rim_color", null) != null, "moon_rim_color is a declared shader global")
