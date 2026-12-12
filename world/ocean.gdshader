shader_type spatial;
// Low Tide sea: Gerstner swell + scrolling detail normals; a three-stop depth
// ramp (shoal -> shallow -> deep, so you see the sandbars through the shallows);
// refraction; foam on crests (whitecaps and wind streaks), wash rings and lace
// where the water meets rock, pier piles and the wreck; a storm palette that stays
// readable; sun / moon glitter. Sky reflections come from the engine's specular
// (low roughness) on the final normal. Particle spray and tide-line decals are
// separate nodes (atmosphere session); this shader only draws water.
render_mode blend_mix, depth_draw_always, cull_back, specular_schlick_ggx;

global uniform vec3 sun_dir;
global uniform vec4 sun_color;
global uniform float daylight;
global uniform float wind;
global uniform float wetness;
global uniform vec4 fog_tint;
global uniform vec4 key_glint;         // sun/moon glitter colour (art/terrain_water_fx.gd)
global uniform float fx_tier;          // 0 low, 1 medium, 2 high

uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D foam_tex : source_color, filter_linear_mipmap, repeat_enable, hint_default_black;

uniform vec4 shoal_col : source_color = vec4(0.4, 0.68, 0.6, 1.0);       // the first metre over sand
uniform vec4 shallow_col : source_color = vec4(0.18, 0.44, 0.43, 1.0);
uniform vec4 deep_col : source_color = vec4(0.06, 0.16, 0.21, 1.0);
uniform vec4 storm_col : source_color = vec4(0.14, 0.23, 0.26, 1.0);     // deep colour once the sea is up: slate-green, not black
uniform vec4 foam_col : source_color = vec4(0.88, 0.91, 0.9, 1.0);
uniform float flow_time = 0.0;         // advanced by Ocean (time_scale 0 freezes the sea)
uniform float wave_height = 0.14;      // from DayData; 0.06 still .. 0.45 storm
uniform float clarity = 3.2;           // metres of water before it reads as deep
uniform float detail_strength = 0.35;
uniform float foam_width = 0.38;
uniform float refraction = 0.025;
uniform float glitter = 1.0;           // strength of the sparkle (0 turns it off)
uniform float whitecap = 1.0;          // crest foam coverage multiplier

varying vec3 v_world;
varying vec3 v_nrm;
varying float v_crest;

vec3 gerstner(vec4 w, vec3 p, float amp, inout vec3 tangent, inout vec3 binormal) {
	float k = TAU / w.w;
	float c = sqrt(9.8 / k);
	vec2 d = normalize(w.xy);
	float f = k * (dot(d, p.xz) - c * flow_time * 0.6);
	float steep = w.z * amp;
	float a = steep / k;
	tangent += vec3(-d.x * d.x * steep * sin(f), d.x * steep * cos(f), -d.x * d.y * steep * sin(f));
	binormal += vec3(-d.x * d.y * steep * sin(f), d.y * steep * cos(f), -d.y * d.y * steep * sin(f));
	return vec3(d.x * a * cos(f), a * sin(f), d.y * a * cos(f));
}

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float amp = clamp(wave_height / 0.3, 0.12, 1.6);
	vec3 t = vec3(1.0, 0.0, 0.0);
	vec3 b = vec3(0.0, 0.0, 1.0);
	vec3 disp = vec3(0.0);
	disp += gerstner(vec4(1.0, 0.35, 0.16, 26.0), wp, amp, t, b);
	disp += gerstner(vec4(0.7, 1.0, 0.12, 15.0), wp, amp, t, b);
	disp += gerstner(vec4(-0.4, 1.0, 0.1, 9.5), wp, amp, t, b);
	disp += gerstner(vec4(1.0, -0.6, 0.08, 6.0), wp, amp, t, b);
	VERTEX += disp;
	v_crest = clamp(disp.y / max(0.05, 0.55 * amp), 0.0, 1.0);
	v_nrm = normalize(cross(b, t));
	NORMAL = (MODEL_MATRIX * vec4(v_nrm, 0.0)).xyz;
	v_world = wp + disp;
}

float scene_distance(vec2 uv, mat4 inv_proj) {
	float raw = texture(depth_tex, uv).r;
	vec4 vp = inv_proj * vec4(uv * 2.0 - 1.0, raw, 1.0);
	return length(vp.xyz / vp.w);
}

void fragment() {
	// Detail normals (two scrolling layers) on top of the swell normal.
	float drift = 0.6 + wind;
	vec2 uv1 = v_world.xz * 0.045 + flow_time * vec2(0.011, 0.007) * drift;
	vec2 uv2 = v_world.xz * 0.12 - flow_time * vec2(0.009, 0.016) * drift;
	vec2 dn = (texture(normal_tex, uv1).xy * 2.0 - 1.0) + (texture(normal_tex, uv2).xy * 2.0 - 1.0) * 0.6;
	float dist = length(VERTEX);
	dn *= detail_strength * mix(1.0, 0.35, smoothstep(30.0, 220.0, dist));
	// Rain: a fast, fine third layer pocks the surface near the camera.
	if (wetness > 0.01) {
		vec2 r1 = texture(normal_tex, v_world.xz * 0.9 + vec2(flow_time * 0.37, -flow_time * 0.29)).xy * 2.0 - 1.0;
		dn += r1 * 0.22 * wetness * (1.0 - smoothstep(10.0, 60.0, dist));
	}
	vec3 wn = normalize(v_nrm + vec3(dn.x, 0.0, -dn.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	// Water thickness along the view ray -> approximate vertical depth.
	float surf = dist;
	float behind = scene_distance(SCREEN_UV, INV_PROJECTION_MATRIX);
	float thick = max(behind - surf, 0.0);
	vec3 vdir = normalize(VERTEX);
	float depth_m = thick * clamp(abs((INV_VIEW_MATRIX * vec4(vdir, 0.0)).y), 0.15, 1.0);

	// Refraction (skip where the offset lands on something in front of the water).
	vec2 ruv = SCREEN_UV + dn * refraction * clamp(depth_m * 0.5, 0.0, 1.0);
	if (scene_distance(ruv, INV_PROJECTION_MATRIX) < surf) {
		ruv = SCREEN_UV;
	}
	vec3 refr = textureLod(screen_tex, ruv, 0.0).rgb;

	float storm = smoothstep(0.2, 0.45, wave_height);
	float absorb = 1.0 - exp(-depth_m / clarity);
	// Colour ramp over depth: shoal (pale, sand shows) -> shallow -> deep (or storm slate).
	vec3 deep = mix(deep_col.rgb, storm_col.rgb, storm);
	vec3 ramp = mix(shallow_col.rgb, shoal_col.rgb, 1.0 - smoothstep(0.0, 1.5, depth_m));
	vec3 body = mix(ramp, deep, smoothstep(0.0, 1.0, absorb));
	vec3 transmit = refr * mix(vec3(0.75, 0.9, 0.88), vec3(0.3, 0.5, 0.55), absorb) * (1.0 - absorb);
	// Light scattered up from the water body: the swell stays readable under a dark sky.
	vec3 scatter = fog_tint.rgb * (0.05 + 0.1 * storm) * (0.35 + v_crest) * clamp(0.3 + daylight, 0.3, 1.0);

	// Foam. Lace textures (two scales) drive every kind.
	vec2 fuv = v_world.xz * 0.42 + vec2(flow_time * 0.03, -flow_time * 0.02);
	float lace = mix(texture(foam_tex, fuv).r, texture(foam_tex, fuv * 1.9 + 0.37).r, 0.5);
	float lace2 = texture(foam_tex, v_world.xz * 0.09 - flow_time * 0.012).r;
	// 1) Contact foam: a band where the surface meets rock, piles, the wreck or the beach,
	//    wider in a storm, plus rings of wash that slide out from the contact line.
	float cw = foam_width * (1.0 + 1.6 * storm);
	float shore = 1.0 - smoothstep(0.0, cw, depth_m + (lace2 - 0.5) * 0.25);
	shore *= shore;
	float pulse = 0.65 + 0.35 * sin(flow_time * 0.9 + v_world.x * 0.05 + v_world.z * 0.04);
	float contact = shore * pulse * smoothstep(0.2, 0.75, lace + shore * 0.35) * 0.85;
	if (fx_tier > 0.5) {
		float ring_t = depth_m * 7.0 - flow_time * (1.1 + storm) + lace * 2.5;
		float ring = smoothstep(0.6, 1.0, sin(ring_t) * 0.5 + 0.5) * (1.0 - smoothstep(cw, cw * 2.8 + 0.5, depth_m));
		contact = max(contact, ring * smoothstep(0.3, 0.7, lace) * 0.55 * (0.6 + 0.4 * storm));
	}
	// 2) Whitecaps on the crests, more of them as the sea gets up, with streaks laid
	//    along the wind where the foam is torn off the tops.
	vec2 wdir = normalize(vec2(1.0, 0.35));
	vec2 suv = vec2(dot(v_world.xz, wdir) * 0.035 - flow_time * 0.05, dot(v_world.xz, vec2(-wdir.y, wdir.x)) * 0.5);
	float streak = texture(foam_tex, suv).r;
	float cover = clamp(wave_height * 3.0, 0.0, 1.0) * whitecap;
	float cth = mix(0.62, 0.34, storm);
	float crest = smoothstep(cth, cth + 0.28, v_crest + lace2 * 0.22 - 0.05) * cover;
	float caps = crest * smoothstep(0.35, 0.65, lace * 0.6 + streak * 0.5);
	float streaks = storm * smoothstep(0.55, 0.85, streak) * smoothstep(0.12, 0.5, v_crest + lace2 * 0.3) * 0.55;
	float foam = clamp(contact + caps + streaks, 0.0, 1.0);

	// Backlit crests glow towards the sun at golden hour.
	vec3 view_w = normalize(v_world - CAMERA_POSITION_WORLD);
	vec3 L = normalize(sun_dir);
	float sss = pow(clamp(dot(view_w, L), 0.0, 1.0), 5.0) * (0.3 + v_crest) * daylight;

	// Glitter: broad sheen from the swell normal plus a fine, fast sparkle from a
	// high-frequency normal. key_glint is the sun by day and the moon at night.
	float sparkle = 0.0;
	if (fx_tier > 0.5 && glitter > 0.0) {
		vec2 gn = texture(normal_tex, v_world.xz * 0.7 + flow_time * vec2(0.05, -0.03)).xy * 2.0 - 1.0;
		vec3 wg = normalize(wn + vec3(gn.x, 0.0, -gn.y) * 0.3);
		sparkle = pow(max(dot(reflect(view_w, wg), L), 0.0), 500.0);
	}
	float sheen = pow(max(dot(reflect(view_w, wn), L), 0.0), 50.0);
	float above = smoothstep(0.0, 0.12, L.y);
	float near_k = 1.0 - smoothstep(80.0, 450.0, dist);
	vec3 glint = key_glint.rgb * (sheen * 0.35 + sparkle * 8.0 * glitter) * above * near_k * (1.0 - foam);

	// Far water melts into the horizon haze instead of ending in a dark edge.
	float far_k = smoothstep(200.0, 750.0, dist);

	ALBEDO = mix(body * absorb, foam_col.rgb, foam) * (1.0 - far_k * 0.5);
	EMISSION = transmit * (1.0 - foam) + scatter * (1.0 - foam * 0.5)
		+ shallow_col.rgb * sun_color.rgb * sss * 0.45 * (1.0 - foam) + glint + fog_tint.rgb * far_k * 0.3;
	ROUGHNESS = mix(0.06 + wind * wind * 0.28, 0.85, foam);
	SPECULAR = mix(0.55, 0.2, foam);
	METALLIC = 0.0;
	ALPHA = 1.0;
}
