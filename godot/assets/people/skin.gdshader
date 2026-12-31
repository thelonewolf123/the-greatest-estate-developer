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

instance uniform float shaded = 0.0;          // 0..1: the face falls into shadow from the brow down (villainy, dread)
instance uniform float glad = 0.0;            // blush

void fragment() {
	vec3 fine = lin(texture(albedo_tex, UV).rgb);
	vec3 c = lin(textureLod(albedo_tex, UV, 6.5).rgb);                               // the photograph, melted to one wash
	float grey = dot(c, vec3(0.3, 0.5, 0.2));
	c = mix(vec3(grey), c, 0.86) * lin(tone.rgb);
	c = pow(max(c, vec3(0.0)), vec3(0.62, 0.74, 0.80)) * vec3(1.04, 1.0, 0.98);           // paper-bright, warm
	c = mix(c, c * lin(lips.rgb) * vec3(0.86, 0.60, 0.56), COLOR.a * 0.42);
	c = mix(c, mix(c * 0.62, lin(stubble.rgb), 0.35), clamp(COLOR.b * stubble_mix * 0.55, 0.0, 0.6));
	c = mix(c, lin(scalp.rgb), smoothstep(0.25, 0.7, COLOR.g) * scalp_mix);
	c *= mix(vec3(1.0), vec3(1.10, 0.72, 0.68), max(flush, glad * 0.6) * (1.0 - COLOR.g));
	float occ = COLOR.r;
	p_soft = normalize(NORMAL);
	float line = smoothstep(0.30, 0.10, occ);                                          // lids, nostrils and the line of the mouth
	c = mix(c, vec3(0.10, 0.030, 0.022), line * 0.82);
	c = mix(c, c * vec3(0.52, 0.40, 0.50), shaded * (1.0 - COLOR.g));
	NORMAL = p_soft;
	vec3 even = normalize(mix(p_soft, VIEW, 0.72));
	Lit o = estate(c, even, 1.0, 0.0, mix(0.72, 1.0, smoothstep(0.1, 0.5, occ)), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = vec3(0.0);
	o.amb *= SKY_SHARE * vec3(1.03, 0.96, 1.0);
	shelter(o, even, INV_VIEW_MATRIX, 0.35);
	PEOPLE_DONE(o);
}

void light() {
	float k = cel(dot(p_soft, LIGHT) - 0.20, 0.045);
	PEOPLE_ADD(e_alb * LIGHT_COLOR / PI * SUN_SHARE * k * cast(ATTENUATION, LIGHT_IS_DIRECTIONAL));
}
