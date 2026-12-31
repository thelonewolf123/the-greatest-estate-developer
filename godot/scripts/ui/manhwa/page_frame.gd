class_name PageFrame
extends Control
## White comic page gutters around the picture: a 16 px white border with a
## 3 px black line at its inner edge. The gutters slide in from outside the
## screen and the bottom inner edge can lean for a slanted panel.

const GUTTER := 16.0
const LINE_W := 3.0
const OPEN_TIME := 0.22
const TILT_TIME := 0.15
const PAPER := Color("#ffffff")
const INK := Color("#000000")

## Bottom inner edge leans by this many pixels between its left and right ends.
var tilt: float:
	get:
		return _tilt_target
	set(value):
		_set_tilt(value)

var _edge := 0.0
var _tilt_shown := 0.0
var _tilt_target := 0.0
var _tween: Tween
var _tilt_tween: Tween


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(queue_redraw)


## Slides the gutters in from outside the screen.
func open() -> void:
	_slide_to(GUTTER)


## Slides the gutters back out past the screen edges.
func close() -> void:
	_slide_to(0.0)


func _slide_to(target: float) -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
	_tween = null
	if not is_inside_tree():
		_edge = target
		return
	_tween = create_tween()
	_tween.tween_method(_set_edge, _edge, target, OPEN_TIME) \
		.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _set_edge(value: float) -> void:
	_edge = value
	if is_inside_tree():
		queue_redraw()


func _set_tilt(value: float) -> void:
	if is_equal_approx(value, _tilt_target):
		return
	_tilt_target = value
	if not is_inside_tree():
		_tilt_shown = value
		return
	if _tilt_tween != null and _tilt_tween.is_valid():
		_tilt_tween.kill()
	_tilt_tween = create_tween()
	_tilt_tween.tween_method(_set_tilt_shown, _tilt_shown, value, TILT_TIME) \
		.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _set_tilt_shown(value: float) -> void:
	_tilt_shown = value
	if is_inside_tree():
		queue_redraw()


# ---------------------------------------------------------------- drawing

func _draw() -> void:
	var w := size.x
	var h := size.y
	if w <= 1.0 or h <= 1.0 or _edge <= 0.02:
		return
	var e := _edge
	var lean := 0.0
	if e > 1.0:
		lean = clampf(_tilt_shown * 0.5, -(e - 1.0), e - 1.0)

	var tl := Vector2(e, e)
	var tr := Vector2(w - e, e)
	var br := Vector2(w - e, h - e + lean)
	var bl := Vector2(e, h - e - lean)

	draw_colored_polygon(PackedVector2Array([
		Vector2(e - GUTTER, e - GUTTER), Vector2(w - e + GUTTER, e - GUTTER), tr, tl]), PAPER)
	draw_colored_polygon(PackedVector2Array([
		tl, Vector2(e - GUTTER, e - GUTTER), Vector2(e - GUTTER, h), bl]), PAPER)
	draw_colored_polygon(PackedVector2Array([
		tr, Vector2(w - e + GUTTER, e - GUTTER), Vector2(w - e + GUTTER, h), br]), PAPER)
	draw_colored_polygon(PackedVector2Array([
		bl, br, Vector2(w - e + GUTTER, h), Vector2(e - GUTTER, h)]), PAPER)

	var o := LINE_W * 0.5
	var a := Vector2(e - o, e - o)
	var b := Vector2(w - e + o, e - o)
	var c := Vector2(w - e + o, h - e + lean + o)
	var d := Vector2(e - o, h - e - lean + o)
	draw_polyline(PackedVector2Array([a, b, c, d, a]), INK, LINE_W, true)
	for p in [a, b, c, d]:
		draw_circle(p, o, INK)
