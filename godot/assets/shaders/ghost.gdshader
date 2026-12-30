shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_opaque, fog_disabled, shadows_disabled;
// The piece that comes next, seen as Lloyd sees it: the real thing drawn in light. Bright
// along its edges, faint in its faces, with a slow gleam passing over it.
uniform vec3 gold = vec3(1.0, 0.80, 0.36);
uniform float strength = 1.0;
uniform float own_colour = 0.0;             // 1: glass, each piece lit in the colour it was given
uniform float above = -100.0;               // nothing under this height: that part is built already
varying vec3 at;
varying float height;
void vertex() {
	height = VERTEX.y;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX += NORMAL * 0.004;
}
void fragment() {
	if (height < above) discard;
	vec3 hue = mix(gold, COLOR.rgb, own_colour);
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), VIEW)), 2.2);
	float edge = clamp(length(fwidth(NORMAL)) * 1.6, 0.0, 1.0);             // where two faces meet
	float sweep = fract((at.x + at.z) * 0.16 + at.y * 0.30 - TIME * 0.34);
	float gleam = smoothstep(0.0, 0.10, sweep) * smoothstep(0.34, 0.10, sweep);
	float breath = 0.5 + 0.5 * sin(TIME * 2.6);
	float a = 0.20 + 0.09 * breath + 0.38 * rim + 0.42 * edge + 0.26 * gleam;
	ALBEDO = mix(hue, vec3(1.0, 0.97, 0.84), clamp(0.65 * edge + 0.55 * gleam + 0.3 * rim, 0.0, 1.0));
	ALPHA = clamp(a * strength, 0.0, 0.92);
}
