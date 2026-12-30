shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, ambient_light_disabled, fog_disabled, shadows_disabled;
// A small wood fire on an upright square: tongues that tear loose and climb, white-yellow at the
// root, red at the tips. Every fire burns its own way, by where it stands.
uniform float width = 1.0;                           // breadth over height of the square
varying float own;

float hash(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float puff(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() { own = fract(dot(MODEL_MATRIX[3].xyz, vec3(3.17, 1.31, 5.73))) * 40.0; }

void fragment() {
	float x = (UV.x * 2.0 - 1.0) * width, up = 1.0 - UV.y, t = TIME * 1.15 + own;
	float sway = (puff(vec2(up * 2.2 - t * 1.9, own)) - 0.5) * 0.55 * up;
	x += sway;
	float torn = puff(vec2(x * 4.2 + own, up * 2.3 - t * 2.3)) * 0.62 + puff(vec2(x * 9.5 - own, up * 4.4 - t * 3.7)) * 0.38;
	float bed = 1.0 - smoothstep(0.55, 1.0, abs(x) / width + up * 0.25);
	float high = 0.42 + 0.50 * puff(vec2(x * 3.1 / width + own * 2.0, t * 0.9)) * (1.0 - 0.6 * abs(x) / width);
	float heat = bed * (1.0 - up / high) + (torn - 0.52) * 1.25 * smoothstep(0.0, 0.35, up);
	float body = smoothstep(0.02, 0.34, heat) * smoothstep(0.0, 0.04, up);
	vec3 colour = mix(vec3(0.62, 0.075, 0.008), vec3(0.95, 0.36, 0.045), smoothstep(0.05, 0.45, heat));
	colour = mix(colour, vec3(1.0, 0.78, 0.34), smoothstep(0.42, 0.95, heat));
	ALBEDO = colour * body * (0.88 + 0.12 * sin(TIME * 9.0 + own));
}
