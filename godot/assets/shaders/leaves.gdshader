shader_type spatial;
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
// Everything that grows, and the boulders between. Meshes from asset-src/realism/plants.py.
//   COLOR.rgb tint, .a skin (50 = cut from the leaf sheet)
//   CUSTOM0   r open sky, g sway, b light let through, a moss
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
uniform sampler2D leaves : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 reach = vec4(-2.0, -1.0, 100000.0, 100001.0);   // fades in over x..y metres, out over z..w
uniform vec3 blossom : source_color = vec3(1.0);             // dye for pale petals
uniform float bloom = 0.0;                                   // petals glow a little at dusk
uniform float portrait = 0.0;                                // 1: flat colours, for baking far pictures
uniform float still = 0.0;                                   // 1: no wind (house plants)

varying flat float layer;
varying vec4 light0;
varying vec3 tint;
varying vec3 at;
varying float show;
varying vec3 mood;

float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	layer = floor(COLOR.a * 255.0 + 0.5);
	light0 = CUSTOM0;
	tint = COLOR.rgb;
	vec3 root = MODEL_MATRIX[3].xyz;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// No two trees are the same green: some yellower, some bluer, some darker.
	float a = speck(root.xz * 0.37), b = speck(root.zx * 0.71 + 3.0), region = 0.5 + 0.25 * (sin(root.x * 0.021 + root.z * 0.013) + sin(root.z * 0.029 - root.x * 0.011));
	mood = mix(vec3(1.0), vec3(0.88 + 0.30 * a, 0.90 + 0.20 * mix(a, b, .5), 0.80 + 0.30 * b) * (0.86 + 0.26 * region), layer > 49.5 ? 1.0 : 0.4);
	if (portrait < 0.5 && still < 0.5 && !IN_SHADOW_PASS) {
		float high = max(at.y - root.y, 0.0), tall = length(MODEL_MATRIX[1].xyz);
		float gust = 0.6 + 0.4 * sin(TIME * 0.31 + root.x * 0.021 + root.z * 0.017);
		vec2 lean = vec2(sin(TIME * 0.9 + root.x * 0.13), cos(TIME * 0.7 + root.z * 0.11)) * 0.0011 * high * high / tall;
		vec3 leaf = vec3(sin(TIME * 2.3 + at.x * 1.9 + at.y), sin(TIME * 2.9 + at.z * 2.1 + at.x) * 0.6, cos(TIME * 2.1 + at.z * 1.7 + at.y)) * 0.055 * CUSTOM0.g * tall;
		vec3 push = (vec3(lean.x, 0.0, lean.y) + leaf) * gust;
		VERTEX += transpose(mat3(MODEL_MATRIX)) * push / (tall * tall);        // turned back into the plant's own space
	}
	float far = length((VIEW_MATRIX * vec4(root, 1.0)).xyz);
	show = IN_SHADOW_PASS ? 1.0 : smoothstep(reach.x, reach.y, far) * (1.0 - smoothstep(reach.z, reach.w, far));
}

void fragment() {
	float grain = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
	if (show < 0.999 && show <= grain) discard;
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;                 // Godot turns the normal for the far side; leaves keep the crown's
	vec3 albedo; float rough = 0.85, through = 0.0, ao = light0.r;
	if (layer > 49.5) {
		vec4 c = texture(leaves, UV);
		// A card seen edge-on is a dark streak, and one against the eye a green wall: both wear away.
		float flat_on = abs(dot(normalize(cross(dFdx(VERTEX), dFdy(VERTEX))), normalize(VERTEX)));
		float keep_ = IN_SHADOW_PASS || portrait > 0.5 ? 1.0 : smoothstep(0.08, 0.34, flat_on) * smoothstep(0.45, 1.9, length(VERTEX));
		if (c.a < mix(1.02, 0.45, keep_)) discard;
		albedo = lin(c.rgb) * tint * tint * 4.0 * mood;
		albedo = mix(vec3(dot(albedo, vec3(0.30, 0.59, 0.11))), albedo, 0.80) * 0.82;      // summer leaves are duller than one remembers
		float pale = smoothstep(0.30, 0.55, min(c.b, c.g)) * smoothstep(0.25, 0.05, max(c.g - c.r, 0.0) * 3.0);
		albedo *= mix(vec3(1.0), lin(blossom) * 0.62, pale);
		through = light0.b;
		rough = 0.95;                          // dull towards the sky, or a crown goes milky
		// Each leaf was painted with its own tilt; let the light feel it.
		float tip = (c.g - 0.42) * 2.6;
		vec2 cell = UV * vec2(4.0, 3.0);
		if (cell.y < 1.0 || cell.y >= 2.0 || (cell.x >= 1.0 && cell.x < 2.0)) {
			// A spray is a cushion of leaves, not a board: round to the light, dark towards its twig and between its leaves.
			vec2 q = fract(cell) - 0.5;
			n = bump(n, VERTEX, UV, q * 1.25);
			float deep = smoothstep(0.62, 0.05, q.y + 0.5 - abs(q.x) * 0.35);
			ao *= mix(0.42, 1.12, deep) * mix(0.55, 1.10, smoothstep(0.18, 0.50, c.g));
			albedo *= mix(vec3(0.80, 0.86, 0.84), vec3(1.14, 1.08, 0.94), speck(floor(at.xz * 2.3 + at.y * 1.7)));
		}
		n = normalize(n + vec3(tip * 0.5, tip, tip * 0.3) * 0.55);
		albedo += albedo * bloom * pale * 0.6;
	} else {
		if (!FRONT_FACING) n = -n;
		vec3 colour; vec4 relief;
		float keep = layer;
		skin(UV, keep, colour, relief);
		vec3 up0 = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
		n = bump(n, VERTEX, UV, relief.xy);
		albedo = lin(colour) * tint * tint * 4.0 * mood;
		rough = relief.z;
		ao *= mix(1.0, relief.w * 1.2, 0.6);
		float m = light0.a;
		if (m > 0.02) {                        // moss: soft, green, thickest where it is flat and damp
			float soft = cloud(at.xz * 5.0 + at.y * 3.0) * 0.55 + cloud(at.xz * 23.0 + at.yy * 17.0) * 0.45;
			float cover = smoothstep(0.50, 0.72, m * 0.85 + soft * 0.55 + (relief.w < 0.6 ? 0.08 : 0.0));
			vec3 green = mix(vec3(0.050, 0.062, 0.018), vec3(0.135, 0.150, 0.038), soft) * (0.8 + 0.4 * cloud(at.xz * 0.8));
			albedo = mix(albedo, green, cover * 0.92);
			rough = mix(rough, 0.96, cover);
		}
		float wet = air_more.y * smoothstep(0.25, 0.7, light0.r) * (0.3 + 0.7 * smoothstep(0.1, 0.7, up0.y));
		albedo *= 1.0 - 0.4 * wet;
		rough = mix(rough, 0.35, wet * 0.6);
	}
	NORMAL = n;
	Lit o = estate(albedo, n, rough, 0.0, clamp(ao, 0.0, 1.0), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, through);
	if (layer > 49.5) { o.f0 = vec3(0.016); o.rough = 1.0; }      // no low-sun glare off a whole crown
	ESTATE_DONE(o);
	if (portrait > 0.5) EMISSION = to_screen(albedo * mix(0.35, 1.0, ao));
}
#include "estate_light_pass.gdshaderinc"
