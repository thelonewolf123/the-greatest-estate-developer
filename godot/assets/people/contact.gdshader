shader_type spatial;
// The dark a person's own feet and hem keep off the floor. Laid flat under them by figure.gd.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
instance uniform float strength = 0.5;

void vertex() {
	// Drawn a hand's breadth nearer than it lies: cobbles and carpets stand a little above the ground we walk on.
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	VERTEX += normalize(eye - VERTEX) * 0.07;
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	ALBEDO = vec3(0.012, 0.010, 0.010);
	ALPHA = strength * (0.62 * pow(max(1.0 - r, 0.0), 1.25) + 0.38 * smoothstep(0.42, 0.05, r));
}
