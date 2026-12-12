class_name TerrainWaterFx
## Exterior ground / sea / night look that sits on top of SkyRig: effect-tier
## gating for the terrain and ocean shaders, the frost amount, the moon key boost
## and the camera-following cool rim light. Pure functions where possible so the
## numbers are testable; SkyRig calls `apply()` once a frame (outdoors only).
##
## Globals written (declared in project.godot): fx_tier, frost, key_glint, moon_rim_color,
## moon_rim_strength (0..1: night * clear sky, 0 indoors; read by the painterly shaders).
## The ocean shader reads fx_tier + key_glint + sun_dir; the terrain shader reads
## fx_tier + frost + wetness + tide_height.

const RIM_COLOR := Color("8fb2ff")
const RIM_ELEVATION := 0.34            # sin(elevation) of the rim light above the horizon
const RIM_YAW := 0.45                  # radians off the camera's forward axis, so it grazes one side

## 0 low, 1 medium, 2 high (same tiers as SkyRig.tier()).
static func fx_tier() -> int:
	return SkyRig.tier()

## Frost 0..1. Hard on the cold, clear day (Day 6), a light dusting on the other
## clear mornings and nights, none in rain/fog. It burns off as the day warms.
static func frost_amount(weather_key: String, day: float) -> float:
	var base := 0.0
	match weather_key:
		"cold_clear": base = 0.95
		"clear": base = 0.3
		"dawn_haze": base = 0.25
	return clampf(base * (1.0 - 0.6 * clampf(day, 0.0, 1.0)), 0.0, 1.0)

## Multiplier on the moon's key light so the cool key models the island at night
## (the Atmosphere key stays the authored base value). Thin cloud hides it.
static func moon_gain(day: float, cloud_cover: float) -> float:
	var night := 1.0 - clampf(day, 0.0, 1.0)
	return lerpf(1.0, 2.4, night * (1.0 - clampf(cloud_cover, 0.0, 1.0) * 0.6))

## Multiplier on sky ambient at night: darker shadows give the moon key something to model.
static func night_ambient_gain(day: float) -> float:
	return lerpf(1.0, 0.7, 1.0 - clampf(day, 0.0, 1.0))

## Rim light strength: 0 by day, up to 0.45 on a clear night; off on the Low tier.
static func rim_energy(day: float, cloud_cover: float, tier: int) -> float:
	if tier < 1:
		return 0.0
	var night := 1.0 - clampf(day, 0.0, 1.0)
	return 0.45 * night * (1.0 - clampf(cloud_cover, 0.0, 1.0) * 0.5)

## Colour of the sea's sun/moon glitter: the key colour scaled so the moon still
## sparkles (the engine key light alone is too dim to glint at night).
static func glint_color(key_color: Color, key_energy: float, is_sun: bool, cloud_cover: float) -> Color:
	var k := clampf(key_energy, 0.0, 2.2) * (1.0 if is_sun else 3.2) * (1.0 - clampf(cloud_cover, 0.0, 1.0) * 0.75)
	return Color(key_color.r * k, key_color.g * k, key_color.b * k, 1.0)

## 0..1 amount a painterly shader should add as cool moon rim: night, clear sky.
static func rim_strength(day: float, cloud_cover: float) -> float:
	return (1.0 - clampf(day, 0.0, 1.0)) * (1.0 - clampf(cloud_cover, 0.0, 1.0) * 0.5)

static func make_rim_light() -> DirectionalLight3D:
	var l := DirectionalLight3D.new()
	l.name = "RimLight"
	l.light_color = RIM_COLOR
	l.light_energy = 0.0
	l.shadow_enabled = false
	l.light_specular = 0.6
	l.light_volumetric_fog_energy = 0.0
	return l

## Points the rim light from behind the view (so it grazes silhouettes facing away
## from the camera) and sets its strength.
static func update_rim(l: DirectionalLight3D, cam: Camera3D, energy: float) -> void:
	l.light_energy = energy
	l.visible = energy > 0.001
	if cam == null or not l.visible:
		return
	var fwd := -cam.global_transform.basis.z
	fwd.y = 0.0
	if fwd.length() < 0.01:
		fwd = Vector3.FORWARD
	fwd = fwd.normalized().rotated(Vector3.UP, RIM_YAW)
	# `to_light` points from the world towards the light: ahead of the camera, above the horizon.
	var to_light := Vector3(fwd.x, RIM_ELEVATION, fwd.z).normalized()
	l.global_transform = Transform3D(Basis.looking_at(-to_light, Vector3.UP), l.global_transform.origin)

## Writes the shader globals. `look_key` is WeatherLook.key_for(...).
static func apply(look_key: String, day: float, cloud_cover: float, key_color: Color, key_energy: float, is_sun: bool) -> void:
	RenderingServer.global_shader_parameter_set("fx_tier", float(fx_tier()))
	RenderingServer.global_shader_parameter_set("frost", frost_amount(look_key, day))
	RenderingServer.global_shader_parameter_set("moon_rim_color", RIM_COLOR)
	RenderingServer.global_shader_parameter_set("moon_rim_strength", rim_strength(day, cloud_cover))
	RenderingServer.global_shader_parameter_set("key_glint", glint_color(key_color, key_energy, is_sun, cloud_cover))
