class_name AtmosphereFx extends Node3D
## Visual-polish effects that sit beside the SkyRig: light shafts through the
## windows, dust motes drifting in them, and (later) the other effects in
## docs/art_direction.md. Main calls `update()` every frame. Every effect has a
## Settings toggle and a quality tier gate (SkyRig.tier(): 0 Low, 1 Medium,
## 2 High), and honours `reduce_motion`.

## Volumetric energy of a window spot light at full strength, per tier. Tier 0
## has no volumetric fog, so it only matters from Medium up.
const SHAFT_ENERGY := [2.0, 3.6, 4.4]
const DUST_AMOUNT := [48, 130, 190]

var dust: GPUParticles3D
var _dust_mat: ParticleProcessMaterial
var _window_lights: Array[Light3D] = []
var _lights_scanned_for: Node = null

func _ready() -> void:
	_build_dust()
	Settings.changed.connect(func(_k): _apply_settings())
	_apply_settings()

## Is the light-shaft look on (Settings toggle, and a tier that has volumetric fog)?
static func shafts_on() -> bool:
	return bool(Settings.v("light_shafts")) and SkyRig.tier() >= 1

# --- dust motes ---------------------------------------------------------------

func _build_dust() -> void:
	dust = GPUParticles3D.new()
	dust.name = "DustMotes"
	dust.lifetime = 16.0
	dust.preprocess = 16.0
	dust.local_coords = false
	dust.visibility_aabb = AABB(Vector3(-8, -4, -8), Vector3(16, 8, 16))
	dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dust.emitting = false
	_dust_mat = ParticleProcessMaterial.new()
	_dust_mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	_dust_mat.emission_box_extents = Vector3(3.6, 1.6, 3.6)
	_dust_mat.direction = Vector3(0.3, 0.1, 0.15)
	_dust_mat.spread = 180.0
	_dust_mat.initial_velocity_min = 0.01
	_dust_mat.initial_velocity_max = 0.05
	_dust_mat.gravity = Vector3(0, -0.008, 0)
	_dust_mat.turbulence_enabled = true
	_dust_mat.turbulence_noise_strength = 0.12
	_dust_mat.turbulence_noise_scale = 1.6
	_dust_mat.turbulence_influence_min = 0.03
	_dust_mat.turbulence_influence_max = 0.09
	_dust_mat.scale_min = 0.6
	_dust_mat.scale_max = 1.5
	# Fade in and out so motes never pop.
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.12, 0.88, 1.0])
	ramp.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	var ramp_tex := GradientTexture1D.new()
	ramp_tex.gradient = ramp
	_dust_mat.color_ramp = ramp_tex
	# Brightness varies from mote to mote.
	var vary := Gradient.new()
	vary.offsets = PackedFloat32Array([0.0, 1.0])
	vary.colors = PackedColorArray([Color(0.45, 0.45, 0.45, 1), Color(1, 1, 1, 1)])
	var vary_tex := GradientTexture1D.new()
	vary_tex.gradient = vary
	_dust_mat.color_initial_ramp = vary_tex
	dust.process_material = _dust_mat
	var quad := QuadMesh.new()
	quad.size = Vector2(0.03, 0.03)
	# A soft round sprite, not a square: radial alpha falloff.
	var disc := Gradient.new()
	disc.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	disc.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.35), Color(1, 1, 1, 0)])
	var disc_tex := GradientTexture2D.new()
	disc_tex.gradient = disc
	disc_tex.fill = GradientTexture2D.FILL_RADIAL
	disc_tex.fill_from = Vector2(0.5, 0.5)
	disc_tex.fill_to = Vector2(1.0, 0.5)
	disc_tex.width = 32
	disc_tex.height = 32
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = disc_tex
	m.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA   # no big grey blobs at the lens
	m.distance_fade_min_distance = 0.15
	m.distance_fade_max_distance = 0.8
	m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL   # lit: only the motes in a light shaft glow
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(1.0, 0.96, 0.88, 0.85)
	m.emission_enabled = true
	m.emission = Color(1.0, 0.95, 0.85)
	m.emission_energy_multiplier = 0.0   # only light in a shaft reveals a mote
	m.disable_receive_shadows = false
	quad.material = m
	dust.draw_pass_1 = quad
	add_child(dust)

func _apply_settings() -> void:
	if dust == null:
		return
	var calm := bool(Settings.v("reduce_motion"))
	dust.amount = DUST_AMOUNT[SkyRig.tier()]
	dust.speed_scale = 0.15 if calm else 1.0
	_dust_mat.turbulence_enabled = not calm

# --- lantern halo --------------------------------------------------------------

var _halo: MeshInstance3D

## A soft glow around the lens, parented to the beam pivot (turns with the lamp
## but is billboarded, so it only brightens as a beam passes the eye).
func attach_halo(island: Node) -> void:
	if _halo != null or island.get("beam_pivot") == null:
		return
	var pivot: Node3D = island.beam_pivot
	_halo = MeshInstance3D.new()
	_halo.name = "LensHalo"
	var q := QuadMesh.new()
	q.size = Vector2(9.0, 9.0)
	var m := ShaderMaterial.new()
	m.shader = load("res://art/lens_halo.gdshader")
	q.material = m
	_halo.mesh = q
	_halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pivot.add_child(_halo)

## Halo strength follows the lamp state and the beam setting; day dims it.
func update_halo(lit: bool, daylight: float) -> void:
	if _halo == null:
		return
	_halo.visible = lit and bool(Settings.v("light_shafts"))
	(_halo.mesh.material as ShaderMaterial).set_shader_parameter("intensity",
		lerpf(0.9, 0.12, daylight) * float(Settings.v("beam_scale")))

# --- per frame ----------------------------------------------------------------

## `outdoors` / `minute` / `dd` as for SkyRig.apply(); `focus` is the player's
## position; `interiors` supplies the window lights.
func update(outdoors: bool, minute: float, rig: SkyRig, focus: Vector3, interiors: Node) -> void:
	var day := rig.atmos.day_factor(minute)
	var show_dust := not outdoors and bool(Settings.v("dust_motes"))
	dust.emitting = show_dust
	dust.visible = show_dust
	if show_dust:
		dust.global_position = focus + Vector3(0, 1.2, 0)
	if not outdoors:
		_tune_window_shafts(rig, minute, day, interiors)

## Window spot lights: their volumetric energy makes the shafts, their colour
## goes from cool sky-blue to the warm low sun by the time of day.
func _tune_window_shafts(rig: SkyRig, minute: float, day: float, interiors: Node) -> void:
	if _lights_scanned_for != interiors:
		_lights_scanned_for = interiors
		_window_lights.clear()
		for n in interiors.get_tree().get_nodes_in_group("window_light"):
			if n is SpotLight3D:
				_window_lights.append(n)
	var on := shafts_on()
	var sun_y: float = rig.atmos.sun_direction(minute).y
	var warmth := smoothstep(0.38, 0.12, sun_y) * day * rig.sun_visibility()
	var sun_c: Color = rig.atmos.sample(minute).sun_color
	var energy: float = SHAFT_ENERGY[SkyRig.tier()] if on else 2.0
	for l in _window_lights:
		if is_instance_valid(l):
			# Overcast or night: the shafts fade away with the direct light.
			l.light_volumetric_fog_energy = energy * clampf(day * (0.25 + 0.75 * rig.sun_visibility()), 0.0, 1.0) \
				if on else 2.0
			if on:
				l.light_color = (l.light_color as Color).lerp(sun_c, warmth * 0.8)
