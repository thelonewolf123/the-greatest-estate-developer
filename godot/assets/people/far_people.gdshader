shader_type spatial;
// A street full of people further off: one small mesh for each kind of dress, every point of it read
// from two pictures (tools/people/bake_far.gd), row by row through walking, talking and standing about.
// INSTANCE_CUSTOM: x this frame's row, y the next one's, z how far between them, w whose colours.
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
#include "res://assets/people/people_light.gdshaderinc"
uniform sampler2D where : filter_nearest, repeat_disable;
uniform sampler2D facing : filter_nearest, repeat_disable;
uniform sampler2D palette : filter_nearest, repeat_disable;       // one row a person: top, lower, hair, skin
uniform vec3 low = vec3(-1.1, -.12, -1.1);
uniform vec3 span = vec3(2.2, 2.32, 2.2);
varying flat float cloth;

void vertex() {
	ivec2 a = ivec2(int(UV.x * float(textureSize(where, 0).x)), int(INSTANCE_CUSTOM.x + .5));
	ivec2 b = ivec2(a.x, int(INSTANCE_CUSTOM.y + .5));
	VERTEX = low + mix(texelFetch(where, a, 0).xyz, texelFetch(where, b, 0).xyz, INSTANCE_CUSTOM.z) * span;
	NORMAL = normalize(mix(texelFetch(facing, a, 0).xyz, texelFetch(facing, b, 0).xyz, INSTANCE_CUSTOM.z) * 2.0 - 1.0);
	int dye = int(COLOR.a * 4.0 + .5);
	vec3 c = COLOR.rgb;
	if (dye > 0) c = pow(texelFetch(palette, ivec2(dye - 1, int(INSTANCE_CUSTOM.w + .5)), 0).rgb, vec3(2.2)) * pow(COLOR.rgb, vec3(1.4));
	else c = pow(COLOR.rgb, vec3(2.2));
	cloth = dye == 4 ? 0.0 : 1.0;
	COLOR.rgb = c;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	p_soft = n;
	vec3 base = mix(vec3(dot(COLOR.rgb, vec3(.27, .60, .13))), COLOR.rgb, .82);
	Lit o = estate(base, n, mix(.55, .92, cloth), 0.0, 1.0, vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	shelter(o, n, INV_VIEW_MATRIX, .8);
	PEOPLE_DONE(o);
}

void light() {
	vec3 power = LIGHT_COLOR * ATTENUATION / PI;
	PEOPLE_ADD(e_alb * power * clamp((dot(NORMAL, LIGHT) + .16) / 1.35, 0.0, 1.0));
}
