shader_type spatial;
render_mode specular_disabled;
varying vec3 at;
varying vec3 axis;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
	axis = abs(normalize(mat3(MODEL_MATRIX) * NORMAL));
}

float grain(vec2 pos) {
	vec3 p = fract(pos.xyx * vec3(.1031,.1030,.0973));
	p += dot(p,p.yzx+33.33);
	return fract((p.x+p.y)*p.z);
}

void fragment() {
	vec2 face = axis.y > .7 ? at.xz : vec2(axis.x > axis.z ? at.z : at.x,at.y);
	vec2 pixel = floor(face*16.);
	vec3 base = COLOR.rgb;
	bool wood = base.r > base.g*1.27 && base.g > base.b*1.12;
	bool stone = base.r > base.b && base.r < base.b*1.31 && axis.y < .7;
	vec2 cell = pixel / (wood ? vec2(16.,4.) : vec2(14.,7.));
	cell.x += mod(floor(cell.y),2.)*.5;
	float pattern = .94+.12*grain(floor(cell))+.065*(grain(pixel)-.5);
	if (stone && (fract(cell.y)<.1 || fract(cell.x)<.065)) pattern *= .86;
	if (wood) pattern += .10*(grain(floor(pixel/vec2(6.,1.)))-.5);
	float near_weight = 1.-smoothstep(15.,60.,length(VERTEX));
	ALBEDO = base*mix(1.,pattern,near_weight);
	ROUGHNESS = .9;
	if (base.r > .95 && base.g > .49 && base.b < .51) EMISSION = base*.25;
}
