class_name PropLoader
## Hybrid art hook. Every generated model in a scene is a MeshInstance3D
## tagged with meta "prop" = its asset name. If an artist drops
## res://assets/models/<name>.glb into the project, that model replaces the
## generated one at load time (same transform), with no code or scene edits.
## Models pulled by tools/fetch_models.sh can ask to be repainted with one of
## the painterly materials ("restyle" in assets/library/manifest.json, kept in
## lock.json) so a library model matches the art direction.

const MODELS := "res://assets/models/"
const LIBRARY_LOCK := "res://assets/library/lock.json"
static var _restyle := {}
static var _lock_read := false

## Painterly material key a library model asked for, or "".
static func restyle_for(prop: String) -> String:
	if not _lock_read:
		_lock_read = true
		if FileAccess.file_exists(LIBRARY_LOCK):
			var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(LIBRARY_LOCK))
			if v is Dictionary:
				for k in v:
					if v[k] is Dictionary and str(v[k].get("restyle", "")) != "":
						_restyle[k] = str(v[k]["restyle"])
	return _restyle.get(prop, "")

static func _repaint(n: Node, mat: Material) -> void:
	if n is MeshInstance3D:
		(n as MeshInstance3D).material_override = mat
	for c in n.get_children():
		_repaint(c, mat)

const PROP_SHADER := "res://art/painterly_prop.gdshader"
static var _prop_shader: Shader
const PROJECT_PREFIX := "project_"
## Light-model settings for authored props, so they keep the look they have in
## Blender (the shared defaults wrap the light and add a broad sheen that washes them out),
## and a cap on metallic: with no reflection probe a fully metallic brass reads black.
static var prop_look := {"wrap": 0.3, "shadow_fill": 0.5, "rim_strength": 0.3, "spec_strength": 0.1, "metal_cap": 0.8}

## A painterly ShaderMaterial carrying over what a glTF BaseMaterial3D says:
## albedo colour + texture, metallic, roughness, emission (colour, energy, texture)
## and vertex colour. Transparent materials are left alone (the shader is opaque).
static func painterly_from(src: Material) -> Material:
	# A GLB material named "project_<name>" is the game's own res://assets/materials/<name>.tres
	# (the live window view, the room glass): the model only says where it goes.
	if src != null and src.resource_name.begins_with(PROJECT_PREFIX):
		var path := "res://assets/materials/%s.tres" % src.resource_name.trim_prefix(PROJECT_PREFIX)
		if ResourceLoader.exists(path):
			return load(path)
	var b := src as BaseMaterial3D
	if b != null and (b.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR or b.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_HASH):
		# Cut-out foliage keeps its own material but joins the painterly look: matte, no gloss,
		# slightly muted and cooled so library trees sit with the generated ones, and it dissolves
		# as the camera nears so branch cards never fill the lens.
		var f := b.duplicate() as BaseMaterial3D
		f.roughness = 1.0
		f.metallic_specular = 0.0
		f.albedo_color = b.albedo_color.lerp(Color(0.62, 0.7, 0.66), 0.18)
		f.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_DITHER
		f.distance_fade_min_distance = 0.6
		f.distance_fade_max_distance = 1.6
		return f
	if b == null or b.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		return src
	if _prop_shader == null:
		_prop_shader = load(PROP_SHADER)
	var m := ShaderMaterial.new()
	m.shader = _prop_shader
	m.resource_name = b.resource_name
	m.set_shader_parameter("albedo", b.albedo_color)
	if b.albedo_texture:
		m.set_shader_parameter("albedo_tex", b.albedo_texture)
	m.set_shader_parameter("use_vertex_color", b.vertex_color_use_as_albedo)
	m.set_shader_parameter("macro_tex", _macro_tex())
	m.set_shader_parameter("roughness", b.roughness)
	m.set_shader_parameter("metallic", minf(b.metallic, float(prop_look["metal_cap"])))
	for k in ["wrap", "shadow_fill", "rim_strength", "spec_strength"]:
		m.set_shader_parameter(k, prop_look[k])
	if b.emission_enabled:
		m.set_shader_parameter("emission_color", b.emission)
		m.set_shader_parameter("emission_energy", b.emission_energy_multiplier)
		if b.emission_texture:
			m.set_shader_parameter("emission_tex", b.emission_texture)
			m.set_shader_parameter("use_emission_tex", true)
	return m

static var _macro: Texture2D

static func _macro_tex() -> Texture2D:
	if _macro == null:
		_macro = load("res://assets/textures/macro_breakup.png")
	return _macro

## Re-skin every mesh under `root` with painterly materials, so authored props
## get the painterly light and the interaction highlight. Returns the number of
## surfaces converted. Surfaces already holding a ShaderMaterial are untouched.
static func reskin(root: Node) -> int:
	var done := 0
	var cache := {}
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var inst := mi as MeshInstance3D
		if inst.mesh == null:
			continue
		for s in inst.mesh.get_surface_count():
			var src: Material = inst.get_active_material(s)
			if src == null or src is ShaderMaterial:
				continue
			if not cache.has(src):
				cache[src] = painterly_from(src)
			if cache[src] != src:
				inst.set_surface_override_material(s, cache[src])
				done += 1
	return done

static func apply_overrides(root: Node) -> void:
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for c in n.get_children():
			stack.append(c)
		if n is MeshInstance3D and n.has_meta("prop"):
			var glb: String = MODELS + str(n.get_meta("prop")) + ".glb"
			if ResourceLoader.exists(glb):
				var scene: PackedScene = load(glb)
				var inst := scene.instantiate() as Node3D
				inst.name = n.name + "_art"
				inst.transform = (n as Node3D).transform
				reskin(inst)
				var key := restyle_for(str(n.get_meta("prop")))
				if key != "" and ResourceLoader.exists("res://assets/materials/%s.tres" % key):
					_repaint(inst, load("res://assets/materials/%s.tres" % key))
				n.get_parent().add_child(inst)
				(n as MeshInstance3D).visible = false
