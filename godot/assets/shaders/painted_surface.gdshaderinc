render_mode specular_disabled;
// Houses, props, people: the model's own colours, laid on in pencil strokes. tint colours the stone of a house.
// Things that move (moves = 1) carry their own hatching, drawn on the model; all else is hatched by ink.gdshader,
// which knows them apart by the roughness.
#include "paint.gdshaderinc"
varying float sunny;      // see faded()
uniform vec4 tint : source_color = vec4(1.0);
uniform bool srgb_vertices = false;
uniform float dab = 1.6;
uniform float moves = 0.0;
varying vec3 at;
varying vec3 side;
varying float hatch;
#ifdef BOOT
// Shin and boot share a mesh. Blend through the soft leather above the ankle.
instance uniform float ankle = 0.0;
#endif
void vertex() {
#ifdef BOOT
	if (ankle != 0.0) {
		float a = ankle * (1.0 - smoothstep(-0.37, -0.25, VERTEX.y));
		mat2 turn = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
		vec2 pivot = vec2(-0.39, 0.0);
		VERTEX.yz = pivot + turn * (VERTEX.yz - pivot);
		NORMAL.yz = turn * NORMAL.yz;
	}
#endif
	at = moves > 0.5 ? VERTEX : (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	side = abs(moves > 0.5 ? NORMAL : (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
void fragment() {
	sunny = faded(length(VERTEX));
	vec2 uv = side.y > 0.7 ? at.xz : (side.x > side.z ? at.zy : at.xy);
	float d = dabs(uv * dab * (1.0 + 3.0 * moves));
	vec3 c = (srgb_vertices ? pow(max(COLOR.rgb, vec3(0.0)),vec3(2.2)) : COLOR.rgb) * plain(tint.rgb);
	vec3 a = mix(c * vec3(0.84, 0.83, 0.90), c * vec3(1.12, 1.08, 1.0), d);
	float darker = 1.0;
	ROUGHNESS = mix(1.0, 0.8, moves);
	hatch = 0.0;
	if (moves > 0.5) {
		float z = length(VERTEX), s = exp2(floor(log2(max(z, 1.5) * 0.0055)));
		float q = (uv.y * 0.82 - uv.x * 0.57) / s;
		hatch = (1.0 - smoothstep(0.12, 0.30, abs(fract(q) - 0.5))) * mix(0.6, 1.0, p_noise(uv / s * 0.12)) * (1.0 - smoothstep(18.0, 40.0, z));
		darker = 1.0 - 0.10 * hatch;
	}
	ALBEDO = drawn(a * darker);
}
void light() {
	float lit = steps(dot(NORMAL, LIGHT)) * ATTENUATION;
	DIFFUSE_LIGHT += lit * (1.0 - hatch * 0.22 * (1.0 - smoothstep(0.4, 0.95, lit))) * sunny * LIGHT_COLOR / PI;
}
