shader_type spatial;
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
// Trees in the distance: one upright picture each, turned to the eye, rounded by its light.
#include "estate_light.gdshaderinc"
uniform sampler2D pictures : filter_linear_mipmap, repeat_disable;     // 4 x 4 portraits
uniform vec2 near_edge = vec2(80.0, 86.0);
varying float show;
varying vec3 mood;
varying vec3 right_;
float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	float s = length(MODEL_MATRIX[1].xyz);
	vec3 eye = INV_VIEW_MATRIX[3].xyz - root;
	float far = length(eye);
	vec3 way = normalize(vec3(eye.x, 0.0001, eye.z));
	vec3 r = vec3(way.z, 0.0, -way.x);
	float flip = speck(root.xz + 5.0) < 0.5 ? -1.0 : 1.0;
	show = smoothstep(near_edge.x, near_edge.y, far);
	VERTEX = show <= 0.0 || s < 0.01 ? vec3(0.0) : (r * VERTEX.x * INSTANCE_CUSTOM.y + vec3(0.0, VERTEX.y * INSTANCE_CUSTOM.y, 0.0)) ;
	// the instance only scales and moves, so model space is turned back here
	VERTEX = transpose(mat3(MODEL_MATRIX)) * VERTEX / max(s, 0.01);
	right_ = r;
	float cell = INSTANCE_CUSTOM.x;
	UV = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + clamp(vec2(flip * (UV.x - 0.5) + 0.5, UV.y), 0.004, 0.996)) / 4.0;
	UV2 = vec2(0.0);
	float a = speck(root.xz * 0.37), b = speck(root.zx * 0.71 + 3.0), region = 0.5 + 0.25 * (sin(root.x * 0.021 + root.z * 0.013) + sin(root.z * 0.029 - root.x * 0.011));
	mood = vec3(0.88 + 0.30 * a, 0.90 + 0.20 * mix(a, b, .5), 0.80 + 0.30 * b) * (0.86 + 0.26 * region);
	COLOR = vec4(flip, 0.0, 0.0, 1.0);
}
void fragment() {
	float grain = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
	vec4 c = texture(pictures, UV);
	if (c.a < 0.42 || show <= grain) discard;
	vec2 q = fract(UV * 4.0);
	float side = (q.x - 0.5) * 2.0 * COLOR.r, high = 1.0 - q.y;
	vec3 fw = vec3(-right_.z, 0.0, right_.x);
	vec3 n = normalize(right_ * side * 1.5 + vec3(0.0, high * 1.1 - 0.15, 0.0) + fw * 0.62);
	n = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	NORMAL = n;
	// The gaps between the sprays go dark, as they do on the trees near by.
	vec3 leaf = lin(c.rgb);
	float lit = smoothstep(0.02, 0.16, dot(leaf, vec3(0.30, 0.59, 0.11)));
	n = normalize(n + (VIEW_MATRIX * vec4(0.0, lit * 0.7 - 0.45, 0.0, 0.0)).xyz);
	Lit o = estate(leaf * mix(0.42, 1.0, lit) * mood, n, 0.9, 0.0, (0.38 + 0.50 * high) * mix(0.55, 1.0, lit), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.28);
	ESTATE_DONE(o);
}
#include "estate_light_pass.gdshaderinc"
