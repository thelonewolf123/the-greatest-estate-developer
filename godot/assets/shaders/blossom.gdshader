shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform sampler2D spray : filter_linear_mipmap, repeat_disable;
uniform float dusk = 0.;
varying float wash;
void vertex(){
	vec3 p = MODEL_MATRIX[3].xyz;
	float sway = sin(p.x*1.12+TIME*1.3)+sin(p.z*2.13+TIME*1.9);
	vec3 size = vec3(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[1].xyz),1.);
	// Face the camera while preserving each cluster’s size.
	MODELVIEW_MATRIX = VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0],INV_VIEW_MATRIX[1],INV_VIEW_MATRIX[2],MODEL_MATRIX[3]);
	VERTEX *= size;
	VERTEX.x += .045*sway;
	wash = .78+.22*UV.y+.05*sway;
	NORMAL = normalize(vec3(VERTEX.xy*.74,1.));
}
void fragment(){
	vec4 leaves = texture(spray,UV);
	ALPHA = leaves.a;
	ALPHA_SCISSOR_THRESHOLD = .38;
	vec3 c = COLOR.rgb * wash * (.52+.53*leaves.r);
	ALBEDO = c;
	EMISSION = c*(.17+.5*dusk);
	ROUGHNESS = 1.;
}
