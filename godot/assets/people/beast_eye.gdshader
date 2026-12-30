shader_type spatial;
// An animal's eye: wet cornea over a sunk iris, pupil round, slit or barred, with
// the sky, the ground and one soft window mirrored in it.
uniform vec4 iris : source_color = vec4(0.16, 0.07, 0.03, 1.0);
uniform vec4 iris_rim : source_color = vec4(0.02, 0.01, 0.01, 1.0);
uniform vec4 white : source_color = vec4(0.05, 0.03, 0.03, 1.0);
uniform float iris_size = 0.80;
uniform vec2 pupil = vec2(0.46, 0.46);
uniform float glow = 0.0;
uniform float mirror = 0.55;
varying vec3 obj_n;
void vertex() { obj_n = NORMAL; }

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }

void fragment() {
	vec2 p = UV * 2.0 - 1.0; vec3 v = normalize(VIEW); vec3 n = normalize(NORMAL);
	vec3 t = normalize(TANGENT); vec3 b = normalize(cross(n, t));
	vec2 q = p - vec2(dot(v, t), -dot(v, b)) * 0.14 * smoothstep(iris_size, 0.0, length(p));
	float r = length(q) / iris_size; float a = atan(q.y, q.x);
	float streak = 0.75 + 0.25 * sin(a * 37.0 + sin(a * 11.0) * 2.0) * sin(a * 23.0 + 1.3) + 0.12 * hash(floor(vec2(a * 40.0, r * 6.0)));
	vec3 c = mix(iris.rgb * streak * 1.5, iris.rgb * 0.8, smoothstep(0.2, 0.75, r)); c = mix(c, iris_rim.rgb, smoothstep(0.72, 0.98, r));
	c = mix(c, white.rgb, smoothstep(0.98, 1.06, r));
	c *= smoothstep(0.92, 1.10, length(q / iris_size / pupil));
	c *= mix(0.45, 1.0, smoothstep(0.95, 0.55, length(p)));
	ALBEDO = c; ROUGHNESS = 0.06; SPECULAR = 0.6;
	vec3 m = reflect(-v, n); vec3 w = (inverse(VIEW_MATRIX) * vec4(m, 0.0)).xyz;
	float fr = 0.05 + 0.75 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 4.0);
	vec3 env = mix(vec3(0.10, 0.075, 0.05), vec3(0.55, 0.66, 0.82), smoothstep(-0.10, 0.45, w.y));
	float win = smoothstep(0.945, 0.965, dot(m, normalize(vec3(-0.36, 0.62, 0.72)))); float soft = smoothstep(0.90, 0.99, dot(m, normalize(vec3(0.42, -0.30, 0.85))));
	EMISSION = env * fr * mirror + vec3(1.0, 0.98, 0.94) * win * 0.85 * mirror * 1.6 + iris.rgb * soft * 0.35 * mirror + c * glow;
}
