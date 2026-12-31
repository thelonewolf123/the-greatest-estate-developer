// People and animals under the estate's light (see assets/shaders/estate_light.gdshaderinc).
// fragment() finishes with PEOPLE_DONE(o); light() works out its own bounce and hands
// it to PEOPLE_ADD(got), so skin, hair and cloth keep their own way of catching light.
#include "res://assets/shaders/estate_light.gdshaderinc"
varying vec3 p_soft;                 // the smooth normal under the pores and folds, view space

#define PEOPLE_DONE(o) ESTATE_DONE(o)
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
#define PEOPLE_ADD(got) { vec3 p_b = film(mix(e_amb, e_fog.rgb, e_fog.a)); vec3 p_a = film(mix(e_amb + (got), e_fog.rgb, e_fog.a)); if (LIGHT_IS_DIRECTIONAL && sun_split) DIFFUSE_LIGHT += to_linear(max(to_screen(p_a) - to_screen(p_b), vec3(0.0))); else DIFFUSE_LIGHT += p_a - p_b; }
#else
#define PEOPLE_ADD(got) { DIFFUSE_LIGHT += film(mix(e_amb + (got), e_fog.rgb, e_fog.a)) - film(mix(e_amb, e_fog.rgb, e_fog.a)); }
#endif

// Where the light comes from around this person: xyz towards the open sky or the windows,
// w how much sky there is (1 in a field, .3 in a hall). scripts/people/figure.gd feels for it.
instance uniform vec4 opening = vec4(0.0, 1.0, 0.0, 1.0);

// Shape the sky's light: a street, a porch or a room lets it in from one side.
void shelter(inout Lit o, vec3 n_view, mat4 inv_view, float strength) {
	vec3 n = normalize((inv_view * vec4(n_view, 0.0)).xyz);
	float from = dot(n, normalize(opening.xyz + vec3(0.0, 0.0001, 0.0)));
	float shut = 1.0 - opening.w;
	float shape = mix(1.0, 0.42 + 0.95 * smoothstep(-0.75, 1.0, from), strength * (0.55 + 0.45 * shut));
	o.amb *= mix(0.34, 1.0, opening.w) * shape;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	o.base = to_screen(film(mix(o.amb, o.fog.rgb, o.fog.a)));
#else
	o.base = film(mix(o.amb, o.fog.rgb, o.fog.a));
#endif
}

vec3 bend(vec3 n, vec3 t, vec3 b, vec2 q) { return normalize(normalize(n) * sqrt(max(0.06, 1.0 - min(dot(q, q), 0.94))) + normalize(t) * q.x + normalize(b) * q.y); }

float p_ggx(float ndh, float a) { float a2 = a * a; float d = ndh * ndh * (a2 - 1.0) + 1.0; return a2 / max(d * d, 1e-4); }
float p_vis(float ndl, float ndv, float rough) { float k = (rough + 1.0) * (rough + 1.0) / 8.0; return 0.25 / ((ndl * (1.0 - k) + k) * (ndv * (1.0 - k) + k)); }

// ---- the drawn look: flat colour, one clean shadow, an ink line (docs/manhwa-direction.md)
const float SKY_SHARE = 1.42;        // the shadow side is a colour, not darkness
const float SUN_SHARE = 0.78;
float cel(float x, float soft) { return smoothstep(-soft, soft, x); }
// A cast shadow with a drawn edge. Lamps keep their falloff.
float cast(float a, bool sun) { return sun ? smoothstep(0.10, 0.34, a) : a; }
