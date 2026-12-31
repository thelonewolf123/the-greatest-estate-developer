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

instance uniform float shock = 0.0;               // 0..1: the iris shrinks to a dot, then goes
instance uniform float hollow = 0.0;              // 1: white eyes, no iris at all
instance uniform float dim = 0.0;                 // lost in the shadow of the brow

void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p);
	vec3 v = normalize(VIEW), n = normalize(NORMAL);
	p_soft = n;
	float big = mix(0.80, 0.20, shock);                                      // a drawn iris fills the eye
	vec2 q = p / big; q.x *= 1.10; float rq = length(q);
	vec3 white = vec3(0.93, 0.92, 0.93) * mix(1.0, 0.62, smoothstep(0.02, 0.50, -p.y + 0.02));      // shade from the upper lid
	vec3 ic = lin(iris.rgb);
	float down = smoothstep(-0.55, 0.75, q.y);                                 // UV runs downwards: light pools at the bottom
	vec3 col = mix(ic * 0.42, pow(ic, vec3(0.62)) * 1.35, down);
	float a = atan(q.y, q.x);
	col *= 1.0 + 0.16 * step(0.5, fract(a * 4.45)) * smoothstep(0.45, 0.8, rq) * down;
	col = mix(col, vec3(0.012, 0.008, 0.010), smoothstep(0.46 * pupil, 0.42 * pupil, rq));
	col = mix(col, ic * 0.10, smoothstep(0.80, 0.90, rq));                     // its dark rim
	col = mix(col, vec3(0.02, 0.012, 0.014), shock);
	vec3 c = mix(col, white, max(smoothstep(0.985, 1.015, rq), hollow));
	float cat = smoothstep(0.215, 0.185, length((q - vec2(-0.32, -0.36)) * vec2(1.0, 0.85))) + smoothstep(0.105, 0.085, length(q - vec2(0.34, 0.34)));
	cat *= (1.0 - shock) * (1.0 - hollow) * (1.0 - dim);
	c = mix(c, vec3(1.0), clamp(cat, 0.0, 1.0));
	c = mix(c, vec3(0.10, 0.05, 0.08), dim * 0.85);
	NORMAL = n;
	Lit o = estate(c, v, 1.0, 0.0, 1.0, ic * smoothstep(1.02, 0.9, rq) * glow * 3.0, VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = vec3(0.0);
	o.amb *= SKY_SHARE * 1.12;
	shelter(o, v, INV_VIEW_MATRIX, 0.2);
	PEOPLE_DONE(o);
}

void light() {
	PEOPLE_ADD(e_alb * LIGHT_COLOR / PI * SUN_SHARE * 0.62 * cast(ATTENUATION, LIGHT_IS_DIRECTIONAL));
}
