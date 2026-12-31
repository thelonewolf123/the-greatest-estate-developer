class_name FocusLines
extends ColorRect
## Manga focus lines: thin uneven wedges running in from the screen's edges
## towards a centre, leaving a clear ellipse around it. The pattern jumps to
## a new random arrangement about eight times a second.

const SHADER_CODE := """
shader_type canvas_item;

uniform vec2 centre = vec2(0.5, 0.5);
uniform float clear_radius = 0.42;
uniform float density = 1.0;
uniform vec4 line_colour : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float strength = 1.0;

float hash(float n) {
	return fract(sin(n * 127.1 + 311.7) * 43758.5453);
}

void fragment() {
	vec2 d = UV - centre;
	float r = length(d);
	float alpha = 0.0;
	if (r > clear_radius && strength > 0.0) {
		float seed = floor(TIME * 8.0) * 13.17;
		float count = max(floor(96.0 * density), 8.0);
		float cell = TAU / count;
		float a = atan(d.y, d.x);
		float idx = floor((a + PI) / cell);
		float h1 = hash(idx * 1.37 + seed);
		float h2 = hash(idx * 3.11 + seed * 2.3 + 7.0);
		float h3 = hash(idx * 7.73 + seed * 0.7 + 13.0);
		float h4 = hash(idx * 11.9 + seed * 1.9 + 29.0);
		float frac = 0.15 + 0.7 * h1;
		float ca = (idx + frac) * cell - PI;
		float da = abs(mod(a - ca + PI, TAU) - PI);
		float margin = min(frac, 1.0 - frac);
		float half_w = cell * margin * (0.04 + 0.9 * h2 * h2 * h2);
		float r_in = clear_radius * (1.0 + 0.4 * h4);
		float taper = smoothstep(r_in, r_in + 0.03 + 0.10 * h2, r);
		float w = half_w * taper;
		float aa = cell * 0.02;
		float line = 1.0 - smoothstep(max(w - aa, 0.0), w + aa, da);
		line *= taper * step(0.3, h3);
		alpha = line * line_colour.a * strength;
	}
	COLOR = vec4(line_colour.rgb, alpha);
}
"""

var _mat: ShaderMaterial
var _fade_tween: Tween


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	color = Color.WHITE
	_mat = ShaderMaterial.new()
	var shader := Shader.new()
	shader.code = SHADER_CODE
	_mat.shader = shader
	material = _mat
	visible = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


## Shows the lines converging on a UV point with the given line colour and strength.
func show_lines(centre: Vector2, colour := Color.BLACK, strength := 1.0) -> void:
	_kill_fade()
	_mat.set_shader_parameter("centre", centre)
	_mat.set_shader_parameter("line_colour", colour)
	_mat.set_shader_parameter("strength", clampf(strength, 0.0, 1.0))
	modulate.a = 1.0
	visible = true


## Fades the lines out and hides them.
func stop() -> void:
	_kill_fade()
	if not is_inside_tree():
		visible = false
		return
	_fade_tween = create_tween()
	_fade_tween.tween_property(self, "modulate:a", 0.0, 0.1)
	_fade_tween.tween_callback(_hide)


func _hide() -> void:
	if is_inside_tree():
		visible = false


func _kill_fade() -> void:
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_tween = null
