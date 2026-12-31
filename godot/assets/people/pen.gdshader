shader_type spatial;
// Brows and lashes as strokes of the pen, on the same cards the hairs used to lie on.
// UV runs from the nose outwards, and across the stroke. COLOR.g: 1 the upper lid, 0 the lower.
render_mode cull_disabled, ambient_light_disabled, fog_disabled, shadows_disabled;
#include "res://assets/people/people_light.gdshaderinc"
uniform vec4 colour : source_color = vec4(0.10, 0.06, 0.05, 1.0);
uniform float lash = 0.0;
uniform float weight = 1.0;
varying float upper;

void vertex() { upper = COLOR.g; }

void fragment() {
	float x = (UV.x - 0.723) / 0.270, y = lash > 0.5 ? (UV.y - 0.9253) / 0.0692 : (UV.y - 0.8276) / 0.0908;
	float d;
	if (lash > 0.5) {
		float up = 0.30 + 0.45 * smoothstep(0.1, 0.9, x);
		up += 0.42 * smoothstep(0.62, 0.95, x) * abs(fract(x * 7.0) - 0.5) * 2.0;      // two or three points at the outer corner
		float low = 0.13 * smoothstep(0.35, 0.8, x);
		d = (upper > 0.5 ? up : low) - y;
	} else {
		float w = 0.36 * weight * smoothstep(-0.06, 0.10, x) * (1.0 - 0.86 * smoothstep(0.35, 1.0, x));
		d = w - abs(y - mix(0.58, 0.46, x));
	}
	ALPHA = clamp(d / max(fwidth(d), 0.0001) + 0.5, 0.0, 1.0);
	vec3 n = normalize(VIEW);
	p_soft = n;
	NORMAL = n;
	Lit o = estate(lin(colour.rgb), n, 1.0, 0.0, 1.0, vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = vec3(0.0);
	PEOPLE_DONE(o);
}

void light() { PEOPLE_ADD(e_alb * LIGHT_COLOR / PI * 0.5 * ATTENUATION); }
