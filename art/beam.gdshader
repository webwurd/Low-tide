shader_type spatial;
// Lighthouse beam shaft: additive, soft at the edges (view-facing falloff) and
// fading along its length, so it reads as light in haze, not a solid cone.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform vec3 beam_color : source_color = vec3(1.0, 0.82, 0.5);
uniform float intensity = 0.25;
uniform float length_m = 95.0;
uniform float core_glow = 1.6;      // hot, narrow centre near the lens
uniform float shimmer = 0.18;       // slow drifting density variation along the shaft
uniform vec3 far_tint : source_color = vec3(0.75, 0.82, 1.0);  // the far end cools into the fog
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;

varying float along;

void vertex() {
	// Cone mesh: local Y runs from -length/2 (narrow end) to +length/2 (wide end).
	along = clamp(VERTEX.y / length_m + 0.5, 0.0, 1.0);
}

void fragment() {
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float edge = pow(facing, 2.2);
	float core = 1.0 + core_glow * pow(facing, 7.0) * (1.0 - along);
	float fade = (1.0 - along) * (1.0 - along * 0.35);
	float wob = 1.0 + shimmer * sin(along * 38.0 - TIME * 0.9) * sin(along * 11.0 + TIME * 0.4);
	float near = smoothstep(0.0, 0.04, along);
	// Soften where the beam meets geometry.
	float depth = texture(depth_tex, SCREEN_UV).r;
	vec4 world = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	float scene_z = -world.z / world.w;
	float soft = clamp((scene_z + VERTEX.z) / 4.0, 0.0, 1.0);
	vec3 col = mix(beam_color, far_tint * beam_color, smoothstep(0.1, 0.9, along));
	float eye = smoothstep(3.0, 14.0, length(VERTEX));   // no hot streak right at the lens of the eye
	ALBEDO = col * eye * intensity * edge * core * wob * fade * near * soft;
}
