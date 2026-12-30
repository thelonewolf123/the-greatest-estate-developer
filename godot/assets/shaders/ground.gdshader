shader_type spatial;
render_mode ambient_light_disabled, fog_disabled;
// The open land. Corner weights say what grows or lies where:
//   COLOR   forest floor, bare soil, trodden path, sand      CUSTOM0  rock, snow
// and whatever is left over is meadow. Only the two strongest are read per pixel.
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
#include "ground.gdshaderinc"
uniform sampler2D height_map : filter_linear, repeat_disable;
uniform float half_size = 600.0;
uniform float grid_step = 2.0;
uniform float grid_size = 601.0;
uniform sampler2D town_sky : filter_linear, repeat_disable, hint_default_white;      // how much sky the houses leave open
uniform sampler2D roads : filter_linear, repeat_disable, hint_default_white;         // metres / 8 from the middle of a country road
uniform float tide = -1.2;                 // water level: the shore stays dark and wet

varying vec4 w0;
varying vec4 w1;
varying vec3 at;
varying float open_sky;

float lay(vec2 p) { return textureLod(height_map, ((p + half_size) / grid_step + 0.5) / grid_size, 0.0).r; }

void vertex() {
	w0 = COLOR;
	w1 = CUSTOM0;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Hollows and the feet of slopes see less sky.
	float shut = 0.0;
	for (int i = 0; i < 6; i++) {
		float a = float(i) * 1.0472;
		vec2 d = vec2(cos(a), sin(a));
		shut += clamp((lay(at.xz + d * 7.0) - at.y) / 7.0, 0.0, 1.6) + clamp((lay(at.xz + d * 26.0) - at.y) / 26.0, 0.0, 1.6);
	}
	open_sky = clamp(1.04 - shut * 0.085, 0.35, 1.0);
}

const float METRES[7] = {3.0, 3.0, 3.0, 3.0, 3.0, 5.0, 4.0};       // meadow, forest, soil, path, sand, rock, snow
const float LAYER[7] = {14.0, 15.0, 17.0, 10.0, 16.0, 13.0, 16.0};

void read(int k, vec2 p, vec2 dx, vec2 dy, float far, out vec3 c, out vec4 r) {
	float s = 1.0 / METRES[k];
	c = textureGrad(skins, vec3(p * s, LAYER[k]), dx * s, dy * s).rgb;
	r = textureGrad(reliefs, vec3(p * s, LAYER[k]), dx * s, dy * s);
	if (far > 0.0) {                      // the same picture, larger and turned, hides the repeats
		vec2 q = mat2(vec2(0.83, 0.56), vec2(-0.56, 0.83)) * p * 0.173 + 3.7, qx = mat2(vec2(0.83, 0.56), vec2(-0.56, 0.83)) * dx * 0.173, qy = mat2(vec2(0.83, 0.56), vec2(-0.56, 0.83)) * dy * 0.173;
		c = mix(c, textureGrad(skins, vec3(q * s, LAYER[k]), qx * s, qy * s).rgb, far * 0.6);
	}
}

// Rock in one direction, at three sizes: buttresses, blocks, and close by the grain. b is how it leans.
void rock_side(vec2 p, vec2 dx, vec2 dy, float close, out vec3 c, out vec4 r) {
	const mat2 T = mat2(vec2(0.83, 0.56), vec2(-0.56, 0.83));
	vec2 m = T * p / 13.0 + 0.37, mx = T * dx / 13.0, my = T * dy / 13.0;
	vec4 mid = textureGrad(reliefs, vec3(m, 13.0), mx, my);
	vec4 wide = textureGrad(reliefs, vec3(p / 37.0 + 0.3, 13.0), dx / 37.0, dy / 37.0);
	c = lin(textureGrad(skins, vec3(m, 13.0), mx, my).rgb) * 0.55 + lin(textureGrad(skins, vec3(p / 37.0 + 0.3, 13.0), dx / 37.0, dy / 37.0).rgb) * 0.45;
	vec2 b = (wide.xy - 0.5) * 0.50 + ((mid.xy - 0.5) * T) * 0.40;
	r = vec4(0.0, 0.0, mid.z, 0.35 + 0.65 * wide.w * mid.w);
	if (close > 0.0) {
		float full = min(close, 1.0);
		vec4 near = textureGrad(reliefs, vec3(p / 5.0, 13.0), dx / 5.0, dy / 5.0);
		c = mix(c, lin(textureGrad(skins, vec3(p / 5.0, 13.0), dx / 5.0, dy / 5.0).rgb), full * 0.6);
		b += (near.xy - 0.5) * 0.42 * full;
		r.w *= mix(1.0, near.w, full * 0.8);
		r.z = mix(r.z, near.z, full);
		if (close > 1.0) {                    // underfoot: the grain itself
			vec2 g = T * p / 1.7 + 0.61, gx = T * dx / 1.7, gy = T * dy / 1.7;
			vec4 grain = textureGrad(reliefs, vec3(g, 13.0), gx, gy);
			vec3 speckled = lin(textureGrad(skins, vec3(g, 13.0), gx, gy).rgb);
			float k = min(close - 1.0, 1.0);
			c *= mix(vec3(1.0), clamp(speckled / 0.155, 0.35, 1.9), 0.55 * k);
			b += ((grain.xy - 0.5) * T) * 0.36 * k;
			r.w *= mix(1.0, grain.w, 0.7 * k);
		}
	}
	r.xy = clamp(b + 0.5, 0.05, 0.95);
}

// Rock is laid on from the two sides it faces most, so that it never stretches, whichever way the ground leans.
void rock(vec3 up, vec3 pos, vec3 n, float away, out vec3 c, out vec4 r, out vec3 nn) {
	vec3 q = normalize(abs(up) * vec3(1.0, 0.66, 1.0)), ax = dFdx(at), ay = dFdy(at);      // from the side while it can: beds of rock lie level, they don't run downhill
	float close = 2.0 - smoothstep(9.0, 22.0, away) - smoothstep(28.0, 75.0, away);     // 2 underfoot, 1 across the road, 0 far off
	int first = q.x > q.y ? (q.x > q.z ? 0 : 2) : (q.y > q.z ? 1 : 2);
	int last = q.x < q.y ? (q.x < q.z ? 0 : 2) : (q.y < q.z ? 1 : 2);
	int second = 3 - first - last;
	vec2 w = q[second] < 0.5 ? vec2(1.0, 0.0) : pow(clamp((vec2(q[first], q[second]) - 0.5) / 0.5, 0.0, 1.0), vec2(2.0));
	w /= w.x + w.y;
	vec2 p1 = first == 0 ? vec2(at.z, -at.y) : first == 1 ? at.xz : vec2(at.x, -at.y);
	rock_side(p1, first == 0 ? vec2(ax.z, -ax.y) : first == 1 ? ax.xz : vec2(ax.x, -ax.y), first == 0 ? vec2(ay.z, -ay.y) : first == 1 ? ay.xz : vec2(ay.x, -ay.y), close, c, r);
	nn = bump(n, pos, p1, r.xy * 2.0 - 1.0);
	if (w.y > 0.02) {
		vec2 p2 = second == 0 ? vec2(at.z, -at.y) : second == 1 ? at.xz : vec2(at.x, -at.y);
		vec3 c2; vec4 r2;
		rock_side(p2 + 11.3, second == 0 ? vec2(ax.z, -ax.y) : second == 1 ? ax.xz : vec2(ax.x, -ax.y), second == 0 ? vec2(ay.z, -ay.y) : second == 1 ? ay.xz : vec2(ay.x, -ay.y), close, c2, r2);
		nn = normalize(nn * w.x + bump(n, pos, p2, r2.xy * 2.0 - 1.0) * w.y);
		c = c * w.x + c2 * w.y;
		r = r * w.x + r2 * w.y;
	}
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 up = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	float away = length(VERTEX);
	vec4 broad = texture(clouds_, at.xz / 400.0), near_ = texture(clouds_, at.xz / 70.0), fine = texture(clouds_, at.zx / 11.0);
	float n1 = near_.b * 0.45 + fine.r * 0.55;
	float steep = 1.0 - up.y;
	float w[7];
	w[1] = w0.r; w[2] = w0.g; w[3] = w0.b; w[4] = w0.a; w[5] = w1.r; w[6] = w1.g;
	w[0] = max(1.0 - w0.r - w0.g - w0.b - w0.a - w1.r - w1.g, 0.0);
	// Earth and rock break through where it is steep, snow slides off.
	float crag = smoothstep(0.16, 0.34, steep + (n1 - 0.5) * 0.16);
	w[5] = mix(w[5], 1.0, crag); w[0] *= 1.0 - crag; w[1] *= 1.0 - crag; w[2] *= 1.0 - crag; w[4] *= 1.0 - crag;
	float slide = smoothstep(0.24, 0.40, steep + (n1 - 0.5) * 0.30);
	w[5] += w[6] * slide; w[6] *= 1.0 - slide;
	// Between the houses the bare earth is trodden hard, with a little straw and grit in it.
	vec2 tq = (at.xz + vec2(112.0, 148.0)) / 256.0;
	bool town = all(greaterThan(tq, vec2(0.002))) && all(lessThan(tq, vec2(0.998)));
	float trod = town ? w[2] * (0.45 + 0.5 * smoothstep(0.25, 0.75, near_.g * 0.4 + fine.a * 0.6)) : 0.0;
	w[3] += trod; w[2] -= trod;
	// Country roads: a mane of grass, two ruts worn by carts, a ragged verge.
	float mid = texture(roads, (at.xz + 600.5) / 1201.0).r * 7.97;
	float rut = 0.0;
	vec2 sides = vec2(0.0);                   // which way the ruts' sides lean
	if (mid < 7.0 && steep < 0.34) {
		float ragged = (near_.g - 0.5) * 1.5 + (fine.b - 0.5) * 0.9;
		float road = 1.0 - smoothstep(2.35, 3.35, mid + ragged);
		float verge = (1.0 - smoothstep(3.0, 4.6, mid + ragged * 1.4)) * 0.45;
		float mane = smoothstep(0.50, 0.10, mid + (fine.g - 0.5) * 0.9 + (n1 - 0.5) * 0.4) * smoothstep(0.30, 0.55, near_.a * 0.5 + fine.r * 0.5);
		road *= 1.0 - 0.62 * mane;
		for (int i = 0; i < 7; i++) if (i != 3) w[i] *= 1.0 - max(road, verge * (i == 2 ? 0.0 : 1.0));
		w[2] += max(verge - road, 0.0); w[3] = max(w[3], road);
		w[0] += road < 0.5 ? mane * 0.55 : 0.0;
		float wander = (fine.a - 0.5) * 0.18 + (near_.r - 0.5) * 0.5;
		vec2 in_ = vec2((mid - 0.86 + wander) / 0.17, (mid - 1.32 + wander * 1.6) / 0.13);
		vec2 deep = exp(-in_ * in_) * vec2(1.0, 0.6 * smoothstep(0.4, 0.6, near_.b)) * road * (1.0 - smoothstep(26.0, 60.0, away)) * smoothstep(0.22, 0.42, fine.r * 0.4 + near_.b * 0.6);
		rut = min(deep.x + deep.y, 1.0);
		if (rut > 0.01) {
			vec2 q = (at.xz + 600.5) / 1201.0; float e = 0.6 / 1201.0;
			vec2 out_ = vec2(texture(roads, q + vec2(e, 0.0)).r - texture(roads, q - vec2(e, 0.0)).r, texture(roads, q + vec2(0.0, e)).r - texture(roads, q - vec2(0.0, e)).r);
			sides = out_ / max(length(out_), 0.01) * dot(deep, in_ / vec2(0.17, 0.13)) * 0.085;
		}
	}
	// Leaf litter thins to grass in glades; some earth shows in the meadow.
	w[2] += w[0] * 0.55 * smoothstep(0.62, 0.78, near_.a * 0.6 + fine.g * 0.4);
	float litter = smoothstep(0.36, 0.62, near_.g * 0.55 + n1 * 0.45);
	w[0] += w[1] * 0.75 * (1.0 - litter); w[1] *= 0.35 + 0.65 * litter;
	int a = 0, b = 0; float wa = -1.0, wb = -1.0;
	for (int i = 0; i < 7; i++) {
		float v = w[i] * (0.80 + 0.40 * fine[i & 3]) + (w[i] > 0.02 ? (n1 - 0.5) * 0.22 * float((i & 1) * 2 - 1) : -1.0);
		if (v > wa) { wb = wa; b = a; wa = v; a = i; } else if (v > wb) { wb = v; b = i; }
	}
	float far = smoothstep(9.0, 60.0, away);
	vec2 p = at.xz;
	vec2 dx = dFdx(at.xz), dy = dFdy(at.xz);
	vec3 lie = cross(dFdy(at), dFdx(at));       // how the land really lies here: its smoothed normal can be far off at the lip of a bank
	lie = normalize(lie * sign(lie.y) / max(length(lie), 1e-9) * 1.2 + up);
	vec3 q = abs(lie);
	if (max(q.x, q.z) > q.y) {
		vec3 ax = dFdx(at), ay = dFdy(at);
		bool east = q.x > q.z;
		p = east ? vec2(at.z, -at.y) : vec2(at.x, -at.y);
		dx = east ? vec2(ax.z, -ax.y) : vec2(ax.x, -ax.y); dy = east ? vec2(ay.z, -ay.y) : vec2(ay.x, -ay.y);
	}
	vec3 green = meadow(broad, near_);
	float calm = 1.0 - smoothstep(30.0, 140.0, away) * 0.75;
	vec3 rc = vec3(0.0), rn = n; vec4 rr = vec4(0.5, 0.5, 0.9, 1.0);
	if (a == 5 || (b == 5 && wb > -0.5)) {    // cliffs: broad beds, runs of damp, turf on the ledges
		rock(lie, VERTEX, n, away, rc, rr, rn);
		float bed = texture(clouds_, vec2(broad.b * 0.35 + 0.3, at.y / 38.0 + near_.r * 0.16)).g;
		float run = texture(clouds_, vec2((q.x > q.z ? at.z : at.x) / 17.0 + near_.g * 0.12, at.y / 95.0)).r;
		rc *= (0.66 + 0.55 * bed) * mix(vec3(1.0), vec3(1.10, 1.0, 0.88), broad.a) * mix(vec3(1.10), vec3(0.62, 0.60, 0.58), smoothstep(0.50, 0.74, run) * (1.0 - up.y));
		float ledge = smoothstep(0.80, 0.93, up.y + (n1 - 0.5) * 0.25) * (1.0 - smoothstep(38.0, 62.0, at.y + n1 * 14.0));
		rc = mix(rc, vec3(0.075, 0.085, 0.030) * green, ledge * 0.8);
	}
	vec3 c = rc; vec4 r = rr;
	vec3 lean = rn;
	if (a != 5) {
		read(a, p, dx, dy, far, c, r);
		c = lin(c);
		if (a == 0) c *= green; else if (a == 6) { c = vec3(0.70, 0.74, 0.80) * (0.9 + 0.2 * n1); r = mix(r, vec4(0.5, 0.5, 0.7, 1.0), 0.75); }
		lean = bump(n, VERTEX, p, (r.xy * 2.0 - 1.0) * calm);
	}
	if (wb > -0.5 && b != a) {
		vec3 c2 = rc, lean2 = rn; vec4 r2 = rr;
		if (b != 5) {
			read(b, p, dx, dy, far, c2, r2);
			c2 = lin(c2);
			if (b == 0) c2 *= green; else if (b == 6) { c2 = vec3(0.70, 0.74, 0.80); r2 = mix(r2, vec4(0.5, 0.5, 0.7, 1.0), 0.75); }
			lean2 = bump(n, VERTEX, p, (r2.xy * 2.0 - 1.0) * calm);
		}
		float soft = a + b == 5 ? 0.42 : mid < 5.0 ? 0.24 : 0.10;                 // bare earth and trodden path are one thing, wearing into each other
		float t = smoothstep(-soft, soft, (wb - wa) * 0.9 + (r2.w - r.w) * 0.16 + 0.02);
		c = mix(c, c2, t); r = mix(r, r2, t); lean = normalize(mix(lean, lean2, t));
		if (t > 0.5) a = b;
	}
	if (a == 3) { c = c * vec3(1.62, 1.42, 1.22) + vec3(0.016, 0.012, 0.007); r.w = mix(r.w, 0.8, 0.5); }          // trodden ground is dusty and pale
	if (a == 2) c = c * 1.45 + vec3(0.010, 0.007, 0.004);
	n = lean;
	if (rut > 0.01) {                         // pressed in, darker and damper
		n = normalize(n + (VIEW_MATRIX * vec4(sides.x, 0.0, sides.y, 0.0)).xyz);
		c *= 1.0 - 0.32 * rut;
	}
	c *= 0.84 + 0.32 * near_.a;
	float rough = mix(r.z, 0.92, 0.4);
	float shore = 1.0 - smoothstep(0.15, 0.9, at.y - tide + (n1 - 0.5) * 0.35);
	float rain = air_more.y * smoothstep(0.3, 0.8, up.y);
	float puddle = rain * smoothstep(0.56, 0.62, near_.r * 0.6 + fine.b * 0.4 + 0.16 * rut) * smoothstep(0.965, 0.99, up.y) * float(a == 2 || a == 3);
	float wet = max(shore, rain * 0.75);
	c *= 1.0 - 0.45 * wet;
	rough = mix(rough, 0.42, wet * 0.8);
	c = mix(c, c * 0.45, puddle); rough = mix(rough, 0.06, puddle); n = normalize(mix(n, normalize(NORMAL), puddle));
	float walls = town ? texture(town_sky, tq).r : 1.0;
	NORMAL = n;
	Lit o = estate(c, n, rough, 0.0, clamp(open_sky * walls * mix(1.0, r.w * 1.15, 0.7), 0.0, 1.0), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
