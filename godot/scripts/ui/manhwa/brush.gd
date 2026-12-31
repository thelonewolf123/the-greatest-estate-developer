class_name Brush
extends Control
## Hand-brushed sound lettering: one word in Permanent Marker, each letter with its own
## turn and size, a thick white outline and a few white dry-brush scratches over the ink.

const FONT_PATH := "res://assets/fonts/PermanentMarker-Regular.ttf"
const ARRIVE_TIME := 0.10
const SHAKE_TIME := 0.18
const FADE_TIME := 0.15
const SHAKE_PX := 3.0
const OUTLINE_PX := 9.0
const MARGIN := 16.0
const MAX_WIDTH_FRAC := 0.6

var word := ""
var ink := Color("#0c0c0e")
var big := 1.0

var _at := Vector2.ZERO
var _font: Font
var _fs := 96
var _slant := 0.0
var _letters: Array[Dictionary] = []
var _scratches: Array[Dictionary] = []
var _bounds := Rect2()
var _base := Vector2.ZERO
var _fit := 1.0
var _age := 0.0
var _leaving := false
var _fade := 0.0
var _built := false


## Builds a burst word, adds it to parent centred on `at` and plays it.
static func burst(parent: Node, word: String, at: Vector2, ink := Color("#0c0c0e"), big := 1.0) -> Brush:
	var b := Brush.new()
	b.word = word
	b.ink = ink
	b.big = big
	b._at = at
	parent.add_child(b)
	return b


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(FONT_PATH)
	_build()
	_place()


## Fades the word out and frees it.
func leave() -> void:
	if _leaving:
		return
	_leaving = true
	_fade = 0.0


func _build() -> void:
	_letters.clear()
	_scratches.clear()
	_bounds = Rect2()
	if word == "" or _font == null:
		return
	_built = true
	var rng := RandomNumberGenerator.new()
	rng.seed = word.hash()
	_fs = int(round(96.0 * big))
	_slant = deg_to_rad(rng.randf_range(6.0, 14.0))
	var asc := _font.get_ascent(_fs)
	var desc := _font.get_descent(_fs)

	var widths: Array[float] = []
	var total_w := 0.0
	for i in word.length():
		var ch := word[i]
		var sz := _font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs)
		var lw := sz.x * 0.94
		widths.append(lw)
		total_w += lw

	var cursor := -total_w * 0.5
	var box := Rect2()
	var have := false
	for i in word.length():
		var ch := word[i]
		var k_fs := rng.randf_range(0.88, 1.12)
		var turn := deg_to_rad(rng.randf_range(-7.0, 7.0))
		var step := rng.randf_range(-11.0, 11.0) * big
		var lw := widths[i]
		var mid := Vector2(cursor + lw * 0.5, step)
		var rot := -_slant + turn
		var post := mid.rotated(-_slant)
		var fs_i := int(round(float(_fs) * k_fs))
		var sz := _font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs_i)
		var y_off := asc * 0.36 * k_fs
		var top := y_off - asc * k_fs
		var bottom := y_off + desc * k_fs
		var pad := OUTLINE_PX * 0.5 * k_fs + 2.0
		var corners: Array[Vector2] = [
			Vector2(-sz.x * 0.5 - pad, top - pad),
			Vector2(sz.x * 0.5 + pad, top - pad),
			Vector2(sz.x * 0.5 + pad, bottom + pad),
			Vector2(-sz.x * 0.5 - pad, bottom + pad),
		]
		for corner in corners:
			var wp := post + corner.rotated(rot)
			if not have:
				box = Rect2(wp, Vector2.ZERO)
				have = true
			else:
				box = box.expand(wp)
		_letters.append({"ch": ch, "at": post, "rot": rot, "fs": fs_i, "y_off": y_off})
		cursor += lw

	# A few thin dry-brush scratches, laid out in the word's own frame.
	var scratch_count := 4 + rng.randi_range(0, 2)
	for i in scratch_count:
		var sx := rng.randf_range(-total_w * 0.42, total_w * 0.42)
		var sy := rng.randf_range(-asc * 0.22, asc * 0.22)
		var ln := rng.randf_range(16.0, 48.0) * big
		var ang := deg_to_rad(rng.randf_range(-14.0, 14.0))
		var a := Vector2(sx, sy)
		var b := a + Vector2(cos(ang), sin(ang)) * ln
		var wide := rng.randf_range(1.0, 2.0)
		_scratches.append({"a": a, "b": b, "w": wide})
		for pt in [a, b]:
			var wp: Vector2 = (pt as Vector2).rotated(-_slant)
			if not have:
				box = Rect2(wp, Vector2.ZERO)
				have = true
			else:
				box = box.expand(wp)

	if not have:
		return
	_bounds = box


func _place() -> void:
	if not _built:
		return
	var vp := Vector2(1600.0, 900.0)
	if is_inside_tree():
		vp = get_viewport().get_visible_rect().size
	self.size = _bounds.size
	pivot_offset = _bounds.size * 0.5
	_fit = minf(1.0, (vp.x * MAX_WIDTH_FRAC) / maxf(1.0, _bounds.size.x))
	var half_x := _bounds.size.x * _fit * 0.5
	var half_y := _bounds.size.y * _fit * 0.5
	var cx := _at.x
	var cy := _at.y
	if half_x * 2.0 <= vp.x - MARGIN * 2.0:
		cx = clampf(cx, MARGIN + half_x, vp.x - MARGIN - half_x)
	else:
		cx = vp.x * 0.5
	if half_y * 2.0 <= vp.y - MARGIN * 2.0:
		cy = clampf(cy, MARGIN + half_y, vp.y - MARGIN - half_y)
	else:
		cy = vp.y * 0.5
	_base = Vector2(cx, cy) - _bounds.size * 0.5
	_apply()
	queue_redraw()


func _apply() -> void:
	var pop := 1.0
	if _age < ARRIVE_TIME:
		var k := clampf(_age / ARRIVE_TIME, 0.0, 1.0)
		pop = lerpf(1.7, 1.0, 1.0 - (1.0 - k) * (1.0 - k))
	var s := _fit * pop
	self.scale = Vector2(s, s)
	var sh := Vector2.ZERO
	var st := _age - ARRIVE_TIME
	if st >= 0.0 and st < SHAKE_TIME:
		var amp := SHAKE_PX * (1.0 - st / SHAKE_TIME)
		sh = Vector2(sin(st * 62.0), cos(st * 47.0)) * amp
	self.position = _base + sh


func _process(delta: float) -> void:
	if _leaving:
		_fade += delta
		modulate.a = clampf(1.0 - _fade / FADE_TIME, 0.0, 1.0)
		if _fade >= FADE_TIME:
			queue_free()
		return
	_age += delta
	_apply()


func _draw() -> void:
	if _letters.is_empty() or _font == null:
		return
	var off := -_bounds.position
	var white := Color(1.0, 1.0, 1.0, 1.0)
	# Outlines first so one letter's outline never paints over a neighbour's ink.
	for layer_pass in 2:
		for letter in _letters:
			var p: Vector2 = (letter["at"] as Vector2) + off
			draw_set_transform(p, float(letter["rot"]), Vector2.ONE)
			var ch: String = letter["ch"]
			var fs_i: int = letter["fs"]
			var sz := _font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs_i)
			var pos := Vector2(-sz.x * 0.5, float(letter["y_off"]))
			if layer_pass == 0:
				draw_string_outline(_font, pos, ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs_i, int(round(OUTLINE_PX)), white)
			else:
				draw_string(_font, pos, ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs_i, ink)
	draw_set_transform(off, -_slant, Vector2.ONE)
	var scratch_col := Color(1.0, 1.0, 1.0, 0.78)
	for scratch in _scratches:
		draw_line(scratch["a"], scratch["b"], scratch_col, float(scratch["w"]), true)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
