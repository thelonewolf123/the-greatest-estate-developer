shader_type spatial;
// The pen's line round a person: the same shape again, a little larger, inside out and dark.
// As wide on screen near and far, up to a point; beyond that nobody draws outlines.
render_mode unshaded, cull_front, fog_disabled, shadows_disabled, depth_draw_opaque;
uniform vec4 ink : source_color = vec4(0.10, 0.06, 0.07, 1.0);
uniform float weight = 1.0;
uniform float hold_back = 0.0;        // metres pushed away from the eye, so inner edges do not show

void vertex() {
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	float d = length(v.xyz) * tan(0.5 * 2.0 * atan(1.0 / PROJECTION_MATRIX[1][1]));
	float w = clamp(d * 0.0030, 0.0007, 0.0105) * weight * smoothstep(26.0, 14.0, length(v.xyz));
	vec3 n = normalize((MODELVIEW_NORMAL_MATRIX * NORMAL));
	v.xyz += n * w + normalize(v.xyz) * (w * 0.6 + hold_back);
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() { ALBEDO = ink.rgb; }
