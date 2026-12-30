shader_type spatial;
// A painted tool seen close up: the two shovels (asset-src/people/shovels.py).
// albedo_tex: colour, alpha = bare metal (0.1 none).  relief_tex: RG normal, B roughness
render_mode ambient_light_disabled, fog_disabled, cull_back;
#include "res://assets/people/people_light.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float relief = 1.0;
uniform float wet = 0.0;

void fragment() {
	vec4 a = texture(albedo_tex, UV);
	a.a = clamp((a.a - 0.1) / 0.9, 0.0, 1.0);
	vec3 r = texture(relief_tex, UV).rgb;
	vec3 c = lin(a.rgb) * (1.0 - 0.35 * wet * (1.0 - a.a));
	float rough = clamp(r.b - 0.3 * wet, 0.08, 1.0);
	p_soft = normalize(NORMAL);
	vec3 n = bend(NORMAL, TANGENT, BINORMAL, clamp((r.rg * 2.0 - 1.0) * relief, vec2(-0.95), vec2(0.95)));
	NORMAL = n;
	c *= mix(1.0, 0.72, a.a);                      // steel is darker than the sky it mirrors
	Lit o = estate(c, n, rough, a.a, 1.0, vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.amb = mix(o.amb, vec3(dot(o.amb, vec3(0.30, 0.55, 0.15))) * vec3(0.97, 1.0, 1.05), 0.62 * a.a);     // brushed steel greys what it mirrors
	shelter(o, normalize(mix(n, p_soft, 0.6)), INV_VIEW_MATRIX, 1.0);
	PEOPLE_DONE(o);
}

void light() {
	float f = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	vec3 power = LIGHT_COLOR * ATTENUATION / PI;
	vec3 got = e_alb * power * f;
	vec3 h = normalize(LIGHT + VIEW); float ndv = clamp(dot(NORMAL, VIEW), 0.06, 1.0), ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
	vec3 fr = e_f0 + (1.0 - e_f0) * pow(1.0 - clamp(dot(VIEW, h), 0.0, 1.0), 5.0) * 0.7;
	got += min(p_ggx(ndh, max(e_rough * e_rough, 0.02)), 40.0) * p_vis(f, ndv, e_rough) * fr * f * power;
	PEOPLE_ADD(got);
}
