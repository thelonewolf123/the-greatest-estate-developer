shader_type spatial;
// Eyeball: iris sunk behind a clear cornea, dark limbus, lid shadow, and a
// catchlight that stays even when no lamp is near.
uniform sampler2D eye_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 iris : source_color = vec4(0.42, 0.25, 0.12, 1.0);
uniform float pupil = 1.0;
uniform float glow = 0.0;
varying vec3 obj_n;

void vertex() { obj_n = NORMAL; }

void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p);
	// Look through the cornea: shift the iris by the view angle.
	vec3 v = normalize(VIEW); vec3 n = normalize(NORMAL);
	vec3 t = normalize(TANGENT); vec3 b = normalize(cross(n, t));
	vec2 off = vec2(dot(v, t), -dot(v, b)) * 0.10 * smoothstep(0.52, 0.3, r);
	vec2 q = p - off; float rq = length(q);
	float pr = 0.19 * pupil;
	vec4 tx = texture(eye_tex, q * 0.5 + 0.5);
	float ir = smoothstep(0.515, 0.475, rq);
	vec3 col = mix(tx.rgb, tx.rgb * iris.rgb * 1.9, ir);
	col += iris.rgb * ir * 0.22 * smoothstep(0.42, 0.2, rq) * smoothstep(pr, pr + 0.08, rq);
	col *= mix(1.0, 0.30, smoothstep(0.40, 0.495, rq) * smoothstep(0.56, 0.50, rq));
	col *= 1.0 - smoothstep(pr + 0.025, pr - 0.015, rq);
	col *= mix(vec3(0.82, 0.58, 0.53), vec3(1.0), smoothstep(1.0, 0.66, r));
	float lid = smoothstep(0.62, -0.05, obj_n.y);                     // the upper lid's shade
	col *= mix(0.42, 1.0, lid);
	ALBEDO = col;
	ROUGHNESS = mix(0.32, 0.07, smoothstep(0.62, 0.5, r));
	SPECULAR = 0.6;
	vec3 h = normalize(vec3(-0.32, 0.55, 0.78));
	float cat = smoothstep(0.988, 0.994, dot(reflect(-v, n), normalize(mix(h, vec3(0.0, 0.4, 1.0), 0.2)))) * smoothstep(0.6, 0.45, r);
	EMISSION = vec3(cat) * 0.55 + iris.rgb * ir * glow;
}
