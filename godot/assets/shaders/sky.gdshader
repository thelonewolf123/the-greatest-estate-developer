shader_type sky;
#if CURRENT_RENDERER != RENDERER_COMPATIBILITY
render_mode use_half_res_pass;
#endif
#include "web.gdshaderinc"
uniform vec3 top : source_color = vec3(0.2, 0.4, 0.7);
uniform vec3 horizon : source_color = vec3(0.8, 0.8, 0.8);
uniform vec3 cloud_light : source_color = vec3(1.0, 0.95, 0.88);
uniform vec3 cloud_dark : source_color = vec3(0.6, 0.65, 0.75);
uniform float night = 0.0;
uniform float overcast = 0.0;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float puffs(vec2 p) {
	float s = 0.0, a = 0.55;
	for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.1 + 17.0; a *= 0.48; }
	return s;
}
vec4 clouds(vec3 d, vec3 to_sun, float toward, float time) {
	vec4 c = vec4(0.0);
	if (d.y > 0.015) {
		vec2 p = d.xz / (d.y + 0.16) * 1.5 + time * vec2(0.006, 0.003);
		float n = puffs(p);
		float cover = smoothstep(0.53 - 0.33 * overcast, 0.60 - 0.12 * overcast, n) * smoothstep(0.015, 0.16, d.y);
		float lit = clamp((n - puffs(p + to_sun.xz * 0.20)) * 3.2 + 0.62, 0.0, 1.0);
		lit = smoothstep(0.20, 0.50, lit) * 0.55 + smoothstep(0.55, 0.80, lit) * 0.45;
		c = vec4(mix(plain(cloud_dark), plain(cloud_light), lit * mix(0.62, 1.0, toward)), cover * 0.9);
	}
	return c;
}
// Two curtains in direction space. Periodic harmonics meet cleanly at north.
vec3 aurora(vec3 d, float t) {
	float a = atan(d.x, d.z + .00001);
	float bend = .10*sin(3.0*a+t*.071)+.035*sin(7.0*a-t*.12);
	float y = d.y - .31 - bend;
	float fold = a+.017*sin(17.0*a+t*.25);
	float filaments = .71+.17*sin(88.0*fold+t*.5)+.12*cos(131.0*fold-t*.45);
	float left = exp(-abs(y)*9.0)*smoothstep(-.024,.022,y);
	float right = exp(-abs(y-.14)*12.0)*smoothstep(.115,.15,y);
	vec3 band = mix(vec3(.025,.48,.36),vec3(.21,.07,.52),smoothstep(0.,.22,y));
	return (band*left+vec3(.06,.22,.45)*right)*filaments*
		(.6+.4*sin(4.0*a-t*.12))*smoothstep(.07,.21,d.y);
}

void sky() {
	vec3 d = EYEDIR;
	float h = max(d.y, 0.0);
	// the glow stands on the side of the sun; the far side of the sky is cooler
	float toward = dot(normalize(d.xz + vec2(0.0001)), normalize(LIGHT0_DIRECTION.xz + vec2(0.0001))) * 0.5 + 0.5;
	vec3 rim = mix(mix(plain(horizon), plain(top), 0.45), plain(horizon), smoothstep(0.15, 0.95, toward));
	vec3 col = mix(rim, plain(top), 1.0 - exp(-h * 4.2));
	bool half_pass = false;
#if CURRENT_RENDERER != RENDERER_COMPATIBILITY
	half_pass = AT_HALF_RES_PASS;
#endif
	if (half_pass) {
		vec4 c = clouds(d, LIGHT0_DIRECTION, toward, TIME);
		COLOR = c.rgb;
		ALPHA = c.a;
	} else {
		float sun = max(dot(d, LIGHT0_DIRECTION), 0.0);
		vec3 glow = LIGHT0_COLOR * (pow(sun, 5.0) * 0.26 + pow(sun, 60.0) * 0.45) * (1.0 - night) * (1.0 - overcast);
		float disc = smoothstep(0.99955, 0.99970, sun) * (night > 0.5 ? 0.9 : 3.0) * (1.0 - smoothstep(0.3, 0.8, overcast));
		vec2 q = floor(d.xz / (abs(d.y) + 0.3) * 130.0);
		float star = step(0.9965, hash(q)) * night * (1.0 - overcast) * smoothstep(0.05, 0.3, d.y);
		if (night > .001 && d.y > .06 && !AT_CUBEMAP_PASS) {
			col += aurora(d,TIME)*night*(1.0-overcast);
			star *= .62+.38*sin(hash(q+4.)*64.+TIME*1.8);
		}
		vec4 c = vec4(0.0);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		if (!AT_CUBEMAP_PASS) c = clouds(d, LIGHT0_DIRECTION, toward, TIME);      // no half-size pass in a browser
#else
		if (!AT_CUBEMAP_PASS) c = HALF_RES_COLOR;
#endif
		COLOR = drawn(mix(col + glow + LIGHT0_COLOR * disc + star * 0.7, c.rgb, c.a));
	}
}
