shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, specular_schlick_ggx;

uniform vec3 deep_color : source_color = vec3(0.055, 0.21, 0.32);
uniform vec3 shallow_color : source_color = vec3(0.12, 0.51, 0.52);
uniform vec3 shore_color : source_color = vec3(0.93, 0.95, 0.88);
uniform vec3 wake = vec3(0.0);
uniform float ripple_strength = 0.022;
uniform float ripple_scale = 1.3;
uniform float ripple_speed = 0.55;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;

varying vec3 wpos;
#include "paint.gdshaderinc"

vec2 ripple_grad(vec2 p, float t) {
	vec2 d1 = normalize(vec2(1.0, 0.42));
	vec2 d2 = normalize(vec2(-0.35, 1.0));
	vec2 d3 = normalize(vec2(0.72, -0.68));
	vec2 g = vec2(0.0);
	g += d1 * cos(dot(p, d1) * 0.23 + t * 1.1) * 0.55;
	g += d2 * cos(dot(p, d2) * 0.37 - t * 1.45) * 0.38;
	g += d3 * cos(dot(p, d3) * 0.61 + t * 1.9) * 0.26;
	g += vec2(sin(p.y * 1.3 + t * 2.1), cos(p.x * 1.1 - t * 1.7)) * 0.12;
	return g * ripple_strength * 6.0;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float t = TIME * ripple_speed;
	vec2 g = ripple_grad(wpos.xz * ripple_scale + (vec2(p_noise(wpos.xz * 0.05 + t * 0.1), p_noise(wpos.zx * 0.05 + 7.0)) - 0.5) * 22.0, t);
	g *= 1.0 - 0.75 * smoothstep(120.0, 900.0, length(VERTEX));      // far waves melt together
	vec3 wn = normalize(vec3(-g.x, 1.0, -g.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	float raw = texture(depth_texture, SCREEN_UV).x;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	raw = raw * 2.0 - 1.0;      // the browser build: OpenGL counts depth from -1
#endif
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, raw);
	vec4 view = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view.xyz /= view.w;
	vec3 scene_world = (INV_VIEW_MATRIX * vec4(view.xyz, 1.0)).xyz;
	float below = clamp(wpos.y - scene_world.y, 0.0, 40.0);

	float shore = 1.0 - smoothstep(0.0, 0.9, below);
	float shallow = 1.0 - smoothstep(0.0, 7.0, below);
	vec3 col = mix(plain(deep_color), plain(shallow_color), shallow * 0.75);
	float laps = 0.5 + 0.5 * sin(below * 5.0 - t * 2.4);
	// A broken line of foam travels up the shelf as the swell comes in.
	float swell = p_noise(wpos.xz * 0.13 + vec2(t * 0.08, 0.0));
	float front = abs(below - 0.85 - 0.45 * sin(t * 1.4 + swell * 4.0));
	float wash = 1.0 - smoothstep(0.04, 0.16 + min(fwidth(below), 0.14), front);
	float edge = shore * (0.42 + 0.35 * laps) + wash * smoothstep(0.38, 0.78, swell) * 0.52;
	col = mix(col, plain(shore_color), clamp(edge, 0.0, 0.9));

	// brushed swell and short white strokes that come and go
	col *= mix(0.80, 1.22, dabs(wpos.xz * 0.16 + t * 0.15));
	vec2 q = wpos.xz * vec2(0.10, 0.42) + vec2(sin(wpos.z * 0.05), t * 0.10);
	vec2 cell = floor(q), f = fract(q) - 0.5;
	float live = smoothstep(0.72, 0.95, sin(TIME * 0.45 + p_hash(cell) * 40.0)) * step(0.55, p_hash(cell + 4.0));
	float stroke = (1.0 - smoothstep(0.02, 0.055, abs(f.y + f.x * f.x * 0.5 - 0.05))) * (1.0 - smoothstep(0.22, 0.44, abs(f.x))) * live;
	col = mix(col, vec3(0.92, 0.97, 0.96), stroke * 0.85 * (1.0 - smoothstep(250.0, 700.0, length(VERTEX))));
	float radius = length(wpos.xz-wake.xy);
	float pulse = radius - (1.0-wake.z)*1.85;
	float rings = exp(-abs(pulse)*11.0) + .48*exp(-abs(pulse+.32)*19.0);
	col += vec3(.43,.66,.63)*rings*wake.z;
	ALBEDO = drawn(col);
	ROUGHNESS = mix(0.24, 0.5, shore);
	SPECULAR = 0.16;
	METALLIC = 0.0;
	ALPHA = mix(0.94, 1.0, shore);
}
