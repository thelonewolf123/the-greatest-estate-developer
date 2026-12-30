// The web build draws with OpenGL, which takes ALBEDO as a screen colour (sRGB) and hands over source_color uniforms
// the same way; Forward+ works in linear light. drawn() goes round the finished colour, plain() round such a uniform.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
vec3 drawn(vec3 c) { c = max(c, vec3(0.0)); return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308))); }
vec3 plain(vec3 c) { return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045))); }
#else
vec3 drawn(vec3 c) { return c; }
vec3 plain(vec3 c) { return c; }
#endif
