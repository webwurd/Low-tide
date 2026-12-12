// Helpers for art/terrain.gdshader: tile-breaking texture sampling, cheap hash
// noise for pebbles/speckle, and the distance fade that hands the close-up
// detail over to the macro colour so no texture repeat shows from far away.
// Needs triplanar.gdshaderinc (tri_sample) to be included first.

global uniform float fx_tier;          // 0 low, 1 medium, 2 high (art/terrain_water_fx.gd)
global uniform float frost;            // 0 none .. 1 hard frost (cold, clear day; clear nights)

float t_hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

// Value noise 0..1 from a 2D position (used for pebble clumps and speckle).
float t_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(t_hash(i), t_hash(i + vec2(1.0, 0.0)), f.x),
		mix(t_hash(i + vec2(0.0, 1.0)), t_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Triplanar sample that breaks the repeat: a second, rotated, differently scaled
// sample is mixed in by a low-frequency mask (`k`, 0..1). On the low tier it is
// a single sample.
vec3 tile_free(sampler2D tex, vec3 p, vec3 b, float k) {
	vec3 a = tri_sample(tex, p, b).rgb;
	if (fx_tier < 0.5) {
		return a;
	}
	const mat2 R = mat2(vec2(0.79, 0.61), vec2(-0.61, 0.79));
	vec2 r = R * p.xz * 0.43;
	vec3 c = tri_sample(tex, vec3(r.x, p.y * 0.43 + 5.7, r.y), b).rgb;
	return mix(a, c, smoothstep(0.3, 0.7, k));
}

// Detail amount: 1 up close, 0 far away (the macro colour carries the distance).
float detail_fade(float dist) {
	return 1.0 - smoothstep(45.0, 140.0, dist);
}
