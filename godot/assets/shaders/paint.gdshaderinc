#include "web.gdshaderinc"
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
const float daylight = 0.9;
// There sunlight is added on top of the finished, fogged picture, which makes it too strong far away: this much of it is right.
float faded(float far) { return mix(1.0, max(0.3, 1.0 - 1.25 * (1.0 - exp(far * -0.0004))), daylight); }
#else
float faded(float far) { return 1.0; }
#endif
// Shared by everything drawn: noise, pencil strokes and light that falls in two soft steps as in a coloured drawing.
float p_hash(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031,.1030,.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float p_noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(p_hash(i), p_hash(i + vec2(1, 0)), f.x), mix(p_hash(i + vec2(0, 1)), p_hash(i + vec2(1, 1)), f.x), f.y);
}
// short strokes of a coloured pencil, laid side by side: 0..1
float dabs(vec2 p) {
	vec2 q = vec2(p.x * 0.94 + p.y * 0.34, p.y * 0.94 - p.x * 0.34);
	q.y += (p_noise(p * 0.22) - 0.5) * 1.6;
	float strokes = p_noise(vec2(q.x * 0.55, q.y * 5.2)) * 0.6 + p_noise(vec2(q.x * 1.3 + 7.0, q.y * 11.0)) * 0.4;
	return clamp(strokes * 0.75 + p_noise(p * 0.45 + 3.0) * 0.25, 0.0, 1.0);
}
float steps(float nl) { return smoothstep(-0.04, 0.16, nl) * 0.62 + smoothstep(0.38, 0.62, nl) * 0.38; }
