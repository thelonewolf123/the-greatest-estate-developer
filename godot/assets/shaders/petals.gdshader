shader_type spatial;
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
// Loose petals, drifting and turning on their way down. Lit by the sky they fall through.
#include "estate_light.gdshaderinc"
uniform float dusk = 0.;
uniform vec3 dye : source_color = vec3(1.);
varying float shown;
varying float face;
void vertex() {
	float id = float(INSTANCE_ID);
	float age = fract(TIME*(.050+.018*sin(id))+id*.618);
	vec3 pos = MODEL_MATRIX[3].xyz;
	pos.y -= age*7.4;
	pos.x += sin(age*9.+id)*.7 + age*1.8;
	pos.z += cos(age*7.+id)*.5;
	float tilt = id+TIME*2.1;
	face = cos(TIME*3.3+id*2.1);
	vec2 corner = mat2(vec2(cos(tilt),sin(tilt)),vec2(-sin(tilt),cos(tilt)))*(VERTEX.xy*vec2(1.,.25+.75*abs(face)));
	shown = smoothstep(0.,.06,age)*(1.-smoothstep(.93,1.,age));
	POSITION = PROJECTION_MATRIX*(VIEW_MATRIX*vec4(pos,1.)+vec4(corner*step(.01,shown),0.,0.));
}
void fragment() {
	vec2 uv = (UV-.5)*2.;
	if (length(uv*vec2(1.,1.5)+vec2(0.,.25*uv.x*uv.x)) > .92*shown) discard;
	vec3 c = lin(dye)*.75;
	EMISSION = to_screen(film(c*(sky_light(vec3(0.,1.,0.))*(.75+.35*face)+vec3(.45)*air_more.z+vec3(.5)*dusk)));
	ALBEDO = vec3(0.); ROUGHNESS = 1.; SPECULAR = 0.;
}
void light() {}
