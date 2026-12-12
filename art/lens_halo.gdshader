shader_type spatial;
// Soft glow around the lantern lens: a camera-facing disc that brightens when
// you look at the lamp and is seen through fog. Additive, unshaded.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform vec3 halo_color : source_color = vec3(1.0, 0.78, 0.42);
uniform float intensity = 0.9;

void vertex() {
	// Face the camera.
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float g = exp(-d * d * 5.0) + 0.35 * exp(-d * 2.2);
	ALBEDO = halo_color * g * intensity * (1.0 - smoothstep(0.85, 1.0, d));
}
