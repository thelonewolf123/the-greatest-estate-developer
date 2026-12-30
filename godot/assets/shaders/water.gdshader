shader_type spatial;
// Calm river and lake water. Drawn in one go (unshaded): it works out sun, sky, haze and
// film curve itself, so the sun's second pass never touches a screen full of water.
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "estate_light.gdshaderinc"
#include "sky_pictures.gdshaderinc"
uniform sampler2D ripples : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
uniform vec3 wake = vec3(0.0);                       // x, z, 1..0: rings where the player stepped in
uniform vec3 murk = vec3(0.62, 0.34, 0.46);          // how fast red, green and blue die, per metre
uniform vec3 body = vec3(0.030, 0.048, 0.026);       // silt and weed, lit from above
uniform float roughen = 1.0;                         // 0 glass .. 1 a light breeze
uniform vec2 drift = vec2(0.05, 0.11);               // which way it all slides, metres a second
uniform vec3 woods = vec3(0.055, 0.075, 0.032);      // what stands along the banks, for the mirror
uniform float scum = 1.0;                            // the pale line where it laps a bank; none on puddles in mud
global uniform vec3 sun_power;

varying vec3 wpos;

float w_hash(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float w_noise(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(w_hash(i), w_hash(i + vec2(1, 0)), f.x), mix(w_hash(i + vec2(0, 1)), w_hash(i + vec2(1, 1)), f.x), f.y);
}

vec2 drops(vec2 p, float t) {          // rings from rain, as a slope
	vec2 cell = floor(p), f = fract(p) - 0.5;
	float r = w_hash(cell), age = fract(t * (0.8 + 0.5 * r) + r * 7.0);
	vec2 c = (vec2(w_hash(cell + floor(t * (0.8 + 0.5 * r) + r * 7.0) * 3.1), w_hash(cell + 9.0 + floor(t * (0.8 + 0.5 * r) + r * 7.0))) - 0.5) * 0.5;
	vec2 v = f - c; float d = length(v) + 0.0001;
	return v / d * sin((d - age * 0.34) * 62.0) * exp(-abs(d - age * 0.34) * 26.0) * (1.0 - age);
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	float far = length(VERTEX);
	vec3 way = normalize(wpos - CAMERA_POSITION_WORLD);      // from the eye
	vec2 p = wpos.xz; float t = TIME;

	// how deep, down through the water and along the look
	float raw = texture(depth_texture, SCREEN_UV).x;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	raw = raw * 2.0 - 1.0;
#endif
	vec4 hit = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	vec3 bed = (INV_VIEW_MATRIX * vec4(hit.xyz / hit.w, 1.0)).xyz;
	float below = clamp(wpos.y - bed.y, 0.0, 30.0);
	float path = min(distance(bed, wpos), below * 1.55 + 0.02);

	// ripples: breeze comes in patches, so some water lies slick and some is ruffled
	float patch_ = w_noise(p * 0.035 + t * 0.012) * 0.65 + w_noise(p * 0.11 - t * 0.02) * 0.35;
	float force = roughen * mix(0.22, 1.0, smoothstep(0.35, 0.72, patch_)) * smoothstep(0.0, 0.5, below);
	vec2 a = texture(ripples, p * 0.071 + drift * t * 0.30).xy * 2.0 - 1.0;
	vec2 b = texture(ripples, vec2(p.y, -p.x) * 0.163 + vec2(0.021, -0.034) * t).xy * 2.0 - 1.0;
	vec2 c = texture(ripples, p * 0.47 + vec2(-0.05, 0.043) * t).xy * 2.0 - 1.0;
	vec2 slope = (a * 0.085 + vec2(-b.y, b.x) * 0.062 + c * 0.045) * force;
	if (sky_mix.y > 0.02 && far < 45.0) slope += (drops(p * 2.3, t) + drops(p * 3.7 + 5.0, t * 1.13)) * 0.22 * sky_mix.y * (1.0 - far / 45.0);
	vec2 off = p - wake.xy; float r = length(off) + 0.001, front = r - (1.0 - wake.z) * 2.1;
	slope += off / r * sin(front * 13.0) * exp(-abs(front) * 3.2) * 0.30 * wake.z;
	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	if (!FRONT_FACING) n = -n;

	float look_down = max(dot(-way, n), 0.0);
	float mirror = 0.02 + 0.98 * pow(1.0 - look_down, 5.0) * (1.0 - 0.35 * smoothstep(0.0, 0.1, 0.12 - look_down));

	vec3 rv = reflect(way, n);
	rv.y = abs(rv.y) + 0.004; rv = normalize(rv);
	float gap;
	vec3 sky = whole_sky(rv, clamp(1.5 + far * 0.012, 1.5, 4.0), gap);
	// trees and hills stand between the low sky and the water
	float crest = 0.055 + 0.075 * w_noise(vec2(atan(rv.x, rv.z) * 9.0, 3.0)) + 0.03 * w_noise(vec2(atan(rv.x, rv.z) * 41.0, 8.0));
	float hidden = smoothstep(crest + 0.035, crest - 0.02, rv.y);
	vec3 bank = mix(woods * (sky_horizon + sky_zenith + sun_power * 0.35), haze(rv), 0.22);
	sky = mix(sky, bank, hidden);

	// the sun on every ripple; the breeze we can't see widens it
	vec3 h = normalize(sun_way - way);
	float nh = max(dot(n, h), 0.0), wide = 0.0022 + 0.010 * force + 0.00012 * far;
	float d = nh * nh * (wide - 1.0) + 1.0;
	vec3 glint = sun_power * min(wide / (3.14159 * d * d), 260.0) * 0.25 * (0.02 + 0.98 * pow(1.0 - max(dot(h, sun_way), 0.0), 5.0)) * gap * (1.0 - hidden) * smoothstep(0.0, 0.05, sun_way.y);

	vec3 through = exp(-murk * path);
	vec3 lit = body * (sky_zenith + sun_power * max(sun_way.y, 0.0) * 0.8);
	vec3 shallow = lit + vec3(0.050, 0.046, 0.026) * (sky_zenith + sun_power * max(sun_way.y, 0.0) * 0.7) * exp(-below * 0.9);
	float solid = 1.0 - dot(through, vec3(0.34, 0.40, 0.26));
	// a thin scum line that breathes at the very edge
	float edge = smoothstep(0.10, 0.015, below) * smoothstep(0.35, 0.65, w_noise(p * 5.5 + slope * 6.0) * 0.6 + w_noise(p * 1.3 + t * 0.10) * 0.4) * 0.5 * scum;

	vec3 colour = (shallow * solid * (1.0 - mirror) + sky * mirror + glint);
	colour = mix(colour, vec3(0.62, 0.60, 0.52) * (sky_zenith + sun_power * max(sun_way.y, 0.0)) * 0.55, edge);
	float cover = clamp(max(solid * (1.0 - mirror) + mirror, edge), 0.0, 1.0);
	cover = mix(cover, 1.0, clamp(dot(glint, vec3(0.3)), 0.0, 1.0)) * smoothstep(0.0, 0.03, below + edge * 0.02);

	float thick = air.a * exp(-0.022 * max(CAMERA_POSITION_WORLD.y - 6.0, 0.0)) * far;
	colour = mix(colour / max(cover, 0.02), haze(way), 1.0 - exp(-thick));
	ALBEDO = to_screen(film(colour));
	ALPHA = cover;
}
