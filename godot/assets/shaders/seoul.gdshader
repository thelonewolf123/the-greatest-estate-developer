shader_type spatial;
render_mode unshaded, fog_disabled;
// Kim Suho's room. asset-src/realism/seoul.py worked the light out beforehand; this adds the
// surfaces (papers, boards, cloth), what shines on them, and lets the monitor, the phone and
// the storm outside flicker. Nothing here reads the estate's sky or sun.

#include "res://assets/shaders/estate_skin.gdshaderinc"
uniform sampler2D prints : filter_linear_mipmap_anisotropic;
uniform sampler2D city : filter_linear_mipmap;
uniform float lamp = 1.0;
uniform float monitor = 1.0;
uniform float phone = 1.0;
uniform float sky = 1.0;               // the window; a far flash of lightning lifts it
uniform float exposure = 1.0;

varying vec3 at;
varying vec3 face;
varying vec4 warm;                     // lamp and corridor, monitor
varying vec4 cold;                     // phone, roughness, window
varying flat float what;

const vec3 MONITOR = vec3(0.78, 0.90, 1.12);
const vec3 PHONE = vec3(0.88, 1.02, 1.26);
const vec3 NIGHT = vec3(0.84, 0.96, 1.22);

void vertex() {
	at = VERTEX;
	face = NORMAL;
	warm = CUSTOM0;
	cold = CUSTOM1;
	what = round(COLOR.a * 255.0);
}

vec3 line(vec3 c) { return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045))); }
vec3 screen_of(vec3 c) { c = max(c, vec3(0.0)); return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308))); }
vec3 film(vec3 x) {
	float l = dot(x, vec3(0.2126, 0.7152, 0.0722));
	x = mix(x, vec3(l), 0.04 + 0.20 * smoothstep(1.5, 9.0, l));
	return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float cloud(vec2 p) { return noise(p) * 0.5 + noise(p * 2.1 + 7.0) * 0.27 + noise(p * 4.3 + 3.0) * 0.15 + noise(p * 8.7) * 0.08; }

// How much of an upright pane (z = depth, middle, half size) a mirror ray meets.
float pane(vec3 r, float z, vec2 mid, vec2 half_size, float soft, out vec2 uv) {
	float t = (z - at.z) / r.z;
	vec2 q = (at + r * t).xy - mid;
	uv = q / (half_size * 2.0) + 0.5;
	if (t <= 0.0) return 0.0;
	float s = 0.004 + soft * t;
	vec2 e = smoothstep(half_size + s, half_size - s, abs(q));
	return e.x * e.y * min(1.0, half_size.x / s) * min(1.0, half_size.y / s);
}

void fragment() {
	vec3 tint = COLOR.rgb * COLOR.rgb * 4.0;
	vec3 colour = tint;
	float rough = cold.y;
	float metal = 0.0;
	vec3 n = normalize(NORMAL);
	vec3 flat_n = n;
	vec3 glow = vec3(0.0);
	float pits = 1.0;
	if (what < 99.0) {                                   // wood, cloth, leather: the estate's own pictures
		vec4 rel;
		vec3 c;
		skin(UV, what, c, rel);
		colour = tint * line(c);
		rough = clamp(rel.z, 0.2, 1.0);
		if (what < 5.0) rough = mix(0.30, 0.62, smoothstep(0.35, 0.65, cloud(at.xz * 3.1)));      // the floor's varnish has gone where he walks
		pits = rel.w;
		n = bump(n, VERTEX, UV, rel.xy * (what < 5.0 ? 0.5 : 0.9));
	} else if (what < 100.5) {                           // wallpaper
		vec2 p = UV;
		float h = at.y;
		float roll = p.x / 0.53;
		float seam = abs(fract(roll) - 0.5);
		vec2 g = p * 12.5;
		vec2 id = floor(g);
		vec2 q = fract(g) - 0.5;
		q = mod(id.x + id.y, 2.0) < 0.5 ? q : vec2(-q.y, q.x);
		float a = atan(q.y, q.x), d = length(q);
		float leaf = smoothstep(0.05, -0.03, abs(d - 0.21 - 0.11 * cos(a * 3.0 + 0.6)) - 0.020) * step(d, 0.46);
		float weave = noise(p * vec2(620.0, 90.0)) * 0.5 + noise(p * vec2(90.0, 620.0)) * 0.5;
		float old = cloud(p * 1.3 + 4.0);
		float high = smoothstep(1.2, 2.45, h);
		colour *= mix(vec3(1.0), vec3(1.10, 1.06, 0.98), leaf * 0.75) * (0.93 + 0.14 * weave);
		colour *= mix(vec3(1.0), vec3(0.93, 0.80, 0.56), clamp(0.22 + 0.55 * high + (old - 0.5) * 1.3, 0.0, 1.0));      // yellowed, most of all under the ceiling
		colour *= 1.0 - 0.16 * smoothstep(0.497, 0.5, seam) - 0.05 * smoothstep(0.485, 0.5, seam);
		// damp: a tide mark over the left wall, spots of mould in the corner by the window
		vec2 s = at.zy - vec2(-1.35, 2.22);
		float wet = length(s * vec2(1.0, 1.35)) + (cloud(at.zy * 5.0) - 0.5) * 0.30;
		if (at.x < -1.5) colour *= mix(vec3(1.0), vec3(0.84, 0.72, 0.52), smoothstep(0.46, 0.40, wet) * 0.55 + smoothstep(0.045, 0.0, abs(wet - 0.44)) * 0.45);
		float corner = min(length(vec2(at.x + 1.6, at.z + 2.1)), length(vec2(at.x - 1.6, at.z + 2.1)));
		float mould = smoothstep(0.66, 0.80, noise(p * 46.0) * 0.55 + cloud(p * 9.0) * 0.55) * smoothstep(0.55, 0.05, corner) * (smoothstep(0.7, 0.0, h) + smoothstep(1.9, 2.4, h));
		colour = mix(colour, vec3(0.045, 0.050, 0.040), clamp(mould * 1.3, 0.0, 0.8));
		colour *= 1.0 - 0.32 * smoothstep(0.35, 0.09, h) * (0.4 + old);                          // scuffs above the skirting
		colour *= 1.0 - 0.20 * smoothstep(0.62, 0.5, abs(at.z - 0.75)) * smoothstep(0.30, 0.0, abs(h - 0.86)) * step(at.x, -1.5) * old * 1.6;   // where his back leans
		n = bump(n, VERTEX, p, vec2(noise(p * vec2(300.0, 60.0)) - 0.5, noise(p * vec2(60.0, 300.0)) - 0.5) * 0.16 + vec2(leaf - 0.3) * 0.05);
		rough = 0.72 - 0.16 * leaf;
	} else if (what < 101.5) {                           // plastic, paint, paper edges
		float dust = noise(at.xz * 70.0 + at.y * 30.0);
		rough = clamp(rough + (dust - 0.5) * 0.14, 0.08, 1.0);
		colour = colour * (0.94 + 0.10 * cloud(at.xy * 24.0 + at.z * 31.0)) + vec3(0.010) * smoothstep(0.55, 0.9, face.y) * dust;
	} else if (what < 102.5) {
		metal = 0.85;
		rough = clamp(rough + (noise(at.xy * 90.0 + at.z * 60.0) - 0.5) * 0.12, 0.1, 1.0);
	} else if (what < 103.5) {
		colour = tint * line(texture(prints, UV).rgb) * (0.96 + 0.06 * noise(at.xy * 300.0 + at.z * 210.0));
	} else if (what < 104.5) {
		glow = tint * 9.0 * (tint.r > tint.b * 1.02 && tint.g > 0.3 ? lamp : 1.0);
		colour = vec3(0.0);
	} else if (what < 105.5) {
		float edge = 0.86 + 0.14 * clamp(dot(n, VIEW) * 1.4, 0.0, 1.0);
		glow = line(texture(prints, UV).rgb) * vec3(0.95, 1.0, 1.10) * 1.55 * monitor * edge + vec3(0.004, 0.005, 0.007) * monitor;
		colour = vec3(0.004);
		rough = 0.22;
	} else if (what < 106.5) {                           // a page of the last chapter, too small to read
		vec2 p = UV;
		float row = p.y * 40.0;
		float text = step(0.09, p.y) * step(p.y, 0.95) * step(0.10, p.x) * step(p.x, 0.62 + 0.30 * hash(vec2(floor(row), 3.0))) * smoothstep(0.30, 0.36, fract(row)) * smoothstep(0.78, 0.72, fract(row)) * step(0.25, hash(vec2(floor(p.x * 34.0), floor(row)))) * step(0.22, hash(vec2(floor(row), 9.0)));
		glow = mix(vec3(0.94, 0.95, 0.98), vec3(0.16), text * 0.85) * PHONE * 1.5 * phone;
		colour = vec3(0.004);
		rough = 0.12;
	} else if (what < 107.5) {                           // ceiling
		float old = cloud(at.xz * 1.6);
		vec2 g = fract(at.xz / 0.53);
		colour *= mix(vec3(1.0), vec3(0.90, 0.78, 0.56), clamp(old * 0.9 - 0.1, 0.0, 1.0)) * (0.95 + 0.08 * noise(at.xz * 260.0));
		float wet = length(at.xz - vec2(-1.25, -1.45)) + (cloud(at.xz * 5.0) - 0.5) * 0.34;
		colour *= mix(vec3(1.0), vec3(0.80, 0.66, 0.46), smoothstep(0.52, 0.45, wet) * 0.5 + smoothstep(0.05, 0.0, abs(wet - 0.49)) * 0.5);
		colour *= 1.0 - 0.12 * smoothstep(0.492, 0.5, abs(g.x - 0.5));
		n = bump(n, VERTEX, at.xz, vec2(noise(at.xz * 190.0) - 0.5, noise(at.zx * 190.0) - 0.5) * 0.22);
		rough = 0.95;
	} else {                                             // printed boards: the desk, the door
		if (at.z < 0.0) {
			float speck = hash(floor(UV * 900.0));
			colour *= 0.95 + 0.09 * speck;
			colour *= mix(vec3(1.0), vec3(0.80, 0.71, 0.58), smoothstep(0.52, 0.78, cloud(UV * 5.0 + 2.0)) * 0.6);
			float ring = min(abs(length(at.xz - vec2(-0.20, -1.52)) - 0.037), abs(length(at.xz - vec2(1.03, -1.55)) - 0.041));
			colour *= 1.0 - 0.30 * smoothstep(0.0032, 0.0010, ring) * smoothstep(0.35, 0.6, noise(at.xz * 60.0));
			rough = 0.34 + 0.24 * cloud(UV * 9.0);
			n = bump(n, VERTEX, UV, vec2(noise(UV * 420.0) - 0.5, noise(UV.yx * 420.0) - 0.5) * 0.06);
		} else {
			float grain = noise(vec2(UV.x * 190.0 + cloud(UV * vec2(3.0, 0.8)) * 14.0, UV.y * 2.6));
			colour *= mix(0.72, 1.12, grain) * (0.93 + 0.10 * noise(UV * vec2(700.0, 14.0)));
			colour *= 1.0 - 0.28 * smoothstep(0.35, 0.02, UV.y) * cloud(UV * 14.0);
			rough = 0.40 + 0.18 * grain;
		}
	}

	// the light that was worked out beforehand, bent a little by the grain of things
	mat3 world = mat3(INV_VIEW_MATRIX);
	vec3 wn = normalize(world * n), wf = normalize(world * flat_n);
	vec3 to_lamp = normalize(vec3(-0.31, 1.15, -1.90) - at), to_glass = normalize(vec3(0.45, 1.25, -2.05) - at);
	float bend = clamp((dot(wn, to_lamp) + 0.25) / max(dot(wf, to_lamp) + 0.25, 0.25), 0.45, 1.7);
	float bend2 = clamp((dot(wn, to_glass) + 0.35) / max(dot(wf, to_glass) + 0.35, 0.25), 0.5, 1.6);
	vec3 night = NIGHT * max(cold.z, 0.0) * sky;
	// a street lamp far below throws the wet window on the wall: the runs on the glass move in it
	float patch_ = smoothstep(0.05, 0.14, cold.z) * smoothstep(-1.0, -1.45, at.x);
	if (patch_ > 0.0) {
		vec2 q = vec2((at.z - at.x) * 11.0, at.y * 1.3);
		float run = noise(vec2(q.x + 0.4 * noise(vec2(at.y * 3.0, floor(q.x))), q.y + TIME * (0.10 + 0.22 * hash(vec2(floor(q.x), 2.0)))) * vec2(1.7, 1.0));
		night *= 1.0 + patch_ * (0.55 * smoothstep(0.55, 0.85, run) - 0.42 * smoothstep(0.45, 0.15, run) + 0.16 * (noise(vec2(q.x * 5.0, at.y * 24.0 + TIME * 0.4)) - 0.5));
	}
	vec3 blue = MONITOR * max(warm.a, 0.0) * monitor;
	vec3 e = max(warm.rgb, vec3(0.0)) * lamp * bend + (night + blue) * bend2 + PHONE * max(cold.x, 0.0) / 9.0 * phone + vec3(0.0045, 0.0045, 0.0055);
	vec3 lit = colour * (1.0 - metal) * e * mix(0.55, 1.0, pits);

	// what shines: the window, the monitor, the bulb, the gap under the door
	vec3 view = normalize(world * VIEW);
	vec3 r = reflect(-view, wn);
	float nv = clamp(dot(wn, view), 0.02, 1.0);
	vec3 f0 = mix(vec3(0.04), colour, metal);
	vec3 fres = f0 + (max(vec3(1.0 - rough), f0) - f0) * pow(1.0 - nv, 5.0);
	float soft = rough * rough * 0.9 + 0.01;
	vec2 uv;
	vec3 shine = e * 0.30;
	float w = pane(r, -2.12, vec2(0.40, 1.50), vec2(0.68, 0.54), soft, uv);
	shine += textureLod(city, vec2(uv.x, 1.0 - uv.y), 2.0 + rough * 6.0).rgb * w * 0.75 * sky * smoothstep(0.0, 0.02, cold.z);
	w = pane(r, -1.915, vec2(0.55, 1.08), vec2(0.29, 0.17), soft, uv);
	shine += MONITOR * w * 0.55 * monitor * smoothstep(0.0, 0.05, warm.a);
	vec3 half_way = normalize(to_lamp + view);
	float p = 2.0 / max(rough * rough * rough * rough, 0.0006);
	shine += vec3(1.0, 0.60, 0.28) * (p + 2.0) * 0.012 * pow(max(dot(wn, half_way), 0.0), p) * lamp * dot(warm.rgb, vec3(0.5));
	vec3 out_light = lit + shine * fres * (1.0 - 0.5 * rough) + glow;
	ALBEDO = screen_of(film(out_light * exposure));
}
