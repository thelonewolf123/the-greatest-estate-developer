// The light of the estate, shared by everything solid: walls, ground, leaves, people.
//
// The web build draws a sun that casts shadows in a second pass and adds it to the
// finished, tone-mapped screen colour. Done the usual way, sun and sky add up too bright
// and wash everything out. So a surface here works out both halves itself: fragment()
// draws the sky light, and light() adds exactly what is missing for the right sum.
// The Environment must use the Linear tone mapper with exposure 1; the film curve is below.
//
//   shader_type spatial;
//   render_mode ambient_light_disabled, fog_disabled;
//   #include "res://assets/shaders/estate_light.gdshaderinc"
//   void fragment() {
//       NORMAL = ...;                       // view space, already bent by any normal map
//       Lit o = estate(albedo, NORMAL, rough, metal, ao, glow, VERTEX, VIEW, INV_VIEW_MATRIX, through);
//       ESTATE_DONE(o);                     // through: 0 solid, about .6 for leaves and thin cloth
//   }
//   #include "res://assets/shaders/estate_light_pass.gdshaderinc"      // the light() function
//
// Colours are linear. A source_color texture or uniform goes through lin() first.

global uniform vec3 sky_zenith;      // light on a surface that faces straight up
global uniform vec3 sky_horizon;     // light on an upright wall turned away from the sun
global uniform vec3 sky_ground;      // light thrown back by the ground, on what faces down
global uniform vec3 sky_glow;        // extra light on a wall turned to the sun's side of the sky
global uniform vec3 sun_way;         // world direction towards the sun or moon
global uniform vec2 sky_side;         // x, z towards the bright side of the sky (still the sunset when the moon is up)
global uniform vec4 air;             // rgb: colour of the haze, a: density per metre
global uniform vec4 air_glow;        // rgb: brighter haze towards the sun, a: how tightly
global uniform vec4 air_more;        // x: exposure, y: rain wetness 0..1, z: daylight 0..1, w: lamps lit 0..1
global uniform bool sun_split;       // the sun is drawn in its own pass (it casts shadows)
global uniform sampler2D sky_small : filter_linear, repeat_enable;     // the whole sky, small, one row of pictures per sun height
global uniform vec4 sky_small_sun;   // x: picture, y: way to the next, z: strength (0 when nothing sets it), w: turn in radians
global uniform vec4 sky_small_moon;
global uniform vec2 sky_small_rain;  // x: rain cloud 0..1, y: its brightness
// scripts/world/daynight.gd sets all of these every frame.

#ifndef ESTATE_SKY                   // a sky shader may not have these
varying vec3 e_amb;
varying vec3 e_alb;
varying vec3 e_f0;
varying vec4 e_fog;
varying float e_rough;
varying float e_through;             // how much light comes through from behind (leaves, cloth)
#endif

vec3 to_screen(vec3 c) { c = max(c, vec3(0.0)); return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308))); }
vec3 to_linear(vec3 c) { return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045))); }
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
vec3 lin(vec3 c) { return to_linear(c); }
#else
vec3 lin(vec3 c) { return c; }
#endif

// A soft film curve: gentle shoulder, colours pale a little as they get bright.
vec3 film(vec3 x) {
	x *= air_more.x;
	float l = dot(x, vec3(0.2126, 0.7152, 0.0722));
	x = max(mix(x, vec3(l), -0.14 + 0.26 * smoothstep(0.6, 6.0, l)), vec3(0.0));     // clear colour, as in print
	return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

// Light arriving at a surface that faces way n.
vec3 sky_light(vec3 n) {
	vec3 c = n.y > 0.0 ? mix(sky_horizon, sky_zenith, n.y) : mix(sky_horizon, sky_ground, -n.y);
	float side = clamp(dot(n.xz, sky_side) * 0.5 + 0.5, 0.0, 1.0);
	return c + sky_glow * side * side * (1.0 - abs(n.y));
}

vec3 sky_small_at(vec3 r, float row, vec4 what) {
	float u = (atan(r.x, r.z) - what.w) * 0.1591549 + 0.5;
	vec3 a = textureLod(sky_small, vec2(u, (what.x * 32.0 + row) / 576.0), 0.0).rgb;
	vec3 b = textureLod(sky_small, vec2(u, ((what.x + 1.0) * 32.0 + row) / 576.0), 0.0).rgb;
	return mix(a, b, what.y) * what.z;
}

// What a mirror facing way r would show; rough surfaces blur towards sky_light().
vec3 sky_mirror(vec3 r, float rough) {
	vec3 soft = sky_light(r);
	if (rough > 0.7) return soft;
	vec3 sharp;
	float h = r.y;
	if (sky_small_sun.z + sky_small_moon.z > 0.0) {
		float row = clamp((sqrt(0.09 + 2.8 * asin(clamp(h, 0.0, 1.0)) * 0.636620) - 0.3) * 0.714286 * 32.0, 0.5, 31.5);
		sharp = vec3(0.0);
		if (sky_small_sun.z > 0.0) sharp += sky_small_at(r, row, sky_small_sun);
		if (sky_small_moon.z > 0.0) sharp += sky_small_at(r, row, sky_small_moon) * vec3(0.80, 0.92, 1.0);
		if (sky_small_rain.x > 0.0) sharp = mix(sharp, sky_small_at(r, row, vec4(16.0, 1.0, sky_small_rain.y, sky_small_sun.w)), sky_small_rain.x);
		sharp = mix(sharp, sky_ground + air.rgb * 0.10, smoothstep(0.02, -0.18, h));      // below the horizon there are houses and hedges
	} else {
		sharp = h > 0.0 ? mix(sky_horizon * 1.25, sky_zenith, pow(clamp(h, 0.0, 1.0), 0.55)) : mix(sky_horizon * 0.8, sky_ground, smoothstep(0.0, 0.25, -h));
		sharp += sky_glow * pow(clamp(dot(r, normalize(vec3(sun_way.x, 0.10, sun_way.z))), 0.0, 1.0), 3.0) * 1.6;
	}
	return mix(sharp, soft, smoothstep(0.08, 0.7, rough));
}

vec3 haze(vec3 way) {          // way: from the eye, world space
	float side = max(dot(normalize(way.xz + vec2(0.0001)), sky_side), 0.0);
	return air.rgb + air_glow.rgb * pow(side, max(air_glow.a, 1.0));
}

struct Lit { vec3 amb; vec3 alb; vec3 f0; vec3 base; vec4 fog; float rough; float through; };

Lit estate(vec3 albedo, vec3 n_view, float rough, float metal, float ao, vec3 glow, vec3 vertex, vec3 view, mat4 inv_view, float through_) {
	Lit o;
	vec3 n = normalize((inv_view * vec4(n_view, 0.0)).xyz);
	vec3 r = (inv_view * vec4(reflect(-view, n_view), 0.0)).xyz;
	float nv = clamp(dot(n_view, view), 0.02, 1.0);
	o.alb = albedo * (1.0 - metal);
	o.f0 = mix(vec3(0.04), albedo, metal);
	o.rough = clamp(rough, 0.05, 1.0);
	o.through = through_;
	vec3 fres = o.f0 + (max(vec3(1.0 - o.rough), o.f0) - o.f0) * pow(1.0 - nv, 5.0);
	float shut = clamp(pow(nv + ao, exp2(-16.0 * o.rough - 1.0)) - 1.0 + ao, 0.0, 1.0);   // no sky in the mirror of a dark corner
	vec3 back = through_ > 0.0 ? sky_light(-n) * through_ : vec3(0.0);
	o.amb = o.alb * (sky_light(n) + back) * ao + sky_mirror(r, o.rough) * fres * shut * (1.0 - 0.55 * o.rough) + glow;
	float far = length(vertex);
	vec3 way = (inv_view * vec4(vertex / max(far, 0.001), 0.0)).xyz;
	float eye_y = inv_view[3].y;
	// thinner with height, so valleys fill and roofs stand clear
	float drop = 0.022;
	float hy = drop * way.y * far;
	float thick = air.a * exp(-drop * max(eye_y - 6.0, 0.0)) * far * (abs(hy) > 0.001 ? (1.0 - exp(-hy)) / hy : 1.0);
	o.fog = vec4(haze(way), 1.0 - exp(-thick));
	o.base = to_screen(film(mix(o.amb, o.fog.rgb, o.fog.a)));
#if CURRENT_RENDERER != RENDERER_COMPATIBILITY
	o.base = film(mix(o.amb, o.fog.rgb, o.fog.a));
#endif
	return o;
}
// Only fragment() itself may write these, hence the macro.
#define ESTATE_DONE(o) e_amb = o.amb; e_alb = o.alb; e_f0 = o.f0; e_fog = o.fog; e_rough = o.rough; e_through = o.through; ALBEDO = vec3(1.0); EMISSION = o.base; ROUGHNESS = 1.0; SPECULAR = 0.0; METALLIC = 0.0
