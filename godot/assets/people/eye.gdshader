shader_type spatial;
// Eyeball: iris sunk behind a clear cornea, dark limbus, lid shadow, the sky
// mirrored in it and a catchlight that stays when no lamp is near.
render_mode ambient_light_disabled, fog_disabled, cull_back;
#include "res://assets/people/people_light.gdshaderinc"
uniform sampler2D eye_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 iris : source_color = vec4(0.42, 0.25, 0.12, 1.0);
uniform float pupil = 1.0;
uniform float glow = 0.0;                 // Lloyd's eyes light up faintly when he surveys
uniform float tired = 0.0;
varying vec3 obj_n;

void vertex() { obj_n = NORMAL; }

void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p);
	vec3 v = normalize(VIEW), n = normalize(NORMAL), t = normalize(TANGENT), b = normalize(cross(n, t));
	vec2 off = vec2(dot(v, t), -dot(v, b)) * 0.10 * smoothstep(0.52, 0.3, r);
	vec2 q = p - off; float rq = length(q);
	float pr = 0.17 * pupil;
	vec3 tx = lin(texture(eye_tex, q * 0.5 + 0.5).rgb);
	vec3 ic = lin(iris.rgb);
	float ir = smoothstep(0.515, 0.475, rq);
	vec3 col = mix(tx * vec3(1.02, 0.98, 0.95), tx * ic * 2.2 + ic * 0.05, ir);
	col += ic * ir * 0.16 * smoothstep(0.42, 0.2, rq) * smoothstep(pr, pr + 0.08, rq);
	col *= mix(1.0, 0.22, smoothstep(0.39, 0.495, rq) * smoothstep(0.57, 0.50, rq));
	col *= 1.0 - smoothstep(pr + 0.025, pr - 0.015, rq);
	col *= mix(vec3(0.72, 0.42, 0.37), vec3(1.0), smoothstep(1.0, 0.64 + 0.1 * tired, r));
	float lid = smoothstep(0.64, -0.10, obj_n.y);                    // the upper lid's shade
	float occ = mix(0.30, 1.0, lid) * mix(0.55, 1.0, smoothstep(0.95, 0.6, r));
	p_soft = n;
	float rough = mix(0.34, 0.06, smoothstep(0.62, 0.5, r));
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec3 m = reflect(-v, n);
	float cat = smoothstep(0.955, 0.975, dot(m, normalize(vec3(-0.42, 0.62, 0.70)))) * smoothstep(0.62, 0.46, r) * smoothstep(-0.3, 0.2, dot(m, up));
	vec3 bright = (sky_horizon + sky_zenith) * 0.5;
	Lit o = estate(col, n, rough, 0.0, occ, bright * cat * 0.55 + ic * ir * glow, VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	shelter(o, n, INV_VIEW_MATRIX, 0.5);
	PEOPLE_DONE(o);
}

void light() {
	float g = dot(NORMAL, LIGHT); vec3 power = LIGHT_COLOR * ATTENUATION / PI;
	vec3 w = vec3(0.35, 0.25, 0.22);
	vec3 got = e_alb * power * clamp((vec3(g) + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0) * mix(0.55, 1.0, smoothstep(0.7, -0.2, obj_n.y));
	vec3 h = normalize(LIGHT + VIEW); float ndl = clamp(g, 0.0, 1.0), ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float a = max(e_rough * e_rough, 0.012);
	got += min(p_ggx(ndh, a), 60.0) * p_vis(ndl, max(dot(NORMAL, VIEW), 0.1), e_rough) * 0.04 * ndl * power;
	PEOPLE_ADD(got);
}
