shader_type spatial;
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
// Meadow grass that walks with the eye. Every tuft keeps its place in the world and
// wraps to the far side of its square when left behind. INSTANCE_CUSTOM: chance, height, turn, square.
#include "estate_light.gdshaderinc"
#include "ground.gdshaderinc"
uniform vec2 center;
uniform vec3 player_pos;
uniform float half_size;
uniform float grid_step;
uniform float grid_size;
uniform float inner = 0.0;                 // no tufts nearer than this (the finer set stands there)
uniform float coarse = 0.0;                // 1: the far, simpler set
uniform sampler2D height_map : filter_linear, repeat_disable;
// Axis-aligned ground rectangles with no grass (fields, floors): x0, z0, x1, z1.
uniform vec4 clear_rects[64];
uniform int clear_count = 0;

uniform sampler2D roads : filter_linear, repeat_disable, hint_default_white;

varying vec3 colour;
varying float open_;

void vertex() {
	float square = INSTANCE_CUSTOM.w;
	vec2 offset = MODEL_MATRIX[3].xz;
	vec2 world = center + mod(offset - center + square * 0.5, square) - square * 0.5;
	vec4 hm = textureLod(height_map, ((world + vec2(half_size)) / grid_step + 0.5) / grid_size, 0.0);
	float chance = INSTANCE_CUSTOM.x;
	vec4 broad = textureLod(clouds_, world / 400.0, 0.0), near_ = textureLod(clouds_, world / 70.0, 0.0);
	float wild = near_.b * 0.65 + textureLod(clouds_, world.yx / 11.0, 0.0).a * 0.35;       // long here, grazed there
	float thick = hm.g * smoothstep(0.10, 0.45, wild + 0.12);
	// Off the road, but for a mane between the ruts and a trodden, ragged verge.
	float road = textureLod(roads, (world + 600.5) / 1201.0, 0.0).r * 7.97 + (near_.g + wild - 1.0) * 0.9;
	float kept = max(smoothstep(2.1, 3.6, road), 0.30 * smoothstep(0.42, 0.18, road));
	thick *= kept;
	float away = distance(world, center);
	float edge = 1.0 - smoothstep(square * 0.36, square * 0.49, away);
	float alive = step(chance, thick) * step(0.02, edge) * smoothstep(inner * 0.72, inner, away + 0.001);
	for (int i = 0; i < clear_count; i++) {
		vec4 r = clear_rects[i];
		if (world.x > r.x && world.x < r.z && world.y > r.y && world.y < r.w) alive = 0.0;
	}
	float seed = fract(chance * 57.31);
	float ear = step(0.88, seed) * step(0.45, wild);           // gone to seed
	float tall = INSTANCE_CUSTOM.y * mix(0.45, 1.35, smoothstep(0.30, 0.75, wild)) * (0.55 + 0.45 * hm.g) * edge * (1.0 + 0.45 * ear) * (0.35 + 0.65 * smoothstep(0.4, 1.0, kept));
	float c = cos(INSTANCE_CUSTOM.z), s = sin(INSTANCE_CUSTOM.z);
	float t = UV.y;
	vec3 v = vec3(c * VERTEX.x + s * VERTEX.z, VERTEX.y, -s * VERTEX.x + c * VERTEX.z);
	v.xz *= mix(1.0, 0.55, ear);
	v *= vec3(0.55 + tall * 1.1, tall, 0.55 + tall * 1.1);
	// Wind goes over the field in slow waves with a quick shiver at the tips.
	float wave = sin(TIME * 1.1 + world.x * 0.21 + world.y * 0.13) * 0.6 + sin(TIME * 0.53 - world.x * 0.07 + world.y * 0.11) * 0.4;
	float shiver = sin(TIME * 3.7 + seed * 40.0 + world.x) * 0.18;
	vec2 sway = vec2(0.94, 0.33) * (0.10 + 0.16 * wave + 0.05 * shiver) * t * t * tall;
	vec2 off = world + v.xz - player_pos.xz;
	float d = length(off), push = 1.0 - smoothstep(0.0, 1.1, d);
	push *= push * step(abs(player_pos.y - hm.r), 3.0);
	sway += off / max(d, 0.05) * push * t * tall * 0.9;
	vec3 wp = vec3(world.x + v.x + sway.x, hm.r - 0.02 + v.y * (1.0 - push * 0.6 * t), world.y + v.z + sway.y);
	wp = mix(vec3(world.x, hm.r - 0.5, world.y), wp, step(0.01, alive * tall));
	VERTEX = wp - MODEL_MATRIX[3].xyz;
	vec3 lean = vec3(c * NORMAL.x + s * NORMAL.z, NORMAL.y, -s * NORMAL.x + c * NORMAL.z);
	NORMAL = normalize(vec3(0.0, 1.0, 0.0) + lean * mix(0.55, 0.25, coarse) + vec3(sway.x, 0.0, sway.y));
	// The turf's own colour at the root, fresher up the blade, bleached at some tips.
	vec3 turf = vec3(0.092, 0.108, 0.026) * meadow(broad, near_);
	vec3 fresh = turf * mix(vec3(1.05, 1.18, 0.95), vec3(1.55, 1.42, 1.25), fract(seed * 7.7));
	vec3 straw = vec3(0.34, 0.27, 0.13);
	float dry = smoothstep(0.62, 1.0, fract(seed * 13.1)) * 0.55 + ear * 0.65;
	colour = mix(turf * 0.85, mix(fresh, straw, dry * smoothstep(0.35, 1.0, t)), smoothstep(0.05, 0.75, t));
	open_ = mix(0.42, 1.0, smoothstep(0.0, 0.7, t));
}

void fragment() {
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;
	NORMAL = n;
	Lit o = estate(colour * (1.0 - 0.3 * air_more.y), n, 0.75, 0.0, open_, vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.45);
	o.f0 = vec3(0.02);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
