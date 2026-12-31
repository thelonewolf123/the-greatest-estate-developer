class_name DialogueUI
extends CanvasLayer
## A scene as a comic page: bubbles by the speaker's head, sounds as lettering, name plates,
## a small picture of the listener. Driven by Events.dialogue_requested; the Director points
## the lens, StoryPlay runs what a line asks the player to do (`do`).
## A line's fields: docs/manhwa-direction.md

signal choice_made(id: String, source: Node)

const REVEAL_SPEED := 45.0
const OPEN_GUARD := 0.15
const MAX_DISTANCE := 8.0
const SPLIT := 105                       ## letters in one bubble; longer lines become several
const EDGE := 34.0                       ## page margin, inside the white gutter
const LEADS := ["Lloyd", "Javier", "Narrator", "System", "Kim Suho", ""]

var _lines: Array = []
var _source: Node = null
var _index := 0
var _open := false

var _typing := false
var _chars := 0.0
var _length := 0
var _guard := 0.0
var _playing := false                    ## the player is doing what the line asks

var _choices_open := false
var _choice_buttons: Array[Button] = []

var _root: Control
var _page: Control                       ## everything drawn for the line that is up
var _body: RichTextLabel                 ## the whole line as plain text, never drawn: for tests and tools
var _hint: Label
var _choice_box: VBoxContainer
var _bubbles: Array[Bubble] = []         ## this line's, in reading order
var _old: Array[Bubble] = []             ## the line before, when it stays on the page
var _marks: Array[Node] = []
var _who := ""                           ## whose head the tails point at
var _portrait: Control
var _picture: TextureRect
var _inset: Control
var _inset_rect: TextureRect
var _frame: PageFrame
var _focus_lines: FocusLines
var _met := {}
## Full-screen scene behind the page for lines with a `bg` ("flood", "black").
var _backdrop: ColorRect
var _backdrop_mat: ShaderMaterial
var _backdrop_tween: Tween
var _backdrop_kind := ""

const BACKDROP_SHADER := """
shader_type canvas_item;
uniform float rain = 0.0;     // 1 = the flood: rain, water, lightning
uniform float flash = 0.0;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void fragment() {
	vec2 uv = UV;
	vec3 col = vec3(0.0);
	if (rain > 0.5) {
		// Storm sky over dark, rising water.
		col = mix(vec3(0.05, 0.07, 0.1), vec3(0.11, 0.14, 0.18), 1.0 - uv.y);
		float surface = 0.64 + sin(uv.x * 9.0 + TIME * 1.1) * 0.006 + sin(uv.x * 23.0 - TIME * 1.7) * 0.003;
		float water = smoothstep(surface - 0.01, surface + 0.01, uv.y);
		vec3 deep = mix(vec3(0.06, 0.09, 0.11), vec3(0.02, 0.04, 0.05), (uv.y - surface) * 2.5);
		col = mix(col, deep, water);
		col += vec3(0.12, 0.14, 0.16) * (1.0 - smoothstep(0.0, 0.012, abs(uv.y - surface))) * 0.6;
		// Slanted rain streaks in two layers.
		for (int layer = 0; layer < 2; layer++) {
			float scale = layer == 0 ? 70.0 : 120.0;
			vec2 r = vec2(uv.x * scale + uv.y * scale * 0.18, uv.y * 3.0 - TIME * (layer == 0 ? 2.4 : 3.4));
			vec2 cell = floor(r);
			float h = hash(cell + float(layer) * 17.0);
			float streak = step(0.86, h) * smoothstep(0.0, 0.25, fract(r.y + h)) * (1.0 - smoothstep(0.25, 0.6, fract(r.y + h)));
			streak *= smoothstep(0.45, 0.5, fract(r.x)) * (1.0 - smoothstep(0.5, 0.55, fract(r.x)));
			col += vec3(0.32, 0.38, 0.45) * streak * (layer == 0 ? 0.55 : 0.3);
		}
		col += vec3(0.55, 0.6, 0.75) * flash;
	}
	COLOR = vec4(col, 1.0);
}
"""


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("dialogue_ui")
	add_child(Director.new())
	add_child(Chatter.new())
	add_child(StoryPlay.new())
	_build()
	Events.dialogue_requested.connect(_on_dialogue_requested)
	Events.input_mode_changed.connect(_on_input_mode_changed)
	_refresh_hint()


func is_open() -> bool:
	return _open


func _full(c: Control) -> Control:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


func _build() -> void:
	_root = _full(Control.new())
	_root.name = "Root"
	add_child(_root)
	_backdrop = ColorRect.new()
	_full(_backdrop)
	_backdrop.name = "Backdrop"
	_backdrop_mat = ShaderMaterial.new()
	var shader := Shader.new()
	shader.code = BACKDROP_SHADER
	_backdrop_mat.shader = shader
	_backdrop.material = _backdrop_mat
	_backdrop.modulate = Color(1.0, 1.0, 1.0, 0.0)
	_backdrop.visible = false
	_root.add_child(_backdrop)
	_focus_lines = FocusLines.new()
	_root.add_child(_focus_lines)
	_full(_focus_lines)
	_frame = PageFrame.new()
	_root.add_child(_frame)
	_full(_frame)
	_portrait = _panel_picture(Vector2(190, 224), -3.0)
	_picture = _portrait.get_child(0)
	_inset = _panel_picture(Vector2(300, 220), 2.5)
	_inset_rect = _inset.get_child(0)
	_page = _full(Control.new())
	_page.name = "Page"
	_root.add_child(_page)

	_body = RichTextLabel.new()
	_body.name = "Body"
	_body.bbcode_enabled = true
	_body.visible = false
	_root.add_child(_body)

	_choice_box = VBoxContainer.new()
	_choice_box.name = "Choices"
	_choice_box.add_theme_constant_override("separation", 10)
	_choice_box.anchor_left = .5
	_choice_box.anchor_right = .5
	_choice_box.anchor_top = 1.0
	_choice_box.anchor_bottom = 1.0
	_choice_box.offset_bottom = -EDGE - 26.0
	_choice_box.offset_top = -EDGE - 26.0
	_choice_box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_choice_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_choice_box.visible = false
	_root.add_child(_choice_box)

	_hint = Label.new()
	_hint.name = "Hint"
	_hint.anchor_left = 1.0
	_hint.anchor_right = 1.0
	_hint.anchor_top = 1.0
	_hint.anchor_bottom = 1.0
	_hint.offset_right = -EDGE
	_hint.offset_bottom = -26.0
	_hint.offset_left = -EDGE
	_hint.offset_top = -26.0
	_hint.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_hint.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_hint.add_theme_font_override("font", load("res://assets/fonts/ComicRelief-Bold.ttf"))
	_hint.add_theme_font_size_override("font_size", 16)
	_hint.add_theme_color_override("font_color", Color.WHITE)
	_hint.add_theme_color_override("font_outline_color", Color("#17171b"))
	_hint.add_theme_constant_override("outline_size", 6)
	_hint.visible = false
	_root.add_child(_hint)


## A leaning panel with a white edge and a black line, for a face from somewhere else.
func _panel_picture(big: Vector2, lean: float) -> Control:
	var p := Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("#dfe6ee")
	sb.border_color = Color("#17171b")
	sb.set_border_width_all(3)
	sb.shadow_color = Color.WHITE
	sb.shadow_size = 7
	p.add_theme_stylebox_override("panel", sb)
	p.size = big
	p.rotation_degrees = lean
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var t := TextureRect.new()
	t.position = Vector2(3, 3)
	t.size = big - Vector2(6, 6)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.size = big - Vector2(6, 6)
	p.add_child(t)
	p.visible = false
	_root.add_child(p)
	return p


func _on_dialogue_requested(lines: Array, source: Node) -> void:
	var was_open := _open
	if was_open: Director.me.finish()
	_wipe(true)
	_lines = lines.duplicate()
	_source = source
	_index = 0
	_open = true
	_playing = false
	_guard = OPEN_GUARD
	_typing = false
	_chars = 0.0
	_length = 0
	_clear_choices()
	if Chatter.me != null: Chatter.me.clear()
	if Game.player is Player:
		(Game.player as Player).input_locked = true
	if _lines.is_empty():
		_close()
		return
	Director.me.begin(_lines)
	_root.visible = true
	_frame.open()
	_show_line(0)


## Which bubble a line is said in, when it does not say.
static func kind_of(line: Dictionary) -> String:
	if line.has("kind"): return str(line.kind)
	var who := str(line.get("speaker", ""))
	var text := str(line.get("text", "")).strip_edges()
	if who == "System": return "system"
	if who == "Narrator" or who == "": return "caption"
	if text.length() <= 4 and text.lstrip(".…!?").is_empty(): return "beat"
	if who.ends_with("(thought)"): return "loud" if text.ends_with("!") and text.length() < 60 else "think"
	if text.ends_with("!!") or str(line.get("mood", "")) in ["scream", "panic"] or (text.length() > 3 and text == text.to_upper() and text != text.to_lower()): return "shout"
	return "say"


## Long lines become several bubbles, cut between sentences where that can be done.
static func split(text: String, most := SPLIT) -> PackedStringArray:
	var out := PackedStringArray()
	var now := ""
	var re := RegEx.new()
	re.compile("[^.!?…]+[.!?…]*[”’\"')]*\\s*|[.!?…]+\\s*")
	for m in re.search_all(text):
		var bit := m.get_string()
		if now != "" and (now + bit).strip_edges().length() > most:
			out.append(now.strip_edges())
			now = ""
		now += bit
	if now.strip_edges() != "": out.append(now.strip_edges())
	return out if not out.is_empty() else PackedStringArray([text])


func _show_line(index: int) -> void:
	if index < 0 or index >= _lines.size():
		_close()
		return
	var line := _line_at(index)
	var speaker := str(line.get("speaker", ""))
	var text := str(line.get("text", ""))
	var kind := kind_of(line)
	var bg := str(line.get("bg", ""))
	_set_backdrop("" if bg == "seoul" else bg)  # the Seoul room draws itself
	_wipe(not line.get("join", false))
	_who = speaker.replace(" (thought)", "")
	var shot := Director.me.shoot(line)
	Events.dialogue_line_shown.emit(line)
	# A System window or a sound cue that goes with this line.
	var sys = line.get("sys")
	if typeof(sys) == TYPE_DICTIONARY and not (sys as Dictionary).is_empty():
		Events.system_window.emit(sys)
	if line.has("fx") and str(line.fx) != "":
		Events.sfx.emit(str(line.fx), Vector3.INF)

	_body.text = _format(text, false)
	var head := Director.me.head(speaker)
	var picture := People.portrait(speaker) if kind != "caption" and kind != "system" and (not shot or Director.me.find(speaker) == null) else null
	_portrait.visible = picture != null
	if picture != null: _picture.texture = picture
	_inset.visible = shot and Director.me.inset_picture() != null
	if _inset.visible: _inset_rect.texture = Director.me.inset_picture()

	var bits := split(text, 170 if kind == "caption" else SPLIT) if text != "" else PackedStringArray()
	for i in bits.size():
		var b := Bubble.new()
		_page.add_child(b)
		var shown := _format(bits[i], kind == "system")
		b.setup(kind, shown if kind in ["system", "caption"] else _caps(shown), minf(440.0, _size().x * .42))
		b.visible = false
		_bubbles.append(b)
	if not bits.is_empty() and _who not in LEADS and not _who.begins_with("Lloyd") and (not head.has_area() or not _met.has(_who)): _tag(_bubbles[0], _who)
	_met[_who] = true
	_arrange(head)

	var on := str(line.get("on", speaker))
	if line.has("mark"):
		var where := on
		for m: String in (line.mark if line.mark is Array else [line.mark]):
			_marks.append(Emote.put(_page, m, func() -> Rect2: return Director.me.head(where)))
	if line.has("sfx"): _letter(str(line.sfx), Color(str(line.get("sfxc", "#0c0c0e"))), head)
	if line.has("card"):
		var plate := Plate.new()
		_page.add_child(plate)
		plate.setup(str(line.card[0]), str(line.card[1]) if (line.card as Array).size() > 1 else "")
		plate.position = Vector2(EDGE + 24.0, _size().y - plate.size.y - 96.0)
		plate.pop()
		_marks.append(plate)
	_frame.tilt = [0.0, 14.0, -12.0][index % 3] if shot and kind in ["shout", "loud"] else 0.0
	if kind == "shout" and not line.has("bgfx") and head.has_area(): _focus_lines.show_lines(head.get_center() / _size(), Color.BLACK, .8)
	else: _focus_lines.stop()

	_length = _body.get_parsed_text().length()
	_chars = 0.0
	_typing = true
	_hint.visible = false
	_clear_choices()
	_reveal()


func _size() -> Vector2:
	return get_viewport().get_visible_rect().size


## Capitals, as comics are lettered, leaving the markup alone.
func _caps(text: String) -> String:
	var out := ""
	var tag := false
	for c in text:
		if c == "[": tag = true
		out += c if tag else c.to_upper()
		if c == "]": tag = false
	return out


func _tag(b: Bubble, who: String) -> void:
	var l := Label.new()
	l.text = " " + who + " "
	l.add_theme_font_override("font", load("res://assets/fonts/ComicRelief-Bold.ttf"))
	l.add_theme_font_size_override("font_size", 15)
	l.add_theme_color_override("font_color", Color.WHITE)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("#23304f")
	l.add_theme_stylebox_override("normal", sb)
	l.position = Vector2(b.size.x * .12, -8)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(l)


## Find the bubbles a place: near the head, off every face, inside the page.
func _arrange(head: Rect2) -> void:
	if _bubbles.is_empty(): return
	var page := _size()
	if _portrait.visible:
		_portrait.position = Vector2(EDGE + 26.0, page.y - _portrait.size.y - 90.0)
		head = Rect2(_portrait.position + Vector2(40, 30), _portrait.size - Vector2(80, 90))
	if _inset.visible: _inset.position = Vector2(page.x - _inset.size.x - EDGE - 22.0, page.y - _inset.size.y - EDGE - 40.0)
	# The chain itself: each a little lower, swinging from side to side, touching.
	var spots: Array[Vector2] = []
	var whole := Rect2(Vector2.ZERO, _bubbles[0].size)
	var at := Vector2.ZERO
	for i in _bubbles.size():
		var b := _bubbles[i]
		if i > 0:
			var before := _bubbles[i - 1]
			at.y += before.size.y - (0.0 if b.kind == "caption" else 16.0) + (6.0 if b.kind == "caption" else 0.0)
			at.x = spots[i - 1].x + (before.size.x - b.size.x) * .5 + (0.0 if b.kind == "caption" else (34.0 if i % 2 else -34.0))
		spots.append(at)
		whole = whole.merge(Rect2(at, b.size))
	for i in spots.size(): spots[i] -= whole.position
	var big := whole.size
	var room := Rect2(Vector2(EDGE, EDGE), page - Vector2(EDGE * 2.0, EDGE * 2.0 + 24.0))
	var free := (room.size - big).max(Vector2.ZERO)
	var avoid: Array[Rect2] = []
	if _portrait.visible: avoid.append(Rect2(_portrait.position, _portrait.size))
	elif Director.me.active: avoid = Director.me.heads()
	if _inset.visible: avoid.append(Rect2(_inset.position, _inset.size))
	for o in _old: avoid.append(Rect2(o.position, o.size))
	var kind := _bubbles[0].kind
	var want := head.get_center() if head.has_area() else page * (Vector2(.2, .3) if str(_line_at(_index).get("bg", "")) == "seoul" else Vector2(.5, .42))
	var best := INF
	var place := room.position
	for gx in 13:
		for gy in 9:
			var p := room.position + free * Vector2(gx / 12.0, gy / 8.0)
			var r := Rect2(p, big)
			var cost := r.get_center().distance_to(want) * .55 + absf(p.y - room.position.y) * .12
			if kind == "caption": cost = p.x + p.y * 1.4                 # captions keep to the top left corner
			elif kind == "system": cost = r.get_center().distance_to(page * Vector2(.5, .22))
			for a: Rect2 in avoid:
				var hit := r.intersection(a.grow(14.0))
				if hit.has_area(): cost += 500.0 + hit.get_area() * .05
			if cost < best:
				best = cost
				place = p
	for i in _bubbles.size():
		_bubbles[i].position = place + spots[i]
		_bubbles[i].z_index = _bubbles.size() - i
		if head.has_area() and i == (_bubbles.size() - 1 if place.y + big.y < head.get_center().y else 0) and kind not in ["caption", "system"]: _bubbles[i].point_at(head.get_center() + Vector2(0, head.size.y * .2))


func _letter(word: String, ink: Color, head: Rect2) -> void:
	var page := _size()
	var at := page * Vector2(.74, .66)
	var taken := Rect2(_bubbles[0].position, _bubbles[0].size) if not _bubbles.is_empty() else Rect2()
	var best := INF
	for c: Vector2 in [Vector2(.76, .68), Vector2(.24, .68), Vector2(.76, .30), Vector2(.24, .30), Vector2(.5, .8)]:
		var r := Rect2(page * c - Vector2(190, 80), Vector2(380, 160))
		var cost := r.intersection(taken).get_area() * 3.0 + r.intersection(head).get_area() + (c * page).distance_to(head.get_center()) * 8.0
		if cost < best:
			best = cost
			at = page * c
	_marks.append(Brush.burst(_page, word, at, ink, 1.25))


## Take the last line off the page.
func _wipe(all: bool) -> void:
	for m in _marks:
		if is_instance_valid(m): m.leave()
	_marks.clear()
	for b in _old:
		if is_instance_valid(b): b.queue_free()
	_old.clear()
	if all:
		for b in _bubbles:
			if is_instance_valid(b): b.queue_free()
	else: _old = _bubbles.duplicate()
	_bubbles = []


func _reveal() -> void:
	var from := 0
	for b in _bubbles:
		if not b.visible and _chars >= from:
			b.visible = true
			b.pop()
		from += int(b.body.get_total_character_count() * .8)


func _tick_typewriter(delta: float) -> void:
	_chars += maxf(float(Game.state.get("settings", {}).get("text_speed", REVEAL_SPEED)) * 1.6, 1.0) * delta
	if _chars >= float(_length): _finish_reveal()
	else: _reveal()


func _finish_reveal() -> void:
	_typing = false
	_chars = INF
	_reveal()
	var line := _line_at(_index)
	if line.has("do") and not _playing:
		_playing = true
		StoryPlay.run(line.do, Vector3.ZERO, _next_line)
		return
	var choices = line.get("choices", [])
	if typeof(choices) == TYPE_ARRAY:
		var list: Array = choices
		if not list.is_empty():
			_show_choices(list)
			return
	_hint.visible = true


func _line_at(index: int) -> Dictionary:
	if index < 0 or index >= _lines.size():
		return {}
	var value = _lines[index]
	if typeof(value) == TYPE_DICTIONARY:
		return value
	return {}


func _show_choices(choices: Array) -> void:
	_clear_choices()
	for entry in choices:
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		var data: Dictionary = entry
		var button := Button.new()
		button.text = str(data.get("text", ""))
		button.custom_minimum_size = Vector2(340.0, 50.0)
		button.alignment = HORIZONTAL_ALIGNMENT_CENTER
		_dress(button)
		button.focus_mode = Control.FOCUS_ALL
		button.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
		button.pressed.connect(_on_choice_pressed.bind(str(data.get("id", ""))))
		_choice_box.add_child(button)
		_choice_buttons.append(button)
	if _choice_buttons.is_empty():
		_hint.visible = true
		return
	_choice_box.visible = true
	_choices_open = true
	_hint.visible = false
	if not _choice_buttons.is_empty():
		_choice_buttons[0].grab_focus()


func _clear_choices() -> void:
	for button in _choice_buttons:
		if is_instance_valid(button):
			button.queue_free()
	_choice_buttons.clear()
	if _choice_box != null:
		_choice_box.visible = false
	_choices_open = false


func _on_choice_pressed(id: String) -> void:
	if not _open:
		return
	_guard = 0.2
	_clear_choices()

	var flags = Game.state.get("flags", {})
	if typeof(flags) != TYPE_DICTIONARY:
		flags = {}
		Game.state["flags"] = flags
	flags["choice_" + id] = true

	choice_made.emit(id, _source)
	Events.choice_made.emit(id)
	_next_line()


func _dress(button: Button) -> void:
	button.add_theme_font_override("font", load("res://assets/fonts/ComicRelief-Bold.ttf"))
	button.add_theme_font_size_override("font_size", 21)
	for state in ["normal", "hover", "focus", "pressed"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color.WHITE if state == "normal" else Color("#ffd84a")
		sb.border_color = Color("#17171b")
		sb.set_border_width_all(3)
		sb.set_corner_radius_all(24)
		sb.content_margin_left = 26
		sb.content_margin_right = 26
		button.add_theme_stylebox_override(state, sb)
	for c in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]: button.add_theme_color_override(c, Color("#17171b"))


func _next_line() -> void:
	if not _open: return
	_playing = false
	_guard = OPEN_GUARD
	if _index + 1 >= _lines.size():
		_close()
		return
	_index += 1
	_show_line(_index)


func _advance() -> void:
	if _typing:
		_finish_reveal()
		return
	_next_line()


func _process(delta: float) -> void:
	if _backdrop_kind == "flood":
		# Lightning: rare, brief double flashes.
		var t := Time.get_ticks_msec() / 1000.0
		var f := fposmod(t, 6.3)
		var lit := (f < 0.08) or (f > 0.2 and f < 0.26)
		_backdrop_mat.set_shader_parameter("flash", 0.35 if lit else 0.0)
	if not _open:
		return
	var head := Director.me.head(_who)
	if head.has_area():
		for b in _bubbles:
			if b.target != Vector2.INF: b.point_at(head.get_center() + Vector2(0, head.size.y * .2))

	if _guard > 0.0:
		_guard = maxf(0.0, _guard - delta)
	if _check_distance() or _playing:
		return

	var pressed := Input.is_action_just_pressed("advance") and _guard <= 0.0 and not _system_blocking()

	if _typing:
		_tick_typewriter(delta)
		if _typing:
			if pressed:
				_finish_reveal()
			return
		if _choices_open:
			return
		if pressed:
			_next_line()
		return

	if _choices_open:
		return
	if pressed:
		_advance()


## A System window is up (or just took this press): it closes first.
func _system_blocking() -> bool:
	var w := get_tree().get_first_node_in_group("system_window")
	return w != null and w.has_method("blocks_advance") and bool(w.call("blocks_advance"))


## Safety: a dialogue whose speaker ran away should not keep the player locked.
func _check_distance() -> bool:
	if not (_source is Node3D) or not is_instance_valid(_source):
		return false
	if Game.player == null:
		return false
	var speaker := _source as Node3D
	if speaker.global_position.distance_to(Game.player.global_position) > MAX_DISTANCE:
		_close()
		return true
	return false


func _on_input_mode_changed(_mode: String, _family: String) -> void:
	_refresh_hint()


func _refresh_hint() -> void:
	if _hint != null:
		_hint.text = "▼ " + Inputs.label("advance")


func _close() -> void:
	if not _open:
		return
	_open = false
	_typing = false
	_playing = false
	_clear_choices()
	_wipe(true)
	_portrait.visible = false
	_inset.visible = false
	_hint.visible = false
	_focus_lines.stop()
	_frame.close()
	Director.me.finish()

	var source := _source
	_source = null
	_lines = []
	_index = 0

	if Game.player is Player:
		(Game.player as Player).input_locked = false

	_set_backdrop("")
	Events.dialogue_finished.emit(source)


## Fade the full-screen backdrop in (a kind) or out ("").
func _set_backdrop(kind: String) -> void:
	if kind == _backdrop_kind:
		return
	_backdrop_kind = kind
	if _backdrop_tween != null and _backdrop_tween.is_valid():
		_backdrop_tween.kill()
	_backdrop_tween = create_tween()
	if kind == "":
		_backdrop_tween.tween_property(_backdrop, "modulate:a", 0.0, 0.9)
		_backdrop_tween.tween_callback(func() -> void: _backdrop.visible = false)
		return
	_backdrop_mat.set_shader_parameter("rain", 1.0 if kind == "flood" else 0.0)
	_backdrop.visible = true
	_backdrop_tween.tween_property(_backdrop, "modulate:a", 1.0, 0.6)


## The backdrop kind showing now ("" when none), for tests.
func backdrop() -> String:
	return _backdrop_kind if _backdrop != null and _backdrop.visible else ""



const ACTION_WORDS := {"attack": "attack", "skill": "skill", "burst": "burst", "rotate site": "rotate_site",
	"jump": "jump", "interact": "interact", "dash": "dash"}

## Display formatting: "[Aqua Bolt]" becomes a highlighted name, and generic
## action words ("Press attack", "hold jump") become the player's real button.
func _format(text: String, system := false) -> String:
	var re := RegEx.new()
	re.compile("\\[([^\\]]+)\\]")
	var out := re.sub(text, "[color=#ffffff][lb]$1[rb][/color]" if system else "[color=#b3261e]$1[/color]", true)
	for word in ACTION_WORDS:
		var lbl := "[color=#b3261e]" + Inputs.label(ACTION_WORDS[word]) + "[/color]"
		for verb in ["Press ", "press ", "hold ", "Hold "]:
			out = out.replace(verb + word, verb + lbl)
	return out
