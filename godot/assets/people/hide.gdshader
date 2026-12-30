shader_type spatial;
// Bare hide, scale, shell and chitin: painted colour, relief with roughness in blue,
// light that bleeds a little past the terminator, wetness and a horn sheen.
// COLOR: r occlusion, g claw/horn override, b lid or tooth tint, a drift
render_mode ambient_light_disabled, fog_disabled, cull_back;
#include "res://assets/people/people_light.gdshaderinc"
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 tint : source_color = vec4(1.0);
uniform vec4 bleed : source_color = vec4(0.30, 0.10, 0.07, 1.0);
uniform float relief = 1.0;
uniform float wet = 0.0;
uniform float spec = 0.4;
uniform vec4 sheen : source_color = vec4(0.0, 0.0, 0.0, 1.0);     // edge colour of chitin
uniform float drift = 0.12;
uniform float fill = 0.5;               // sky seen in glossy places
varying vec3 soft_n;

void fragment() {
	vec3 c = lin(texture(albedo_tex, UV).rgb) * lin(tint.rgb); vec3 r = texture(relief_tex, UV).rgb;
	c *= 1.0 + (COLOR.a - 0.5) * 2.0 * drift;
	soft_n = normalize(NORMAL); p_soft = soft_n;
	vec3 n = bend(soft_n, TANGENT, BINORMAL, (r.rg * 2.0 - 1.0) * relief); NORMAL = n;
	float rough = clamp(r.b - wet * 0.35, 0.16, 1.0);
	float f = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0);
	Lit o = estate(c, normalize(mix(n, soft_n, 0.3)), rough, 0.0, mix(0.12, 1.0, COLOR.r), lin(sheen.rgb) * f * fill * (0.3 + 0.7 * COLOR.r) * sky_horizon * 2.0, VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = vec3(0.02 + 0.05 * spec);
	shelter(o, soft_n, INV_VIEW_MATRIX, 0.9);
	PEOPLE_DONE(o);
}

void light() {
	float g = dot(soft_n, LIGHT); float f = dot(NORMAL, LIGHT); vec3 nl = mix(vec3(g), vec3(f), vec3(0.55, 0.85, 0.95)); vec3 w = bleed.rgb; vec3 power = LIGHT_COLOR * ATTENUATION / PI;
	vec3 got = e_alb * clamp((nl + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0) * power;
	vec3 h = normalize(LIGHT + VIEW); float ndl = clamp(f, 0.0, 1.0); float ndh = clamp(dot(NORMAL, h), 0.0, 1.0); float ndv = clamp(dot(NORMAL, VIEW), 0.06, 1.0);
	got += min(p_ggx(ndh, max(e_rough * e_rough, 0.03)), 40.0) * p_vis(ndl, ndv, e_rough) * (e_f0 + 0.7 * pow(1.0 - clamp(dot(VIEW, h), 0.0, 1.0), 5.0)) * ndl * power;
	PEOPLE_ADD(got);
}
