shader_type spatial;
// Hair cards for the WebGL2 renderer. That renderer has no alpha to coverage, so
// hair is drawn twice: this shader is the solid core (writes depth, casts the
// shadow), and hair_soft.gdshader, set as its next_pass, blends the fine strand
// edges over it. Crowds can skip the second pass; brows and lashes need only it.
// hair_soft.gdshader is this file with SOFT defined: run asset-src/people/hair.py after edits.
// Normals are baked from the whole head of hair and TANGENT runs root to tip.
// Set on_face = 1 on HairBeard, HairBrow and HairLash.
render_mode cull_disabled, depth_draw_opaque;

uniform sampler2D strand_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 colour : source_color = vec4(0.18, 0.10, 0.06, 1.0);
uniform vec4 tips : source_color = vec4(0.30, 0.18, 0.10, 1.0);
uniform float cut = 0.55;            // cover at which a strand becomes solid
uniform float shine = 1.0;
uniform float on_face = 0.0;         // 1 for beards, brows and lashes: they carry face shapes, which spoil tangents, so their hair is taken to hang
uniform float grey = 0.0;            // 0..1: share of locks gone grey
varying float rnd;
varying float occ;
varying vec3 strand;
varying float pale;
varying float own;

void vertex() { rnd = COLOR.g; occ = COLOR.r; }

void fragment() {
	vec4 t = texture(strand_tex, UV);
	vec2 px = UV * vec2(textureSize(strand_tex, 0)); vec2 gx = dFdx(px); vec2 gy = dFdy(px);
	float mip = max(0.0, 0.5 * log2(max(min(dot(gx, gx), dot(gy, gy)), 1e-6)) + 0.5);
	float a = clamp(t.a * (1.0 + mip * 0.30) * 1.12, 0.0, 1.0);         // thin strands average away in small mips
#ifdef SOFT
	ALPHA = a;
#else
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = cut;
#endif
	float g = clamp((sqrt(max(t.r, 0.0)) - 0.28) / 0.62, 0.0, 1.2);     // strand depth, 0 back .. 1 front
	float root = COLOR.b; float r2 = fract(rnd * 7.31);
	vec3 base = mix(colour.rgb, tips.rgb, clamp(smoothstep(0.05, 1.0, root) * 0.75 + (rnd - 0.5) * 0.34, 0.0, 1.0));
	base = mix(base, vec3(0.42, 0.41, 0.40), smoothstep(1.0 - grey, 1.15 - grey, r2 * 0.8 + g * 0.2) * step(0.001, grey) * 0.8);
	vec3 n = NORMAL; if (!FRONT_FACING) n = -n;                          // the baked normal points out of the hair on both faces
	NORMAL = normalize(n);
	vec3 down = -(VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	vec3 along = on_face > 0.5 ? normalize(down + vec3((rnd - 0.5) * 0.7, 0.0, 0.0)) : TANGENT; along = normalize(along - NORMAL * dot(along, NORMAL));
	strand = normalize(along + n * ((g - 0.6) * 0.30 + (rnd - 0.5) * 0.22));
	pale = sqrt(clamp(dot(base, vec3(0.45)), 0.0, 1.0));                 // light hair scatters: less contrast, less gloss
	vec3 c = base * mix(0.90, 1.10, r2) * mix(mix(0.42, 0.62, pale), mix(1.30, 1.08, pale), g) * mix(mix(0.62, 0.85, pale), 1.0, smoothstep(0.0, 0.25, root)) * mix(mix(0.55, 0.86, pale), 1.0, occ);
	// The sky's own soft highlight. It sits in the albedo so that the scene's ambient light colours it.
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz); vec3 hs = normalize(up + VIEW * 1.2);
	float hd = dot(strand, hs); float sky = pow(max(0.0, 1.0 - hd * hd), 5.0) * smoothstep(-0.7, 0.8, dot(NORMAL, up));
	float vd = dot(strand, VIEW); float ring = pow(max(0.0, 1.0 - vd * vd), 3.0);          // upright strands mirror the horizon
	vec3 env = (vec3(0.115, 0.092, 0.078) * (0.35 + 0.65 * g) + (vec3(0.150, 0.128, 0.112) + c * 0.6) * sky * mix(0.3, 1.0, g) + (vec3(0.150, 0.125, 0.108) + c * 0.35) * ring * g * g) * mix(0.50, 1.0, occ) * shine * (1.0 - 0.9 * pale);
	own = dot(c, vec3(1.0)) / max(dot(c + env, vec3(1.0)), 1e-4); c += env;       // direct light must not count this part again
	ALBEDO = c;
	AO = mix(mix(0.50, 0.70, pale), 1.0, occ); AO_LIGHT_AFFECT = 0.6;
	ROUGHNESS = 1.0; SPECULAR = 0.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float att = mix(0.16, 1.0, ATTENUATION);
	// Light soaks into a head of hair: wide wrap, and a glow when the sun is behind it.
	float wrap = clamp((ndl + 0.40) / 1.40, 0.0, 1.0); wrap *= mix(wrap, 1.0, 0.45);
	float sl = dot(strand, LIGHT); float across = sqrt(max(0.0, 1.0 - sl * sl));
	float back = pow(clamp(dot(-LIGHT, VIEW), 0.0, 1.0), 6.0) * pow(1.0 - abs(dot(NORMAL, VIEW)), 2.0);
	DIFFUSE_LIGHT += (wrap * mix(0.55, 1.05, across) + back * 1.2 * occ) * att * mix(own, 1.0, 0.05) * LIGHT_COLOR / PI;
	// Two bands across the strands: a tight pale one near the root side, a broad one in the hair's own colour.
	vec3 h = normalize(LIGHT + VIEW);
	float a = dot(normalize(strand + NORMAL * 0.09), h); float b = dot(normalize(strand - NORMAL * 0.13), h);
	float s1 = pow(max(0.0, 1.0 - a * a), 110.0); float s2 = pow(max(0.0, 1.0 - b * b), 14.0);
	float lit = smoothstep(-0.10, 0.70, ndl) * ATTENUATION * mix(0.25, 1.0, occ);
	SPECULAR_LIGHT += (s1 * (0.010 + 0.55 * ALBEDO) + s2 * 0.70 * ALBEDO) * mix(1.0, 0.22, pale) * lit * shine * LIGHT_COLOR;
}
