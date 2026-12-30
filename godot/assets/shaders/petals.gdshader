shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform float dusk = 0.;
varying float sparkle;
void vertex() {
	float id = float(INSTANCE_ID);
	float age = fract(TIME*(.078+.028*sin(id))+id*.618);
	vec3 pos = MODEL_MATRIX[3].xyz;
	pos.y -= age*7.;
	pos.x += sin(age*8.+id)*.88 + age*1.4;
	pos.z += cos(age*6.+id)*.55;
	float tilt = id+TIME*1.5;
	vec2 corner = mat2(vec2(cos(tilt),sin(tilt)),vec2(-sin(tilt),cos(tilt)))*VERTEX.xy;
	sparkle = smoothstep(0.,.14,age)*(1.-smoothstep(.8,1.,age))*(.8+.2*sin(id+TIME*4.));
	POSITION = PROJECTION_MATRIX*(VIEW_MATRIX*vec4(pos,1.)+vec4(corner,0.,0.));
}
void fragment() {
	vec2 uv = UV-.5;
	float shape = length(uv*vec2(1.1,1.65));
	ALBEDO = mix(vec3(1.,.79,.59),vec3(.62,1.,.87),dusk);
	ALPHA = sparkle*(1.-smoothstep(.17,.36,shape)+.2*(1.-smoothstep(.23,.51,length(uv))));
}
