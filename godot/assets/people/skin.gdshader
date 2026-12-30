shader_type spatial;
// Skin for the WebGL2 renderer: light bleeds red past the terminator, two
// highlights (broad oily, tight), pores up close, hair-coloured scalp.
// COLOR: r occlusion, g scalp, b beard, a lips
render_mode ambient_light_disabled, fog_disabled, cull_back;
#include "res://assets/people/people_light.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;   // normal xy, roughness
uniform vec4 tone : source_color = vec4(1.0);          // multiplies the photo
uniform float redness = 1.0;
uniform float relief = 1.6;
uniform vec4 scalp : source_color = vec4(0.12, 0.08, 0.05, 1.0);
uniform float scalp_mix = 0.0;                          // how much hair covers the crown
uniform vec4 stubble : source_color = vec4(0.16, 0.12, 0.10, 1.0);
uniform float stubble_mix = 0.0;
uniform vec4 lips : source_color = vec4(1.0);
uniform float flush = 0.0;                              // blood in the cheeks: anger, wine, cold
uniform float wet = 0.0;

varying float p_occ;

uniform float tuck = 0.0;              // metres: hats and hoods press the hair, and the scalp it is painted on, flat

void vertex() {
	p_occ = COLOR.r;
	VERTEX -= NORMAL * tuck * smoothstep(0.0, 0.4, COLOR.g);
}

void fragment() {
	vec3 c = lin(texture(albedo_tex, UV).rgb);
	vec3 r = texture(relief_tex, UV).rgb;
	float grey = dot(c, vec3(0.3, 0.5, 0.2));
	c = max(mix(vec3(grey), c, redness), vec3(0.0)) * lin(tone.rgb);
	grey *= dot(lin(tone.rgb), vec3(0.3, 0.5, 0.2));
	c = mix(c, c * lin(lips.rgb), COLOR.a);
	float grain = 0.55 + 0.9 * r.b;
	c = mix(c, mix(c * 0.45, lin(stubble.rgb), 0.5), clamp(COLOR.b * stubble_mix * grain, 0.0, 0.85));
	c = mix(c, lin(scalp.rgb) * (0.40 + 0.60 * grey), COLOR.g * scalp_mix);
	c *= mix(vec3(1.0), vec3(1.12, 0.78, 0.76), flush * (1.0 - COLOR.g));
	float occ = COLOR.r;
	c *= mix(vec3(1.0, 0.94, 0.91), vec3(1.0), smoothstep(0.15, 0.85, occ));        // creases glow warm, not grey
	p_soft = normalize(NORMAL);
	vec3 n = bend(NORMAL, TANGENT, BINORMAL, (r.rg * 2.0 - 1.0) * relief * (UV.x > 0.6885 && UV.y < 0.686 ? 0.18 : 1.0));      // the body's map is small and streaks along the arms
	NORMAL = n;
	float rough = clamp(r.b * 1.05 - wet * 0.3 - COLOR.a * 0.14, 0.25, 1.0);
	Lit o = estate(c, normalize(mix(n, p_soft, 0.5)), rough, 0.0, mix(0.10, 1.0, occ * occ), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = vec3(0.028);
	shelter(o, normalize(mix(n, p_soft, 0.5)), INV_VIEW_MATRIX, 1.0);
	PEOPLE_DONE(o);
}

void light() {
	vec3 l = LIGHT, n = NORMAL, v = VIEW;
	float g = dot(p_soft, l), f = dot(n, l);
	// Red travels furthest through skin, blue hardly at all.
	vec3 w = mix(vec3(0.14, 0.11, 0.09), vec3(0.32, 0.12, 0.07), smoothstep(0.25, 0.8, p_occ));      // not in the folds of the lids: sore eyes
	vec3 nl = vec3(mix(g, f, 0.35), mix(g, f, 0.75), mix(g, f, 0.95));
	vec3 d = clamp((nl + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0);
	float at = clamp(ATTENUATION, 0.0, 1.0);
	vec3 shade = LIGHT_IS_DIRECTIONAL ? pow(vec3(at), vec3(0.80, 1.0, 1.04)) : vec3(ATTENUATION);
	vec3 power = LIGHT_COLOR / PI;
	vec3 got = e_alb * power * d * shade * mix(0.45, 1.0, smoothstep(0.05, 0.6, p_occ));
	vec3 h = normalize(l + v); float ndl = clamp(f, 0.0, 1.0), ndh = clamp(dot(n, h), 0.0, 1.0), vdh = clamp(dot(v, h), 0.0, 1.0), ndv = clamp(dot(n, v), 0.06, 1.0);
	float a = e_rough * e_rough;
	float s = mix(p_ggx(ndh, a), p_ggx(ndh, max(a * 0.45, 0.07)), 0.20);
	got += s * p_vis(ndl, ndv, e_rough) * (0.026 + 0.6 * pow(1.0 - vdh, 5.0)) * ndl * ATTENUATION * power;
	PEOPLE_ADD(got);
}
