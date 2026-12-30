// Pictures for everything built: two stacks of tiling materials (1 m and up in the
// first, small things in the second). Made by asset-src/realism/skins.py.
uniform sampler2DArray skins : filter_linear_mipmap_anisotropic, repeat_enable;       // colour
uniform sampler2DArray reliefs : filter_linear_mipmap_anisotropic, repeat_enable;     // bump x, bump y, roughness, hollows
uniform sampler2DArray skins_small : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray reliefs_small : filter_linear_mipmap_anisotropic, repeat_enable;

// Bend normal n (view space) by a bump read at uv, without stored tangents.
vec3 bump(vec3 n, vec3 pos, vec2 uv, vec2 b) {
	vec3 dx = dFdx(pos), dy = dFdy(pos);
	vec2 ux = dFdx(uv), uy = dFdy(uv);
	vec3 px = cross(dy, n), py = cross(n, dx);
	vec3 t = px * ux.x + py * uy.x, s = px * ux.y + py * uy.y;
	float k = inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-20));
	if (dot(cross(dx, dy), n) < 0.0) k = -k;      // the browser renderer draws upside down, which turns dFdy round
	return normalize(t * (b.x * k) + s * (b.y * k) + n * sqrt(max(1.0 - dot(b, b), 0.05)));
}

void skin(vec2 uv, float layer, out vec3 colour, out vec4 relief) {
	if (layer < 31.5) {
		colour = texture(skins, vec3(uv, layer)).rgb;
		relief = texture(reliefs, vec3(uv, layer));
	} else {
		colour = texture(skins_small, vec3(uv, layer - 32.0)).rgb;
		relief = texture(reliefs_small, vec3(uv, layer - 32.0));
	}
	relief.xy = relief.xy * 2.0 - 1.0;
}
