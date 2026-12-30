shader_type spatial;
render_mode ambient_light_disabled, fog_disabled;
// Lake ice cut into blocks: clear and blue-green in the deep, white where it froze fast,
// with threads of bubbles and a few cracks that catch the light. The depth is painted by
// looking a little way in along the bent line of sight.
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
uniform sampler2D clouds_ : filter_linear_mipmap, repeat_enable;
uniform vec3 lamplight = vec3(1.0, 0.80, 0.58);
uniform float lamp = 0.26;                  // lanterns about it
uniform float open_sky = 0.16;              // daylight that finds its way in
varying vec3 at;
varying vec3 own;
varying vec3 facing;
varying float odd;

void vertex() {
	own = VERTEX;
	facing = NORMAL;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	odd = fract(sin(dot(MODEL_MATRIX[3].xz, vec2(12.99, 78.23))) * 437.5);
}

vec4 inside(vec3 p, vec3 n) {               // read the clouds on the plane the face lies in
	vec3 a = abs(n);
	vec2 uv = a.x > a.y && a.x > a.z ? p.zy : (a.y > a.z ? p.xz : p.xy);
	return texture(clouds_, uv);
}

void fragment() {
	vec3 c; vec4 r;
	skin(UV * 1.7, 41.0, c, r);
	vec3 n = bump(normalize(NORMAL), VERTEX, UV * 1.7, r.xy * 0.8);
	vec3 view = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 into = refract(-view, wn, 0.76);
	vec3 p = at + odd * 3.7;
	float veil = 0.0, bub = 0.0;
	for (int i = 0; i < 3; i++) {
		float d = 0.05 + 0.10 * float(i);
		vec4 q = inside((p + into * d) * 0.85, facing);
		vec4 f = inside((p + into * d) * vec3(4.3, 1.3, 4.3), facing);
		veil += smoothstep(0.42, 0.86, q.r * 0.65 + q.g * 0.35) * (1.0 - 0.28 * float(i));
		bub += smoothstep(0.66, 0.80, f.b) * (0.8 - 0.22 * float(i));
	}
	vec4 k = inside((p + into * 0.07) * 0.62 + 0.4, facing);
	float crack = smoothstep(0.022, 0.0, abs(k.a - 0.5)) * smoothstep(0.4, 0.62, k.r);
	float frost = clamp(veil * 0.36 + bub * 0.30, 0.0, 1.0);
	float nv = clamp(dot(n, VIEW), 0.02, 1.0);
	float edge = clamp(length(fwidth(NORMAL)) * 1.4, 0.0, 1.0);                    // light gathers where a block is worn round
	float thin = smoothstep(0.30, 0.75, inside((p + into * 0.16) * 0.42 + 0.2, facing).b);
	vec3 deep = mix(mix(vec3(0.13, 0.30, 0.34), vec3(0.34, 0.55, 0.58), thin), vec3(0.52, 0.72, 0.75), pow(1.0 - nv, 1.5));
	vec3 albedo = mix(deep, vec3(0.62, 0.80, 0.86), frost) + vec3(0.30, 0.36, 0.38) * crack + vec3(0.34, 0.38, 0.38) * edge;
	vec3 fire = lamplight * lamp * (0.75 + 0.35 * wn.y);
	// light goes in at the top and comes out of the sides, bluer for the way it went
	vec3 glow = albedo * fire + vec3(0.05, 0.16, 0.19) * (1.0 - frost) * (lamp * 0.5 + open_sky * 0.6);
	vec3 back = reflect(-view, wn);
	float spark = pow(max(dot(back, normalize(vec3(0.45, 0.60, 0.65))), 0.0), 40.0) + pow(max(dot(back, normalize(vec3(-0.55, 0.45, -0.60))), 0.0), 40.0) + 0.5 * pow(max(back.y, 0.0), 6.0);
	glow += (lamplight * lamp * 1.6 + sky_horizon * open_sky) * (spark * 0.9 + 0.35 * pow(1.0 - nv, 4.0));
	NORMAL = n;
	Lit o = estate(albedo, n, 0.12 + 0.35 * frost, 0.0, open_sky, glow, VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
