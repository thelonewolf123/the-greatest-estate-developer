shader_type spatial;
// Skin for the WebGL2 renderer: light bleeds red past the terminator, two
// highlights (broad oily, tight), pores up close, hair-coloured scalp.
render_mode blend_mix, depth_draw_opaque, cull_back;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;   // normal xy, roughness
uniform vec4 tone : source_color = vec4(1.0);          // multiplies the photo
uniform float redness = 1.0;
uniform float relief = 1.0;
uniform vec4 scalp : source_color = vec4(0.12, 0.08, 0.05, 1.0);
uniform float scalp_mix = 0.0;                          // how much hair covers the crown
uniform vec4 stubble : source_color = vec4(0.16, 0.12, 0.10, 1.0);
uniform float stubble_mix = 0.0;
uniform vec4 lips : source_color = vec4(1.0);
uniform vec4 blush : source_color = vec4(1.0, 0.55, 0.5, 1.0);
uniform float blush_mix = 0.0;
uniform float wet = 0.0;
varying vec3 soft_n;

void fragment() {
	// COLOR: r = occlusion, g = scalp, b = beard area, a = lips
	vec3 c = texture(albedo_tex, UV).rgb * tone.rgb;
	vec3 r = texture(relief_tex, UV).rgb;
	float grey = dot(c, vec3(0.33));
	c = mix(vec3(grey), c, redness);
	c = mix(c, c * lips.rgb, COLOR.a);
	c = mix(c, c * mix(vec3(1.0), stubble.rgb * 2.6, 0.85), COLOR.b * stubble_mix * (0.55 + 0.9 * r.b));
	c = mix(c, scalp.rgb * (0.6 + 0.6 * grey), COLOR.g * scalp_mix);
	ALBEDO = c;
	soft_n = normalize(NORMAL);
	vec2 nxy = (r.rg * 2.0 - 1.0) * relief;
	NORMAL_MAP = vec3(nxy * 0.5 + 0.5, 1.0);
	ROUGHNESS = clamp(r.b * 1.12 - wet * 0.3 - COLOR.a * 0.2, 0.2, 1.0);
	SPECULAR = 0.42;
	AO = mix(0.35, 1.0, COLOR.r);
	AO_LIGHT_AFFECT = 0.45;
	RIM = 0.0;
}

float ggx(float ndh, float a) {
	float a2 = a * a; float d = ndh * ndh * (a2 - 1.0) + 1.0;
	return a2 / max(PI * d * d, 1e-4);
}

void light() {
	vec3 l = LIGHT; vec3 n = NORMAL; vec3 v = VIEW;
	float g = dot(soft_n, l); float f = dot(n, l);
	// Red travels furthest through skin, blue hardly at all.
	vec3 w = vec3(0.34, 0.13, 0.08);
	vec3 nl = vec3(mix(g, f, 0.35), mix(g, f, 0.75), mix(g, f, 0.95));
	vec3 d = clamp((nl + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0);
	vec3 shadow = pow(vec3(clamp(ATTENUATION, 0.0, 1.0)), vec3(0.72, 1.0, 1.06));
	DIFFUSE_LIGHT += d * shadow * LIGHT_COLOR / PI;
	vec3 h = normalize(l + v); float ndl = clamp(f, 0.0, 1.0); float ndh = clamp(dot(n, h), 0.0, 1.0); float vdh = clamp(dot(v, h), 0.0, 1.0);
	float fr = 0.026 + 0.6 * pow(1.0 - vdh, 5.0);
	float a = ROUGHNESS * ROUGHNESS;
	float s = mix(ggx(ndh, a), ggx(ndh, max(a * 0.5, 0.08)), 0.18);
	float ndv = clamp(dot(n, v), 0.06, 1.0); float k = (ROUGHNESS + 1.0) * (ROUGHNESS + 1.0) / 8.0;
	float vis = 0.25 / ((ndl * (1.0 - k) + k) * (ndv * (1.0 - k) + k));
	SPECULAR_LIGHT += s * vis * fr * ndl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
}
