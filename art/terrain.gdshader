shader_type spatial;
// Gannet Rock ground. Layers are chosen by height, slope, wetness and region,
// with painterly noise breaking every boundary:
//   sand (bars + beaches), wet sand below the live tide line, a glossy swash band
//   granite on steep faces: dark and weedy in the intertidal zone, pink-grey and
//     lichen-speckled above, banded so big faces are not one flat colour
//   scree / gravel on the skirts of every outcrop
//   winter grass on the upper slopes, dark peat in the hollows, moss on the summit
//   frost on cold, clear days and nights (patchy, cooler in the lee), a few snow drifts
//   a worn footpath from the pier to the cottage door and the lighthouse
//   puddles on flat ground and the path, tide pools on the intertidal rock
// Close-up detail fades into the macro colour with distance and every texture is
// sampled tile-free (two rotated samples), so no repeat reads on a long view.
render_mode blend_mix, depth_draw_opaque, cull_back;

#include "res://art/painterly_light.gdshaderinc"
#include "res://art/triplanar.gdshaderinc"
#include "res://art/terrain_layers.gdshaderinc"

global uniform float wetness;
global uniform float tide_height;
global uniform float daylight;

uniform sampler2D sand_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D rock_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D grass_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D moss_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D macro_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D sand_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;

uniform vec4 sand_col : source_color = vec4(0.66, 0.6, 0.5, 1.0);
uniform vec4 wet_sand_col : source_color = vec4(0.46, 0.43, 0.38, 1.0);
uniform vec4 rock_col : source_color = vec4(0.5, 0.48, 0.47, 1.0);
uniform vec4 rock_low_col : source_color = vec4(0.3, 0.33, 0.34, 1.0);
uniform vec4 weed_col : source_color = vec4(0.26, 0.28, 0.17, 1.0);
uniform vec4 grass_col : source_color = vec4(0.5, 0.48, 0.27, 1.0);
uniform vec4 grass_dry_col : source_color = vec4(0.34, 0.33, 0.19, 1.0);
uniform vec4 moss_col : source_color = vec4(0.3, 0.38, 0.27, 1.0);
uniform vec4 peat_col : source_color = vec4(0.17, 0.14, 0.11, 1.0);
uniform vec4 scree_light_col : source_color = vec4(0.58, 0.54, 0.5, 1.0);
uniform vec4 scree_dark_col : source_color = vec4(0.26, 0.28, 0.3, 1.0);
uniform vec4 lichen_col : source_color = vec4(0.55, 0.52, 0.3, 1.0);
uniform vec4 path_col : source_color = vec4(0.4, 0.34, 0.27, 1.0);
uniform vec4 frost_col : source_color = vec4(0.8, 0.87, 0.93, 1.0);
uniform vec4 snow_col : source_color = vec4(0.9, 0.94, 0.98, 1.0);
uniform float sand_scale = 0.35;
uniform float rock_scale = 0.2;
uniform float grass_scale = 0.28;
uniform float normal_strength = 0.8;
// Footpaths as segments (xz start, xz end): pier head -> fork -> cottage door and
// fork -> lighthouse door. Kept in step with Terrain.PATH_SEGMENTS (world/terrain.gd).
uniform vec4 path_seg0 = vec4(0.0, 12.6, -1.6, 7.4);
uniform vec4 path_seg1 = vec4(-1.6, 7.4, 0.0, -1.0);
uniform vec4 path_seg2 = vec4(-1.6, 7.4, -6.8, 4.9);
uniform float path_width = 1.0;

varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_dist;

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_dist = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

float seg_dist(vec2 p, vec4 s) {
	vec2 a = s.xy, b = s.zw;
	vec2 ab = b - a;
	float t = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0);
	return length(p - (a + ab * t));
}

void fragment() {
	vec3 p = v_wpos;
	vec3 n = normalize(v_wnrm);
	vec3 b = tri_weights(n, 4.0);
	vec3 bm = tri_weights(n, 2.0);
	float fade = detail_fade(v_dist);

	// Noise fields (each channel of the macro texture is an independent field).
	vec3 m = tri_sample(macro_tex, p * 0.03, bm).rgb;           // ~33 m blotches
	vec3 m2 = tri_sample(macro_tex, p * 0.11 + 0.37, bm).rgb;   // ~9 m
	vec3 m3 = tri_sample(macro_tex, p * 0.47 + 0.81, bm).rgb;   // ~2 m
	float slope = 1.0 - n.y;
	float h = p.y + (m.g - 0.5) * 0.9 + (m2.r - 0.5) * 0.4;

	// ---- Masks ----
	float ax = abs(p.x);
	float bars = smoothstep(21.0, 26.0, ax) * (1.0 - smoothstep(63.0, 69.0, ax));
	float sand_m = max(1.0 - smoothstep(1.0, 1.7, h), bars * (1.0 - smoothstep(2.0, 2.7, h)));
	// The sea stacks are bare granite outcrops above the sand line.
	float stack = max(1.0 - smoothstep(13.0, 18.0, length(p.xz - vec2(76.0, 6.0))),
		1.0 - smoothstep(13.0, 19.0, length(p.xz - vec2(-74.0, -8.0))));
	float rock_m = max(smoothstep(0.24, 0.42, slope + (m.r - 0.5) * 0.25), stack * smoothstep(0.6, 1.6, h));
	float grass_m = smoothstep(3.4, 5.0, h) * (1.0 - rock_m);
	float moss_m = smoothstep(5.2, 8.0, h) * smoothstep(0.3, 0.6, m.b) * grass_m;
	// Dark peat where the ground dips between knolls (low `m2.g`, below the summit moss).
	float peat_m = grass_m * smoothstep(0.62, 0.28, m2.g) * (1.0 - moss_m) * smoothstep(0.7, 0.35, m.b) * 0.95;
	// Scree: loose stones on the skirts of outcrops (the band between grass and sheer rock).
	float skirt = smoothstep(0.12, 0.26, slope) * (1.0 - smoothstep(0.42, 0.62, slope));
	float scree_m = clamp(skirt * (0.55 + 0.9 * m3.g) + rock_m * (1.0 - rock_m) * 3.0 * m3.b, 0.0, 1.0)
		* smoothstep(2.6, 4.2, h) * (1.0 - sand_m);

	// ---- Albedo layers ----
	vec3 rock_d = mix(vec3(1.0), tile_free(rock_tex, p * rock_scale, b, m2.g) * 2.0, fade);
	vec3 rock_f = mix(vec3(1.0), tile_free(rock_tex, p * rock_scale * 3.1, b, m3.r) * 2.0, fade * 0.7);
	vec3 sand_d = mix(vec3(1.0), tile_free(sand_tex, p * sand_scale, b, m2.b) * 2.0, fade);
	vec3 grass_d = mix(vec3(1.0), tile_free(grass_tex, p * grass_scale, b, m2.r) * 2.0, fade);
	vec3 moss_d = mix(vec3(1.0), tile_free(moss_tex, p * grass_scale * 1.3, b, m2.g) * 2.0, fade);

	// Granite: dark and weedy in the intertidal zone, pink-grey above, with bedding
	// bands and a second, finer scale so a big face is never one flat colour.
	float strata = sin(p.y * 2.6 + m.g * 7.0 + m2.b * 3.0) * 0.5 + 0.5;
	vec3 rock = mix(rock_low_col.rgb, rock_col.rgb, smoothstep(1.2, 5.0, h)) * rock_d * rock_f;
	rock *= 0.88 + 0.24 * mix(strata, m2.g, 0.5);
	// Big-scale colour: cool blue-grey and warm pink-grey patches, plus dark wet streaks
	// running down steep faces, so a whole stack is never one flat tone.
	rock *= mix(vec3(0.82, 0.9, 1.08), vec3(1.2, 1.02, 0.84), smoothstep(0.3, 0.7, m.g * 0.6 + m2.r * 0.4)) * (0.78 + 0.5 * m2.b);
	float drip = smoothstep(0.55, 0.85, t_noise(vec2((p.x + p.z) * 1.7, p.y * 0.22 + m.r * 3.0)));
	rock *= 1.0 - 0.32 * drip * smoothstep(0.2, 0.5, slope);
	rock = mix(rock, weed_col.rgb * rock_d, smoothstep(4.0, 2.6, h) * smoothstep(0.45, 0.7, m2.g) * 0.8);
	// Lichen speckle on upward faces above the splash zone.
	float lichen = smoothstep(0.62, 0.78, m3.r * 0.6 + t_noise(p.xz * 2.3) * 0.5) * n.y * smoothstep(4.0, 6.0, h);
	rock = mix(rock, lichen_col.rgb * rock_d, lichen * 0.55);

	vec3 grass = mix(grass_dry_col.rgb, grass_col.rgb, m2.b) * grass_d;
	// Gravel: pebbles of two tones from a clumped noise field.
	float pebble = t_noise(p.xz * 5.0 + p.y * 1.3);
	vec3 scree = mix(scree_dark_col.rgb, scree_light_col.rgb, smoothstep(0.35, 0.7, pebble * 0.6 + m3.g * 0.5)) * rock_f;
	scree *= 0.8 + 0.4 * t_noise(p.xz * 11.0);

	vec3 col = rock;
	col = mix(col, grass, grass_m);
	col = mix(col, peat_col.rgb * grass_d, peat_m);
	col = mix(col, moss_col.rgb * moss_d, moss_m);
	col = mix(col, scree, scree_m);
	vec3 sand = mix(wet_sand_col.rgb, sand_col.rgb, smoothstep(0.4, 2.2, h)) * sand_d;
	// Beach texture: shell/pebble speckle and long, soft ripple bands.
	sand *= (0.86 + 0.3 * t_noise(p.xz * 9.0)) * (0.92 + 0.16 * sin(p.x * 1.3 + p.z * 0.9 + m2.g * 9.0));
	col = mix(col, sand, sand_m * (1.0 - rock_m * 0.75));

	// ---- Footpath: packed earth, frayed edges, darker along the middle ----
	float d = min(seg_dist(p.xz, path_seg0), min(seg_dist(p.xz, path_seg1), seg_dist(p.xz, path_seg2)));
	float fray = (m2.r - 0.5) * 0.9 + (m3.b - 0.5) * 0.35;
	float path_m = (1.0 - smoothstep(path_width * 0.6, path_width * 1.4, d + fray)) * step(3.5, p.y);
	float path_core = 1.0 - smoothstep(0.0, path_width * 0.7, d + fray * 0.5);
	vec3 path = path_col.rgb * sand_d * (1.0 - 0.18 * path_core);
	path = mix(path, scree_dark_col.rgb * 1.3 * rock_f, smoothstep(0.55, 0.8, m3.g) * 0.4);   // trodden-in stones
	col = mix(col, path, path_m * 0.9);

	// ---- Water on the ground ----
	// Puddles: flat ground (and the path, where the earth is packed) holds rain.
	float flat_g = smoothstep(0.9, 0.97, n.y);
	float pool_noise = m2.r * 0.55 + m3.g * 0.35 + m.b * 0.1;
	float puddle = smoothstep(0.58, 0.64, pool_noise + path_m * 0.1 + wetness * 0.1) * flat_g
		* smoothstep(3.6, 4.6, p.y) * (1.0 - rock_m) * (1.0 - sand_m) * smoothstep(0.0, 0.3, 0.12 + wetness);
	// Tide pools: water caught in the flat hollows of the intertidal rock, whatever the tide.
	float pool_zone = smoothstep(0.6, 1.2, p.y) * (1.0 - smoothstep(3.0, 3.8, p.y));
	float tide_pool = smoothstep(0.55, 0.62, m3.r * 0.6 + m2.b * 0.4) * smoothstep(0.82, 0.95, n.y) * pool_zone * (1.0 - sand_m * 0.5);
	puddle = max(puddle, tide_pool);
	if (fx_tier < 0.5) {
		puddle *= 0.0;     // Low tier: no standing water (no reflection to pay for)
	}

	// ---- Frost and snow (cold, clear days and nights) ----
	float lee = smoothstep(0.35, 0.75, 1.0 - clamp(dot(normalize(vec3(0.6, 0.0, 0.8)), vec3(n.x, 0.0, n.z)) * 0.5 + 0.5, 0.0, 1.0));
	float frost_patch = frost * smoothstep(0.25, 0.65, m2.b * 0.55 + m3.r * 0.3 + lee * 0.25 + (h - 4.0) * 0.02)
		* smoothstep(0.55, 0.9, n.y) * (1.0 - sand_m) * smoothstep(3.0, 4.0, p.y) * (1.0 - path_m * 0.55);
	float snow = smoothstep(0.7, 0.95, frost) * smoothstep(0.62, 0.74, m.g * 0.55 + m2.g * 0.3 + lee * 0.3 + (h - 5.0) * 0.03)
		* smoothstep(0.8, 0.96, n.y) * (1.0 - path_m) * (1.0 - puddle) * smoothstep(4.5, 6.0, p.y);
	vec3 frosted = mix(col, col * 0.5 + frost_col.rgb * 0.6, 0.65 * frost_patch);
	col = mix(frosted, snow_col.rgb * (0.9 + 0.1 * m3.b), snow);

	// ---- Wet: below the live water line, the swash band above it, the splash zone, rain ----
	float wet_tide = smoothstep(tide_height + 0.45, tide_height + 0.02, p.y);
	float swash = smoothstep(tide_height + 1.1, tide_height + 0.2, p.y) * (1.0 - wet_tide) * (1.0 - smoothstep(3.2, 3.9, p.y));
	float intertidal = (1.0 - smoothstep(3.6, 4.5, p.y)) * 0.3;
	float wet = clamp(max(max(max(wet_tide, swash * 0.85), intertidal), wetness * 0.75 * smoothstep(0.3, 0.9, n.y)), 0.0, 1.0);
	col *= mix(1.0, mix(0.55, 0.72, sand_m), wet);
	// A thin dark edge at the high-water mark and a pale salt line just above it.
	float hw = tide_height + 0.9 + (m3.g - 0.5) * 0.25;
	col *= 1.0 - 0.12 * smoothstep(0.12, 0.0, abs(p.y - hw)) * sand_m;
	col = mix(col, col * 0.45, puddle * (1.0 - frost * 0.8));
	col = mix(col, frost_col.rgb, puddle * frost * 0.55);     // frozen puddles

	// ---- Normals: blend each layer's detail normal by its mask, fade with distance ----
	vec3 pr = tri_normal(rock_nrm, p * rock_scale, b);
	vec3 pr2 = tri_normal(rock_nrm, p * rock_scale * 3.1, b);
	vec3 ps = tri_normal(sand_nrm, p * sand_scale, b);
	vec3 pg = tri_normal(grass_nrm, p * grass_scale, b);
	vec3 pert = pr + pr2 * 0.5;
	pert = mix(pert, pg, grass_m * (1.0 - peat_m * 0.5));
	pert = mix(pert, pr2 * 1.6, scree_m);
	pert = mix(pert, ps, sand_m * (1.0 - rock_m * 0.75));
	pert = mix(pert, ps * 0.7, path_m);
	float flatten = clamp(wet_tide * 0.6 + puddle + snow * 0.7, 0.0, 1.0);
	vec3 nw = normalize(n + pert * normal_strength * fade * (1.0 - flatten));
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);

	ALBEDO = col;
	float rough = mix(0.92, 0.85, sand_m);
	rough = mix(rough, 0.55, swash * 0.6);                      // damp sheen above the waterline
	rough = mix(rough, 0.12, wet_tide * 0.9 + wetness * 0.3);
	rough = mix(rough, 0.45, frost_patch * 0.5);
	rough = mix(rough, 0.04, puddle);                           // still water mirrors the sky
	ROUGHNESS = rough;
	SPECULAR = mix(mix(0.35, 0.6, wet), 0.9, puddle);
}
