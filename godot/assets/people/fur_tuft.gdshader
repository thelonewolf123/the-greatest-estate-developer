shader_type spatial;
// Loose guard hairs: small bent cards rooted in the coat, coloured from the hide
// beneath them, that break the outline. COLOR as in fur.gdshader; UV2 is the card.
render_mode cull_disabled, depth_draw_opaque, diffuse_burley;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tuft_tex : filter_linear_mipmap, repeat_disable;     // r shade, g coverage
uniform vec4 tint : source_color = vec4(1.0);
uniform float gloss = 1.0;
uniform float scatter = 0.08;
varying float shell;
varying vec3 lie;

void vertex() {
	shell = 1.0 - UV2.y;
	VERTEX += normalize(cross(NORMAL, TANGENT)) * sin(TIME * 1.7 + VERTEX.x * 4.0 + VERTEX.y * 3.0) * 0.006 * shell * shell;
}

void fragment() {
	vec4 s = texture(tuft_tex, UV2);
	vec3 c = texture(albedo_tex, UV).rgb * tint.rgb * mix(0.58, 0.96, shell) * mix(0.72, 1.12, s.r) * mix(0.88, 1.12, COLOR.a);
	ALBEDO = c;
	ALPHA = s.g * 1.35; ALPHA_SCISSOR_THRESHOLD = 0.45; ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV2 * vec2(textureSize(tuft_tex, 0));
	vec3 n = normalize(NORMAL); NORMAL = n;
	ROUGHNESS = 0.72; SPECULAR = 0.3; AO = mix(0.45, 1.0, COLOR.r) * mix(0.75, 1.0, shell); AO_LIGHT_AFFECT = 0.30;
	EMISSION = c * vec3(0.95, 0.98, 1.05) * scatter * mix(0.5, 1.0, COLOR.r);
	lie = normalize(normalize(TANGENT) + n * 0.55);
}

void light() {
	float ndl = dot(NORMAL, LIGHT); float w = 0.60;
	float d = clamp((ndl + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0);
	DIFFUSE_LIGHT += d * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW); float th = dot(normalize(lie), h); float sn = sqrt(max(0.0, 1.0 - th * th));
	float lit = clamp(ndl * 1.3 + 0.3, 0.0, 1.0) * ATTENUATION;
	SPECULAR_LIGHT += (pow(sn, 60.0) * 0.05 + pow(sn, 14.0) * 0.10 * ALBEDO * 2.6) * lit * gloss * LIGHT_COLOR * (0.35 + 0.65 * shell);
	// Light coming round through the loose outer hairs.
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0); float back = clamp(-dot(LIGHT, VIEW) * 0.6 + 0.55, 0.0, 1.0);
	DIFFUSE_LIGHT += edge * back * shell * clamp(ndl + 0.6, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR * 0.45;
}
