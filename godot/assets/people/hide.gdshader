shader_type spatial;
// Bare hide, scale, shell and chitin: painted colour, relief with roughness in blue,
// light that bleeds a little past the terminator, wetness and a horn sheen.
// COLOR: r occlusion, g claw/horn override, b lid or tooth tint, a drift
render_mode cull_back, depth_draw_opaque;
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

vec3 sky(vec3 r) { return mix(vec3(0.16, 0.13, 0.10), vec3(0.62, 0.72, 0.86), smoothstep(-0.25, 0.6, r.y)); }

void fragment() {
	vec3 c = texture(albedo_tex, UV).rgb * tint.rgb; vec3 r = texture(relief_tex, UV).rgb;
	ALBEDO = c * (1.0 + (COLOR.a - 0.5) * 2.0 * drift);
	soft_n = normalize(NORMAL); vec2 q = (r.rg * 2.0 - 1.0) * relief;
	vec3 n = normalize(soft_n * sqrt(max(0.05, 1.0 - min(dot(q, q), 0.95))) + normalize(TANGENT) * q.x + normalize(BINORMAL) * q.y); NORMAL = n;
	ROUGHNESS = clamp(r.b - wet * 0.35, 0.10, 1.0); SPECULAR = spec;
	AO = mix(0.25, 1.0, COLOR.r); AO_LIGHT_AFFECT = 0.4;
	float f = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0);
	vec3 up = (inverse(VIEW_MATRIX) * vec4(reflect(-VIEW, n), 0.0)).xyz;
	EMISSION = sky(up) * fill * (0.04 + 0.6 * f) * pow(1.0 - ROUGHNESS, 2.0) * mix(0.3, 1.0, COLOR.r) + sheen.rgb * f * fill * (0.3 + 0.7 * COLOR.r);
}

void light() {
	float g = dot(soft_n, LIGHT); float f = dot(NORMAL, LIGHT); vec3 nl = mix(vec3(g), vec3(f), vec3(0.55, 0.85, 0.95)); vec3 w = bleed.rgb;
	DIFFUSE_LIGHT += clamp((nl + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW); float ndl = clamp(f, 0.0, 1.0); float ndh = clamp(dot(NORMAL, h), 0.0, 1.0); float ndv = clamp(dot(NORMAL, VIEW), 0.06, 1.0);
	float a = ROUGHNESS * ROUGHNESS; float a2 = a * a; float d = ndh * ndh * (a2 - 1.0) + 1.0; float k = (ROUGHNESS + 1.0) * (ROUGHNESS + 1.0) / 8.0;
	float fr = 0.03 + 0.10 * SPECULAR_AMOUNT + 0.8 * pow(1.0 - clamp(dot(VIEW, h), 0.0, 1.0), 5.0);
	SPECULAR_LIGHT += a2 / max(PI * d * d, 1e-4) * 0.25 / ((ndl * (1.0 - k) + k) * (ndv * (1.0 - k) + k)) * fr * ndl * ATTENUATION * LIGHT_COLOR;
}
