shader_type spatial;
// Drawn hair: solid locks from asset-src/people/hair_locks.py. One wash of colour, one shadow,
// and a broken band of gloss round the head. COLOR: r open to the light, g the lock's own shade, b root to tip.
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
#include "res://assets/people/people_light.gdshaderinc"
uniform vec4 colour : source_color = vec4(0.36, 0.16, 0.13, 1.0);
uniform vec4 tips : source_color = vec4(0.47, 0.23, 0.18, 1.0);
uniform vec4 gloss_colour : source_color = vec4(0.80, 0.50, 0.42, 1.0);
uniform float shine = 1.0;
varying float own;
varying float along;
varying float free_;

void vertex() { own = COLOR.g; along = COLOR.b; free_ = COLOR.r; }

void fragment() {
	vec3 n = normalize(NORMAL);
	p_soft = n;
	vec3 c = mix(lin(colour.rgb), lin(tips.rgb), clamp(smoothstep(0.35, 1.0, along) * 0.7 + (own - 0.5) * 0.5, 0.0, 1.0));
	float groove = max(smoothstep(0.42, 0.50, abs(UV.x - 0.5)), smoothstep(0.06, 0.0, abs(UV.x - 0.36 - own * 0.2)) * smoothstep(0.1, 0.4, along) * step(0.45, own));
	c *= 1.0 - 0.38 * groove;                                                     // the pen's lines along the lock
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float ring = dot(n, normalize(up * 0.95 + VIEW));
	float jag = (abs(UV.x - 0.5) * 0.10 + own * 0.05);
	float band = smoothstep(0.900 + jag, 0.912 + jag, ring) * smoothstep(0.990 - jag * 0.4, 0.978 - jag * 0.4, ring) * smoothstep(0.44, 0.36, abs(UV.x - 0.5));
	c = mix(c, lin(gloss_colour.rgb), band * shine * 0.75);
	NORMAL = n;
	vec3 even = normalize(mix(n, VIEW, 0.5));
	Lit o = estate(c, even, 1.0, 0.0, mix(0.55, 1.0, free_), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = vec3(0.0);
	o.amb *= SKY_SHARE;
	shelter(o, even, INV_VIEW_MATRIX, 0.4);
	PEOPLE_DONE(o);
}

void light() {
	float k = cel(dot(NORMAL, LIGHT) - 0.08, 0.04) * cast(ATTENUATION, LIGHT_IS_DIRECTIONAL);
	PEOPLE_ADD(e_alb * LIGHT_COLOR / PI * SUN_SHARE * k * free_);
}
