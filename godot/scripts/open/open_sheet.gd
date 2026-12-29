class_name OpenSheet
extends Control
## The drawing itself, redrawn as choices change. It moves: smoke runs through
## the channels, rain runs off the street, the river rises against the piers and
## a cart crosses the deck. Whatever is wrong with the design shows up here.

var work := ""
var design := {}
var facts := {}
var values := {}                 ## measure id: value (-1 unknown)
var clock := 0.0

const INK := Color("35506a")
const THIN := Color(.21, .31, .42, .45)
const HOT := Color("d9682c")
const WATER := Color("4f93b8")
const MUD := Color("8a6a48")
const STONE := Color("a79c8b")
const WOOD := Color("9a6a42")


func show_work(w: String, d: Dictionary, f: Dictionary, a: Dictionary) -> void:
	work = w
	design = d
	facts = f
	values.clear()
	for m in a.measures: values[m[0]] = int(m[2])
	queue_redraw()


func _process(delta: float) -> void:
	if is_visible_in_tree():
		clock += delta
		queue_redraw()


func _bad(id: String) -> bool:
	return int(values.get(id, 100)) >= 0 and int(values.get(id, 100)) < OpenWorks.PASS


func _note(at: Vector2, t: String, c := INK, size_px := 13, centre := true) -> void:
	var font := get_theme_default_font()
	var w := font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px).x
	draw_string(font, at - Vector2(w * .5 if centre else 0.0, 0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, c)


func _dim(a: Vector2, b: Vector2, t: String) -> void:
	draw_line(a, b, THIN, 1.0)
	for p in [a, b]: draw_line(p - Vector2(0, 4), p + Vector2(0, 4), THIN, 1.0)
	_note((a + b) * .5 - Vector2(0, 5), t, INK, 12)


func _draw() -> void:
	if size.x < 40 or size.y < 40: return
	draw_rect(Rect2(Vector2.ZERO, size), Color("f6ecd3"))
	var g := 0.0
	while g < size.x:
		draw_line(Vector2(g, 0), Vector2(g, size.y), Color(.3, .45, .6, .09), 1)
		g += 18
	g = 0.0
	while g < size.y:
		draw_line(Vector2(0, g), Vector2(size.x, g), Color(.3, .45, .6, .09), 1)
		g += 18
	match work:
		"floor": _floor()
		"street": _street()
		"bridge": _bridge()


# --- the floor, from above and cut through ---------------------------------------------------

func _floor() -> void:
	var w := size.x
	var h := size.y
	var plan := Rect2(w * .1, h * .07, w * .8, h * .5)
	draw_rect(plan, Color("e6d3a8"))
	draw_rect(plan, INK, false, 2)
	var n: int = [3, 4, 5][int(design.spacing)]
	var fire := Rect2(plan.end.x - 40, plan.position.y + plan.size.y * .32, 34, plan.size.y * .36)
	var flue := Vector2(plan.position.x + 16, plan.position.y + 18)
	var draws: int = values.get("draw", -1)
	var warm: int = values.get("warmth", 60)
	var inset := Rect2(plan.position.x + 34, plan.position.y + 14, plan.size.x - 84, plan.size.y - 28)
	for i in n:
		var y := inset.position.y + inset.size.y * (i + .5) / n
		var width := inset.size.y / n * .34
		draw_line(Vector2(inset.position.x, y), Vector2(inset.end.x, y), Color(HOT, .16 + .3 * clampf(warm / 100.0, 0, 1)), inset.size.y / n * (.62 if warm > 70 else .45))
		draw_line(Vector2(inset.position.x, y), Vector2(inset.end.x, y), Color("5d3a26"), width * .5)
		var from := fire.get_center() - Vector2(17, 0)
		draw_line(from, Vector2(inset.end.x, y), Color("5d3a26"), 3)
		draw_line(Vector2(inset.position.x, y), flue, Color("5d3a26"), 2)
		for k in 7:
			var u := fposmod(k / 7.0 + clock * (.11 if draws >= OpenWorks.PASS else .02) + i * .07, 1.0)
			var p := Vector2(lerpf(inset.end.x, inset.position.x, u), y + sin(u * 20 + i) * 1.5)
			draw_circle(p, 3.2, HOT.lerp(Color("8f8a84"), u))
	draw_rect(fire, HOT)
	draw_rect(fire, INK, false, 1.5)
	_note(fire.get_center() + Vector2(0, fire.size.y * .5 + 14), "firebox", INK, 12)
	draw_circle(flue, 9, STONE)
	draw_arc(flue, 9, 0, TAU, 18, INK, 1.5)
	_note(flue + Vector2(30, -4), "chimney", INK, 12)
	if facts.has("nest") and not facts.has("nest_cleared"): _note(flue + Vector2(34, 12), "nest!", OpenUi.BAD, 12)
	if draws >= 0 and draws < OpenWorks.PASS:
		for k in 9: draw_circle(plan.get_center() + Vector2(sin(clock + k * 1.7) * 60, cos(clock * .7 + k) * 26), 9, Color(.35, .33, .32, .14))
	if facts.has("damp"):
		var corner := Vector2(plan.end.x - 74, plan.end.y - 18)
		for k in 3: draw_arc(corner, 8 + k * 7 + fposmod(clock * 6, 7), PI, TAU, 14, Color(WATER, .8 if int(design.bed) == 0 else .25), 2)
		_note(corner + Vector2(0, 12), "damp" if int(design.bed) == 0 else "gravel bed", WATER.darkened(.2), 12)
	# Section below: earth, bed, channels, slabs, joists.
	var cut := Rect2(w * .1, h * .66, w * .8, h * .26)
	draw_rect(Rect2(cut.position + Vector2(0, cut.size.y * .62), Vector2(cut.size.x, cut.size.y * .38)), MUD)
	if int(design.bed) == 1:
		for k in 34: draw_circle(cut.position + Vector2(cut.size.x * (k + .5) / 34.0, cut.size.y * .65 + (k % 3) * 4), 3.6, STONE)
	var slab: float = [6.0, 10.0, 17.0][int(design.slab)]
	var sag: float = 14.0 * clampf((OpenWorks.PASS - int(values.get("strength", 100))) / 40.0, 0.0, 1.0) if int(values.get("strength", 100)) >= 0 else 0.0
	for i in n:
		var x := cut.position.x + cut.size.x * (i + .5) / n
		draw_rect(Rect2(x - 15, cut.position.y + cut.size.y * .42, 30, cut.size.y * .22), Color("4a2c1c"))
		draw_circle(Vector2(x, cut.position.y + cut.size.y * .54), 7 + sin(clock * 3 + i) * 1.2, Color(HOT, .8))
	var pts := PackedVector2Array()
	for k in 25:
		var u := k / 24.0
		pts.append(Vector2(cut.position.x + cut.size.x * u, cut.position.y + cut.size.y * .4 - slab * .5 + sag * sin(clampf((u - .15) / .4, 0, 1) * PI)))
	draw_polyline(pts, STONE, slab)
	for i in 7:
		var x := cut.position.x + cut.size.x * (i + .5) / 7
		var weak: bool = i == 2 and facts.has("joist") and int(design.joists) == 0
		draw_rect(Rect2(x - 5, cut.position.y + cut.size.y * .4 + (sag if i == 2 else 0.0), 10, 22), OpenUi.BAD if weak else WOOD)
		if i == 2 and int(design.joists) == 1: draw_rect(Rect2(x + 6, cut.position.y + cut.size.y * .4, 8, 22), OpenUi.GOOD)
	_note(Vector2(w * .5, h * .635), "seen from above", THIN.darkened(.3), 12)
	_note(Vector2(w * .5, h * .975), "cut through the middle", THIN.darkened(.3), 12)


# --- the street, cut across -----------------------------------------------------------------------

func _street() -> void:
	var w := size.x
	var ground := size.y * .56
	var scale_x := w / 16.0
	var mid := w * .5
	for s in [-1, 1]:
		var x: float = mid + s * 6.3 * scale_x
		var house := Rect2(x - scale_x * 1.4, ground - 96, scale_x * 2.8, 96)
		draw_rect(house, Color("ead9b4"))
		draw_rect(house, INK, false, 1.5)
		draw_colored_polygon(PackedVector2Array([Vector2(house.position.x - 10, house.position.y), Vector2(x, house.position.y - 46), Vector2(house.end.x + 10, house.position.y)]), Color("a5634a"))
	draw_rect(Rect2(0, ground, w, size.y - ground), MUD.lightened(.15))
	for k in 3:       # the three earlier streets
		if facts.has("layers"): draw_dashed_line(Vector2(mid - 5 * scale_x, ground + 74 + k * 18), Vector2(mid + 5 * scale_x, ground + 74 + k * 18), Color(STONE.darkened(.2), .9), 4, 9)
	var width: float = [4.0, 6.0, 8.0][int(design.width)] * scale_x
	var deep: float = [4.0, 20.0, 40.0][int(design.base)]
	var sink: float = 26.0 * clampf((OpenWorks.PASS - int(values.get("bearing", 100))) / 40.0, 0, 1) if int(values.get("bearing", 100)) >= 0 else 0.0
	var crown: float = 9.0 if int(design.drain) == 2 else 0.0
	var top := PackedVector2Array()
	for k in 21:
		var u := k / 20.0 * 2 - 1
		top.append(Vector2(mid + u * width * .5, ground - crown * (1 - u * u) + sink * exp(-pow((absf(u) - .3) * 5, 2)) + sink * .3))
	var fill: Color = [Color("8a6f50"), Color("a89a80"), Color("8d8778")][int(design.base)]
	for k in 20:
		var bottom := ground + deep + 6 + sink
		draw_rect(Rect2(top[k].x, minf(top[k].y, top[k + 1].y), top[k + 1].x - top[k].x + .5, bottom - minf(top[k].y, top[k + 1].y)), fill)
	if int(design.base) > 0:
		for k in 46: draw_circle(Vector2(mid - width * .5 + width * fposmod(k * .618, 1.0), ground + 8 + fposmod(k * .377, 1.0) * deep), 2.6 if int(design.base) == 1 else 4.4, STONE.darkened(.15 * (k % 3)))
	var stones: int = [0, 14, 9][int(design.surface)]
	draw_polyline(top, [Color("b5a688"), STONE, Color("d6cdb9")][int(design.surface)], 8)
	for k in stones:
		var i := int(k / float(stones) * 20)
		draw_line(top[i] - Vector2(0, 5), top[i] + Vector2(0, 5), INK, 1.4)
	for s in ([] if int(design.drain) == 0 else [1] if int(design.drain) == 1 else [-1, 1]):
		var x: float = mid + s * (width * .5 + 12)
		draw_colored_polygon(PackedVector2Array([Vector2(x - 11, ground - 1), Vector2(x + 11, ground - 1), Vector2(x + 7, ground + 20), Vector2(x - 7, ground + 20)]), Color("5f574b"))
		draw_rect(Rect2(x - 7, ground + 11 + sin(clock * 4) * 1.2, 14, 8), WATER)
	# Rain off both roofs, and where it ends up.
	if facts.has("gutters"):
		for s in [-1, 1]:
			for k in 6:
				var u := fposmod(clock * 1.3 + k / 6.0, 1.0)
				draw_circle(Vector2(mid + s * 4.55 * scale_x, lerpf(ground - 96, ground, u)), 2.2, WATER)
		if int(design.drain) == 0:
			for k in 5: draw_line(Vector2(mid - width * .35 + k * width * .17, ground - 3 + sin(clock * 3 + k) * 1.5), Vector2(mid - width * .25 + k * width * .17, ground - 3), WATER, 4)
	if facts.has("spring"):
		var x := mid + width * .22
		if int(design.culvert) == 1:
			draw_circle(Vector2(x, ground + deep + 26), 12, STONE.darkened(.2))
			draw_circle(Vector2(x, ground + deep + 26), 8, WATER)
			_note(Vector2(x, ground + deep + 54), "culvert", INK, 12)
		else:
			for k in 4: draw_line(Vector2(x + k * 6 - 9, ground + deep + 50), Vector2(x + k * 6 - 9 + sin(clock * 2 + k) * 3, ground + deep + 18), WATER, 2.5)
			_note(Vector2(x, ground + deep + 66), "spring", OpenUi.BAD, 12)
	# Two carts, if they fit.
	var pass_by := int(design.width) > 0
	for c in ([-1, 1] if pass_by else [0]): _cart(Vector2(mid + c * width * .24, ground - crown * .8 + sink * .8 - 7), .8)
	_dim(Vector2(mid - width * .5, ground - 118), Vector2(mid + width * .5, ground - 118), "%d m" % [4, 6, 8][int(design.width)])


func _cart(at: Vector2, s := 1.0, tilt := 0.0) -> void:
	draw_set_transform(at, tilt, Vector2.ONE * s)
	draw_rect(Rect2(-22, -30, 44, 16), WOOD)
	for k in 3: draw_circle(Vector2(-13 + k * 13, -35), 7, Color("cbb27e"))
	for k in [-13, 13]:
		draw_circle(Vector2(k, -8), 9, Color("5d4028"))
		draw_circle(Vector2(k, -8), 5, Color("f6ecd3"))
	draw_set_transform(Vector2.ZERO)


# --- the bridge, from the side -------------------------------------------------------------------------

func _bridge() -> void:
	var w := size.x
	var h := size.y
	var bank := w * .11
	var span := w - bank * 2
	var water := h * .56
	var m := h * .062                         # pixels a metre, upright
	var rise := sin(clock * .7 - 1.2) * .5 + .5   # the river comes up and goes down again
	var known: bool = facts.has("flood")
	var level := water - (rise * OpenWorks.FLOOD_RISE * m if known else 0.0)
	var bed := water + m * 2.4
	draw_rect(Rect2(bank * .6, level, w - bank * 1.2, bed - level), Color(WATER, .4))
	draw_rect(Rect2(0, bed, w, h - bed), MUD.lightened(.2) if not facts.has("silt") else Color("b7a27c"))
	if facts.has("silt"):
		draw_rect(Rect2(0, bed + m * 2, w, m * 1.1), Color("9a9080"))
		draw_rect(Rect2(0, bed + m * 3.1, w, h - bed - m * 3.1), Color("77706a"))
		_note(Vector2(w * .5, bed + m * 1.2), "silt", INK, 12)
		_note(Vector2(w * .5, bed + m * 2.75), "gravel", INK, 12)
	if known:
		draw_dashed_line(Vector2(0, water - OpenWorks.FLOOD_RISE * m), Vector2(w, water - OpenWorks.FLOOD_RISE * m), OpenUi.BAD, 1.5, 8)
		_note(Vector2(w - 6 - 62, water - OpenWorks.FLOOD_RISE * m - 5), "highest flood", OpenUi.BAD, 12)
	for s in [0, 1]:
		var pts := PackedVector2Array([Vector2(0, water - m * 3.6), Vector2(bank, water - m * 3.4), Vector2(bank * 1.35, bed), Vector2(0, bed)])
		if s: for i in pts.size(): pts[i].x = w - pts[i].x
		draw_colored_polygon(pts, Color("93805f"))
	var n: int = OpenWorks.PIERS[int(design.piers)]
	var deck := water - float(OpenWorks.DECK[int(design.height)]) * m
	var weak := clampf((OpenWorks.PASS - int(values.get("strength", 100))) / 50.0, 0, 1)
	var foot := int(design.footing)
	var walk: float = 9.0 * rise if _bad("footing") else 0.0
	for i in n:
		var x := bank + span * (i + 1) / (n + 1) + walk * (1 if i % 2 else -1)
		var pw: float = 13.0
		draw_rect(Rect2(x - pw * .5, deck, pw, bed - deck + 6), STONE)
		if int(design.nose) == 1: draw_colored_polygon(PackedVector2Array([Vector2(x - pw * .5, level - 4), Vector2(x - pw * .5 - 7, bed), Vector2(x - pw * .5, bed)]), STONE.darkened(.15))
		draw_rect(Rect2(x - pw, bed - 5, pw * 2, 10), STONE.darkened(.2))
		if foot == 1: for k in [-7, 0, 7]: draw_line(Vector2(x + k, bed), Vector2(x + k, bed + m * 2.7), WOOD.darkened(.2), 3)
		if foot == 2: draw_rect(Rect2(x - pw * .8, bed, pw * 1.6, m * 3.3), STONE.darkened(.1))
		if facts.has("piles") and known and int(design.nose) == 0: draw_circle(Vector2(x - pw, level + 3), 5, WOOD)
	# Deck, span by span, sagging where it is too long.
	var cart_u := fposmod(clock * .09, 1.25) - .1
	for i in n + 1:
		var a := bank + span * i / (n + 1)
		var b := bank + span * (i + 1) / (n + 1)
		var line_pts := PackedVector2Array()
		for k in 13:
			var u := k / 12.0
			var x := lerpf(a, b, u)
			var load_here := exp(-pow((x - (bank + span * cart_u)) / (span / (n + 1)) * 2.0, 2))
			line_pts.append(Vector2(x, _deck_line(x, bank, w, deck, water - m * 3.4) + sin(u * PI) * weak * (8 + 26 * load_here)))
		var build := int(design.build)
		if build == 2:
			var r := (b - a) * .5
			var arch := PackedVector2Array()
			for k in 17:
				var t := PI * k / 16.0
				arch.append(Vector2((a + b) * .5 - cos(t) * (r - 6), minf(bed, deck + m * 1.7) - sin(t) * m * 1.4))
			draw_polyline(arch, STONE.darkened(.1), 7)
		if build == 1:
			var up := m * 1.1
			for k in range(0, 12, 2):
				draw_line(line_pts[k], line_pts[k + 1] - Vector2(0, up), WOOD, 2.5)
				draw_line(line_pts[k + 1] - Vector2(0, up), line_pts[k + 2], WOOD, 2.5)
			var rail := PackedVector2Array()
			for k in line_pts: rail.append(k - Vector2(0, up))
			draw_polyline(rail, WOOD, 3)
		draw_polyline(line_pts, STONE if build == 2 else WOOD.darkened(.1), 8 if build == 2 else 6)
	if cart_u > 0 and cart_u < 1 and int(design.width) > 0:
		var x := bank + span * cart_u
		var local := fposmod(cart_u * (n + 1), 1.0)
		_cart(Vector2(x, _deck_line(x, bank, w, deck, water - m * 3.4) + sin(local * PI) * weak * 30), .62)
	if known and level < deck + 2: _note(Vector2(w * .5, deck - m * 2.0), "the river goes over the deck", OpenUi.BAD, 14)
	_dim(Vector2(bank, h * .07), Vector2(w - bank, h * .07), "58 m")
	_dim(Vector2(bank, h * .13), Vector2(bank + span / (n + 1), h * .13), "%.0f m" % (58.0 / (n + 1)))


func _deck_line(x: float, bank: float, w: float, deck: float, land: float) -> float:
	var ramp := (w - bank * 2) * .2
	var t := clampf(minf(x - bank, w - bank - x) / ramp, 0, 1)
	return lerpf(land, deck, smoothstep(0, 1, t))
