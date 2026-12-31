class_name Plate
extends Control
## Comic name plate: a gradient rectangle with an ornate double border and
## filigree scrolls in its corners, a big name over a smaller subtitle.

const FONT_SPEECH := "res://assets/fonts/ComicRelief-Bold.ttf"

const TITLE_SIZE := 34
const SUB_SIZE := 18
const PAD_X := 54.0
const PAD_Y := 24.0
const MIN_WIDTH := 280.0

const NAVY_TOP := Color("#16264f")
const NAVY_BOTTOM := Color("#0d1836")
const NAVY_ALPHA := 0.94
const TRIM := Color("#9fd0ff")
const TITLE_COLOR := Color("#ffffff")
const SUB_COLOR := Color("#bcd8ff")

const PALE_TOP := Color("#ffffff")
const PALE_BOTTOM := Color("#edf2fa")
const PALE_TRIM := Color("#5f86c8")
const PALE_TITLE := Color("#121a30")
const PALE_SUB := Color("#3c5580")

const OPEN_TIME := 0.22
const TEXT_FADE := 0.14
const LEAVE_TIME := 0.2

var _title := ""
var _sub := ""
var _pale := false
var _title_w := 0.0
var _sub_w := 0.0
var _title_h := 0.0
var _sub_h := 0.0
var _font: Font
var _text_alpha := 1.0
var _tween: Tween
var _text_tween: Tween


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(FONT_SPEECH)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## Sets the title, the optional subtitle and the pale style, then sizes the plate.
func setup(title: String, sub := "", pale := false) -> void:
	_title = title
	_sub = sub
	_pale = pale
	_measure()
	var w := maxf(MIN_WIDTH, maxf(_title_w, _sub_w) + PAD_X * 2.0)
	var h := PAD_Y * 2.0 + _title_h
	if _sub != "":
		h += 2.0 + _sub_h
	custom_minimum_size = Vector2(w, h)
	size = Vector2(w, h)
	pivot_offset = size * 0.5
	queue_redraw()


## Unfolds the plate from its middle sideways, then lets the text fade in.
func pop() -> void:
	if not is_inside_tree():
		return
	_kill_tweens()
	pivot_offset = size * 0.5
	scale = Vector2(0.03, 1.0)
	modulate.a = 1.0
	_text_alpha = 0.0
	queue_redraw()
	_tween = create_tween()
	_tween.tween_property(self, "scale:x", 1.0, OPEN_TIME) \
		.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_text_tween = create_tween()
	_text_tween.tween_interval(OPEN_TIME)
	_text_tween.tween_method(_set_text_alpha, 0.0, 1.0, TEXT_FADE)


## Fades the plate out and frees it.
func leave() -> void:
	if not is_inside_tree():
		queue_free()
		return
	_kill_tweens()
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 0.0, LEAVE_TIME)
	_tween.tween_callback(queue_free)


func _measure() -> void:
	_title_w = _font.get_string_size(_title, HORIZONTAL_ALIGNMENT_LEFT, -1, TITLE_SIZE).x
	_title_h = _font.get_ascent(TITLE_SIZE) + _font.get_descent(TITLE_SIZE)
	if _sub != "":
		_sub_w = _font.get_string_size(_sub, HORIZONTAL_ALIGNMENT_LEFT, -1, SUB_SIZE).x
		_sub_h = _font.get_ascent(SUB_SIZE) + _font.get_descent(SUB_SIZE)
	else:
		_sub_w = 0.0
		_sub_h = 0.0


func _set_text_alpha(value: float) -> void:
	_text_alpha = value
	if is_inside_tree():
		queue_redraw()


func _kill_tweens() -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
	_tween = null
	if _text_tween != null and _text_tween.is_valid():
		_text_tween.kill()
	_text_tween = null


# ---------------------------------------------------------------- drawing

func _draw() -> void:
	var w := size.x
	var h := size.y
	if w <= 1.0 or h <= 1.0:
		return
	var top := PALE_TOP if _pale else NAVY_TOP
	var bottom := PALE_BOTTOM if _pale else NAVY_BOTTOM
	if _pale:
		top.a = 0.97
		bottom.a = 0.97
	else:
		top.a = NAVY_ALPHA
		bottom.a = NAVY_ALPHA
	draw_polygon(
		PackedVector2Array([Vector2.ZERO, Vector2(w, 0.0), Vector2(w, h), Vector2(0.0, h)]),
		PackedColorArray([top, top, bottom, bottom]))

	var trim := PALE_TRIM if _pale else TRIM
	draw_rect(Rect2(3.5, 3.5, w - 7.0, h - 7.0), trim, false, 2.4)
	var inner_trim := Color(trim.r, trim.g, trim.b, 0.8)
	draw_rect(Rect2(10.5, 10.5, w - 21.0, h - 21.0), inner_trim, false, 1.2)
	for corner in 4:
		_filigree(corner, w, h, trim)

	var title_col := PALE_TITLE if _pale else TITLE_COLOR
	var sub_col := PALE_SUB if _pale else SUB_COLOR
	title_col.a *= _text_alpha
	sub_col.a *= _text_alpha
	var title_y := PAD_Y + _font.get_ascent(TITLE_SIZE)
	draw_string(_font, Vector2(0.0, title_y), _title, HORIZONTAL_ALIGNMENT_CENTER, w, TITLE_SIZE, title_col)
	if _sub != "":
		var sub_y := PAD_Y + _title_h + 2.0 + _font.get_ascent(SUB_SIZE)
		draw_string(_font, Vector2(0.0, sub_y), _sub, HORIZONTAL_ALIGNMENT_CENTER, w, SUB_SIZE, sub_col)


## Corner spiral and two small flourishes, mirrored into each of the four corners.
func _filigree(corner: int, w: float, h: float, col: Color) -> void:
	var left := corner == 0 or corner == 3
	var upper := corner < 2
	var c := Vector2(0.0 if left else w, 0.0 if upper else h)
	var ix := 1.0 if left else -1.0
	var iy := 1.0 if upper else -1.0

	var spiral := PackedVector2Array()
	for i in 36:
		var t := float(i) / 35.0
		var ang := PI * 0.25 + t * 1.15 * TAU
		var rad := lerpf(11.5, 2.2, t)
		spiral.append(c + Vector2((25.0 + cos(ang) * rad) * ix, (25.0 + sin(ang) * rad) * iy))
	draw_polyline(spiral, col, 1.6, true)

	for axis in 2:
		var sweep := PackedVector2Array()
		for i in 12:
			var t := float(i) / 11.0
			var u := lerpf(33.0, 60.0, t)
			var v := 15.0 - sin(t * PI) * 3.6
			if axis == 0:
				sweep.append(c + Vector2(u * ix, v * iy))
			else:
				sweep.append(c + Vector2(v * ix, u * iy))
		draw_polyline(sweep, col, 1.3, true)
	draw_circle(c + Vector2(63.5 * ix, 15.0 * iy), 1.5, col)
	draw_circle(c + Vector2(15.0 * ix, 63.5 * iy), 1.5, col)
