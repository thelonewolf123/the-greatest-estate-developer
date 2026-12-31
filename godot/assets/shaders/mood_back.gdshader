shader_type spatial;
// The page behind a person when a feeling is bigger than the place they stand in.
// A sheet held up behind them by scripts/story/director.gd.
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
uniform int kind = 0;            // 1 focus 2 red 3 dread 4 pink 5 flames 6 gold 7 plan 8 tone 9 awe
uniform float aspect = 1.78;
uniform vec2 centre = vec2(0.5, 0.45);

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { return noise(p) * 0.55 + noise(p * 2.1 + 7.0) * 0.3 + noise(p * 4.3 + 3.0) * 0.15; }
float star(vec2 p, float r) { p = abs(p); return smoothstep(r, r * 0.6, pow(p.x, 0.5) * sqrt(r) + pow(p.y, 0.5) * sqrt(r) - 0.0); }
// uneven wedges running out from the centre
float rays(vec2 p, float n, float seed, float hole) {
	float a = atan(p.y, p.x) / 6.28318 * n, i = floor(a), h = hash(vec2(mod(i, n), seed));
	float w = 0.10 + 0.55 * h * h, from = hole * (0.75 + 0.9 * hash(vec2(mod(i, n), seed + 3.0)));
	float r = length(p); float edge = w * clamp((r - from) * 1.6, 0.0, 1.0);
	return step(abs(fract(a) - 0.5) * 2.0, edge);
}

void fragment() {
	vec2 uv = UV, p = (uv - centre) * vec2(aspect, 1.0);
	float tick = floor(TIME * 7.0);
	vec3 c = vec3(1.0);
	if (kind == 1) {
		c = mix(vec3(0.97), vec3(0.80, 0.84, 0.90), smoothstep(0.2, 1.1, length(p)));
		c = mix(c, vec3(0.05), rays(p, 150.0, tick, 0.30));
	} else if (kind == 2) {
		c = mix(vec3(0.93, 0.16, 0.10), vec3(0.28, 0.015, 0.03), smoothstep(-0.55, 0.75, -p.y * 0.4 + length(p) * 0.6 + (fbm(p * vec2(1.5, 5.0)) - 0.5) * 0.7));
		c = mix(c, vec3(0.13, 0.0, 0.015), rays(p, 120.0, tick, 0.42) * 0.75);
	} else if (kind == 3) {
		c = mix(vec3(0.40, 0.41, 0.52), vec3(0.055, 0.05, 0.10), smoothstep(-0.5, 0.45, -p.y + (fbm(vec2(p.x * 9.0, p.y * 0.7)) - 0.5) * 0.9));
		float a = hash(vec2(floor(uv.x * 90.0), 2.0)); c *= 1.0 - 0.55 * step(0.72, a) * smoothstep(0.15 + a * 0.7, 0.0, uv.y);
	} else if (kind == 4) {
		c = mix(vec3(1.0, 0.80, 0.88), vec3(1.0, 0.95, 0.90), uv.y);
		for (int i = 0; i < 16; i++) { vec2 h = vec2(hash(vec2(float(i), 1.0)), hash(vec2(float(i), 2.0))); h.y = fract(h.y + TIME * 0.03);
			vec2 q = (uv - h) * vec2(aspect, 1.0); float r = 0.03 + 0.07 * hash(vec2(float(i), 3.0));
			if (i < 8) c = mix(c, vec3(1.0, 0.99, 0.97), 0.65 * smoothstep(r, r * 0.92, length(q)));
			else { float t = atan(q.y, q.x) + float(i); float f = r * 0.62 * (0.72 + 0.28 * abs(cos(t * 2.5))); c = mix(c, vec3(0.98, 0.47, 0.62), smoothstep(f, f * 0.94, length(q))); c = mix(c, vec3(1.0, 0.86, 0.4), smoothstep(r * 0.17, r * 0.15, length(q))); } }
	} else if (kind == 5) {
		float f = fbm(vec2(p.x * 3.2, p.y * 1.5 + TIME * 1.3)) + fbm(vec2(p.x * 7.0 + 4.0, p.y * 2.6 + TIME * 2.1)) * 0.4; float h = f + (uv.y - 0.62) * 1.5;
		c = vec3(0.20, 0.03, 0.05); c = mix(c, vec3(0.80, 0.13, 0.05), step(0.36, h)); c = mix(c, vec3(0.99, 0.50, 0.07), step(0.60, h)); c = mix(c, vec3(1.0, 0.87, 0.36), step(0.88, h));
	} else if (kind == 6) {
		c = mix(vec3(1.0, 0.90, 0.42), vec3(0.98, 0.66, 0.10), length(p)); c = mix(c, vec3(1.0, 0.97, 0.72), rays(p, 26.0, 4.0, 0.05) * 0.55);
		for (int i = 0; i < 16; i++) { vec2 h = vec2(hash(vec2(float(i), 5.0)), hash(vec2(float(i), 6.0))); h.y = fract(h.y + TIME * (0.22 + 0.2 * h.x)); vec2 q = (uv - h) * vec2(aspect, 1.0);
			float s = abs(sin(TIME * 2.2 + float(i))) * 0.8 + 0.2; q.x /= s; float r = 0.028 + 0.022 * h.x; float d = length(q);
			c = mix(c, vec3(0.62, 0.36, 0.03), smoothstep(r, r * 0.95, d)); c = mix(c, vec3(1.0, 0.83, 0.22), smoothstep(r * 0.88, r * 0.83, d)); c = mix(c, vec3(0.86, 0.58, 0.08), smoothstep(r * 0.55, r * 0.5, d) - smoothstep(r * 0.42, r * 0.37, d)); }
	} else if (kind == 7) {
		c = mix(vec3(0.03, 0.17, 0.36), vec3(0.02, 0.34, 0.42), uv.y); vec2 g = p * 14.0; vec2 l = abs(fract(g - 0.5) - 0.5) / fwidth(g); vec2 l2 = abs(fract(g / 5.0 - 0.5) - 0.5) / fwidth(g / 5.0);
		c += vec3(0.06, 0.32, 0.30) * (1.0 - min(min(l.x, l.y), 1.0)); c += vec3(0.20, 0.75, 0.60) * (1.0 - min(min(l2.x, l2.y) / 1.5, 1.0)); c += vec3(0.10, 0.5, 0.42) * smoothstep(0.02, 0.0, abs(fract(p.x + p.y * 0.4 - TIME * 0.25) - 0.5)) * 0.6;
	} else if (kind == 8) {
		c = mix(vec3(0.99, 0.985, 0.96), vec3(0.80, 0.86, 0.92), uv.y); vec2 g = (mat2(vec2(0.707, 0.707), vec2(-0.707, 0.707)) * p) * 46.0; float r = 0.42 * smoothstep(0.25, 1.0, uv.y);
		c = mix(c, vec3(0.62, 0.71, 0.82), smoothstep(r, r - 0.08, length(fract(g) - 0.5)));
	} else {
		c = mix(vec3(0.55, 0.36, 0.85), vec3(0.14, 0.10, 0.36), length(p)); 
		for (int i = 0; i < 18; i++) { vec2 h = vec2(hash(vec2(float(i), 8.0)), hash(vec2(float(i), 9.0))); vec2 q = abs((uv - h) * vec2(aspect, 1.0)); float s = (0.02 + 0.05 * h.x) * (0.6 + 0.4 * sin(TIME * 3.0 + float(i) * 2.0)); c = mix(c, vec3(1.0, 0.95, 1.0), smoothstep(s, s * 0.85, q.x + q.y + 6.0 * q.x * q.y / s)); }
	}
	ALBEDO = pow(c, vec3(2.2));
}
