shader_type spatial;
render_mode ambient_light_disabled, fog_disabled;
// Streets of the town: old cobbles that mud has crept over, and paving once Lloyd mends it.
//   COLOR.r inside the street (0 rim)   COLOR.g wheel ruts   COLOR.b crown of the road
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
uniform float mud = 0.35;              // 0 clean stones, 1 nothing but mud
uniform float wet = 0.0;               // 0 dry .. 1 standing water
uniform sampler2D clouds_ : filter_linear_mipmap, repeat_enable;
uniform sampler2D town_sky : filter_linear, repeat_disable;

varying vec3 at;
varying vec3 way;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	way = COLOR.rgb;
}

void fragment() {
	vec2 p = at.xz;
	vec4 broad = texture(clouds_, p / 47.0), fine = texture(clouds_, p.yx / 9.0);
	float n1 = broad.g * 0.5 + fine.r * 0.5;
	float rim = (way.r - 0.1) * 3.2;                         // metres in from the edge
	if (rim + (fine.g - 0.5) * 1.1 + (broad.b - 0.5) * 0.7 < 0.06) discard;
	float away = length(VERTEX);
	vec3 c0; vec4 r0; skin(p / 2.1, 8.0, c0, r0);            // cobbles
	vec3 c1; vec4 r1; skin(p / 4.0, 9.0, c1, r1);            // mud
	vec3 stone = lin(c0) * 1.05, dirt = lin(c1);
	float cover = mud + (n1 - 0.5) * 0.85 + way.g * 0.40 * mud + (1.0 - smoothstep(0.2, 1.6, rim)) * 0.45 - way.b * 0.10 - (r0.w - 0.55) * 0.55;
	cover = smoothstep(0.40, 0.60, cover);
	vec3 c = mix(stone, dirt, cover);
	vec4 r = mix(r0, r1, cover);
	// dust and trodden straw between
	c = mix(c, dirt * 1.25, (1.0 - cover) * smoothstep(0.62, 0.30, r0.w) * 0.55);
	c *= 0.80 + 0.40 * broad.a;
	// soot, dung and dust trodden in, patch by patch
	c = mix(c, dirt * (0.8 + 0.7 * fine.b), 0.34 * smoothstep(0.45, 0.75, fine.g * 0.6 + broad.b * 0.5));
	float low = way.g * 0.55 + (1.0 - way.b) * 0.12 + (broad.r - 0.5) * 1.5 + (fine.b - 0.5) * 0.35;
	float damp = max(wet, air_more.y);
	float pool = smoothstep(0.46 - 0.30 * damp, 0.56 - 0.30 * damp, low * (0.45 + 0.55 * cover) + 0.18 * cover * (1.0 - r.w)) * smoothstep(0.12, 0.5, damp + 0.2 * mud);
	float moist = clamp(damp * 0.9 + pool, 0.0, 1.0);
	c *= 1.0 - 0.55 * moist;
	float rough = mix(r.z, 0.24, moist * 0.8 * (0.5 + 0.5 * r.w));
	c = mix(c, c * 0.42 + vec3(0.004, 0.003, 0.002), pool);
	rough = mix(rough, 0.05, pool);
	vec3 n = normalize(NORMAL);
	vec3 flat_ = n;
	n = bump(n, VERTEX, p / 2.1, r.xy * (1.0 - 0.6 * smoothstep(18.0, 80.0, away)));
	n = normalize(mix(n, flat_, pool * 0.97));
	float sky = texture(town_sky, (p + vec2(112.0, 148.0)) / 256.0).r;
	if (p.x < -112.0) sky = 0.95;
	float ao = sky * mix(1.0, r.w * 1.2, 0.7 * (1.0 - pool));
	NORMAL = n;
	Lit o = estate(c, n, rough, 0.0, clamp(ao, 0.0, 1.0), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
