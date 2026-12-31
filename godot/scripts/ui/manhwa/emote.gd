class_name Emote
extends Control
## The small manga marks around a head: sweat, anger vein, sparkles, steam puffs,
## gloom lines, a light bulb, a "?" / "!", or rising Zs. Everything is drawn relative
## to the head rect returned by `follow` and scales with its height.

const KINDS := ["sweat", "vein", "spark", "puff", "gloom", "bulb", "ask", "bang", "zzz"]
const FONT_PATH := "res://assets/fonts/PermanentMarker-Regular.ttf"
const POP_TIME := 0.12
const FADE_TIME := 0.12
const INK := Color("#0c0c0e")

var follow := Callable()

var _kind := "sweat"
var _font: Font
var _rect := Rect2()
var _t := 0.0
var _started := false
var _leaving := false
var _fade := 0.0


## Adds one mark to parent; `follow_` returns the head rect in canvas pixels.
static func put(parent: Node, what: String, follow_: Callable) -> Emote:
	var e := Emote.new()
	e._kind = what
	e.follow = follow_
	e.mouse_filter = Control.MOUSE_FILTER_IGNORE
	e.anchor_right = 1.0
	e.anchor_bottom = 1.0
	parent.add_child(e)
	return e


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(FONT_PATH)


## Fades the mark out and frees it.
func leave() -> void:
	if _leaving:
		return
	_leaving = true
	_fade = 0.0


func _pop_scale() -> float:
	if _t >= POP_TIME:
		return 1.0
	var k := clampf(_t / POP_TIME, 0.0, 1.0)
	var c1 := 1.70158
	var c3 := c1 + 1.0
	var km := k - 1.0
	return 1.0 + c3 * km * km * km + c1 * km * km


func _process(delta: float) -> void:
	if _leaving:
		_fade += delta
		modulate.a = clampf(1.0 - _fade / FADE_TIME, 0.0, 1.0)
		if _fade >= FADE_TIME:
			queue_free()
			return
	else:
		if _started:
			_t += delta
		var next_rect := Rect2()
		if follow.is_valid():
			var value: Variant = follow.call()
			if typeof(value) == TYPE_RECT2:
				next_rect = value
		next_rect.position.y = maxf(next_rect.position.y, 74.0)      # the mark over a head stays on the page
		_rect = next_rect
		if _rect.size.x <= 0.0 or _rect.size.y <= 0.0:
			visible = false
			return
		visible = true
		if not _started:
			_started = true
			_t = 0.0
		var pop := _pop_scale()
		pivot_offset = _rect.get_center()
		self.scale = Vector2(maxf(0.05, pop), maxf(0.05, pop))
	if _rect.size.x > 0.0 and _rect.size.y > 0.0:
		queue_redraw()


func _draw() -> void:
	if _rect.size.x <= 0.0 or _rect.size.y <= 0.0 or _font == null:
		return
	match _kind:
		"sweat":
			_draw_sweat(_rect)
		"vein":
			_draw_vein(_rect)
		"spark":
			_draw_spark(_rect)
		"puff":
			_draw_puff(_rect)
		"gloom":
			_draw_gloom(_rect)
		"bulb":
			_draw_bulb(_rect)
		"ask", "bang":
			_draw_ask_bang(_rect)
		"zzz":
			_draw_zzz(_rect)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _qbez(p0: Vector2, p1: Vector2, p2: Vector2, t: float) -> Vector2:
	var u := 1.0 - t
	return p0 * (u * u) + p1 * (2.0 * u * t) + p2 * (t * t)


func _ellipse(c: Vector2, rx: float, ry: float, count := 24, rot := 0.0) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in count:
		var a := TAU * float(i) / float(count)
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry).rotated(rot))
	return pts


func _shape_fill(pts: PackedVector2Array, fill: Color, line: Color, width: float) -> void:
	if pts.size() < 3:
		return
	draw_colored_polygon(pts, fill)
	if width > 0.0 and line.a > 0.0:
		var loop := PackedVector2Array(pts)
		loop.append(pts[0])
		draw_polyline(loop, line, width, true)


func _disc(c: Vector2, rad: float, col: Color) -> void:
	if rad <= 0.0 or col.a <= 0.0:
		return
	draw_colored_polygon(_ellipse(c, rad, rad, 16), col)


func _label(center_pt: Vector2, txt: String, fs: int, fill: Color, outline_col: Color, outline_px: int, scl := 1.0, rot := 0.0) -> void:
	var sz := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	var asc := _font.get_ascent(fs)
	var pos := Vector2(-sz.x * 0.5, asc * 0.36)
	draw_set_transform(center_pt, rot, Vector2(scl, scl))
	if outline_px > 0 and outline_col.a > 0.0:
		draw_string_outline(_font, pos, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, outline_px, outline_col)
	draw_string(_font, pos, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, fill)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _drop_points(c: Vector2, s: float, rot: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var tip := Vector2(0.0, -2.05)
	var shoulder_r := Vector2(0.70, -0.70)
	for i in 7:
		pts.append(_qbez(tip, Vector2(0.60, -1.25), shoulder_r, float(i) / 6.0))
	for i in 19:
		var a := lerpf(-PI * 0.25, PI * 1.25, float(i) / 18.0)
		pts.append(Vector2(cos(a), sin(a)))
	for i in 7:
		pts.append(_qbez(Vector2(-0.70, -0.70), Vector2(-0.60, -1.25), tip, float(i) / 6.0))
	var out := PackedVector2Array()
	for p in pts:
		out.append(c + (p * s).rotated(rot))
	return out


func _draw_tear(c: Vector2, s: float, fill: Color, line: Color, lw: float, rot := 0.0) -> void:
	_shape_fill(_drop_points(c, s, rot), fill, line, lw)


func _draw_sweat(rect: Rect2) -> void:
	var h := rect.size.y
	var w := rect.size.x
	var pale := Color("#d8f1ff")
	var dark := Color("#23384a")
	var lw := maxf(2.0, h * 0.018)
	# One big drop sliding down the side of the head and looping.
	var cyc := fposmod(_t * 0.5, 1.0)
	var s := h * 0.066
	var spot := Vector2(rect.position.x + w * 0.86, rect.position.y + h * 0.04 + cyc * h * 0.46)
	var fade := clampf((1.0 - cyc) / 0.18, 0.0, 1.0)
	_draw_tear(spot, s, Color(pale, fade), Color(dark, fade), lw, 0.12)
	# Two small ones on the upper left.
	var sm := h * 0.034
	var bob := sin(_t * 2.2) * h * 0.008
	_draw_tear(Vector2(rect.position.x + w * 0.13, rect.position.y + h * 0.20 + bob), sm, pale, dark, lw * 0.8, -0.15)
	_draw_tear(Vector2(rect.position.x + w * 0.30, rect.position.y + h * 0.04 - bob), sm * 0.75, pale, dark, lw * 0.8, 0.1)


func _draw_vein(rect: Rect2) -> void:
	var h := rect.size.y
	var c := Vector2(rect.position.x + rect.size.x * 0.80, rect.position.y + h * 0.15)
	var pulse := 1.0 + 0.10 * sin(_t * 9.5)
	var s := h * 0.23 * pulse
	var lw := maxf(3.0, h * 0.042)
	var edge := maxf(2.0, h * 0.02)
	var strokes: Array[PackedVector2Array] = []
	for k in 4:
		var spin := float(k) * PI * 0.5
		var pts := PackedVector2Array()
		for i in 11:
			var t := float(i) / 10.0
			var p := _qbez(Vector2(0.56, 0.16), Vector2(0.95, 0.95), Vector2(0.16, 0.56), t)
			pts.append(c + p.rotated(spin) * s)
		strokes.append(pts)
	var white := Color("#ffffff")
	var red := Color("#d8202c")
	for pts in strokes:
		draw_polyline(pts, white, lw + edge * 2.0, true)
		_disc(pts[0], (lw + edge * 2.0) * 0.5, white)
		_disc(pts[pts.size() - 1], (lw + edge * 2.0) * 0.5, white)
	for pts in strokes:
		draw_polyline(pts, red, lw, true)
		_disc(pts[0], lw * 0.5, red)
		_disc(pts[pts.size() - 1], lw * 0.5, red)


func _draw_spark(rect: Rect2) -> void:
	var h := rect.size.y
	var w := rect.size.x
	var c := rect.get_center()
	for i in 5:
		var ang := -PI * 0.5 + float(i) * TAU / 5.0 + 0.3
		var spot := c + Vector2(cos(ang) * w * 0.82, sin(ang) * h * 0.70)
		var tw := 0.5 + 0.5 * sin(_t * 5.2 + float(i) * 1.35)
		var rad := h * (0.065 + 0.065 * tw)
		if rad < 2.0:
			continue
		_shape_fill(_ellipse(spot, rad * 1.9, rad * 1.9, 20), Color("#ffe86a", 0.22 + 0.16 * tw), Color.TRANSPARENT, 0.0)
		var star := PackedVector2Array()
		var spin := 0.15 * sin(_t * 2.0 + float(i))
		for k in 8:
			var a := spin + float(k) * TAU / 8.0
			var rr := rad * (1.0 if k % 2 == 0 else 0.24)
			star.append(spot + Vector2(cos(a), sin(a)) * rr)
		_shape_fill(star, Color("#fffde8", 0.85 + 0.15 * tw), Color(1.0, 1.0, 1.0, 0.5), maxf(1.0, h * 0.008))


func _draw_puff(rect: Rect2) -> void:
	var h := rect.size.y
	var w := rect.size.x
	var c := rect.get_center()
	var sides: Array[float] = [-1.0, 1.0]
	var blobs: Array[Vector3] = [Vector3(-0.55, 0.12, 0.62), Vector3(0.42, 0.08, 0.72), Vector3(0.02, -0.38, 0.56)]
	for side in sides:
		var cyc := fposmod(_t * 1.25 + (0.0 if side < 0.0 else 0.5), 1.0)
		var base_r := h * (0.072 + 0.05 * cyc)
		var pc := Vector2(c.x + side * (w * 0.60 + cyc * h * 0.34), rect.position.y + h * (0.60 - cyc * 0.12))
		var alpha := minf(1.0, clampf(1.0 - cyc, 0.0, 1.0) * 1.5)
		var edge := maxf(1.5, h * 0.012)
		for b in blobs:
			var o := Vector2(b.x, b.y) * base_r
			var rr: float = b.z * base_r + edge
			_shape_fill(_ellipse(pc + o, rr, rr, 18), Color("#9aa8b2", alpha * 0.9), Color.TRANSPARENT, 0.0)
		for b in blobs:
			var o := Vector2(b.x, b.y) * base_r
			var rr: float = b.z * base_r
			_shape_fill(_ellipse(pc + o, rr, rr, 18), Color(1.0, 1.0, 1.0, alpha), Color.TRANSPARENT, 0.0)


func _draw_gloom(rect: Rect2) -> void:
	var h := rect.size.y
	var w := rect.size.x
	var col := Color("#1b2a55", 0.55)
	var wide := maxf(2.0, h * 0.022)
	var top := rect.position.y + h * 0.03
	for i in 9:
		var f := float(i) / 8.0
		var lx := rect.position.x + w * (0.13 + 0.74 * f)
		var ln := h * (0.16 + 0.30 * absf(sin(float(i) * 2.13 + 0.6)))
		draw_line(Vector2(lx, top), Vector2(lx, top + ln), col, wide, true)


func _draw_bulb(rect: Rect2) -> void:
	var h := rect.size.y
	var c := Vector2(rect.get_center().x, rect.position.y - h * 0.20)
	var lit := 1.0
	if _t < 0.26:
		var fl := int(floor(_t * 26.0))
		lit = 0.3 if (fl % 2 == 1 and _t > 0.08) else 1.0
	if lit > 0.5:
		_shape_fill(_ellipse(c, h * 0.27, h * 0.27, 28), Color("#ffe14a", 0.16), Color.TRANSPARENT, 0.0)
		_shape_fill(_ellipse(c, h * 0.20, h * 0.20, 26), Color("#ffe14a", 0.24), Color.TRANSPARENT, 0.0)
		_shape_fill(_ellipse(c, h * 0.14, h * 0.14, 24), Color("#fff3a0", 0.30), Color.TRANSPARENT, 0.0)
	var ray_col := Color("#ffe14a", lit)
	var ray_w := maxf(2.5, h * 0.022)
	for i in 8:
		var a := float(i) * TAU / 8.0 + PI / 8.0
		var dir := Vector2(cos(a), sin(a))
		if dir.y > 0.75:
			continue
		var r0 := h * 0.145
		var r1 := r0 + h * 0.075 * (0.6 + 0.4 * lit)
		draw_line(c + dir * r0, c + dir * r1, ray_col, ray_w, true)
	# Screw base.
	var base := Rect2(c.x - h * 0.04, c.y + h * 0.07, h * 0.08, h * 0.05)
	_shape_fill(PackedVector2Array([base.position, Vector2(base.end.x, base.position.y), base.end, Vector2(base.position.x, base.end.y)]), Color("#9a9ca2"), Color("#2b2b30"), maxf(1.5, h * 0.014))
	draw_line(Vector2(c.x - h * 0.032, c.y + h * 0.095), Vector2(c.x + h * 0.032, c.y + h * 0.095), Color("#2b2b30"), maxf(1.5, h * 0.012), true)
	# Glass.
	_shape_fill(_ellipse(c, h * 0.10, h * 0.105, 28), Color("#ffe25a").lerp(Color("#fff6b8"), 0.4 * lit), Color("#3a2f18"), maxf(2.0, h * 0.02))
	draw_line(c + Vector2(-h * 0.025, h * 0.038), c + Vector2(0.0, -h * 0.012), Color("#c27a1e", 0.85), maxf(1.5, h * 0.014), true)
	draw_line(c + Vector2(0.0, -h * 0.012), c + Vector2(h * 0.025, h * 0.038), Color("#c27a1e", 0.85), maxf(1.5, h * 0.014), true)
	_shape_fill(_ellipse(c + Vector2(-h * 0.034, -h * 0.038), h * 0.022, h * 0.03, 12, -0.5), Color(1.0, 1.0, 1.0, 0.7), Color.TRANSPARENT, 0.0)


func _draw_ask_bang(rect: Rect2) -> void:
	var h := rect.size.y
	var txt := "?" if _kind == "ask" else "!"
	var fs := int(round(h * 0.62))
	var c := Vector2(rect.get_center().x, rect.position.y - h * 0.20)
	var scl := 1.0
	if _t > POP_TIME:
		scl = 1.0 + 0.05 * sin((_t - POP_TIME) * 6.5)
	_label(c, txt, fs, INK, Color("#ffffff"), int(round(h * 0.07)), scl)


func _draw_zzz(rect: Rect2) -> void:
	var h := rect.size.y
	var w := rect.size.x
	for i in 3:
		var cyc := fposmod(_t * 0.5 + float(i) / 3.0, 1.0)
		var spot := Vector2(rect.position.x + w * 0.78 + cyc * h * 0.34, rect.position.y + h * 0.12 - cyc * h * 0.62)
		var fs := int(round(h * (0.20 + 0.17 * cyc)))
		var alpha := clampf(cyc * 5.0, 0.0, 1.0) * clampf((1.0 - cyc) * 4.0, 0.0, 1.0)
		_label(spot, "Z", fs, Color("#16213c", alpha), Color(1.0, 1.0, 1.0, alpha), int(round(h * 0.045)), 1.0, 0.22)
