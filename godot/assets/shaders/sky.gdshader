shader_type sky;
// Real air and real clouds, worked out beforehand (see sky_pictures.gdshaderinc);
// here they are only turned to the sun, coloured for the hour and shown.
#define ESTATE_SKY
#include "estate_light.gdshaderinc"
#include "sky_pictures.gdshaderinc"
uniform vec4 disc = vec4(0.0, 1.0, 0.0, 0.0);      // way to the sun or moon, w: 0 sun, 1 moon
uniform vec3 disc_light = vec3(0.0);
uniform sampler2D milky_way : filter_linear, repeat_enable;
uniform float spin = 0.0;                          // the stars wheel round slowly

float grain(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 grain3(vec3 p) { vec3 q = fract(p * vec3(.1031, .1030, .0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yxx) * q.zyx); }

vec3 stars(vec3 d) {
	float c = cos(spin), s = sin(spin);
	d = vec3(d.x, d.y * c - d.z * s, d.y * s + d.z * c);
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 2; i++) {
		float n = i == 0 ? 46.0 : 118.0;
		vec3 cell = floor(d * n);
		vec3 h = grain3(cell + float(i) * 57.0);
		vec3 way = normalize((cell + 0.25 + 0.5 * h) / n);
		float off = length(way - d);
		float big = pow(h.z, i == 0 ? 14.0 : 6.0);
		float size = 0.00070 + 0.0008 * big;
		vec3 tone = mix(vec3(1.0, 0.82, 0.62), vec3(0.72, 0.84, 1.0), h.x);
		sum += exp(-off * off / (size * size)) * (i == 0 ? 0.03 + 1.1 * big : 0.10 * big) * step(0.45, fract(h.x * 7.13)) * tone;
	}
	return sum;
}

void sky() {
	vec3 d = EYEDIR;
	float gap;
	if (AT_CUBEMAP_PASS) {
		COLOR = to_screen(film(whole_sky(d, 5.0, gap)));
	} else {
		vec3 c = whole_sky(d, 0.0, gap);
		if (sky_mix.z > 0.002) {
			float mw = textureLod(milky_way, vec2(half_turn(d, sky_moon.w + spin * 0.4) * 0.5 + 0.5, 1.0 - sky_row(d.y) * 0.99 - 0.005), 0.0).r;
			c += (stars(d) + vec3(0.62, 0.70, 0.95) * mw * mw * 0.06) * sky_mix.z * gap * smoothstep(0.02, 0.25, d.y);
		}
		// the disc, and the glare the eye makes of it
		float away = acos(clamp(dot(d, disc.xyz), -1.0, 1.0)) * 57.29578;
		if (disc.w < 0.5) {
			c += disc_light * gap * (smoothstep(0.42, 0.34, away) * 60.0 + 1.6 * exp(-away * 0.9) + 0.22 * exp(-away * 0.16));
		} else if (away < 14.0) {
			vec3 side = normalize(cross(disc.xyz, vec3(0.0, 1.0, 0.0)));
			vec2 face = vec2(dot(d, side), dot(d, cross(side, disc.xyz))) * 57.29578 / 0.80;
			float seas = 0.72 + 0.28 * smoothstep(0.35, 0.65, grain(floor(face * 2.3 + 9.0)) * 0.35 + grain(floor(face * 5.1 + 3.0)) * 0.2 + 0.22 + 0.25 * sin(face.x * 3.1 + 1.0) * cos(face.y * 2.7));
			float shape = smoothstep(1.03, 0.97, length(face));
			c += disc_light * gap * (shape * 5.0 * seas + 0.30 * exp(-away * 1.1) + 0.06 * exp(-away * 0.35));
		}
		// a camera set for the shade shows a paler, softer blue
		c = mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 1.0 - 0.20 * air_more.z) * (1.0 + 0.45 * air_more.z * (1.0 - sky_mix.y));
		// far ground and sky meet in the haze
		c = mix(c, haze(d), smoothstep(0.012, -0.03, d.y));
		COLOR = to_screen(film(c)) + (grain(FRAGCOORD.xy) - 0.5) / 255.0;
	}
}
