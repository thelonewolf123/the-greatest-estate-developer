shader_type spatial;
// Shell fur in one draw. The mesh holds the hide and then the same surface again
// once per shell (scripts/people/beast.gd builds it); the vertex number says which
// layer a point belongs to. TANGENT is the way the hair lies.
// COLOR: r occlusion, g hair length / 0.12 m, b how well the flow is defined, a tint drift
render_mode ambient_light_disabled, fog_disabled, cull_back, depth_draw_opaque;
#include "res://assets/people/people_light.gdshaderinc"
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D strand_tex : hint_default_white, filter_linear_mipmap, repeat_enable;   // r height, g tone
uniform int layer_points = 100000000;   // vertices in one layer
uniform float layers = 1.0;             // shells above the hide
uniform float tiles = 13.0;
uniform float length_scale = 1.0;
uniform float comb = 0.95;              // how flat the coat lies
uniform vec4 tint : source_color = vec4(1.0);
uniform float gloss = 1.0;
uniform float wind = 1.0;
uniform float scatter = 0.08;           // daylight that finds its way through the coat
varying float shell;
varying float len;
varying vec3 lie;

void vertex() {
	shell = layers > 0.5 ? floor(float(VERTEX_ID / layer_points)) / layers : 0.0;
	len = COLOR.g * 0.12 * length_scale;
	vec3 n = normalize(NORMAL); vec3 t = normalize(TANGENT);
	float bend = comb * mix(0.35, 1.0, COLOR.b);
	float sway = sin(TIME * 1.7 + VERTEX.x * 4.0 + VERTEX.y * 3.0) * 0.05 * wind;
	vec3 up = n * shell * (1.0 - 0.36 * bend * shell) + t * bend * shell * (0.55 + 0.45 * shell) + (cross(n, t) * sway + vec3(0.0, -0.10, 0.0)) * shell * shell;
	VERTEX += up * len;
}

void fragment() {
	float have = smoothstep(0.012, 0.05, COLOR.g);
	vec4 s = COLOR.g > 0.36 ? texture(strand_tex, UV * tiles) : texture(strand_tex, UV * tiles * 2.3);      // short hair is fine hair
	vec2 rel = texture(relief_tex, UV).rg * 2.0 - 1.0;
	vec3 c = lin(texture(albedo_tex, UV).rgb) * lin(tint.rgb);
	if (shell > 0.001) {
		float cover = s.r - mix(0.10, 0.93, shell);
		if (COLOR.g < 0.012) discard;
		ALPHA = clamp(cover / max(fwidth(s.r) * 1.2, 0.02) + 0.5, 0.0, 1.0);
		ALPHA_SCISSOR_THRESHOLD = 0.5;
		ALPHA_ANTIALIASING_EDGE = 0.3;
		ALPHA_TEXTURE_COORDINATE = UV * tiles * vec2(textureSize(strand_tex, 0));
	}
	float depth = mix(1.0, mix(0.56, 1.03, pow(shell, 0.8)), have);       // roots sit in shade, tips catch light
	c *= depth * mix(1.0, mix(0.80, 1.12, s.g), have);
	c *= mix(0.88, 1.12, COLOR.a);
	c = mix(c, c * vec3(1.05, 0.99, 0.90) + 0.012, shell * 0.6);
	vec3 n = normalize(NORMAL); vec3 t = normalize(TANGENT); vec3 b = normalize(BINORMAL); p_soft = n;
	NORMAL = normalize(n * sqrt(max(0.05, 1.0 - dot(rel, rel))) + t * rel.x * 1.1 + b * rel.y * 1.1 + (t * (s.g - 0.5) * 0.25 + b * (s.r - 0.5) * 0.35) * have);
	float shut = mix(0.35, 1.0, COLOR.r) * mix(1.0, mix(0.62, 1.0, shell), have);
	Lit o = estate(c, normalize(mix(NORMAL, n, 0.5)), 0.95, 0.0, shut, vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, scatter * 2.0);
	o.f0 = vec3(0.0);
	shelter(o, n, INV_VIEW_MATRIX, 0.9);
	PEOPLE_DONE(o);
	lie = normalize(t + n * 0.55);
}

void light() {
	float ndl = dot(NORMAL, LIGHT); float w = 0.60; vec3 power = LIGHT_COLOR / PI;
	vec3 got = e_alb * clamp((ndl + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0) * ATTENUATION * power;
	vec3 h = normalize(LIGHT + VIEW); float th = dot(normalize(lie), h); float sn = sqrt(max(0.0, 1.0 - th * th));
	float lit = clamp(ndl * 1.3 + 0.3, 0.0, 1.0) * ATTENUATION;
	got += (pow(sn, 60.0) * 0.04 + pow(sn, 14.0) * 0.55 * e_alb) * lit * gloss * power * (0.35 + 0.65 * shell);
	// Light coming round through the loose outer hairs.
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0); float back = clamp(-dot(LIGHT, VIEW) * 0.6 + 0.55, 0.0, 1.0);
	got += e_alb * edge * back * shell * clamp(ndl + 0.6, 0.0, 1.0) * ATTENUATION * power * 1.3;
	PEOPLE_ADD(got);
}
