shader_type spatial;
render_mode unshaded, fog_disabled;
// Seoul through a wet window: the picture of the city, out of focus, turned upside down in
// every drop, with lines cleared by the ones that ran.
uniform sampler2D city : filter_linear_mipmap;
uniform float exposure = 1.0;
uniform float sky = 1.0;
varying vec3 way;

float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 line(vec3 c) { return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045))); }
vec3 screen_of(vec3 c) { c = max(c, vec3(0.0)); return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308))); }
vec3 film(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }

void vertex() { way = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - CAMERA_POSITION_WORLD; }

// Drops that run: xy how the drop bends the view, z the clear trail behind it.
vec3 running(vec2 p, float t, float seed) {
	vec2 g = p * vec2(17.0, 3.2);
	float col = floor(g.x);
	float speed = 0.10 + 0.32 * hash(vec2(col, seed));
	float shift = hash(vec2(col, seed + 5.0));
	g.y += t * speed + shift * 9.0;
	float row = floor(g.y);
	vec2 h = vec2(hash(vec2(col, row + seed)), hash(vec2(col + 3.0, row + seed)));
	if (h.x < 0.45) return vec3(0.0);
	vec2 q = fract(g) - vec2(0.5, 0.0);
	float stop = 0.22 + 0.16 * sin(t * 0.7 * (0.5 + h.y) + h.x * 20.0) + 0.05 * sin(t * 2.3 + h.y * 9.0);
	float wander = (h.y - 0.5) * 0.5 + 0.10 * sin(q.y * 9.0 + h.x * 6.0) * q.y;
	vec2 d = vec2((q.x - wander) / 17.0, (q.y - stop) / 3.2);
	float size = 0.0055 + 0.0045 * h.y;
	float drop = smoothstep(size, size * 0.55, length(d * vec2(1.0, 0.72)));
	float trail = smoothstep(0.0048, 0.0018, abs(d.x)) * smoothstep(0.0, 0.03, d.y) * smoothstep(1.0 - stop, 0.10, d.y * 3.2);
	return vec3(d / size * drop, trail);
}

vec3 resting(vec2 p, float n, float t) {
	vec2 g = p * n;
	vec2 id = floor(g);
	float h = hash(id), k = hash(id + 11.0);
	vec2 c = vec2(0.5) + (vec2(hash(id + 3.0), k) - 0.5) * 0.6;
	float live = fract(h * 7.0 + t * 0.018 * (0.4 + k));
	float size = (0.10 + 0.25 * k) * smoothstep(0.0, 0.2, live) * step(0.42, h) * smoothstep(1.0, 0.97, live) + 0.002;
	vec2 d = fract(g) - c;
	float drop = smoothstep(size, size * 0.6, length(d));
	return size < 0.03 ? vec3(0.0) : vec3(d / size * drop, drop);
}

void fragment() {
	vec2 p = UV * vec2(1.42, 1.12);
	p.y = 1.12 - p.y;                                    // metres, up
	vec3 dir = way / max(-way.z, 0.2);
	vec2 uv = UV + vec2(dir.x - 0.1, -dir.y) * vec2(0.22, 0.28);
	vec3 a = running(p, TIME, 0.0), b = running(p * 1.35 + 0.37, TIME * 1.15, 21.0);
	vec3 s = resting(p, 42.0, TIME), m = resting(p + 3.1, 90.0, TIME);
	float cleared = clamp(a.z + b.z, 0.0, 1.0);
	vec2 bend = a.xy + b.xy + (s.xy + m.xy * 0.7) * (1.0 - cleared);
	float in_drop = clamp(length(bend) * 3.0, 0.0, 1.0);
	float misted = mix(3.1, 1.4, cleared);
	vec3 c = line(textureLod(city, uv - bend * vec2(0.16, -0.20), mix(misted, 0.6, in_drop)).rgb);
	c = mix(c, line(textureLod(city, uv, 5.0).rgb) * 1.25 + vec3(0.004, 0.004, 0.006), (1.0 - in_drop) * (1.0 - cleared) * 0.45);     // breath on the pane
	c *= 1.0 - 0.45 * smoothstep(0.55, 1.0, length(a.xy)) - 0.45 * smoothstep(0.55, 1.0, length(b.xy)) - 0.30 * smoothstep(0.6, 1.0, length(s.xy));
	c += vec3(0.05, 0.06, 0.08) * smoothstep(0.35, 0.0, length(a.xy + vec2(0.35, -0.4))) * step(0.01, length(a.xy)) * 0.6;
	c *= 1.65 * sky;
	c += vec3(0.05, 0.026, 0.011) * smoothstep(0.55, 0.0, length((p - vec2(0.05, 0.28)) * vec2(1.0, 1.3)));                       // the lamp, looking back in
	ALBEDO = screen_of(film(c * exposure));
}
