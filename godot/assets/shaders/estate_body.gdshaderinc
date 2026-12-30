// Buildings, furniture and clutter made by asset-src/realism/estate_kit.py.
//   COLOR.rgb  tint, .5 grey leaves the picture as it is     COLOR.a  which skin
//   CUSTOM0    sky seen, warm light, window light, grime
// With ROOM defined it draws the inside of a house, lit by asset-src/realism/roomlight.py:
//   CUSTOM0    daylight in colour, firelight                 CUSTOM1  (ROOM_SUN) sun thrown back, sun straight in
#include "estate_light.gdshaderinc"
#include "estate_skin.gdshaderinc"
uniform vec3 wash : source_color = vec3(1.0);            // colour given to one house's plaster
uniform vec3 roof_wash : source_color = vec3(1.0);
uniform vec3 paint : source_color = vec3(1.0);           // colour of shutters shared by many houses
uniform float fire = 1.0;                                // hearths and candles, 0 out .. 1 lit
uniform float worn = 1.0;                                // grime: 0 freshly mended, 1 a poor estate

varying flat float layer;
varying vec4 light0;
varying vec3 at;
varying vec3 tint;
varying flat float home;            // one number per house or thing, so no two light their lamps alike
#ifdef ROOM
uniform int pane_count = 0;                              // windows as the floor shows them: corner, edge, edge (in the house's own frame)
uniform vec3 panes[72];
uniform vec3 warmth = vec3(1.0);
varying vec3 here;
varying vec3 facing;
#ifdef ROOM_SUN
uniform vec3 own_sun = vec3(0.0, 1.0, 0.0);              // way to this room's own low sun
uniform float own_power = 0.0;
varying vec4 sunny;
#endif
#endif

float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	layer = floor(COLOR.a * 255.0 + 0.5);
	light0 = CUSTOM0;
	tint = COLOR.rgb;
	home = speck(floor(MODEL_MATRIX[3].xz * 3.0 + 0.5));
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
#ifdef ROOM
	here = VERTEX;
	facing = NORMAL;
#ifdef ROOM_SUN
	sunny = CUSTOM1;
#endif
#endif
}

#ifdef ROOM
// How much of a window a mirror ray r from here meets, softened by how rough the mirror is.
float window_seen(vec3 r, float soft, out float up_) {
	float sum = 0.0;
	up_ = 0.5;
	for (int i = 0; i < pane_count; i++) {
		vec3 c = panes[i * 3], a = panes[i * 3 + 1], b = panes[i * 3 + 2];
		vec3 n = cross(a, b);
		float t = dot(c - here, n) / dot(r, n);
		if (t < 0.02 || t > 24.0) continue;
		vec3 q = here + r * t - c;
		vec2 size = vec2(length(a), length(b));
		vec2 uv = vec2(dot(q, a), dot(q, b)) / (size * size);
		vec2 s = (0.01 + soft * t) / size;
		vec2 e = smoothstep(vec2(0.5) + s, vec2(0.5) - s, abs(uv - 0.5));
		float w = e.x * e.y * min(1.0, 1.0 / (2.0 * s.x)) * min(1.0, 1.0 / (2.0 * s.y));
		if (w > sum) up_ = uv.y;
		sum += w;
	}
	return min(sum, 1.0);
}
#ifdef ROOM_SUN
// The sun through leaded windows, drawn where it falls: x by z panes in the wall z = 10.9, one in x = -19.9.
float sun_patch() {
	float sum = 0.0;
	for (int i = 0; i < pane_count; i++) {
		vec3 c = panes[i * 3], a = panes[i * 3 + 1], b = panes[i * 3 + 2];
		vec3 n = cross(a, b);
		float t = dot(c - here, n) / dot(own_sun, n);
		if (t < 0.0) continue;
		vec3 q = here + own_sun * t - c;
		vec2 size = vec2(length(a), length(b));
		vec2 uv = vec2(dot(q, a), dot(q, b)) / size;
		float s = 0.004 + 0.0075 * t;
		vec2 e = smoothstep(vec2(-s), vec2(s), uv) * smoothstep(size + s, size - s, uv);
		vec2 g = vec2(uv.x * 9.0 + uv.y * 6.4, uv.x * 9.0 - uv.y * 6.4);
		vec2 lead = abs(fract(g) - 0.5);
		float w = s * 9.0 + fwidth(g.x) * 0.5;
		vec2 k = smoothstep(vec2(0.46 - w), vec2(0.46 + w), lead) * min(1.0, 0.07 / w);
		float odd = speck(floor(g));
		sum += e.x * e.y * (1.0 - max(k.x, k.y)) * (0.72 + 0.4 * odd);
	}
	return sum;
}
#endif
#endif

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 up = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	float day = air_more.z, lamps = air_more.w;
#ifdef ROOM
	float sky = 0.0, grimy = 0.0;
	vec3 outside = (sky_horizon + sky_zenith * 0.4 + sky_glow) * 2.6 * warmth;
	vec3 fire_light = vec3(1.0, 0.50, 0.19) * max(light0.a, 0.0) * fire;
	vec3 day_light = outside * max(light0.rgb, vec3(0.0));
#ifdef ROOM_SUN
	vec3 low_sun = vec3(1.0, 0.80, 0.56) * own_power;
	day_light += sunny.rgb * own_power;
	float beam = sunny.a > 0.002 ? sun_patch() * sunny.a : 0.0;
#endif
#else
	float sky = light0.r, grimy = light0.a;
	vec3 fire_light = vec3(1.0, 0.50, 0.19) * light0.g * light0.g * 4.0 * fire;
	vec3 day_light = (sky_horizon + sky_zenith * 0.4 + sky_glow) * light0.b * light0.b * 2.6;
#endif
	vec3 albedo; float rough = 0.9, metal = 0.0, ao = sky, ao_in = 1.0; vec3 glow = vec3(0.0);
	if (layer > 59.5) {
		// Small leaded panes, no two set quite level.
		vec2 q = vec2(UV.x * 9.0 + UV.y * 6.4, UV.x * 9.0 - UV.y * 6.4);
		vec2 cell = floor(q), lead = abs(fract(q) - 0.5), soft = fwidth(q) * 0.75;
		float odd = speck(cell), odd2 = speck(cell + 7.0);
		float came = max(smoothstep(0.455 - soft.x, 0.455 + soft.x, lead.x), smoothstep(0.455 - soft.y, 0.455 + soft.y, lead.y));
		came = mix(came, 0.17, smoothstep(0.3, 0.9, max(soft.x, soft.y)));
		if (layer < 60.5) {                       // from the street: dark old glass, lit rooms at dusk
			vec3 bent = normalize(n + (vec3(odd, odd2, speck(cell + 3.0)) - 0.5) * 0.09 + (cloud(UV * 31.0) - 0.5) * 0.05);
			float sees = pow(1.0 - clamp(dot(bent, VIEW), 0.0, 1.0), 4.0) * 0.6 + 0.12;
			vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, bent), 0.0)).xyz;
			float dust = cloud(UV * 5.0 + cell * 0.31) * 0.5 + 0.3 * odd2;
			albedo = mix(mix(vec3(0.012, 0.015, 0.013), vec3(0.075, 0.07, 0.055), dust * 0.45), vec3(0.045, 0.044, 0.042), came);
			rough = mix(0.16 + 0.2 * dust, 0.6, came);
			float who = fract(tint.r * 7.13 + home);      // the builder gives each window its own tint; not every room is awake
			float lit = lamps * step(0.35, who) * (0.5 + 0.7 * who) * fire;
			float hearth = 0.45 + 0.75 * cloud(UV * 2.3 + who * 17.0) - 0.25 * cloud(UV * 7.0 + 3.0);     // light pools behind the glass
			glow = (sky_mirror(r, 0.12) * sees * mix(0.35, 1.0, sky) + vec3(1.0, 0.40, 0.095) * lit * hearth * (0.50 + 0.30 * odd)) * (1.0 - came);
			glow += vec3(0.05, 0.022, 0.008) * lit * came;
			n = bent;
			ao = max(sky, 0.35);
		} else if (layer < 61.5) {                // the same window from the room
			albedo = vec3(0.02);
			vec3 out_ = mix(sky_ground * 1.6 + sky_horizon * 0.25, sky_horizon * 1.1 + sky_glow, smoothstep(-0.15, 0.25, cloud(UV * 3.0) * 0.3 - 0.1 + fract(-UV.y) * 0.3));
			glow = out_ * (0.62 + 0.30 * odd + 0.25 * cloud(UV * 19.0)) * vec3(0.96, 1.0, 0.90) * (1.0 - came) * 0.95;
			ao = 0.2;
		} else {                                  // flame, embers
			albedo = vec3(0.0);
			float flick = 0.86 + 0.14 * sin(TIME * 11.0 + at.x * 9.0) * sin(TIME * 7.3 + at.z * 5.0);
			float lick = cloud(vec2(at.x + at.z, at.y * 0.55) * 26.0 - vec2(0.0, TIME * 3.4));
			vec3 burn = mix(vec3(1.5, 0.30, 0.025), vec3(2.9, 1.25, 0.24), smoothstep(0.25, 0.75, lick + 0.25 * (1.0 - abs(dot(n, VIEW))) - 0.1));
			glow = (layer < 62.5 ? burn : vec3(1.5, 0.27, 0.03) * (0.15 + 1.1 * cloud(UV * 24.0 + TIME * 0.12))) * flick * fire;
		}
	} else {
		vec3 colour; vec4 relief;
		skin(UV, layer, colour, relief);
		vec2 wide = abs(up.y) > 0.6 ? at.xz : vec2(at.x + at.z, at.y);
		float big = cloud(wide * 0.45) * 0.6 + cloud(wide * 1.7 + 9.0) * 0.4;
		float limed = layer < 1.5 ? 1.0 : 0.0;
		if (layer < 0.5 && sky > 0.03) {              // here and there the old coat has come away
			vec3 c2; vec4 r2;
			skin(UV * 0.83 + 0.37, 1.0, c2, r2);
			float gone = smoothstep(0.60, 0.66, cloud(wide * 0.62 + home * 40.0) * 0.72 + big * 0.18 + (0.5 - relief.w) * 0.25 + grimy * 0.22) * worn;
			colour = mix(colour, c2, gone);
			relief = mix(relief, r2, gone);
		}
		n = bump(n, VERTEX, UV, relief.xy);
		vec3 t = tint * tint * 4.0;               // .5 -> 1
		if (layer < 1.5) t *= lin(wash);
		else if (layer > 42.5 && layer < 43.5) t *= lin(paint);
		if ((layer > 5.5 && layer < 7.5) || (layer > 31.5 && layer < 33.5)) t *= lin(roof_wash);
		albedo = lin(colour) * t;
		rough = relief.z;
		metal = layer > 34.5 && layer < 36.5 ? 0.85 : 0.0;
		// Big soft differences, so a tile never shows itself twice.
		albedo *= 0.82 + 0.36 * big;
		if (limed > 0.5 && sky > 0.03) {              // rain runs down a limewashed wall for a hundred years
			float run = cloud(vec2(wide.x * 7.0, wide.y * 0.55)) * 0.6 + cloud(vec2(wide.x * 19.0 + 5.0, wide.y * 1.1)) * 0.4;
			float stain = smoothstep(0.46, 0.86, run * 0.62 + big * 0.42) * worn;
			albedo *= mix(vec3(0.86), vec3(0.47, 0.43, 0.36), stain * 0.75);
		}
		// Rain-splash, soot and moss where they gather.
		if (grimy * worn > 0.03) {
			float dirt = grimy * worn * smoothstep(0.15, 0.75, grimy * 0.9 + big * 0.6 + (0.62 - relief.w) * 0.45 - 0.22);
			float green = smoothstep(0.42, 0.72, cloud(wide * 0.9 + 31.0) + 0.12 * up.y) * smoothstep(0.02, 0.3, sky);
			vec3 moss = mix(vec3(0.062, 0.050, 0.036), vec3(0.050, 0.064, 0.022), green);
			albedo = mix(albedo, moss * (0.5 + big), dirt * 0.66);
			rough = mix(rough, 0.97, dirt);
		}
		ao_in = clamp(relief.w * 1.25, 0.0, 1.0);
		ao *= mix(1.0, relief.w * 1.25, 0.65);
		// Rain on whatever faces the sky.
		float wet = air_more.y * smoothstep(0.25, 0.7, sky) * (0.35 + 0.65 * smoothstep(0.1, 0.7, up.y));
		albedo *= 1.0 - 0.45 * wet * (1.0 - metal);
		rough = mix(rough, 0.28, wet * 0.75);
	}
#ifdef ROOM
	if (layer < 59.5) {
		vec3 all = fire_light + day_light;
		vec3 view = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz * mat3(MODEL_MATRIX));      // back into the house's frame
		vec3 wn = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz * mat3(MODEL_MATRIX));
		vec3 wf = normalize(facing);
		// light from the windows' side shows the grain: bend it by the bump
		float grain = clamp(1.0 + dot(wn - wf, vec3(0.0, 0.9, 0.0)) * 0.6 + (dot(wn, view) - dot(wf, view)) * 0.55, 0.6, 1.5);
		float hollow = mix(0.55, 1.0, ao_in);
		float shin = layer < 5.5 && wf.y > 0.7 ? rough * 0.62 : rough;                   // boards and table tops, rubbed by feet and elbows
		vec3 r = reflect(-view, wn);
		float nv = clamp(dot(wn, view), 0.02, 1.0);
		vec3 f0 = mix(vec3(0.04), albedo, metal);
		vec3 fres = f0 + (max(vec3(1.0 - shin), f0) - f0) * pow(1.0 - nv, 5.0);
		float up_;
		float seen = shin < 0.75 ? window_seen(r, shin * shin * 0.55 + 0.012, up_) : 0.0;
		vec3 mirror = all * 0.40 + outside * 0.36 * seen * mix(0.5, 1.15, up_) * smoothstep(0.0, 0.012, light0.r + light0.b);
		glow += albedo * (1.0 - metal * 0.85) * all * grain * hollow + mirror * fres * (1.0 - 0.55 * shin);
#ifdef ROOM_SUN
		vec3 hv = normalize(own_sun + view);
		float p = 2.0 / max(shin * shin * shin * shin, 0.002);
		glow += low_sun * beam * (albedo * clamp(1.0 + (dot(wn, own_sun) - dot(wf, own_sun)) * 1.4, 0.4, 1.8) + fres * (p + 2.0) * 0.04 * pow(max(dot(wn, hv), 0.0), p));
#endif
		ao = 0.0;
	}
#else
	glow += albedo * (1.0 - metal * 0.5) * (fire_light + day_light);
#endif
	NORMAL = n;
	Lit o = estate(albedo, n, rough, metal, clamp(ao, 0.0, 1.0), glow, VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
