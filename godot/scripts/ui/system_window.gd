class_name SystemWindow
extends CanvasLayer
## The System: translucent blue holographic windows that pop up in front of
## Lloyd. Windows queue and show one at a time. Everything is built in code and
## driven by Events.system_window(spec), where spec is a Dictionary with "kind":
##
##   quest    title, body, reward?, penalty?, time?    ("Accepted" stamp lands)
##   notice   title, body
##   reward   title, rows [[label, value], ...]        (values count up / pop in)
##   penalty  title, body                              (red glass, shake, denied tone)
##   skill    title, body
##   shop     title, rows [[name, price], ...], pick   ("Purchased" stamp on pick)
##   summon   title, result, grade, body               (card draw and reveal)
##   status   Lloyd's live status window (built from Game.state.powers)
##
## Every kind also takes optional "body", "rows" and "auto" (seconds: the window
## closes by itself; otherwise it waits for the "advance" input).
## Animation is time-driven from _process so it runs while the tree is paused
## and a skip simply jumps the clock.

signal window_shown(kind: String)
signal window_closed(kind: String)

const CYAN := Color("#ffffff")
const CYAN_SOFT := Color("#bcdcff")
const TEXT := Color("#ffffff")
const LABEL := Color("#d6e8ff")
const RED := Color("#ff6474")
const GOLD := Color("#ffe38a")
const GOOD := Color("#b6ffd8")
const WIDTH := 580.0
const WIDE := 760.0
const CPS := 120.0             ## body characters per second
const TEXT_AT := 0.3           ## when text starts typing
const OPEN_TIME := 0.36
const CLOSE_TIME := 0.26
const GLOW := 36.0             ## outer glow margin around the glass
const SPIN_AT := 0.35
const REVEAL_AT := 1.6         ## the summon card flips here
const KIND_TAGS := {"quest": "QUEST", "notice": "NOTICE", "reward": "REWARD", "penalty": "PENALTY",
	"skill": "SKILL", "shop": "SKILL SHOP", "summon": "RANDOM SUMMON", "status": "STATUS"}

const GLASS_SHADER := """
shader_type canvas_item;
uniform vec2 size = vec2(600.0, 300.0);
uniform float glow = 36.0;
uniform float flash = 0.0;
uniform float danger = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float panel_sdf(vec2 p, vec2 half_size, float cut) {
	vec2 a = abs(p);
	float box = max(a.x - half_size.x, a.y - half_size.y);
	float diag = (a.x + a.y - (half_size.x + half_size.y - cut)) * 0.70710678;
	return max(box, diag);
}

void fragment() {
	vec2 px = UV * size;
	vec2 lo = vec2(glow);
	vec2 hi = size - vec2(glow);
	vec2 inner = max(hi - lo, vec2(1.0));
	vec2 center = (lo + hi) * 0.5;
	vec2 half_size = inner * 0.5;
	float cut = min(22.0, min(half_size.x, half_size.y) * 0.5);
	vec2 rel = px - center;
	float sd = panel_sdf(rel, half_size, cut);

	// Clear saturated blue, swapped to red for the penalty window.
	vec3 top = mix(vec3(0.165, 0.471, 0.918), vec3(0.847, 0.188, 0.235), danger);
	vec3 bot = mix(vec3(0.102, 0.333, 0.784), vec3(0.612, 0.082, 0.133), danger);
	vec3 line_col = mix(vec3(0.663, 0.824, 1.0), vec3(1.0, 0.76, 0.78), danger);
	vec3 pix_a = mix(vec3(0.165, 0.471, 0.918), vec3(0.847, 0.188, 0.235), danger);
	vec3 pix_b = mix(vec3(0.427, 0.694, 1.0), vec3(1.0, 0.42, 0.42), danger);

	vec4 col;
	if (sd > 0.0) {
		// Only a very soft outer glow.
		float g = exp(-sd / 12.0) * 0.2;
		g *= 1.0 - smoothstep(glow * 0.55, glow, sd);
		vec3 rgb = line_col;
		float alpha = g * (1.0 + flash * 1.4);

		// Square pixels breaking off the edges and drifting outward,
		// denser near two opposite corners (top-left and bottom-right).
		if (sd < glow) {
			float ex = panel_sdf(rel + vec2(1.0, 0.0), half_size, cut) - panel_sdf(rel - vec2(1.0, 0.0), half_size, cut);
			float ey = panel_sdf(rel + vec2(0.0, 1.0), half_size, cut) - panel_sdf(rel - vec2(0.0, 1.0), half_size, cut);
			vec2 n = normalize(vec2(ex, ey) + vec2(0.0001));
			vec2 edge_pt = px - n * sd;
			float d_tl = length(edge_pt - lo);
			float d_br = length(edge_pt - hi);
			float near = 1.0 - smoothstep(30.0, 230.0, min(d_tl, d_br));
			float density = 0.1 + 0.62 * near;
			float p_a = 0.0;
			vec3 p_rgb = pix_a;
			for (int i = 0; i < 2; i++) {
				float fi = float(i);
				vec2 gridp = edge_pt + vec2(fi * 19.0, fi * 11.0);
				vec2 cell = floor(gridp / 24.0);
				float h0 = hash21(cell + fi * 37.1);
				if (h0 < density) {
					float h1 = hash21(cell * 1.7 + 5.3 + fi * 13.0);
					float h2 = hash21(cell * 2.3 + 9.1 + fi * 29.0);
					float sz = mix(5.0, 14.0, h1);
					float speed = 0.05 + 0.07 * h2;
					float phase = fract(h1 * 3.7 + TIME * speed);
					vec2 ppos = edge_pt + n * (4.0 + phase * (glow - 8.0));
					vec2 dd = abs(px - ppos);
					float half_px = sz * 0.5;
					float inside = (1.0 - smoothstep(half_px - 0.8, half_px + 0.8, dd.x))
						* (1.0 - smoothstep(half_px - 0.8, half_px + 0.8, dd.y));
					float fade = smoothstep(0.0, 0.12, phase) * (1.0 - smoothstep(0.55, 1.0, phase));
					float pa = inside * fade * (0.65 + 0.35 * h2);
					if (pa > p_a) {
						p_rgb = mix(pix_a, pix_b, step(0.5, h2));
						p_a = pa;
					}
				}
			}
			if (p_a > 0.0) {
				float oa = p_a + alpha * (1.0 - p_a);
				rgb = (p_rgb * p_a + rgb * alpha * (1.0 - p_a)) / max(oa, 0.0001);
				alpha = oa;
			}
		}
		col = vec4(rgb, alpha);
	} else {
		float d = -sd;
		float y = clamp((px.y - lo.y) / inner.y, 0.0, 1.0);
		vec3 base = mix(top, bot, y);
		// Slightly lighter bevel band (7 px) inside the edge.
		float bevel = (1.0 - smoothstep(9.2, 10.0, d)) * smoothstep(1.8, 2.6, d);
		base = mix(base, mix(base, vec3(1.0), 0.18), bevel);
		// Thin light line along the outer edge.
		float line = 1.0 - smoothstep(1.8, 2.6, d);
		base = mix(base, line_col, line);
		base += line_col * flash * 0.18;
		col = vec4(base, mix(0.94, 1.0, line));
	}
	COLOR = col;
}
"""

const RAYS_SHADER := """
shader_type canvas_item;
uniform float intensity = 0.0;
uniform vec4 tint : source_color = vec4(0.5, 0.9, 1.0, 1.0);
void fragment() {
	vec2 p = UV - 0.5;
	float r = length(p) * 2.0;
	float a = atan(p.y, p.x);
	float rays = pow(0.5 + 0.5 * sin(a * 12.0 + TIME * 0.7), 7.0)
		+ 0.7 * pow(0.5 + 0.5 * sin(a * 7.0 - TIME * 0.45 + 1.3), 9.0);
	float fall = 1.0 - smoothstep(0.05, 1.0, r);
	float core = exp(-r * r * 14.0);
	COLOR = vec4(tint.rgb + core * 0.4, clamp((rays * 0.6 * fall * fall + core * 0.8) * intensity, 0.0, 1.0));
}
"""

const DIM_SHADER := """
shader_type canvas_item;
uniform float amount = 0.0;
void fragment() {
	float r = length((UV - vec2(0.5, 0.45)) * vec2(1.6, 1.0));
	float a = (0.12 + 0.4 * smoothstep(0.25, 1.0, r)) * amount;
	COLOR = vec4(0.0, 0.02, 0.06, a);
}
"""

var _queue: Array = []
var _spec: Dictionary = {}
var _kind := ""
var _phase := 0                ## 0 idle, 1 open, 2 closing
var _t := 0.0
var _ct := 0.0
var _gap := 0.0
var _settle := 0.5
var _auto := 0.0
var _fired: Dictionary = {}
var _silent := false
var _consumed_frame := -1
var _locked_player := false
var _shake := 0.0
var _dim_amount := 0.0
var _rng := RandomNumberGenerator.new()

var _root: Control
var _dim: ColorRect
var _dim_mat: ShaderMaterial
var _frame: Control
var _bg: ColorRect
var _bg_mat: ShaderMaterial
var _rays: ColorRect
var _rays_mat: ShaderMaterial
var _sparks: CPUParticles2D
var _stamp: PanelContainer
var _stamp_label: Label
var _stamp_at := -1.0
var _stamp_row: Control = null

# Per-window nodes (rebuilt for every window).
var _panel: MarginContainer
var _title: Label
var _body: RichTextLabel
var _body_len := 0
var _body_at := TEXT_AT
var _rows: Array = []          ## [{node, value, text, at}]
var _hint: Label
var _timer: ColorRect
var _card: SystemCard
var _result: Label
var _grade: Label
var _pick := -1

var _font_tag: FontVariation
var _font_title: FontVariation
var _font_bold: FontVariation
var _font_stamp: FontVariation
var _font_ding: Font
var _ding: Label


func _ready() -> void:
	layer = 12
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("system_window")
	_rng.randomize()
	_fonts()
	_build()
	Events.system_window.connect(show_window)


# --- public -----------------------------------------------------------------

## Queue a window. Shows at once when nothing else is up.
func show_window(spec: Dictionary) -> void:
	if typeof(spec) != TYPE_DICTIONARY or spec.is_empty():
		return
	_queue.append(spec.duplicate(true))
	if _phase == 0 and _gap <= 0.0:
		_next()


## Lloyd's live status window.
func show_status() -> void:
	show_window({"kind": "status"})


## Windows showing or waiting.
func pending() -> int:
	return _queue.size() + (0 if _phase == 0 else 1)


func is_showing() -> bool:
	return _phase != 0


func current_kind() -> String:
	return _kind if _phase != 0 else ""


## True while a window that waits for the player is up, and on the frame a press
## closed one: the dialogue box must not also take that press.
func blocks_advance() -> bool:
	if _consumed_frame == Engine.get_process_frames():
		return true
	if _phase != 0 and _auto <= 0.0:
		return true
	return not _queue.is_empty() and float(_queue[0].get("auto", 0.0)) <= 0.0


## Every animation of the current window has played out.
func settled() -> bool:
	return _phase == 1 and _t >= _settle


## The advance press: first finishes the window's animation, then closes it.
func advance() -> void:
	if _phase != 1:
		return
	if _t < 0.15:
		return
	if _t < _settle:
		if _kind == "summon" and _t < REVEAL_AT - 0.05:
			_t = REVEAL_AT - 0.05
		else:
			_t = _settle
			_silent = true
		return
	_begin_close()


## Close the current window (even an auto one) at once.
func close() -> void:
	if _phase == 1:
		_begin_close()


# --- input ------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if event.is_echo():
		return
	if event.is_action_pressed("system"):
		if _phase != 0 and _kind == "status":
			_begin_close()
			get_viewport().set_input_as_handled()
		elif _phase == 0 and _queue.is_empty() and _can_open_status():
			show_status()
			get_viewport().set_input_as_handled()
		return
	if _phase == 0 or _auto > 0.0:
		return
	if event.is_action_pressed("advance"):
		_consumed_frame = Engine.get_process_frames()
		get_viewport().set_input_as_handled()
		advance()
	elif event.is_action_pressed("menu") and _kind == "status":
		_consumed_frame = Engine.get_process_frames()
		get_viewport().set_input_as_handled()
		_begin_close()


func _can_open_status() -> bool:
	if get_tree().paused or Game.player == null:
		return false
	for group in ["menus", "dialogue_ui", "open_book", "open_board", "knowledge_panel"]:
		for node in get_tree().get_nodes_in_group(group):
			if node.has_method("is_open") and bool(node.call("is_open")):
				return false
	var sub := get_tree().get_first_node_in_group("subtitles")
	if sub and sub.has_method("in_cutscene") and bool(sub.call("in_cutscene")):
		return false
	return true


func _dialogue_open() -> bool:
	for node in get_tree().get_nodes_in_group("dialogue_ui"):
		if node.has_method("is_open") and bool(node.call("is_open")):
			return true
	return false


# --- construction -------------------------------------------------------------

func _fonts() -> void:
	var base: Font = load("res://assets/fonts/ComicRelief-Bold.ttf")
	if base == null:
		base = ThemeDB.fallback_font
	var fallbacks: Array[Font] = [ThemeDB.fallback_font]
	_font_tag = FontVariation.new()
	_font_tag.base_font = base
	_font_tag.fallbacks = fallbacks
	_font_tag.spacing_glyph = 3
	_font_tag.variation_embolden = 0.15
	_font_title = FontVariation.new()
	_font_title.base_font = base
	_font_title.fallbacks = fallbacks
	_font_title.spacing_glyph = 1
	_font_title.variation_embolden = 0.3
	_font_bold = FontVariation.new()
	_font_bold.base_font = base
	_font_bold.fallbacks = fallbacks
	_font_bold.variation_embolden = 0.1
	_font_stamp = FontVariation.new()
	_font_stamp.base_font = base
	_font_stamp.fallbacks = fallbacks
	_font_stamp.spacing_glyph = 4
	_font_stamp.variation_embolden = 0.5
	_font_ding = load("res://assets/fonts/PermanentMarker-Regular.ttf")
	if _font_ding == null:
		_font_ding = base


func _build() -> void:
	_root = Control.new()
	_root.name = "Root"
	_root.anchor_right = 1.0
	_root.anchor_bottom = 1.0
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	_dim = ColorRect.new()
	_dim.name = "Dim"
	_dim.anchor_right = 1.0
	_dim.anchor_bottom = 1.0
	_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dim_mat = _material(DIM_SHADER)
	_dim.material = _dim_mat
	_dim.visible = false
	_root.add_child(_dim)

	_frame = Control.new()
	_frame.name = "Frame"
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.visible = false
	_root.add_child(_frame)

	_bg = ColorRect.new()
	_bg.name = "Glass"
	_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bg_mat = _material(GLASS_SHADER)
	_bg.material = _bg_mat
	_frame.add_child(_bg)

	_rays = ColorRect.new()
	_rays.name = "Rays"
	_rays.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rays_mat = _material(RAYS_SHADER)
	_rays.material = _rays_mat
	_rays.size = Vector2(620, 620)
	_rays.visible = false
	_frame.add_child(_rays)

	_sparks = CPUParticles2D.new()
	_sparks.name = "Sparks"
	_sparks.emitting = false
	_sparks.one_shot = true
	_sparks.amount = 90
	_sparks.lifetime = 1.3
	_sparks.explosiveness = 0.92
	_sparks.local_coords = false
	_sparks.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	_sparks.emission_sphere_radius = 30.0
	_sparks.direction = Vector2(0, -1)
	_sparks.spread = 180.0
	_sparks.gravity = Vector2(0, 90)
	_sparks.initial_velocity_min = 140.0
	_sparks.initial_velocity_max = 420.0
	_sparks.damping_min = 120.0
	_sparks.damping_max = 220.0
	_sparks.scale_amount_min = 2.0
	_sparks.scale_amount_max = 5.0
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1, 1, 1, 1))
	ramp.set_color(1, Color(1, 1, 1, 0))
	_sparks.color_ramp = ramp
	_frame.add_child(_sparks)

	_stamp = PanelContainer.new()
	_stamp.name = "Stamp"
	_stamp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stamp_label = Label.new()
	_stamp_label.add_theme_font_override("font", _font_stamp)
	_stamp_label.add_theme_font_size_override("font_size", 24)
	_stamp_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stamp.add_child(_stamp_label)
	_stamp.visible = false
	_stamp.rotation = -0.16


func _material(code: String) -> ShaderMaterial:
	var shader := Shader.new()
	shader.code = code
	var mat := ShaderMaterial.new()
	mat.shader = shader
	return mat


func _label(text: String, size: int, color: Color, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_font_override("font", font if font else _font_bold)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _rule(width: float, color := CYAN) -> TextureRect:
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	grad.colors = PackedColorArray([Color(color, 0.0), Color(color, 0.75), Color(color, 0.0)])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.width = 256
	tex.height = 1
	var r := TextureRect.new()
	r.texture = tex
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.custom_minimum_size = Vector2(width, 1.5)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


func _row_style(lit: bool) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("#1546ac")
	sb.bg_color.a = 0.8 if lit else 0.55
	sb.border_color = Color("#ffffff", 0.95) if lit else Color("#a9d2ff", 0.35)
	sb.border_width_bottom = 1
	if lit:
		sb.border_width_left = 1
		sb.border_width_top = 1
		sb.border_width_right = 1
	sb.set_corner_radius_all(3)
	sb.content_margin_left = 14.0
	sb.content_margin_right = 14.0
	sb.content_margin_top = 6.0
	sb.content_margin_bottom = 6.0
	return sb


func _stamp_style(color: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(color.r * 0.2, color.g * 0.2, color.b * 0.2, 0.55)
	sb.border_color = color
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(6)
	sb.shadow_color = Color(color, 0.35)
	sb.shadow_size = 12
	sb.content_margin_left = 18.0
	sb.content_margin_right = 14.0
	sb.content_margin_top = 4.0
	sb.content_margin_bottom = 4.0
	return sb


## "[Quest]" highlights in body text, keeping the brackets.
func _format(text: String) -> String:
	var safe := text.replace("[", "\u0001").replace("]", "\u0002")
	var re := RegEx.new()
	re.compile("\u0001([^\u0002]+)\u0002")
	safe = re.sub(safe, "[color=#9ff2ff][lb]$1[rb][/color]", true)
	return safe.replace("\u0001", "[lb]").replace("\u0002", "[rb]")


func _build_window() -> void:
	if _panel != null and is_instance_valid(_panel):
		_panel.queue_free()
	_rows.clear()
	_card = null
	_result = null
	_grade = null
	_body = null
	_hint = null
	_timer = null
	_pick = -1
	_stamp_at = -1.0
	_stamp_row = null
	if _stamp.get_parent():
		_stamp.get_parent().remove_child(_stamp)
	_stamp.visible = false
	_rays.visible = false
	_sparks.emitting = false
	if _ding != null and is_instance_valid(_ding):
		_ding.queue_free()
	_ding = null

	var width := minf(WIDE if _kind == "status" else WIDTH, get_viewport().get_visible_rect().size.x - 110.0)
	var danger := _kind == "penalty"
	var title_color := CYAN

	_panel = MarginContainer.new()
	_panel.name = "Panel"
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side in ["left", "right"]:
		_panel.add_theme_constant_override("margin_" + side, 34)
	_panel.add_theme_constant_override("margin_top", 22)
	_panel.add_theme_constant_override("margin_bottom", 22)
	_frame.add_child(_panel)
	# Stamp and sparks draw over the panel.
	_frame.move_child(_sparks, -1)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	box.custom_minimum_size = Vector2(width, 0)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.add_child(box)

	# Header: a small lit diamond, SYSTEM, and the kind.
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 10)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(head)
	var gem := Control.new()
	gem.custom_minimum_size = Vector2(12, 12)
	gem.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var diamond := ColorRect.new()
	diamond.color = title_color
	diamond.size = Vector2(7, 7)
	diamond.position = Vector2(2.5, 2.5)
	diamond.pivot_offset = Vector2(3.5, 3.5)
	diamond.rotation = PI / 4.0
	gem.add_child(diamond)
	head.add_child(gem)
	head.add_child(_label("SYSTEM", 13, Color(title_color, 0.85), _font_tag))
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(spacer)
	head.add_child(_label(str(_spec.get("tag", KIND_TAGS.get(_kind, "NOTICE"))), 13, Color(LABEL, 0.8), _font_tag))

	var title_text := str(_spec.get("title", _default_title()))
	if not title_text.begins_with("["):
		title_text = "[ %s ]" % title_text
	_title = _label(title_text, 30, title_color, _font_title)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_title.custom_minimum_size = Vector2(width, 0)
	_title.add_theme_color_override("font_shadow_color", Color("#0d3273", 0.55))
	_title.add_theme_constant_override("shadow_offset_x", 2)
	_title.add_theme_constant_override("shadow_offset_y", 2)
	_title.add_theme_constant_override("shadow_outline_size", 0)
	_title.visible_characters = 0
	box.add_child(_title)
	box.add_child(_rule(width, title_color))

	match _kind:
		"summon":
			_build_summon(box, width)
		"status":
			_build_status(box, width)
		_:
			_add_body(box, width, str(_spec.get("body", "")))
			_build_rows(box)

	# Footer: what closes the window.
	_auto = float(_spec.get("auto", 0.0))
	var foot := Control.new()
	foot.custom_minimum_size = Vector2(width, 24 if _kind != "quest" else 46)
	foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(foot)
	if _auto > 0.0:
		_timer = ColorRect.new()
		_timer.color = Color(title_color, 0.6)
		_timer.size = Vector2(width, 2)
		_timer.position = Vector2(0, foot.custom_minimum_size.y - 4)
		foot.add_child(_timer)
	else:
		_hint = _label(Inputs.prompt("advance", "Close" if _kind == "status" else "Confirm"), 15, Color(LABEL, 0.9))
		_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_hint.size = Vector2(width, 24)
		_hint.position = Vector2(0, foot.custom_minimum_size.y - 24)
		_hint.modulate.a = 0.0
		foot.add_child(_hint)

	_bg_mat.set_shader_parameter("danger", 1.0 if danger else 0.0)
	_settle = _settle_time()
	if _kind != "status":
		_build_ding()


func _build_ding() -> void:
	_ding = Label.new()
	_ding.name = "Ding"
	_ding.text = "BUZZ" if _kind == "penalty" else "DING"
	_ding.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ding.add_theme_font_override("font", _font_ding)
	_ding.add_theme_font_size_override("font_size", 54)
	_ding.add_theme_color_override("font_color", Color("#d8303c") if _kind == "penalty" else Color("#2f86f0"))
	_ding.add_theme_color_override("font_outline_color", Color("#ffffff"))
	_ding.add_theme_constant_override("outline_size", 10)
	_ding.rotation = deg_to_rad(-12.0)
	_ding.modulate.a = 0.0
	_frame.add_child(_ding)


func _default_title() -> String:
	match _kind:
		"quest": return "Quest"
		"reward": return "Reward"
		"penalty": return "Penalty"
		"skill": return "Skill Acquired"
		"shop": return "Skill Shop"
		"summon": return "Random Summon"
		"status": return "Status"
	return "Notice"


func _add_body(box: VBoxContainer, width: float, text: String) -> void:
	if text == "":
		return
	_body = RichTextLabel.new()
	_body.bbcode_enabled = true
	_body.fit_content = true
	_body.scroll_active = false
	_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_body.custom_minimum_size = Vector2(width, 0)
	_body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_body.add_theme_font_override("normal_font", _font_bold)
	_body.add_theme_font_size_override("normal_font_size", 20)
	_body.add_theme_color_override("default_color", TEXT)
	_body.add_theme_constant_override("line_separation", 5)
	_body.text = "[center]" + _format(text) + "[/center]"
	_body.visible_characters = 0
	_body_len = _body.get_total_character_count()
	box.add_child(_body)


func _row(label: String, value: String, value_color := TEXT, label_size := 17) -> PanelContainer:
	var wrap := PanelContainer.new()
	wrap.add_theme_stylebox_override("panel", _row_style(false))
	wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wrap.add_child(h)
	var l := _label(label, label_size, LABEL)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(l)
	var v := _label(value, 19, value_color, _font_bold)
	v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	h.add_child(v)
	return wrap


func _add_row(parent: Control, label: String, value: String, at: float, value_color := TEXT, count := false) -> PanelContainer:
	var r := _row(label, value, value_color)
	r.modulate.a = 0.0
	parent.add_child(r)
	var v: Label = r.get_child(0).get_child(1)
	_rows.append({"node": r, "value": v, "text": value, "at": at, "count": count})
	return r


func _build_rows(box: VBoxContainer) -> void:
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 4)
	list.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var start := _body_at + 0.2 + float(_body_len) / CPS
	if _kind == "quest":
		var i := 0
		for pair in [["reward", "Reward", GOLD], ["penalty", "Failure penalty", RED], ["time", "Time limit", TEXT]]:
			if _spec.has(pair[0]) and str(_spec[pair[0]]) != "":
				_add_row(list, pair[1], str(_spec[pair[0]]), start + i * 0.14, pair[2])
				i += 1
	var rows = _spec.get("rows", [])
	if typeof(rows) == TYPE_ARRAY:
		var step := 0.13 if _kind == "shop" else 0.3
		var i := 0
		var pick := str(_spec.get("pick", ""))
		for entry in rows:
			var label := ""
			var value := ""
			if typeof(entry) == TYPE_ARRAY and entry.size() > 0:
				label = str(entry[0])
				value = str(entry[1]) if entry.size() > 1 else ""
			else:
				label = str(entry)
			var color := GOLD if _kind == "shop" else _value_color(value)
			_add_row(list, label, value, start + i * step, color, _kind == "reward")
			if _kind == "shop" and pick != "" and label == pick:
				_pick = _rows.size() - 1
			i += 1
	if not _rows.is_empty():
		box.add_child(list)
	else:
		list.free()


func _value_color(value: String) -> Color:
	var v := value.strip_edges()
	if v.begins_with("-") or v.begins_with("−"):
		return RED
	if v.begins_with("+"):
		return GOOD
	return TEXT


func _build_summon(box: VBoxContainer, width: float) -> void:
	var holder := CenterContainer.new()
	holder.custom_minimum_size = Vector2(width, 262)
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(holder)
	_card = SystemCard.new()
	_card.custom_minimum_size = Vector2(172, 240)
	_card.grade_color = _grade_color(str(_spec.get("grade", "")))
	_card.grade = str(_spec.get("grade", ""))
	holder.add_child(_card)
	_result = _label(str(_spec.get("result", "???")), 38, Color.WHITE, _font_title)
	_result.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_result.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_result.custom_minimum_size = Vector2(width, 0)
	_result.add_theme_color_override("font_shadow_color", Color(_card.grade_color, 0.5))
	_result.add_theme_constant_override("shadow_offset_x", 0)
	_result.add_theme_constant_override("shadow_offset_y", 0)
	_result.add_theme_constant_override("shadow_outline_size", 12)
	_result.modulate.a = 0.0
	box.add_child(_result)
	var grade_text := str(_spec.get("grade", ""))
	_grade = _label(("GRADE  ·  " + grade_text.to_upper()) if grade_text != "" else "", 15, _card.grade_color, _font_tag)
	_grade.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_grade.modulate.a = 0.0
	box.add_child(_grade)
	_body_at = REVEAL_AT + 0.45
	_add_body(box, width, str(_spec.get("body", "")))
	_build_rows(box)


func _grade_color(grade: String) -> Color:
	var s := grade.to_lower().strip_edges()
	if s.contains("legend") or s.contains("unique") or s.begins_with("ss") or s == "s" or s.contains("mythic"):
		return GOLD
	if s.contains("epic") or s.contains("hero") or s == "sr" or s == "a":
		return Color("#d1a3ff")
	if s.contains("rare") or s == "r" or s == "b":
		return Color("#74c7ff")
	return CYAN


func _build_status(box: VBoxContainer, width: float) -> void:
	var p = Game.state.get("powers") if typeof(Game.state) == TYPE_DICTIONARY else null
	var ok := typeof(p) == TYPE_DICTIONARY
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 26)
	cols.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(cols)
	var left := VBoxContainer.new()
	var right := VBoxContainer.new()
	for c in [left, right]:
		c.add_theme_constant_override("separation", 4)
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.custom_minimum_size = Vector2((width - 26.0) * 0.5, 0)
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cols.add_child(c)
	var at := TEXT_AT + 0.1
	var step := 0.045
	left.add_child(_section("PROFILE"))
	var profile := [
		["Name", "Lloyd Frontera", TEXT],
		["Title", "Heir of Frontera", TEXT],
		["Relationship Points", ("%d RP" % int(p.get("rp", 0))) if ok else "—", GOLD],
		["Mana core", _safe_core(p) if ok else "—", CYAN],
		["Companion", str(p.get("companion", "—")) if ok else "—", TEXT],
	]
	for item in profile:
		_add_row(left, item[0], item[1], at, item[2])
		at += step
	var rat := TEXT_AT + 0.1
	right.add_child(_section("SKILLS"))
	var any := false
	if ok and typeof(p.get("ranks")) == TYPE_DICTIONARY:
		for key in Powers.TRACKS:
			var r := int(p.ranks.get(key, 0))
			if r <= 0:
				continue
			var track: Array = Powers.TRACKS[key]
			var value := "Lv. %d / %d" % [r, Powers.max_rank(key)]
			_add_row(right, str(track[0]), value, rat)
			rat += step
			any = true
	if not any:
		_add_row(right, "No skills yet", "—", rat, Color(LABEL, 0.7))
		rat += step
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 6)
	right.add_child(gap)
	right.add_child(_section("RELATIONSHIPS"))
	var any_people := false
	if ok and typeof(p.get("approval")) == TYPE_DICTIONARY:
		for person in p.approval:
			var v := int(p.approval[person])
			var text := ("+%d" % v) if v > 0 else str(v)
			_add_row(right, str(person), text, rat, GOOD if v > 0 else (RED if v < 0 else TEXT))
			rat += step
			any_people = true
	if not any_people:
		_add_row(right, "No one yet", "—", rat, Color(LABEL, 0.7))
	var hint := _label("Approval earns RP. RP buys skills in the Skill Shop.", 14, Color(LABEL, 0.7))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.custom_minimum_size = Vector2(width, 0)
	box.add_child(hint)


func _section(text: String) -> Label:
	var l := _label(text, 12, Color(CYAN_SOFT, 0.9), _font_tag)
	l.custom_minimum_size = Vector2(0, 20)
	return l


func _safe_core(p: Dictionary) -> String:
	var ranks = p.get("ranks", {})
	var level := int(ranks.get("core", 0)) if typeof(ranks) == TYPE_DICTIONARY else 0
	if level == 0:
		return "Dormant"
	return "Double circle" if level == 11 else "Single circle %d" % level


func _settle_time() -> float:
	var t := _body_at + float(_body_len) / CPS + 0.15
	for r in _rows:
		t = maxf(t, float(r.at) + 0.45)
	match _kind:
		"quest":
			_stamp_at = maxf(0.95, t + 0.15)
			t = _stamp_at + 0.4
		"shop":
			if _pick >= 0:
				_stamp_at = t + 0.3
				t = _stamp_at + 0.4
		"summon":
			t = maxf(t, REVEAL_AT + 0.7)
	return maxf(t, OPEN_TIME + 0.1)


# --- flow -------------------------------------------------------------------

func _next() -> void:
	if _queue.is_empty():
		_all_done()
		return
	_spec = _queue.pop_front()
	_kind = str(_spec.get("kind", "notice"))
	_body_at = TEXT_AT
	_body_len = 0
	_build_window()
	_phase = 1
	_t = 0.0
	_ct = 0.0
	_fired.clear()
	_silent = false
	_shake = 0.0
	_frame.visible = true
	_frame.scale = Vector2(0.15, 0.012)
	_panel.modulate.a = 0.0
	_dim.visible = _auto <= 0.0
	Events.sfx.emit("system_denied" if _kind == "penalty" else "system", Vector3.INF)
	if _auto <= 0.0 and not _dialogue_open() and Game.player is Player:
		var player := Game.player as Player
		if not player.input_locked:
			player.input_locked = true
			_locked_player = true
	window_shown.emit(_kind)


func _begin_close() -> void:
	if _phase != 1:
		return
	_phase = 2
	_ct = 0.0


func _end_window() -> void:
	_phase = 0
	_frame.visible = false
	_rays.visible = false
	var kind := _kind
	if _panel != null and is_instance_valid(_panel):
		_panel.queue_free()
	_panel = null
	if _ding != null and is_instance_valid(_ding):
		_ding.queue_free()
	_ding = null
	if _stamp.get_parent():
		_stamp.get_parent().remove_child(_stamp)
	window_closed.emit(kind)
	if _queue.is_empty():
		_all_done()
	else:
		_gap = 0.08


func _all_done() -> void:
	_kind = ""
	if _locked_player:
		_locked_player = false
		if Game.player is Player and not _dialogue_open():
			(Game.player as Player).input_locked = false


func _exit_tree() -> void:
	if _locked_player and Game.player is Player:
		(Game.player as Player).input_locked = false


func _notification(what: int) -> void:
	# The stamp lives outside the tree between windows.
	if what == NOTIFICATION_PREDELETE and _stamp != null and is_instance_valid(_stamp) and _stamp.get_parent() == null:
		_stamp.free()


func _fire(key: String) -> bool:
	if _fired.has(key):
		return false
	_fired[key] = true
	return true


func _sound(name: String) -> void:
	if not _silent:
		Events.sfx.emit(name, Vector3.INF)


# --- per frame ----------------------------------------------------------------

func _process(delta: float) -> void:
	# Presses that arrive without an input event (a pad poll, the playtest
	# driver) still close the window, once per frame.
	if _phase != 0 and _auto <= 0.0 and Input.is_action_just_pressed("advance") \
			and _consumed_frame != Engine.get_process_frames():
		_consumed_frame = Engine.get_process_frames()
		advance()
	var want_dim := 0.0
	if _phase == 1 and _auto <= 0.0:
		want_dim = 0.55 if _dialogue_open() else 1.0
	_dim_amount = move_toward(_dim_amount, want_dim, delta * 4.0)
	_dim_mat.set_shader_parameter("amount", _dim_amount)
	_dim.visible = _dim_amount > 0.001
	if _phase == 0:
		if _gap > 0.0:
			_gap -= delta
			if _gap <= 0.0:
				_next()
		return
	if _locked_player and Game.player is Player and not _dialogue_open():
		(Game.player as Player).input_locked = true
	if _phase == 1:
		_t += delta
		_update_open(delta)
		_silent = false
		if _auto > 0.0 and _t >= maxf(_auto, _settle + 0.5):
			_begin_close()
	elif _phase == 2:
		_ct += delta
		_update_close()
		if _ct >= CLOSE_TIME:
			_end_window()
			return
	_place(delta)


func _place(delta: float) -> void:
	if _panel == null:
		return
	_panel.reset_size()
	var ps := _panel.size
	_panel.position = -ps * 0.5
	_bg.position = _panel.position - Vector2(GLOW, GLOW)
	_bg.size = ps + Vector2(GLOW, GLOW) * 2.0
	_bg_mat.set_shader_parameter("size", _bg.size)
	_bg_mat.set_shader_parameter("glow", GLOW)
	var vs := get_viewport().get_visible_rect().size
	var cy := clampf(vs.y * 0.42, ps.y * 0.5 + 24.0, maxf(ps.y * 0.5 + 24.0, vs.y - ps.y * 0.5 - 24.0))
	var offset := Vector2.ZERO
	if _shake > 0.0:
		offset = Vector2(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * 12.0 * _shake * _shake
		_shake = maxf(0.0, _shake - delta * 2.6)
	_frame.position = Vector2(vs.x * 0.5, cy) + offset
	if _stamp.get_parent() == _frame:
		_place_stamp()
	if _ding != null and is_instance_valid(_ding):
		_ding.reset_size()
		_ding.pivot_offset = _ding.size * 0.5
		_ding.position = _panel.position - _ding.size * 0.5 + Vector2(-6.0, 2.0)


func _update_open(_delta: float) -> void:
	var t := _t
	# Unfold: a thin line widens, then opens to full height.
	var a := clampf(t / 0.13, 0.0, 1.0)
	var b := clampf((t - 0.1) / (OPEN_TIME - 0.1), 0.0, 1.0)
	var sx := lerpf(0.15, 1.0, 1.0 - pow(1.0 - a, 3.0))
	var sy := lerpf(0.012, 1.0, _back_out(b))
	_frame.scale = Vector2(sx, sy)
	var flash := clampf(1.0 - absf(t - 0.17) / 0.2, 0.0, 1.0)
	_bg_mat.set_shader_parameter("flash", flash)
	_bg.modulate.a = clampf(t / 0.05, 0.0, 1.0)
	_panel.modulate.a = clampf((t - 0.2) / 0.14, 0.0, 1.0)
	if _ding != null and is_instance_valid(_ding):
		_ding.modulate.a = clampf((t - 0.12) / 0.18, 0.0, 1.0)
	# Text types in.
	var title_chars := int((t - 0.2) * CPS * 1.6)
	_title.visible_characters = -1 if title_chars >= _title.text.length() else maxi(title_chars, 0)
	if _body != null:
		var chars := int((t - _body_at) * CPS)
		_body.visible_characters = -1 if chars >= _body_len else maxi(chars, 0)
	# Rows appear one by one.
	for i in _rows.size():
		var r: Dictionary = _rows[i]
		var node: Control = r.node
		var rt := t - float(r.at)
		node.modulate.a = clampf(rt / 0.16, 0.0, 1.0)
		if rt >= 0.0 and _fire("row%d" % i) and _kind in ["reward", "shop", "quest"]:
			_sound("system_tick")
		var v: Label = r.value
		if bool(r.count):
			v.text = _count_text(str(r.text), clampf(rt / 0.4, 0.0, 1.0))
		var pop := clampf(rt / 0.22, 0.0, 1.0)
		v.pivot_offset = v.size * Vector2(1.0, 0.5)
		v.scale = Vector2.ONE * lerpf(1.35, 1.0, 1.0 - pow(1.0 - pop, 3.0))
	match _kind:
		"summon":
			_update_summon(t)
		"penalty":
			if t >= 0.3 and _fire("shake"):
				_shake = 1.0
	if _stamp_at >= 0.0:
		_update_stamp(t)
	if _hint != null:
		_hint.modulate.a = clampf((t - _settle + 0.2) / 0.3, 0.0, 1.0) * (0.82 + 0.18 * sin(t * 3.0))
	if _timer != null:
		var total := maxf(_auto, _settle + 0.5)
		_timer.scale.x = clampf(1.0 - t / total, 0.0, 1.0)


func _update_close() -> void:
	var c := clampf(_ct / CLOSE_TIME, 0.0, 1.0)
	var fold := clampf(c / 0.7, 0.0, 1.0)
	var sy := lerpf(1.0, 0.012, fold * fold)
	var sx := 1.0 if c < 0.65 else lerpf(1.0, 0.0, (c - 0.65) / 0.35)
	_frame.scale = Vector2(sx, sy)
	_panel.modulate.a = clampf(1.0 - c * 2.2, 0.0, 1.0)
	if _ding != null and is_instance_valid(_ding):
		_ding.modulate.a = clampf((1.0 - c) / 0.3, 0.0, 1.0)
	_bg_mat.set_shader_parameter("flash", clampf(1.0 - absf(c - 0.7) / 0.25, 0.0, 1.0) * 0.7)
	_bg.modulate.a = clampf((1.0 - c) / 0.25, 0.0, 1.0)
	_rays_mat.set_shader_parameter("intensity", maxf(0.0, 0.35 * (1.0 - c * 2.0)))


func _back_out(x: float) -> float:
	var c1 := 1.4
	var c3 := c1 + 1.0
	return 1.0 + c3 * pow(x - 1.0, 3.0) + c1 * pow(x - 1.0, 2.0)


## "+81 RP" counted up to `p` (0..1). Non-numeric values pop in as they are.
func _count_text(text: String, p: float) -> String:
	var re := RegEx.new()
	re.compile("^([+\\-−]?)(\\d[\\d,]*)(.*)$")
	var m := re.search(text.strip_edges())
	if m == null or p >= 1.0:
		return text
	var n := int(m.get_string(2).replace(",", ""))
	return "%s%d%s" % [m.get_string(1), int(round(n * (1.0 - pow(1.0 - p, 2.0)))), m.get_string(3)]


func _update_summon(t: float) -> void:
	if _card == null:
		return
	_card.pivot_offset = _card.size * 0.5
	if t < REVEAL_AT:
		var u := clampf((t - SPIN_AT) / (REVEAL_AT - SPIN_AT), 0.0, 1.0)
		# Spins fast, then slows into the flip.
		var angle := PI * 6.0 * (1.0 - pow(1.0 - u, 2.0))
		_card.scale.x = maxf(absf(cos(angle)), 0.04)
		_card.face = 0
		_card.flicker = 0.55 + 0.45 * sin(t * 47.0) * sin(t * 13.0) if u > 0.0 else 0.4
		if u > 0.0 and _fire("spin"):
			_sound("system_tick")
		if int(u * 9.0) > 0 and _fire("tick%d" % int(u * 9.0)):
			_sound("system_tick")
	else:
		var w := clampf((t - REVEAL_AT) / 0.3, 0.0, 1.0)
		_card.scale.x = maxf(absf(cos(PI * w)), 0.04)
		_card.face = 0 if w < 0.5 else 1
		_card.flicker = 1.0
		if w >= 0.5 and _fire("reveal"):
			_sound("system")
			_sound("system_stamp")
			_burst()
	_card.queue_redraw()
	var rt := t - (REVEAL_AT + 0.15)
	if _result != null:
		_result.modulate.a = clampf(rt / 0.25, 0.0, 1.0)
		_result.pivot_offset = _result.size * 0.5
		_result.scale = Vector2.ONE * lerpf(1.25, 1.0, clampf(rt / 0.3, 0.0, 1.0))
	if _grade != null:
		_grade.modulate.a = clampf((rt - 0.15) / 0.25, 0.0, 1.0)
	if _rays.visible:
		var since := t - (REVEAL_AT + 0.15)
		var k := 0.4 + 0.6 * exp(-maxf(since, 0.0) * 2.2)
		_rays_mat.set_shader_parameter("intensity", clampf(since / 0.08, 0.0, 1.0) * k)
		_rays.position = _card_center() - _rays.size * 0.5
		_rays.rotation = 0.0


func _card_center() -> Vector2:
	if _card == null or _panel == null:
		return Vector2.ZERO
	var local := _panel.get_global_transform().affine_inverse() * (_card.get_global_transform() * (_card.size * 0.5))
	return local + _panel.position


func _burst() -> void:
	var color := _card.grade_color if _card else CYAN
	_rays.visible = true
	_rays_mat.set_shader_parameter("tint", color)
	_rays.position = _card_center() - _rays.size * 0.5
	_frame.move_child(_rays, 1)
	_sparks.position = _card_center()
	_sparks.color = color.lerp(Color.WHITE, 0.35)
	_sparks.restart()
	_sparks.emitting = true
	_shake = 0.5


func _update_stamp(t: float) -> void:
	var st := t - _stamp_at
	if st < 0.0:
		if _kind == "shop" and _pick >= 0:
			var hl := clampf((st + 0.3) / 0.2, 0.0, 1.0)
			if hl > 0.0 and _fire("highlight"):
				_highlight()
		return
	if _fire("stamp"):
		if _kind == "shop" and _pick >= 0 and not _fired.has("highlight"):
			_fired["highlight"] = true
			_highlight()
		var is_quest := _kind == "quest"
		var color := GOLD if is_quest else Color("#8dffd0")
		_stamp.add_theme_stylebox_override("panel", _stamp_style(color))
		_stamp_label.text = str(_spec.get("stamp", "ACCEPTED" if is_quest else "PURCHASED"))
		_stamp_label.add_theme_color_override("font_color", color)
		_stamp_label.add_theme_font_size_override("font_size", 24 if is_quest else 20)
		_frame.add_child(_stamp)
		_stamp.visible = true
		_stamp.reset_size()
		_place_stamp()
		_sound("system_stamp")
		_shake = 0.35
	var land := clampf(st / 0.16, 0.0, 1.0)
	var pulse := 0.0 if land < 1.0 else sin((st - 0.16) * 4.2)
	_stamp.scale = Vector2.ONE * (lerpf(2.4, 1.0, land * land) + pulse * 0.025)
	_stamp.modulate.a = land * (0.9 + 0.1 * pulse)


func _highlight() -> void:
	for i in _rows.size():
		var node: PanelContainer = _rows[i].node
		if i == _pick:
			node.add_theme_stylebox_override("panel", _row_style(true))
			var v: Label = _rows[i].value
			v.add_theme_color_override("font_color", Color.WHITE)
			var l: Label = (node.get_child(0) as HBoxContainer).get_child(0)
			l.add_theme_color_override("font_color", Color.WHITE)
			_stamp_row = node
		else:
			node.self_modulate = Color(1, 1, 1, 0.45)
	_sound("system_tick")


func _place_stamp() -> void:
	_stamp.pivot_offset = _stamp.size * 0.5
	var ps := _panel.size
	if _stamp_row != null and is_instance_valid(_stamp_row):
		var local := _panel.get_global_transform().affine_inverse() * (_stamp_row.get_global_transform() * Vector2(_stamp_row.size.x * 0.58, _stamp_row.size.y * 0.5))
		_stamp.position = local + _panel.position - _stamp.size * 0.5
	else:
		_stamp.position = Vector2(ps.x * 0.5 - _stamp.size.x - 44.0, ps.y * 0.5 - _stamp.size.y - 24.0)


# --- the summon card ----------------------------------------------------------

## The card drawn in a random summon: a "?" back that flickers while it spins,
## and a radiant front in the grade's colour.
class SystemCard extends Control:
	var face := 0
	var flicker := 0.5
	var grade := ""
	var grade_color := Color("#7fe9ff")

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var font := ThemeDB.fallback_font
		var sb := StyleBoxFlat.new()
		sb.set_corner_radius_all(12)
		sb.set_border_width_all(2)
		if face == 0:
			var cyan := Color("#7fe9ff")
			sb.bg_color = Color(0.03, 0.1, 0.22, 0.96)
			sb.border_color = Color(cyan, 0.6 + 0.4 * flicker)
			sb.shadow_color = Color(cyan, 0.25 + 0.35 * flicker)
			sb.shadow_size = int(8 + 10 * flicker)
			draw_style_box(sb, r)
			var inner := r.grow(-10)
			draw_rect(inner, Color(cyan, 0.3), false, 1.0)
			# Lattice on the back.
			var step := 18.0
			var x := inner.position.x + step
			while x < inner.end.x:
				draw_line(Vector2(x, inner.position.y), Vector2(x, inner.end.y), Color(cyan, 0.06), 1.0)
				x += step
			var y := inner.position.y + step
			while y < inner.end.y:
				draw_line(Vector2(inner.position.x, y), Vector2(inner.end.x, y), Color(cyan, 0.06), 1.0)
				y += step
			var q_size := 104
			var qw := font.get_string_size("?", HORIZONTAL_ALIGNMENT_LEFT, -1, q_size).x
			var base := Vector2((size.x - qw) * 0.5, size.y * 0.5 + q_size * 0.36)
			draw_string(font, base, "?", HORIZONTAL_ALIGNMENT_LEFT, -1, q_size, Color(cyan, 0.45 + 0.55 * flicker))
			for corner in [inner.position, Vector2(inner.end.x, inner.position.y), inner.end, Vector2(inner.position.x, inner.end.y)]:
				_diamond(corner, 5.0, Color(cyan, 0.8))
		else:
			var g := grade_color
			sb.bg_color = Color(g.r * 0.16 + 0.02, g.g * 0.16 + 0.05, g.b * 0.16 + 0.12, 0.97)
			sb.border_color = g
			sb.shadow_color = Color(g, 0.55)
			sb.shadow_size = 18
			draw_style_box(sb, r)
			draw_rect(r.grow(-10), Color(g, 0.45), false, 1.0)
			var c := size * 0.5 + Vector2(0, 8)
			# Radiant star.
			for k in 3:
				var pts := PackedVector2Array()
				var spikes := 8
				var outer := 58.0 - k * 16.0
				for i in spikes * 2:
					var ang := PI * float(i) / spikes - PI * 0.5
					var rad := outer if i % 2 == 0 else outer * 0.42
					pts.append(c + Vector2(cos(ang), sin(ang)) * rad)
				var col := g.lerp(Color.WHITE, 0.25 + 0.3 * k)
				col.a = 0.55 + 0.2 * k
				draw_colored_polygon(pts, col)
			draw_circle(c, 9.0, Color(1, 1, 1, 0.95))
			if grade != "":
				var gs := 16
				var text := grade.to_upper()
				var tw := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, gs).x
				draw_string(font, Vector2((size.x - tw) * 0.5, 34), text, HORIZONTAL_ALIGNMENT_LEFT, -1, gs, g.lerp(Color.WHITE, 0.3))

	func _diamond(at: Vector2, s: float, color: Color) -> void:
		draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s), at + Vector2(s, 0), at + Vector2(0, s), at + Vector2(-s, 0)]), color)
