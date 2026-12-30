// The second half of estate_light.gdshaderinc. Include it after fragment().
void light() {
#ifdef MINE
	if (LIGHT_IS_DIRECTIONAL && at.x > lamp_row.x + 9.0) { DIFFUSE_LIGHT += vec3(0.0); } else {      // no sun this deep in the hill
#endif
	float nl = dot(NORMAL, LIGHT);
	vec3 power = LIGHT_COLOR * ATTENUATION / PI;
	vec3 got = e_alb * power * max(nl, 0.0);
	if (e_through > 0.0) got += e_alb * power * e_through * (max(-nl, 0.0) * 0.8 + 0.2) * vec3(1.05, 1.1, 0.6);
	if (nl > 0.0) {
		vec3 h = normalize(LIGHT + VIEW);
		float nh = max(dot(NORMAL, h), 0.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = max(dot(LIGHT, h), 0.0);
		float a = max(e_rough * e_rough, 0.006), a2 = a * a;
		float d = nh * nh * (a2 - 1.0) + 1.0;
		float k = a * 0.5;
		float vis = 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k));
		vec3 f = e_f0 + (1.0 - e_f0) * pow(1.0 - lh, 5.0);
		got += min(a2 / (d * d) * vis, 40.0) * f * power * nl;
	}
	vec3 before = film(mix(e_amb, e_fog.rgb, e_fog.a));
	vec3 after = film(mix(e_amb + got, e_fog.rgb, e_fog.a));
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	if (LIGHT_IS_DIRECTIONAL && sun_split) DIFFUSE_LIGHT += to_linear(max(to_screen(after) - to_screen(before), vec3(0.0)));
	else DIFFUSE_LIGHT += after - before;
#else
	DIFFUSE_LIGHT += after - before;
#endif
#ifdef MINE
	}
#endif
}
