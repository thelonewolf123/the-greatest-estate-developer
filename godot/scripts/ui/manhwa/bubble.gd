class_name Bubble
extends Control
## One comic speech bubble drawn in code with _draw. Supports eight kinds:
## say, shout, think, loud, weak, beat, caption and system. The tail points at
## a global canvas point (target); Vector2.INF means no tail.

const KINDS := ["say", "shout", "think", "loud", "weak", "beat", "caption", "system"]

const FONT_SPEECH := "res://assets/fonts/ComicRelief-Bold.ttf"
const FONT_SOUND := "res://assets/fonts/PermanentMarker-Regular.ttf"

const FILL := Color("#ffffff")
const INK := Color("#2a2a2e")
const TEXT_INK := Color("#111114")
const SYS_TOP := Color("#1f66d6")
const SYS_BOTTOM := Color("#2f86f0")
const SYS_LINE := Color("#8fc4ff")
const SYS_EDGE := Color("#1546a0")

const ELLIPSE_KINDS := ["say", "shout", "think", "loud", "weak", "beat"]

var kind := "say"
var body: RichTextLabel
## Global canvas point the tail points at; Vector2.INF = no tail.
var target := Vector2.INF

var _bbcode := ""
var _rng_seed := 0
var _text_rect := Rect2()
var _tween: Tween
var _home := Vector2.ZERO


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## Sets the bubble kind and text, sizes the bubble and lays out its text.
func setup(new_kind: String, bbcode: String, max_width := 420.0) -> void:
	if not KINDS.has(new_kind):
		new_kind = "say"
	kind = new_kind
	_bbcode = bbcode
	_rng_seed = hash(bbcode)
	if body == null:
		_make_body()
	_layout(max_width)
	queue_redraw()


## Sets the global point the tail aims at; redraws only when it moves over 1 px.
func point_at(p: Vector2) -> void:
	if target != Vector2.INF and target.distance_squared_to(p) <= 1.0:
		return
	target = p
	queue_redraw()


## Little entrance pop: scales from .82 to 1 with a back ease and fades in.
func pop() -> void:
	if not is_inside_tree():
		return
	if _tween != null and _tween.is_valid():
		_tween.kill()
	pivot_offset = size * 0.5
	scale = Vector2(0.82, 0.82)
	modulate.a = 0.0
	_home = position
	_tween = create_tween()
	_tween.set_parallel(true)
	_tween.tween_property(self, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.tween_property(self, "modulate:a", 1.0, 0.08)
	if kind == "shout":
		_tween.tween_method(_shake, 0.0, 1.0, 0.2)


## Text block rectangle in local coordinates.
func text_box() -> Rect2:
	return _text_rect


func _shake(t: float) -> void:
	if not is_inside_tree():
		return
	var fall := 1.0 - t
	var dx := sin(t * TAU * 4.5) * 4.0 * fall
	var dy := cos(t * TAU * 3.5) * 2.0 * fall
	position = _home + Vector2(dx, dy)
	if t >= 1.0:
		position = _home


func _make_body() -> void:
	body = RichTextLabel.new()
	body.bbcode_enabled = true
	body.fit_content = true
	body.scroll_active = false
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.focus_mode = Control.FOCUS_NONE
	body.clip_contents = false
	body.add_theme_constant_override("line_separation", 0)
	add_child(body)


func _font_size_for(k: String) -> int:
	match k:
		"shout": return 27
		"beat": return 32
		"caption": return 20
		"system": return 21
	return 23


func _min_text_width(k: String) -> float:
	match k:
		"beat": return 44.0
		"caption": return 56.0
	return 90.0


func _plain(src: String) -> String:
	var re := RegEx.new()
	re.compile("\\[[^\\]]*\\]")
	return re.sub(src, "", true)


func _layout(max_width: float) -> void:
	var fpath := FONT_SOUND if kind == "loud" else FONT_SPEECH
	var font: Font = load(fpath)
	var fsize := _font_size_for(kind)
	body.add_theme_font_override("normal_font", font)
	body.add_theme_font_size_override("normal_font_size", fsize)
	body.add_theme_color_override("default_color", Color.WHITE if kind == "system" else TEXT_INK)
	body.text = "[center]" + _bbcode + "[/center]"
	var plain := _plain(_bbcode)
	var one := font.get_multiline_string_size(plain, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize)
	var line_h := maxf(one.y, float(fsize) * 1.25)
	var lo := _min_text_width(kind)
	var ideal := sqrt(2.2 * maxf(one.x, 1.0) * line_h)
	var tw := clampf(ideal, lo, maxf(max_width, lo))
	if one.x > 0.0:
		tw = minf(tw, maxf(one.x, lo))
	tw = maxf(tw, lo)
	var wrapped := font.get_multiline_string_size(plain, HORIZONTAL_ALIGNMENT_CENTER, tw - 2.0, fsize, -1, TextServer.BREAK_MANDATORY | TextServer.BREAK_WORD_BOUND)
	var th := maxf(wrapped.y, line_h) + 2.0
	var bub := Vector2.ZERO
	var off := Vector2.ZERO
	if kind == "caption":
		bub = Vector2(tw + 32.0, th + 20.0)
		off = Vector2(16.0, 10.0)
	elif kind == "system":
		bub = Vector2(tw + 32.0, th + 22.0)
		off = Vector2(16.0, 11.0)
	else:
		bub = Vector2(tw * 1.3 + 14.0, th * 1.45 + 14.0)
		off = (bub - Vector2(tw, th)) * 0.5
	body.position = off - Vector2(3, 0)        # a hair wider than measured, so that it breaks where the measure did
	body.size = Vector2(tw + 6.0, th)
	_text_rect = Rect2(off, Vector2(tw, th))
	custom_minimum_size = bub
	size = bub


func _target_local() -> Vector2:
	if target == Vector2.INF:
		return Vector2.INF
	return get_global_transform().affine_inverse() * target


# ---------------------------------------------------------------- drawing

func _draw() -> void:
	var rect := Rect2(Vector2.ZERO, size)
	var rng := RandomNumberGenerator.new()
	rng.seed = _rng_seed
	match kind:
		"say":
			_draw_tailed(rect, rng, 2.3, 0.03, 22.0, 70.0, 0.10)
		"shout":
			_draw_shout(rect, rng)
		"think":
			_draw_think(rect)
		"loud":
			_draw_loud(rect, rng)
		"weak":
			_draw_weak(rect)
		"beat":
			_draw_tailed(rect, rng, 2.0, 0.0, 12.0, 34.0, 0.12)
		"caption":
			_draw_caption(rect)
		"system":
			_draw_system(rect, rng)


func _fill_stroke(pts: PackedVector2Array, fill: Color, ink: Color, width: float) -> void:
	if pts.size() < 3:
		return
	draw_colored_polygon(pts, fill)
	_stroke(pts, ink, width)


func _stroke(pts: PackedVector2Array, col: Color, width: float) -> void:
	if pts.size() < 2:
		return
	var loop := pts.duplicate()
	loop.append(pts[0])
	draw_polyline(loop, col, width, true)


func _blob(center: Vector2, rx: float, ry: float, ang: float, power_e: float, amp: float, ph: float, ph2: float) -> Vector2:
	var ca := cos(ang)
	var sa := sin(ang)
	var k := 1.0 + amp * (0.62 * sin(3.0 * ang + ph) + 0.38 * sin(5.0 * ang + ph2))
	var ux := signf(ca) * pow(absf(ca), 2.0 / power_e) * rx * k
	var uy := signf(sa) * pow(absf(sa), 2.0 / power_e) * ry * k
	return center + Vector2(ux, uy)


func _edge_theta(rx: float, ry: float, dir: Vector2, power_e: float) -> float:
	var e := power_e * 0.5
	var cx := signf(dir.x) * pow(absf(dir.x) / maxf(rx, 0.001), e)
	var sy := signf(dir.y) * pow(absf(dir.y) / maxf(ry, 0.001), e)
	return atan2(sy, cx)


func _dir_radius(rx: float, ry: float, ang: float) -> float:
	var dx := absf(cos(ang)) / maxf(rx, 0.001)
	var dy := absf(sin(ang)) / maxf(ry, 0.001)
	return pow(dx * dx + dy * dy, -0.5)


func _half_angle(center: Vector2, rx: float, ry: float, th: float, half_w: float, power_e: float, amp: float, ph: float, ph2: float) -> float:
	var e := _blob(center, rx, ry, th, power_e, amp, ph, ph2)
	var d := 0.02
	while d < 0.7:
		if _blob(center, rx, ry, th + d, power_e, amp, ph, ph2).distance_to(e) >= half_w:
			break
		d += 0.01
	return d


func _quad(p0: Vector2, p1: Vector2, p2: Vector2, t: float) -> Vector2:
	var u := 1.0 - t
	return p0 * (u * u) + p1 * (2.0 * u * t) + p2 * (t * t)


func _draw_tailed(rect: Rect2, rng: RandomNumberGenerator, power_e: float, amp: float, base_w: float, max_len: float, bend_k: float) -> void:
	var c := rect.get_center()
	var rx := rect.size.x * 0.5
	var ry := rect.size.y * 0.5
	var ph := rng.randf() * TAU
	var ph2 := rng.randf() * TAU
	var tp := _target_local()
	var tail_ok := tp != Vector2.INF and (tp - c).length() > 1.0
	var dir := Vector2.DOWN
	var th := 0.0
	var edge := c
	var length := 0.0
	if tail_ok:
		dir = (tp - c).normalized()
		th = _edge_theta(rx, ry, dir, power_e)
		edge = _blob(c, rx, ry, th, power_e, amp, ph, ph2)
		length = clampf(tp.distance_to(edge), 0.0, max_len)
	if not tail_ok or length < 8.0:
		var full := PackedVector2Array()
		for i in 72:
			full.append(_blob(c, rx, ry, TAU * float(i) / 72.0, power_e, amp, ph, ph2))
		_fill_stroke(full, FILL, INK, 1.6)
		return
	var delta := _half_angle(c, rx, ry, th, base_w * 0.5, power_e, amp, ph, ph2)
	var ea := _blob(c, rx, ry, th + delta, power_e, amp, ph, ph2)
	var eb := _blob(c, rx, ry, th - delta, power_e, amp, ph, ph2)
	var pts := PackedVector2Array()
	var steps := 60
	pts.append(ea)
	for i in range(1, steps):
		pts.append(_blob(c, rx, ry, th + delta + (TAU - 2.0 * delta) * float(i) / float(steps), power_e, amp, ph, ph2))
	pts.append(eb)
	var perp := Vector2(-dir.y, dir.x)
	var bend := 4.0 + length * bend_k
	var tip := edge + dir * length
	var ctrl := dir * (length * 0.45) + perp * bend
	var c_b := eb + ctrl
	var c_a := ea + ctrl
	for i in range(1, 7):
		pts.append(_quad(eb, c_b, tip, float(i) / 6.0))
	for i in range(1, 6):
		pts.append(_quad(tip, c_a, ea, float(i) / 6.0))
	_fill_stroke(pts, FILL, INK, 1.6)


func _draw_shout(rect: Rect2, rng: RandomNumberGenerator) -> void:
	var c := rect.get_center()
	var rx := rect.size.x * 0.5
	var ry := rect.size.y * 0.5
	var n := 18 + (rng.randi() % 5)
	var angs := PackedFloat32Array()
	var grows := PackedFloat32Array()
	for i in n:
		angs.append(TAU * float(i) / float(n) + rng.randf_range(-0.05, 0.05))
		grows.append(1.08 + rng.randf() * 0.28)
	var extra := -1
	var tp := _target_local()
	if tp != Vector2.INF:
		var dv := tp - c
		if dv.length() > 0.5:
			var ta := atan2(dv.y, dv.x)
			var best := 20.0
			for i in n:
				var da := absf(angle_difference(angs[i], ta))
				if da < best:
					best = da
					extra = i
	var pts := PackedVector2Array()
	var seg := 3
	for i in n:
		var j := (i + 1) % n
		var a0: float = angs[i]
		var a1: float = angs[j] + (TAU if i == n - 1 else 0.0)
		var g0: float = grows[i] * (1.28 if i == extra else 1.0)
		var g1: float = grows[j] * (1.28 if j == extra else 1.0)
		var tip0 := c + Vector2(cos(a0), sin(a0)) * (_dir_radius(rx, ry, a0) * g0)
		var tip1 := c + Vector2(cos(a1), sin(a1)) * (_dir_radius(rx, ry, a1) * g1)
		var mid_a := (a0 + a1) * 0.5
		var valley := c + Vector2(cos(mid_a), sin(mid_a)) * (_dir_radius(rx, ry, mid_a) * 0.85)
		var c0 := c + ((tip0 + valley) * 0.5 - c) * 0.84
		var c1 := c + ((valley + tip1) * 0.5 - c) * 0.84
		for k in seg:
			pts.append(_quad(tip0, c0, valley, float(k) / float(seg)))
		for k in seg:
			pts.append(_quad(valley, c1, tip1, float(k) / float(seg)))
	_fill_stroke(pts, FILL, INK, 2.2)


func _draw_think(rect: Rect2) -> void:
	var c := rect.get_center()
	var rx := rect.size.x * 0.5
	var ry := rect.size.y * 0.5
	var pts := PackedVector2Array()
	for i in 72:
		pts.append(_blob(c, rx, ry, TAU * float(i) / 72.0, 2.0, 0.0, 0.0, 0.0))
	_fill_stroke(pts, FILL, INK, 1.6)
	var tp := _target_local()
	if tp == Vector2.INF:
		return
	var dv := tp - c
	if dv.length() < 1.0:
		return
	var dir := dv.normalized()
	var th := _edge_theta(rx, ry, dir, 2.0)
	var edge := _blob(c, rx, ry, th, 2.0, 0.0, 0.0, 0.0)
	var length := clampf(tp.distance_to(edge), 0.0, 70.0)
	if length < 16.0:
		return
	var radii := [11.0, 7.5, 4.5]
	var fracs := [0.34, 0.66, 0.94]
	var scale_f := clampf(length / 60.0, 0.4, 1.0)
	for i in 3:
		var r: float = radii[i] * scale_f
		var pc: Vector2 = edge + dir * (length * float(fracs[i]))
		draw_circle(pc, r, FILL, true, -1.0, true)
		draw_arc(pc, r, 0.0, TAU, 40, INK, 1.6, true)


func _draw_loud(rect: Rect2, rng: RandomNumberGenerator) -> void:
	var c := rect.get_center()
	var rx := rect.size.x * 0.5
	var ry := rect.size.y * 0.5
	var pts := PackedVector2Array()
	for i in 72:
		pts.append(_blob(c, rx, ry, TAU * float(i) / 72.0, 2.0, 0.0, 0.0, 0.0))
	draw_colored_polygon(pts, FILL)
	_stroke(pts, Color.BLACK, 3.0)
	var n := 150
	for i in n:
		var ang := TAU * (float(i) + rng.randf_range(-0.35, 0.35)) / float(n)
		var e := _blob(c, rx, ry, ang, 2.0, 0.0, 0.0, 0.0)
		var u := e - c
		var nrm := Vector2(u.x / (rx * rx), u.y / (ry * ry)).normalized()
		var ln := rng.randf_range(5.0, 12.0)
		var wob := rng.randf_range(-0.3, 0.3)
		var dirn := nrm.rotated(wob)
		draw_line(e - dirn * (ln * 0.35), e + dirn * (ln * 0.65), Color.BLACK, 1.3, true)


func _wavy(center: Vector2, rx: float, ry: float, ang: float) -> Vector2:
	var ca := cos(ang)
	var sa := sin(ang)
	var q := Vector2(ca * rx, sa * ry)
	var radial := q.normalized() if q.length() > 0.001 else Vector2.RIGHT
	return center + q + radial * (3.0 * sin(12.0 * ang))


func _draw_weak(rect: Rect2) -> void:
	var c := rect.get_center()
	var rx := rect.size.x * 0.5
	var ry := rect.size.y * 0.5
	var tp := _target_local()
	var tail_ok := tp != Vector2.INF and (tp - c).length() > 1.0
	var dir := Vector2.DOWN
	var th := 0.0
	var edge := c
	var length := 0.0
	if tail_ok:
		dir = (tp - c).normalized()
		th = _edge_theta(rx, ry, dir, 2.0)
		edge = _wavy(c, rx, ry, th)
		length = clampf(tp.distance_to(edge), 0.0, 64.0)
	if not tail_ok or length < 10.0:
		var full := PackedVector2Array()
		for i in 96:
			full.append(_wavy(c, rx, ry, TAU * float(i) / 96.0))
		_fill_stroke(full, FILL, INK, 1.6)
		return
	var delta := 0.05
	while delta < 0.8 and _wavy(c, rx, ry, th + delta).distance_to(edge) < 5.0:
		delta += 0.005
	var pts := PackedVector2Array()
	var steps := 84
	pts.append(_wavy(c, rx, ry, th + delta))
	for i in range(1, steps):
		pts.append(_wavy(c, rx, ry, th + delta + (TAU - 2.0 * delta) * float(i) / float(steps)))
	pts.append(_wavy(c, rx, ry, th - delta))
	var perp := Vector2(-dir.y, dir.x)
	var side_b := PackedVector2Array()
	var side_a := PackedVector2Array()
	for i in range(1, 9):
		var t := float(i) / 8.0
		var mid := edge + dir * (length * t) + perp * (4.0 * sin(t * PI * 1.8) * t)
		var hw := 5.0 * (1.0 - t)
		side_b.append(mid - perp * hw)
		if i < 8:
			side_a.append(mid + perp * hw)
	for p in side_b:
		pts.append(p)
	side_a.reverse()
	for p in side_a:
		pts.append(p)
	_fill_stroke(pts, FILL, INK, 1.6)


func _draw_caption(rect: Rect2) -> void:
	var pts := PackedVector2Array([
		rect.position,
		rect.position + Vector2(rect.size.x, 0.0),
		rect.end,
		rect.position + Vector2(0.0, rect.size.y),
	])
	_fill_stroke(pts, FILL, INK, 1.6)


func _draw_system(rect: Rect2, rng: RandomNumberGenerator) -> void:
	var w := rect.size.x
	var h := rect.size.y
	var cut := 14.0
	var pts := PackedVector2Array([
		Vector2(cut, 0.0), Vector2(w - cut, 0.0), Vector2(w, cut), Vector2(w, h - cut),
		Vector2(w - cut, h), Vector2(cut, h), Vector2(0.0, h - cut), Vector2(0.0, cut),
	])
	var top := SYS_TOP
	top.a = 0.93
	var bot := SYS_BOTTOM
	bot.a = 0.93
	var cols := PackedColorArray([top, top, top, bot, bot, bot, bot, top])
	draw_polygon(pts, cols)
	_stroke(pts, SYS_EDGE, 1.4)
	var ins := 5.0
	var c2 := 10.0
	var iw := w - ins * 2.0
	var ih := h - ins * 2.0
	var inner := PackedVector2Array([
		Vector2(ins + c2, ins), Vector2(ins + iw - c2, ins), Vector2(ins + iw, ins + c2), Vector2(ins + iw, ins + ih - c2),
		Vector2(ins + iw - c2, ins + ih), Vector2(ins + c2, ins + ih), Vector2(ins, ins + ih - c2), Vector2(ins, ins + c2),
	])
	_stroke(inner, SYS_LINE, 2.0)
	var n := 14 + (rng.randi() % 5)
	var palette := [Color("#2f86f0"), Color("#8fc4ff"), Color("#1f66d6"), Color("#5aa2f7")]
	for i in n:
		var s := rng.randf_range(4.0, 10.0)
		var side := rng.randi() % 4
		var t := rng.randf()
		var p := Vector2.ZERO
		var outv := Vector2.ZERO
		match side:
			0:
				p = Vector2(t * w, 0.0)
				outv = Vector2(0.0, -1.0)
			1:
				p = Vector2(w, t * h)
				outv = Vector2(1.0, 0.0)
			2:
				p = Vector2(t * w, h)
				outv = Vector2(0.0, 1.0)
			_:
				p = Vector2(0.0, t * h)
				outv = Vector2(-1.0, 0.0)
		p = rect.position + p + outv * rng.randf_range(-2.0, 8.0)
		var rot := rng.randf() * TAU
		var hs := s * 0.5
		var col: Color = palette[rng.randi() % palette.size()]
		var sq := PackedVector2Array([
			p + Vector2(-hs, -hs).rotated(rot),
			p + Vector2(hs, -hs).rotated(rot),
			p + Vector2(hs, hs).rotated(rot),
			p + Vector2(-hs, hs).rotated(rot),
		])
		draw_colored_polygon(sq, col)
