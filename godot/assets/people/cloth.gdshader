shader_type spatial;
// Clothes, leather and metal of one whole outfit in one surface.
// baked:  RG folds (tangent space), B cavity, A distance to the pattern edge (1 = 30 mm or more)
// fabric: tiling weaves, one per layer (see asset-src/people/fabrics.py): RG normal, B albedo or pattern, A roughness
// vertex colour: r occlusion, g region / 8, b dirt, a edge wear.  UV2 is in metres along the cloth.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D baked : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray fabric : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 region_colour[8] : source_color;   // cloth colour, a = how much the tone wanders
uniform vec4 region_second[8] : source_color;   // damask ground, or the thread colour of the stitching
uniform vec4 region_cloth[8];                   // x fabric layer, y tiles per metre, z weave depth, w stitching 0..2 rows
uniform vec4 region_surf[8];                    // x roughness, y metallic, z sheen, w how readily it wears and soils
uniform vec4 lining : source_color = vec4(.30, .22, .16, 1.0);
uniform vec4 dirt_colour : source_color = vec4(.30, .23, .15, 1.0);
uniform float dirt = 1.0;
uniform float fold_depth = 1.25;
uniform float wet = 0.0;
uniform float saturation = .80;                 // the game's film curve makes dyes louder than they are

varying flat int region;
varying flat float seed;

void vertex() {
	region = clamp(int(COLOR.g * 8.0 + .5), 0, 7);
	seed = fract(sin(dot(NODE_POSITION_WORLD.xz, vec2(12.9898, 78.233))) * 437.5);
}

void fragment() {
	vec4 b = texture(baked, UV);
	vec4 cloth = region_cloth[region], surf = region_surf[region], col = region_colour[region], second = region_second[region];
	vec2 st = UV2 * cloth.y;
	vec4 f = texture(fabric, vec3(st, cloth.x));
	float broad = (textureLod(fabric, vec3(UV2 * 1.1 + .37 + seed, 7.0), 4.0).b + textureLod(fabric, vec3(UV2.yx * 3.7 + seed, 7.0), 4.0).b - 1.36) * 1.5;  // slow drift of the dye
	float back = FRONT_FACING ? 0.0 : 1.0;

	vec2 n = (b.rg * 2.0 - 1.0) * fold_depth + (f.rg * 2.0 - 1.0) * cloth.z;

	bool figured = abs(cloth.x - 3.0) < .5;
	vec3 base = figured ? mix(second.rgb, col.rgb, f.b) : col.rgb * mix(1.0, f.b * 1.22, clamp(cloth.z * 1.2, .35, 1.0));
	base *= 1.0 + broad * col.a * .40;
	base = mix(base, base.gbr, clamp(broad * .10, -.03, .03));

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
	float seam = (1.0 - smoothstep(.2, 1.5 + aa, d)) * step(.01, 1.0 - b.a);
	base *= 1.0 - .28 * seam * near;

	float occ = COLOR.r * mix(1.0, b.b, .85);
	float wear = clamp(COLOR.a * (1.3 - b.b * .3) * (.55 + f.b * .75) + (1.0 - smoothstep(0.0, 2.5 + aa, d)) * .45 * step(.01, 1.0 - b.a), 0.0, 1.0) * surf.w;
	base = mix(base, mix(vec3(dot(base, vec3(.3, .55, .15))), base, .72) * 1.38 + .018, wear * .55 * (1.0 - surf.y));
	float grime = clamp(COLOR.b * dirt * surf.w * (.75 + broad * 2.2), 0.0, 1.0);
	base = mix(base, dirt_colour.rgb * (.65 + .5 * f.b), grime * .62);
	base = mix(base, lining.rgb * (.7 + .35 * f.b), back * (1.0 - surf.y));
	base *= mix(1.0, .8, back);

	// fibres standing off the surface catch light at the rim
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	base += (base * 1.3 + .035) * rim * surf.z * occ;
	base *= mix(vec3(1.0), mix(vec3(.50, .46, .50), vec3(1.0), occ), .75);   // folds keep their colour as they darken

	base = mix(vec3(dot(base, vec3(.27, .60, .13))), base, saturation);
	ALBEDO = max(base, vec3(0.0)) * (1.0 - .35 * wet);
	ROUGHNESS = clamp(mix(surf.x, surf.x * f.a * 1.18, .8) + grime * .2 - wear * .10 * surf.y - wet * .35, .16, 1.0);
	METALLIC = surf.y * (1.0 - grime * .8) * (1.0 - back);
	SPECULAR = mix(.28, .5, surf.y) * (1.0 - .5 * surf.z);
	AO = occ;
	AO_LIGHT_AFFECT = .35;
	NORMAL_MAP = vec3(clamp(n, vec2(-.95), vec2(.95)) * .5 + .5, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
}
