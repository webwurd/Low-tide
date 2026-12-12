shader_type spatial;
// Painterly surface for authored (Blender) GLB props. Same light model and
// interactable highlight as painterly.gdshader, but the albedo comes from the
// model's own UV-mapped texture instead of a triplanar detail map, so printed
// dials, labels and hand-painted wood survive. PropLoader builds one of these
// from each GLB material (albedo texture/colour, metallic, roughness, emission).
render_mode blend_mix, depth_draw_opaque, cull_back;

#include "res://art/painterly_light.gdshaderinc"
#include "res://art/painterly_surface.gdshaderinc"
#include "res://art/triplanar.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform bool use_vertex_color = false;
uniform sampler2D macro_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;   // PropLoader sets macro_breakup.png
uniform float macro_scale = 0.18;
uniform float grain_strength : hint_range(0.0, 2.0) = 0.3;   // painted breakup of flat authored albedo (plaster, boards): value + hue drift, two scales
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
	vec3 wpos = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wnrm = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 wb = tri_weights(wnrm, 2.0);
	vec3 g1 = tri_sample(macro_tex, wpos * 0.45, wb).rgb;
	vec3 g2 = tri_sample(macro_tex, wpos * 2.3 + vec3(3.1, 8.2, 1.7), wb).rgb;
	float grain = (g1.r - 0.48) * 1.6 + (g2.r - 0.48) * 1.1;     // about +-0.25
	col *= 1.0 + grain * grain_strength;
	col = mix(col, col * vec3(1.06, 1.0, 0.9), clamp((g1.g - 0.45) * 1.6 * grain_strength, -1.0, 1.0));
	if (use_vertex_color) {
		col *= mix(vec3(1.0), COLOR.rgb, vertex_ao);
	}
	// Surface response (painterly_surface.gdshaderinc). The prop has no triplanar detail, so
	// the albedo texture's luminance stands in for it; the patches come from world-space noise.
	float patch = tri_sample(macro_tex, wpos * macro_scale + vec3(7.3, 1.9, 4.1), tri_weights(wnrm, 2.0)).g;
	float ao_lum = use_vertex_color ? dot(mix(vec3(1.0), COLOR.rgb, vertex_ao), vec3(0.3333)) : 1.0;
	float lum = dot(texture(albedo_tex, UV).rgb, vec3(0.3333));
	float damp;
	float rough = surf_response(col, roughness, mix(0.5, lum, 0.6), clamp(patch + grain * 0.6, 0.0, 1.0), surf_curvature(wnrm, wpos), ao_lum, metallic, damp);
	surf_moss(col, rough, wnrm, patch, metallic);
	ALBEDO = col;
	ROUGHNESS = rough;
	METALLIC = metallic;
	SPECULAR = mix(specular, 0.6, damp * 0.6);
	float ndv = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 glow = emission_color.rgb * emission_energy;
	if (use_emission_tex) {
		glow *= texture(emission_tex, UV).rgb;
	}
	EMISSION = glow + surf_moon_rim(ndv, wnrm, col)
		+ highlight * (vec3(1.0, 0.62, 0.28) * (pow(1.0 - ndv, 2.0) * 0.9 + 0.035) + col * vec3(1.0, 0.7, 0.4) * 0.07);   // same as painterly.gdshader
}
