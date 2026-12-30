shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
// Water that falls: a thin sheet with threads of foam running down it. UV.y goes down the
// fall in metres, UV.x across it 0..1. Lit by sky and sun like the water it comes from.
#include "estate_light.gdshaderinc"
uniform sampler2D clouds_ : filter_linear_mipmap, repeat_enable;
uniform float speed = 2.4;
uniform float width = 1.0;                  // metres across, so threads keep their size
uniform float reach = 2.0;                  // metres it falls; it breaks up towards the end
uniform vec3 hue = vec3(0.80, 0.90, 0.92);
global uniform vec3 sun_power;

void fragment() {
	float down = UV.y / reach;
	vec2 p = vec2(UV.x * width, UV.y);
	float t = TIME * speed;
	float a = texture(clouds_, vec2(p.x * 0.90, p.y * 0.16 - t * 0.16)).r;
	float b = texture(clouds_, vec2(p.x * 2.30 + 0.3, p.y * 0.34 - t * 0.38)).g;
	float c = texture(clouds_, vec2(p.x * 0.35, p.y * 0.55 - t * 0.62)).b;
	float thread = a * 0.45 + b * 0.40 + c * 0.15;
	float foam = smoothstep(0.42 - 0.10 * down, 0.70, thread);
	float side = smoothstep(0.0, 0.10, UV.x + (b - 0.5) * 0.10) * smoothstep(1.0, 0.90, UV.x + (a - 0.5) * 0.10);
	vec3 light = sky_light(vec3(0.0, 0.7, 0.7)) + sun_power * 0.16 * max(sun_way.y, 0.0);
	vec3 col = mix(hue * 0.32, vec3(0.90), foam) * light;
	float far = length(VERTEX);
	col = mix(col, haze(normalize((INV_VIEW_MATRIX * vec4(VERTEX, 0.0)).xyz)), 1.0 - exp(-air.a * far));
	ALBEDO = to_screen(film(col));
	ALPHA = side * mix(0.42, 0.95, foam) * smoothstep(1.02, 0.94 - 0.18 * b, down * 0.98);
}
