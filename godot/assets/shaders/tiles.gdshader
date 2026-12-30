shader_type spatial;
render_mode ambient_light_disabled, fog_disabled;
// Lays a roof slope tile by tile. The mesh is one tile; which tile it is comes from
// INSTANCE_ID, so a roof of three thousand costs nothing to store or load.
//   VERTEX.x  -1, 0, 1 across the tile      VERTEX.y  -1 head, 1 tail      VERTEX.z  1 top face, 0 under the tail
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
uniform vec3 ridge_a;          // ridge from a ..
uniform vec3 ridge_b;          // .. to b
uniform vec3 down;             // from the ridge to the eave
uniform vec4 lay;              // rows, tiles in a row, sag, seed
uniform vec4 make;             // thickness, cup, skin, brightness
uniform vec2 hip;              // half length at the ridge, growth per metre down (0 0 = a plain slope)
uniform vec3 roof_wash : source_color = vec3(1.0);

varying flat float layer;
varying vec3 tint;
varying float moss;
varying vec3 at;

float h1(float n) { return fract(sin(n * 12.9898 + 4.1414) * 43758.5453); }

void vertex() {
	float rows = lay.x, cols = lay.y;
	float id = float(INSTANCE_ID);
	float row = floor(id / (cols + 1.0)), col = id - row * (cols + 1.0);
	float len = length(ridge_b - ridge_a), run = length(down);
	vec3 u = (ridge_b - ridge_a) / len, v = down / run, n = cross(v, u);
	float hand = sign(n.y);                 // mirror the tile on slopes that run the other way
	n *= hand;
	vec3 c = vec3(VERTEX.x * hand, VERTEX.yz);
	float w = len / cols, lap = run / rows;
	float key = id + lay.w * 91.7;
	float r1 = h1(key), r2 = h1(key + 0.37), r3 = h1(key + 0.71), r4 = h1(key + 0.93);
	float x0 = max((col - mod(row, 2.0) * 0.5) * w, 0.0), x1 = min((col + 1.0 - mod(row, 2.0) * 0.5) * w, len);
	float tail = min((row + 1.0) * lap, run + 0.05), head = max(tail - lap * 1.28, 0.0);
	float slip = step(0.984, r1) * (0.02 + 0.08 * r2) + (r3 - 0.5) * 0.018;
	float turn = (r2 - 0.5) * 0.045 + step(0.984, r1) * (r4 - 0.5) * 0.25;
	float cx = 0.5 * (x0 + x1), cy = 0.5 * (head + tail) + slip;
	vec2 half_ = vec2(0.5 * (x1 - x0) - 0.0035, 0.5 * (tail - head));
	vec2 e = c.xy * half_;
	vec2 p = vec2(cx + e.x * cos(turn) - e.y * sin(turn), max(cy + e.x * sin(turn) + e.y * cos(turn), 0.0));
	float lift = r3 * 0.011;
	float up = mix(make.x + lift + 0.012, 0.004 + lift * 0.3 + make.x, step(0.0, c.y));
	up = mix(0.004 + lift * 0.3, up, c.z) + make.y * (1.0 - abs(c.x)) * mix(0.5, 1.0, c.z);
	float dip = -lay.z * sin(clamp(p.x / len, 0.0, 1.0) * 3.14159) * (1.0 - 0.35 * p.y / run)
		+ 0.020 * sin(p.x * 1.7 + lay.w) * sin(p.y * 1.3 + lay.w * 2.0) + 0.012 * sin(p.x * 4.1 + p.y * 2.3 + lay.w);
	vec3 q = ridge_a + u * p.x + v * p.y + n * (up + dip);
	bool out_ = x1 - x0 < 0.03 || row >= rows || r4 < 0.004;
	if (hip.y > 0.0) out_ = out_ || abs(cx - len * 0.5) > hip.x + hip.y * cy + 0.06;
	if (out_) q = ridge_a - n * 0.03;
	VERTEX = q;
	NORMAL = normalize(n + u * UV2.x * hand * 0.22 + v * UV2.y * 40.0);     // UV2: which way this corner leans; the tail's edge looks down the roof
	UV = vec2(r2 * 5.0 + UV.x * half_.x * 2.0, r4 * 5.0 + UV.y * half_.y * 2.0);
	float old = step(0.95, r2);
	float bright = make.w * (0.72 + 0.56 * r1);
	tint = vec3(bright) * (1.0 + vec3(0.07, 0.0, -0.07) * (r3 * 2.0 - 1.0)) * mix(vec3(1.0), vec3(1.2, 1.0, 0.8), old);
	moss = clamp(0.10 + 0.35 * r4 + 0.4 * pow(p.y / run, 3.0), 0.0, 1.0);
	layer = make.z;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 colour; vec4 relief;
	skin(UV, layer, colour, relief);
	n = bump(n, VERTEX, UV, relief.xy);
	float big = cloud(at.xz * 0.5) * 0.6 + cloud(at.xz * 1.9 + 9.0) * 0.4;
	vec3 albedo = lin(colour) * tint * lin(roof_wash) * (0.78 + 0.44 * big);
	float green = moss * smoothstep(0.40, 0.72, big + moss * 0.35 - relief.w * 0.15 + 0.1);
	albedo = mix(albedo, vec3(0.052, 0.060, 0.022) * (0.6 + big), green * 0.8);
	float rough = mix(relief.z, 0.97, green);
	float wet = air_more.y * 0.9;
	albedo *= 1.0 - 0.42 * wet;
	rough = mix(rough, 0.25, wet * 0.8);
	NORMAL = n;
	Lit o = estate(albedo, n, rough, 0.0, clamp(relief.w * 0.6 + 0.4, 0.0, 1.0), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
