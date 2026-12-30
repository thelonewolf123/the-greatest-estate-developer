shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, ambient_light_disabled, fog_disabled, shadows_disabled;
// Soft smoke that takes its colour from the sky and hides its own square.
#include "estate_light.gdshaderinc"
uniform sampler2D clouds_ : filter_linear_mipmap, repeat_enable;
uniform vec3 body = vec3(0.62, 0.60, 0.57);
varying float id;
void vertex() {
	mat4 turn = mat4(normalize(INV_VIEW_MATRIX[0]) * length(MODEL_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]) * length(MODEL_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]) * length(MODEL_MATRIX[2]), MODEL_MATRIX[3]);
	float a = INSTANCE_CUSTOM.x;
	VERTEX.xy = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy;
	MODELVIEW_MATRIX = VIEW_MATRIX * turn;
	id = float(INSTANCE_ID) * 0.37;
}
void fragment() {
	vec2 q = UV - 0.5;
	float n = texture(clouds_, UV * 0.23 + id).r * 0.6 + texture(clouds_, UV * 0.61 + id * 1.7).g * 0.4;
	float round_ = 1.0 - smoothstep(0.08, 0.5, length(q) + (n - 0.5) * 0.35);
	vec3 lit = body * (sky_light(vec3(0.0, 1.0, 0.0)) * 0.75 + sky_glow * 0.6);
	ALBEDO = to_screen(film(lit));
	ALPHA = COLOR.a * round_ * smoothstep(0.2, 0.7, n + 0.25);
}
