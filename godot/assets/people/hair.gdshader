shader_type spatial;
// Hair cards for the WebGL2 renderer. That renderer has no alpha to coverage, so
// hair is drawn twice: this shader is the solid core (writes depth, casts the
// shadow), and hair_soft.gdshader, set as its next_pass, blends the fine strand
// edges over it. Crowds can skip the second pass; brows and lashes need only it.
// hair_soft.gdshader is this file with SOFT defined: run asset-src/people/hair.py after edits.
// Normals are baked from the whole head of hair and TANGENT runs root to tip.
// Set on_face = 1 on HairBeard, HairBrow and HairLash.
render_mode cull_disabled, depth_draw_opaque, ambient_light_disabled, fog_disabled;
#include "res://assets/people/people_light.gdshaderinc"

uniform sampler2D strand_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 colour : source_color = vec4(0.18, 0.10, 0.06, 1.0);
uniform vec4 tips : source_color = vec4(0.30, 0.18, 0.10, 1.0);
uniform float cut = 0.55;            // cover at which a strand becomes solid
uniform float shine = 1.0;
uniform float on_face = 0.0;         // 1 for beards, brows and lashes: they carry face shapes, which spoil tangents, so their hair is taken to hang
uniform float thin = 1.0;            // below 1 the soft pass is laid on lighter: brows
uniform float grey = 0.0;            // 0..1: share of locks gone grey
uniform vec2 hat = vec2(9.0, 0.0);   // the band of a hat: metres above the eyes, and its rise per metre forward. Hair above it is pressed flat inside
varying float over;
varying float rnd;
varying float occ;
varying vec3 strand;
varying float pale;

void vertex() { rnd = COLOR.g; occ = COLOR.r; over = on_face > 0.5 ? -1.0 : UV2.x - hat.x - hat.y * UV2.y; }

void fragment() {
	vec4 t = texture(strand_tex, UV);
	vec2 px = UV * vec2(textureSize(strand_tex, 0)); vec2 gx = dFdx(px); vec2 gy = dFdy(px);
	float mip = max(0.0, 0.5 * log2(max(min(dot(gx, gx), dot(gy, gy)), 1e-6)) + 0.5);
	float a = clamp(t.a * (1.0 + mip * 0.30) * 1.12, 0.0, 1.0);         // thin strands average away in small mips
	if (on_face < 0.5) a *= smoothstep(0.0, 0.24, COLOR.a + 0.03);                                              // hair thins out where it leaves the skin
	a *= smoothstep(0.002, -0.004, over);
	if (on_face > 0.5) a *= smoothstep(0.02, 0.50, COLOR.b) * smoothstep(1.02, 0.70, COLOR.b);          // no hard ends in a beard
#ifdef SOFT
	ALPHA = a * thin;
#else
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = cut;
#endif
	float g = clamp((sqrt(max(t.r, 0.0)) - 0.28) / 0.62, 0.0, 1.2);     // strand depth, 0 back .. 1 front
	float fine = mix(fract(sin(floor(UV.x * 420.0) * 12.9898) * 43758.5), 0.5, clamp(mip * 0.35, 0.0, 0.8));     // each hair its own shade, not each lock
	float root = on_face > 0.5 ? 0.15 : COLOR.b; float shut = on_face > 0.5 ? mix(occ, 1.0, 0.45) : occ; float tone = mix(rnd, fine, 0.12); float r2 = mix(fract(rnd * 7.31), fine, 0.12);
	vec3 base = mix(lin(colour.rgb), lin(tips.rgb), clamp(smoothstep(0.05, 1.0, root) * 0.75 + (tone - 0.5) * 0.34, 0.0, 1.0));
	base = mix(base, vec3(0.15, 0.145, 0.14), smoothstep(1.0 - grey, 1.15 - grey, r2 * 0.8 + g * 0.2) * step(0.001, grey) * 0.8);
	vec3 n = NORMAL; if (!FRONT_FACING) n = -n;                          // the baked normal points out of the hair on both faces
	NORMAL = normalize(n);
	vec3 down = -(VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	vec3 along = on_face > 0.5 ? normalize(down + vec3((tone - 0.5) * 0.7, 0.0, 0.0)) : TANGENT; along = normalize(along - NORMAL * dot(along, NORMAL));
	strand = normalize(along + n * ((g - 0.6) * 0.30 + (rnd - 0.5) * 0.22));
	pale = sqrt(clamp(dot(base, vec3(0.45)), 0.0, 1.0));                 // light hair scatters: less contrast, less gloss
	vec3 c = base * mix(0.90, 1.10, r2) * mix(mix(0.72, 0.82, pale), mix(1.12, 1.04, pale), smoothstep(0.35, 0.55, g)) * mix(mix(0.62, 0.85, pale), 1.0, smoothstep(0.0, 0.25, root)) * mix(mix(0.55, 0.86, pale), 1.0, shut);
	// The sky's own soft highlight, across the strands.
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz); vec3 hs = normalize(up + VIEW * 1.2);
	float hd = dot(strand, hs); float sky = pow(max(0.0, 1.0 - hd * hd), 5.0) * smoothstep(-0.7, 0.8, dot(NORMAL, up));
	float vd = dot(strand, VIEW); float ring = pow(max(0.0, 1.0 - vd * vd), 3.0);          // upright strands mirror the horizon
	vec3 gl = ((vec3(0.022) + c * 0.45) * sky * mix(0.3, 1.0, g) * sky_zenith + (vec3(0.018) + c * 0.28) * ring * g * g * sky_horizon) * mix(0.35, 1.0, shut) * shine * (1.0 - 0.8 * pale) * 0.25;
	p_soft = NORMAL;
	Lit o = estate(c, NORMAL, 1.0, 0.0, mix(mix(0.40, 0.65, pale), 1.0, shut), gl, VERTEX, VIEW, INV_VIEW_MATRIX, 0.18);
	o.f0 = vec3(0.0);
	o.amb *= SKY_SHARE;
	shelter(o, NORMAL, INV_VIEW_MATRIX, 0.4);
	PEOPLE_DONE(o);
}

void light() {
	float k = cel(dot(NORMAL, LIGHT) - 0.05, 0.05) * cast(ATTENUATION, LIGHT_IS_DIRECTIONAL);
	vec3 h = normalize(LIGHT + VIEW); float a = dot(normalize(strand + NORMAL * 0.09), h);
	float gloss = smoothstep(0.93, 0.96, sqrt(max(0.0, 1.0 - a * a))) * step(0.6, fract(rnd * 3.7)) * (1.0 - on_face);
	PEOPLE_ADD(e_alb * LIGHT_COLOR / PI * SUN_SHARE * k * (1.0 + 0.5 * gloss * shine));
}
