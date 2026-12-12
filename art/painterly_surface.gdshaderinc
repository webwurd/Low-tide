// Surface response shared by painterly.gdshader (triplanar) and painterly_prop.gdshader (UV).
// Replaces "one roughness per material" with a painted-looking response:
//  - rough_contrast: roughness drifts with the detail texture (pits, scratches) and with
//    large soft glossy / dull patches (world-space noise), so light slides across a
//    surface unevenly instead of reading as one matte sheet.
//  - wear: convex edges (bevels, corners) show bare, lighter, differently-glossy material,
//    broken up by the detail texture so it is patchy, not a stroked outline.
//  - cavity: concave creases, pits and vertex-AO shadow collect dirt (darker, rougher).
//  - damp_patch: slow dark, glossy patches where moisture sits (not rain; see `wetness`).
// Curvature comes from screen-space derivatives of the interpolated normal, so it needs no
// authored data and works on mesh-kit meshes and on GLB props alike. Everything is a pure
// function of its inputs, no extra textures, one macro sample reused.

uniform float rough_contrast : hint_range(0.0, 1.5) = 0.8;
uniform float wear : hint_range(0.0, 1.0) = 0.3;
uniform float cavity : hint_range(0.0, 1.0) = 0.4;
uniform float damp_patch : hint_range(0.0, 1.0) = 0.0;

// Signed mean curvature in 1/metre: positive on convex edges, negative in creases.
float surf_curvature(vec3 wnrm, vec3 wpos) {
	vec3 dnx = dFdx(wnrm);
	vec3 dny = dFdy(wnrm);
	vec3 dpx = dFdx(wpos);
	vec3 dpy = dFdy(wpos);
	float num = dot(dnx, dpx) + dot(dny, dpy);
	float den = dot(dpx, dpx) + dot(dpy, dpy);
	return num / max(den, 1e-8);
}

// col: albedo (modified). base_rough: material roughness. lum: detail luminance (0.5 neutral).
// patch: 0..1 low-frequency noise. ao: vertex AO luminance (1 = open). metal: 0..1.
// Returns the new roughness; `damp` is returned through the out parameter (0..1) for callers
// that also want it for specular.
float surf_response(inout vec3 col, float base_rough, float lum, float patch, float curv, float ao, float metal, out float damp) {
	float d = lum - 0.5;
	float r = base_rough + rough_contrast * (d * 0.9 + (patch - 0.5) * 0.7);

	float convex = smoothstep(1.5, 9.0, curv);
	float concave = smoothstep(1.5, 9.0, -curv);
	float broken = smoothstep(0.38, 0.62, lum + (patch - 0.5) * 0.6);
	float edge = clamp(convex * 1.3, 0.0, 1.0) * broken * wear;
	vec3 bare = mix(col * 1.45 + 0.04, col * 1.7 + 0.06, metal);
	col = mix(col, bare, edge);
	r = mix(r, mix(0.78, 0.22, metal), edge * 0.7);

	float dirt = clamp(concave * 1.2 + (1.0 - ao) * 0.9 + smoothstep(0.36, 0.16, lum) * 0.25, 0.0, 1.0) * cavity;
	col *= 1.0 - dirt * 0.3;
	r += dirt * 0.18;

	damp = damp_patch * smoothstep(0.58, 0.78, patch);
	col *= 1.0 - damp * 0.22;
	r = mix(r, 0.2, damp * 0.8);
	return clamp(r, 0.05, 1.0);
}

// Moss / lichen on upward faces, patchy by the same noise as the gloss patches. Rocks and wet wood set `moss`;
// everything else leaves it at 0. Matte, slightly cool green-olive.
uniform float moss : hint_range(0.0, 1.0) = 0.0;
uniform float rough_floor : hint_range(0.0, 1.0) = 0.0;   // minimum roughness of non-metals: keeps rocks and clutter from reading wet or polished

void surf_moss(inout vec3 col, inout float r, vec3 wnrm, float patch, float metal) {
	float up = smoothstep(0.5, 0.9, wnrm.y);
	float m = up * smoothstep(0.42, 0.68, patch) * moss;
	col = mix(col, vec3(0.2, 0.27, 0.13) * (0.8 + patch * 0.5), m * 0.8);
	r = mix(r, 0.96, m);
	r = max(r, rough_floor * (1.0 - clamp(metal * 2.0, 0.0, 1.0)));
}

// Cool moonlit rim on edge-facing and up-facing surfaces at clear night. Both globals are set from SkyRig
// (art/terrain_water_fx.gd): strength is 0 by day and indoors, so this costs nothing in the lamp-lit rooms.
global uniform vec4 moon_rim_color;
global uniform float moon_rim_strength;

vec3 surf_moon_rim(float ndv, vec3 wnrm, vec3 col) {
	float rim = pow(1.0 - clamp(ndv, 0.0, 1.0), 3.0);
	float top = smoothstep(-0.1, 0.8, wnrm.y);
	return moon_rim_color.rgb * moon_rim_strength * rim * (0.3 + 0.7 * top) * mix(vec3(1.0), col * 2.0, 0.4) * 0.7;
}
