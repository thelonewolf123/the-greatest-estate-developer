// Large soft differences in the land, shared by the ground and the grass on it.
// One small picture of four tileable clouds, read at a few sizes.
uniform sampler2D clouds_ : filter_linear_mipmap, repeat_enable;

// What the meadow's green is multiplied by: lush in some hollows, bleached on some rises.
// broad: clouds at 1/400, near_: clouds at 1/70.
vec3 meadow(vec4 broad, vec4 near_) {
	float dry = smoothstep(0.34, 0.70, broad.r * 0.55 + near_.r * 0.45);
	vec3 c = mix(vec3(0.80, 0.97, 0.74), vec3(1.40, 1.16, 0.95), dry);
	return c * (0.80 + 0.40 * near_.g);
}
