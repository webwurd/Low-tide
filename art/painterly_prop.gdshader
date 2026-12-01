shader_type spatial;
// Painterly surface for authored (Blender) GLB props. Same light model and
// interactable highlight as painterly.gdshader, but the albedo comes from the
// model's own UV-mapped texture instead of a triplanar detail map, so printed
// dials, labels and hand-painted wood survive. PropLoader builds one of these
// from each GLB material (albedo texture/colour, metallic, roughness, emission).
render_mode blend_mix, depth_draw_opaque, cull_back;

#include "res://art/painterly_light.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform bool use_vertex_color = false;
uniform float vertex_ao : hint_range(0.0, 1.0) = 1.0;
uniform float roughness : hint_range(0.0, 1.0) = 0.8;
uniform float metallic : hint_range(0.0, 1.0) = 0.0;
uniform float specular : hint_range(0.0, 1.0) = 0.4;
uniform vec4 emission_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_energy = 0.0;
uniform sampler2D emission_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform bool use_emission_tex = false;
instance uniform float highlight : hint_range(0.0, 1.0) = 0.0;   // interactable glow (per instance)

void fragment() {
	vec3 col = albedo.rgb * texture(albedo_tex, UV).rgb;
	if (use_vertex_color) {
		col *= mix(vec3(1.0), COLOR.rgb, vertex_ao);
	}
	ALBEDO = col;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	SPECULAR = specular;
	float ndv = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 glow = emission_color.rgb * emission_energy;
	if (use_emission_tex) {
		glow *= texture(emission_tex, UV).rgb;
	}
	EMISSION = glow
		+ highlight * (vec3(1.0, 0.62, 0.28) * (pow(1.0 - ndv, 2.0) * 0.9 + 0.035) + col * vec3(1.0, 0.7, 0.4) * 0.07);   // same as painterly.gdshader
}
