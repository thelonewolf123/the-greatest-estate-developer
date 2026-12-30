shader_type spatial;
render_mode ambient_light_disabled, fog_disabled;
// Buildings, furniture and clutter made by asset-src/realism/estate_kit.py.
//   COLOR.rgb  tint, .5 grey leaves the picture as it is     COLOR.a  which skin
//   CUSTOM0    sky seen, warm light, window light, grime
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
uniform vec3 wash : source_color = vec3(1.0);            // colour given to one house's plaster and paint
uniform vec3 roof_wash : source_color = vec3(1.0);
uniform float fire = 1.0;                                // hearths and candles, 0 out .. 1 lit
uniform float worn = 1.0;                                // grime: 0 freshly mended, 1 a poor estate

varying flat float layer;
varying vec4 light0;
varying vec3 at;
varying vec3 tint;

float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	layer = floor(COLOR.a * 255.0 + 0.5);
	light0 = CUSTOM0;
	tint = COLOR.rgb;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 up = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	float sky = light0.r, day = air_more.z, lamps = air_more.w;
	vec3 fire_light = vec3(1.0, 0.50, 0.19) * light0.g * light0.g * 4.0 * fire;
	vec3 day_light = (sky_horizon + sky_zenith * 0.4 + sky_glow) * light0.b * light0.b * 2.6;
	vec3 albedo; float rough = 0.9, metal = 0.0, ao = sky; vec3 glow = vec3(0.0);
	if (layer > 59.5) {
		if (layer < 60.5) {                       // window from the street: dark old glass, lit rooms at dusk
			vec2 pane = UV * vec2(8.0, 8.0);
			vec2 cell = floor(vec2(pane.x + pane.y, pane.x - pane.y));
			float odd = speck(cell);
			vec2 lead = abs(fract(vec2(pane.x + pane.y, pane.x - pane.y)) - 0.5);
			float came = smoothstep(0.44, 0.47, max(lead.x, lead.y));
			n = normalize(n + (vec3(odd, speck(cell + 7.0), speck(cell + 3.0)) - 0.5) * 0.10);
			albedo = mix(vec3(0.018, 0.022, 0.02), vec3(0.05), came);
			rough = mix(0.10 + 0.12 * odd, 0.55, came);
			float who = speck(floor(at.xz * 0.21) + floor(at.y / 3.2));      // not every room is awake
			float lit = lamps * step(0.35, who) * (0.55 + 0.6 * who);
			glow = vec3(1.0, 0.52, 0.18) * (lit * 1.6 * (0.7 + 0.5 * odd) + 0.012) * (1.0 - came) * fire;
			ao = max(sky, 0.35);
		} else if (layer < 61.5) {                // the same window from the room
			vec2 pane = UV * vec2(8.0, 8.0);
			vec2 lead = abs(fract(vec2(pane.x + pane.y, pane.x - pane.y)) - 0.5);
			float came = smoothstep(0.44, 0.47, max(lead.x, lead.y));
			float odd = speck(floor(vec2(pane.x + pane.y, pane.x - pane.y)));
			albedo = vec3(0.02);
			glow = (sky_horizon * 1.1 + sky_glow) * (0.75 + 0.35 * odd) * (1.0 - came) * 1.3;
			ao = 0.2;
		} else {                                  // flame, embers
			albedo = vec3(0.0);
			float flick = 0.86 + 0.14 * sin(TIME * 11.0 + at.x * 9.0) * sin(TIME * 7.3 + at.z * 5.0);
			glow = (layer < 62.5 ? vec3(4.2, 2.0, 0.55) : vec3(1.7, 0.34, 0.05) * (0.35 + cloud(UV * 24.0 + TIME * 0.12))) * flick * fire;
		}
	} else {
		vec3 colour; vec4 relief;
		skin(UV, layer, colour, relief);
		n = bump(n, VERTEX, UV, relief.xy);
		vec3 t = tint * tint * 4.0;               // .5 -> 1
		if (layer < 1.5 || (layer > 42.5 && layer < 43.5)) t *= lin(wash);
		if ((layer > 5.5 && layer < 7.5) || (layer > 31.5 && layer < 33.5)) t *= lin(roof_wash);
		albedo = lin(colour) * t;
		rough = relief.z;
		metal = layer > 34.5 && layer < 36.5 ? 0.85 : 0.0;
		// Big soft differences, so a tile never shows itself twice.
		vec2 wide = abs(up.y) > 0.6 ? at.xz : vec2(at.x + at.z, at.y);
		float big = cloud(wide * 0.45) * 0.6 + cloud(wide * 1.7 + 9.0) * 0.4;
		albedo *= 0.82 + 0.36 * big;
		// Rain-splash, soot and moss where they gather.
		float dirt = light0.a * worn * smoothstep(0.15, 0.75, light0.a * 0.9 + big * 0.55 + (relief.w < 0.5 ? 0.12 : 0.0) - 0.25);
		vec3 moss = mix(vec3(0.050, 0.040, 0.026), vec3(0.055, 0.075, 0.020), smoothstep(0.35, 0.7, cloud(wide * 0.9 + 31.0)) * step(0.02, sky));
		albedo = mix(albedo, moss * (0.6 + big), dirt * 0.72);
		rough = mix(rough, 0.97, dirt);
		ao *= mix(1.0, relief.w * 1.25, 0.65);
		// Rain on whatever faces the sky.
		float wet = air_more.y * smoothstep(0.25, 0.7, sky) * (0.35 + 0.65 * smoothstep(0.1, 0.7, up.y));
		albedo *= 1.0 - 0.45 * wet * (1.0 - metal);
		rough = mix(rough, 0.28, wet * 0.75);
	}
	glow += albedo * (1.0 - metal * 0.5) * (fire_light + day_light);
	NORMAL = n;
	Lit o = estate(albedo, n, rough, metal, clamp(ao, 0.0, 1.0), glow, VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
