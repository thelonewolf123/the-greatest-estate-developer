shader_type spatial;
// Teeth, claws, whiskers and anything small: one colour or picture under the estate's light.
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
#include "res://assets/people/people_light.gdshaderinc"
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap, repeat_disable;
uniform vec4 tint : source_color = vec4(1.0);
uniform float rough = 0.4;
uniform float metal = 0.0;
uniform float shade = 1.0;
void fragment() {
	vec3 n = normalize(NORMAL); if (!FRONT_FACING) n = -n; NORMAL = n; p_soft = n;
	Lit o = estate(lin(texture(albedo_tex, UV).rgb) * lin(tint.rgb) * COLOR.rgb, n, rough, metal, shade, vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	shelter(o, n, INV_VIEW_MATRIX, 0.8);
	PEOPLE_DONE(o);
}
void light() {
	float ndl = max(dot(NORMAL, LIGHT), 0.0); vec3 power = LIGHT_COLOR * ATTENUATION / PI; vec3 h = normalize(LIGHT + VIEW);
	vec3 got = e_alb * power * clamp((dot(NORMAL, LIGHT) + 0.2) / 1.44, 0.0, 1.0) * mix(0.4, 1.0, shade);
	got += p_ggx(max(dot(NORMAL, h), 0.0), max(e_rough * e_rough, 0.02)) * p_vis(ndl, max(dot(NORMAL, VIEW), 0.08), e_rough) * e_f0 * ndl * power * shade;
	PEOPLE_ADD(got);
}
