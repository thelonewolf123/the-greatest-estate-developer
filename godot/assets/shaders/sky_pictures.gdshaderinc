// The whole sky for one direction, put together from pictures made by
// asset-src/realism/sky. Shared by the sky itself and by water, which mirrors it.
// A picture holds no colour: red-green-blue of clouds_sun is how much sunlight a cloud
// throws at the eye for a low, a middling and a high sun; clouds_body holds sky light
// caught by clouds (red) and what of the clear sky shows between them (green). So one
// cloudscape serves every hour, and the moon as well.
// All angles are measured from the sun, which stands at the middle of a picture.
uniform sampler2D clouds_sun : filter_linear_mipmap, repeat_enable;
uniform sampler2D clouds_body : filter_linear_mipmap, repeat_enable;
uniform sampler2D veil : filter_linear_mipmap, repeat_enable;          // rain cloud
uniform sampler2D clear_air : filter_linear, repeat_disable;

global uniform vec4 sky_sun;           // x: picture row below, y: way to the next, z: strength, w: turn in radians
global uniform vec4 sky_moon;          // the same for the moon
global uniform vec4 sky_mix;           // x: night's cloudscape 0..1, y: rain cloud 0..1, z: stars 0..1, w: brightness of rain cloud
global uniform vec3 sky_sun_suns;      // how to mix the three lit clouds, by sun height
global uniform vec3 sky_moon_suns;
global uniform vec3 sky_sun_high;      // sunlight at cloud height
global uniform vec3 sky_moon_high;
global uniform vec3 sky_mean;          // light of the clear sky on clouds

const float AIR_ROWS = 40.0;
const float AIR_PICTURES = 17.0;
const vec3 RAIN_TINT = vec3(1.86, 2.0, 2.16);

float sky_row(float up) {              // 0 at the horizon, 1 straight up; rows crowd near the horizon
	float x = asin(clamp(up, 0.0, 1.0)) * 0.636620;
	return (sqrt(0.09 + 2.8 * x) - 0.3) * 0.714286;
}

vec3 air_from(float turn, float row, vec4 what) {
	float u = (abs(turn) * 63.0 + 0.5) / 64.0;
	float v = row * (AIR_ROWS - 1.0) + 0.5;
	vec3 a = textureLod(clear_air, vec2(u, (what.x * AIR_ROWS + v) / (AIR_ROWS * AIR_PICTURES)), 0.0).rgb;
	vec3 b = textureLod(clear_air, vec2(u, ((what.x + 1.0) * AIR_ROWS + v) / (AIR_ROWS * AIR_PICTURES)), 0.0).rgb;
	return mix(a, b, what.y) * what.z;
}

// turn: -1..1, half turns away from the light. lod < 0 lets the card choose.
void clouds_at(float turn, float row, float lod, vec3 suns, vec3 light, out vec3 cloud, out float gap) {
	vec2 uv = vec2(turn * 0.5 + 0.5, 1.0 - row * 0.998 - 0.001);
	vec3 s = textureLod(clouds_sun, uv, lod).rgb, b = textureLod(clouds_body, uv, lod).rgb;
	cloud = dot(s * s, suns) * light + b.r * b.r * 1.2 * sky_mean;
	gap = b.g;
}

float half_turn(vec3 d, float turn) {  // -1..1 round from the light
	return fract((atan(d.x, d.z) - turn) * 0.1591549 + 0.5) * 2.0 - 1.0;
}

// d: world direction. gap comes back as how much of the open sky shows, for the sun's disc and the stars.
vec3 whole_sky(vec3 d, float lod, out float gap) {
	float row = sky_row(d.y);
	float ts = half_turn(d, sky_sun.w), tm = half_turn(d, sky_moon.w);
	vec3 open = vec3(0.0);
	if (sky_sun.z > 0.0) open += air_from(ts, row, sky_sun);
	if (sky_moon.z > 0.0) open += air_from(tm, row, sky_moon) * vec3(0.80, 0.92, 1.0);
	vec3 cloud = vec3(0.0); gap = 1.0;
	if (sky_mix.y < 0.995) {
		if (sky_mix.x < 0.999) clouds_at(ts, row, lod, sky_sun_suns, sky_sun_high, cloud, gap);
		if (sky_mix.x > 0.001) {
			vec3 c2; float g2;
			clouds_at(-tm, row, lod, sky_moon_suns, sky_moon_high, c2, g2);
			cloud = mix(cloud, c2, sky_mix.x); gap = mix(gap, g2, sky_mix.x);
		}
	}
	vec3 c = open * gap + cloud;
	if (sky_mix.y > 0.005) {
		float v = textureLod(veil, vec2(ts * 0.5 + 0.5, 1.0 - row * 0.996 - 0.002), lod).r;
		c = mix(c, v * RAIN_TINT * sky_mix.w, sky_mix.y);
		gap *= 1.0 - sky_mix.y;
	}
	return c;
}
