shader_type spatial;
// Clothes, leather and metal of one whole outfit in one surface.
// baked:  RG folds (tangent space), B cavity, A distance to the pattern edge (1 = 30 mm or more)
// fabric: tiling weaves, one per layer (see asset-src/people/fabrics.py): RG normal, B albedo or pattern, A roughness
// vertex colour: r occlusion, g region / 8, b dirt, a edge wear.  UV2 is in metres along the cloth.
render_mode ambient_light_disabled, fog_disabled, cull_disabled;
#include "res://assets/people/people_light.gdshaderinc"

uniform sampler2D baked : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray fabric : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 region_colour[8] : source_color;   // cloth colour, a = how much the tone wanders
uniform vec4 region_second[8] : source_color;   // damask ground, or the thread colour of the stitching
uniform vec4 region_cloth[8];                   // x fabric layer, y tiles per metre, z weave depth, w stitching 0..2 rows
uniform vec4 region_surf[8];                    // x roughness, y metallic, z sheen, w how readily it wears and soils
uniform vec4 lining : source_color = vec4(.30, .22, .16, 1.0);
uniform vec4 dirt_colour : source_color = vec4(.30, .23, .15, 1.0);
uniform float dirt = 0.25;
uniform float fold_depth = 1.0;
uniform float wet = 0.0;
uniform float saturation = .98;                 // the game's film curve makes dyes louder than they are

varying flat int region;
varying flat float seed;
varying float fuzz;
varying float shut;

void vertex() {
	region = clamp(int(COLOR.g * 8.0 + .5), 0, 7);
	seed = fract(sin(dot(NODE_POSITION_WORLD.xz, vec2(12.9898, 78.233))) * 437.5);
}

void fragment() {
	vec4 b = texture(baked, UV);
	vec4 cloth = region_cloth[region], surf = region_surf[region], col = vec4(lin(region_colour[region].rgb), region_colour[region].a), second = vec4(lin(region_second[region].rgb), 1.0);
	vec2 st = UV2 * cloth.y;
	vec4 f = texture(fabric, vec3(st, cloth.x));
	float broad = (textureLod(fabric, vec3(UV2 * 1.1 + .37 + seed, 7.0), 4.0).b + textureLod(fabric, vec3(UV2.yx * 3.7 + seed, 7.0), 4.0).b - 1.36) * 1.5;  // slow drift of the dye
	float back = FRONT_FACING ? 0.0 : 1.0;

	vec2 n = (b.rg * 2.0 - 1.0) * fold_depth + (f.rg * 2.0 - 1.0) * cloth.z * .04;

	bool figured = abs(cloth.x - 3.0) < .5;
	vec3 base = figured ? mix(second.rgb, col.rgb, f.b) : col.rgb * mix(1.0, f.b * 1.22, .10);
	base *= 1.0 + broad * col.a * .04;
	base = mix(base, base.gbr, clamp(broad * .05, -.015, .015));

	// needlework: a groove on the seam itself, then one or two rows of real stitches
	float d = b.a * 30.0;                                  // millimetres to the edge
	float aa = max(fwidth(d), .15);
	float near = 1.0 - smoothstep(.6, 3.0, aa);
	if (cloth.w > .5 && b.a < .9) {
		float across = abs(d - 5.0);
		if (cloth.w > 1.5) across = min(across, abs(d - 9.5));
		float dash = fract((UV2.x + UV2.y) * 210.0); dash = smoothstep(.0, .12, dash) * (1.0 - smoothstep(.62, .74, dash));
		float line = 1.0 - smoothstep(.45, .45 + aa, across);
		float dent = 1.0 - smoothstep(.3, 2.2 + aa, across);
		base *= 1.0 - .16 * dent * near;
		base = mix(base, (figured ? col.rgb : second.rgb), line * dash * near * .85);
	}
	float seam = (1.0 - smoothstep(.4, 2.2 + aa, d)) * step(.01, 1.0 - b.a);
	base *= 1.0 - .62 * seam * near;

	float occ = COLOR.r * mix(1.0, b.b, .85);
	float wear = clamp(COLOR.a * (1.3 - b.b * .3) * (.55 + f.b * .75) + (1.0 - smoothstep(0.0, 2.5 + aa, d)) * .45 * step(.01, 1.0 - b.a), 0.0, 1.0) * surf.w * .35;
	base = mix(base, mix(vec3(dot(base, vec3(.3, .55, .15))), base, .72) * 1.38 + .018, wear * .55 * (1.0 - surf.y));
	float grime = clamp(COLOR.b * dirt * surf.w * (.80 + broad * .9), 0.0, 1.0);
	base = mix(base, lin(dirt_colour.rgb) * (.65 + .5 * f.b), grime * .50);
	base = mix(base, lin(lining.rgb) * (.7 + .35 * f.b), back * (1.0 - surf.y));
	base *= mix(1.0, .8, back);

	// fibres standing off the surface catch light at the rim
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	
	base *= mix(vec3(1.0), mix(vec3(.50, .46, .50), vec3(1.0), occ), .75);   // folds keep their colour as they darken

	base = mix(vec3(dot(base, vec3(.27, .60, .13))), base, saturation);
	base = max(base, vec3(0.0)) * (1.0 - .45 * wet);
	float rough = clamp(mix(surf.x, surf.x * f.a * 1.18, .8) + grime * .2 - wear * .10 * surf.y - wet * .35, mix(.16, .34, surf.y), 1.0);
	base *= mix(1.0, 0.52, surf.y);                                  // steel is darker than the sky it mirrors
	float metal = surf.y * (1.0 - grime * .8) * (1.0 - back);
	vec3 face = NORMAL;                                              // Godot has already turned it towards us on a back face
	p_soft = normalize(face);
	vec3 nn = bend(face, TANGENT, BINORMAL, clamp(n, vec2(-.95), vec2(.95)));
	NORMAL = nn;
	base = pow(base, vec3(.90));
	vec3 even = normalize(mix(nn, VIEW, .45));
	Lit o = estate(base, metal > .3 ? nn : even, metal > .3 ? rough : 1.0, metal, mix(.12, 1.0, occ), vec3(0.0), VERTEX, VIEW, INV_VIEW_MATRIX, 0.0);
	o.f0 = mix(vec3(mix(.022, .04, surf.y)) * (1.0 - .5 * surf.z), base, metal);
	fuzz = surf.z; shut = occ;
	o.amb *= SKY_SHARE;
	shelter(o, even, INV_VIEW_MATRIX, 0.45);
	PEOPLE_DONE(o);
}

void light() {
	float f = dot(NORMAL, LIGHT), g = dot(p_soft, LIGHT);
	vec3 power = LIGHT_COLOR / PI * SUN_SHARE * cast(ATTENUATION, LIGHT_IS_DIRECTIONAL);
	float k = cel(mix(g, f, .28) - .24, .03);                       // folds are cut out of the cloth as one darker tone
	vec3 got = e_alb * power * k * mix(.8, 1.0, shut);
	vec3 h = normalize(LIGHT + VIEW); float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float shine = max(max(e_f0.r, e_f0.g), e_f0.b);                  // leather and metal: one hard glint
	got += power * k * smoothstep(.965, .98, ndh) * smoothstep(.05, .5, shine) * (e_f0 * 2.0);
	PEOPLE_ADD(got);
}
