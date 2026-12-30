shader_type spatial;
// The dark a person's own feet and hem keep off the floor. Laid flat under them by figure.gd.
render_mode unshaded, blend_mul, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
instance uniform float depth = 0.5;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = depth * (0.55 * smoothstep(1.0, 0.0, r) + 0.45 * smoothstep(0.55, 0.0, r));
	ALBEDO = vec3(1.0 - a) * vec3(1.0, 0.985, 0.97) ;
}
