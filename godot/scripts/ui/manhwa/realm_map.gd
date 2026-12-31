class_name RealmMap
extends Control
## Hand-inked parchment map of the kingdom, drawn entirely in _draw from
## normalised coordinates on an 860x860 design square. show_until() reveals
## places as the story reaches them; here() bobs a red pin on one place.

const DESIGN := 860.0
const FONT_SPEECH := "res://assets/fonts/ComicRelief-Bold.ttf"
const FONT_SOUND := "res://assets/fonts/PermanentMarker-Regular.ttf"
const NAME_SIZE := 20
const NAME_OUTLINE := 6

const INK := Color("#4a3018")
const INK_DARK := Color("#3a2616")
const PENCIL := Color("#82735c")
const PAPER := Color("#e2c68b")
const PAPER_LIGHT := Color("#f3e4bd")
const PAPER_DARK := Color("#c9a96c")
const SEA := Color("#8fb6bd")
const SEA_DEEP := Color("#5d8b97")
const SNOW := Color("#f4f1e6")
const MOUNTAIN := Color("#b79a74")
const MOUNTAIN_SHADE := Color("#8a7156")
const STONE := Color("#b9ab94")
const ROOF := Color("#d3712d")
const ROOF_DARK := Color("#a9582a")
const MESA := Color("#b8623f")
const MESA_DARK := Color("#8e4730")
const PIN := Color("#c9342b")
const PIN_DARK := Color("#7a1f1a")
const CLEAR := Color(0.0, 0.0, 0.0, 0.0)

## The places on the map. `at` is normalised 0..1 from the north-west corner;
## `from` is the first novel chapter in which the place matters (Frontera 0,
## orc canyons 29, Cremo 42, Lacona and Maritz 43, Royal Capital 57 = not yet
## reached by the 56-chapter novel).
const PLACES := [
	{"id": "frontera", "label": "Frontera", "at": Vector2(0.46, 0.76), "from": 0},
	{"id": "lacona", "label": "Lacona", "at": Vector2(0.42, 0.20), "from": 43},
	{"id": "maritz", "label": "Maritz", "at": Vector2(0.50, 0.47), "from": 43},
	{"id": "cremo", "label": "Cremo", "at": Vector2(0.86, 0.62), "from": 42},
	{"id": "orc_canyons", "label": "Orc Canyons", "at": Vector2(0.16, 0.60), "from": 29},
	{"id": "capital", "label": "Royal Capital", "at": Vector2(0.72, 0.26), "from": 57},
]

const LABEL_DY := {
	"frontera": 76.0, "lacona": 52.0, "maritz": 80.0,
	"cremo": 56.0, "orc_canyons": 82.0, "capital": 62.0,
}
const PIN_DY := {
	"frontera": -92.0, "lacona": -40.0, "maritz": -66.0,
	"cremo": -48.0, "orc_canyons": -52.0, "capital": -82.0,
}
const ROAD_TRIM := {
	"lacona": 46.0, "maritz": 80.0, "cremo": 46.0,
	"orc_canyons": 80.0, "capital": 66.0,
}
const ROAD_BEND := {
	"lacona": -52.0, "maritz": 34.0, "cremo": -36.0,
	"orc_canyons": 38.0, "capital": 30.0,
}

var _chapter := 99
var _here_id := ""
var _time := 0.0
var _built := false
var _font_speech: Font
var _font_sound: Font
var _rng := RandomNumberGenerator.new()

var _stains: Array[Dictionary] = []
var _specks: Array[Dictionary] = []
var _coast := PackedVector2Array()
var _sea_poly := PackedVector2Array()
var _beach := PackedVector2Array()
var _shores: Array[PackedVector2Array] = []
var _waves: Array[PackedVector2Array] = []
var _sea_blobs: Array[Dictionary] = []
var _ground: Array[Dictionary] = []
var _river: Array[Dictionary] = []
var _forest: Array[Dictionary] = []
var _north: Array[Dictionary] = []
var _roads: Array[Dictionary] = []
var _shapes: Dictionary = {}
var _clouds: Dictionary = {}
var _place_at: Dictionary = {}


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font_speech = load(FONT_SPEECH) as Font
	_font_sound = load(FONT_SOUND) as Font
	if not _built:
		_build()
	if not resized.is_connected(queue_redraw):
		resized.connect(queue_redraw)
	queue_redraw()


## Reveals every place whose first chapter is at or before `chapter`; the rest
## stay as faint pencil outlines under a cloud, marked with "?".
func show_until(chapter: int) -> void:
	_chapter = chapter
	queue_redraw()


## Bobs a red pin over the place with this id; an empty id hides the pin.
func here(id: String) -> void:
	_here_id = id
	_time = 0.0
	queue_redraw()


func _process(delta: float) -> void:
	if _here_id == "":
		return
	_time += delta
	queue_redraw()


func _is_known(place: Dictionary) -> bool:
	return int(place["from"]) <= _chapter


func _place_by_id(id: String) -> Dictionary:
	for place in PLACES:
		if place["id"] == id:
			return place
	return {}


func _draw() -> void:
	if not _built:
		_build()
	if _font_speech == null:
		_font_speech = load(FONT_SPEECH) as Font
	if _font_sound == null:
		_font_sound = load(FONT_SOUND) as Font
	var span := minf(size.x, size.y)
	if span <= 2.0:
		return
	var sc := span / DESIGN
	var org := (size - Vector2(DESIGN, DESIGN) * sc) * 0.5
	draw_set_transform(org, 0.0, Vector2(sc, sc))

	# Parchment and watercolour stains.
	draw_rect(Rect2(0.0, 0.0, DESIGN, DESIGN), PAPER)
	for st in _stains:
		draw_colored_polygon(st["pts"], st["col"])

	# The eastern sea.
	draw_colored_polygon(_sea_poly, Color(SEA.r, SEA.g, SEA.b, 0.8))
	for bl in _sea_blobs:
		draw_colored_polygon(bl["pts"], bl["col"])
	draw_colored_polygon(_beach, Color("#e6d3a4", 0.65))
	for i in _shores.size():
		var shore_col := Color(SEA_DEEP.r, SEA_DEEP.g, SEA_DEEP.b, 0.5 - float(i) * 0.12)
		draw_polyline(_shores[i], shore_col, 1.6, true)
	for wv in _waves:
		draw_polyline(wv, Color(SEA_DEEP.r, SEA_DEEP.g, SEA_DEEP.b, 0.78), 1.7, true)
	draw_polyline(_coast, INK, 2.4, true)

	# Land washes, river, forests and the northern mountains.
	_draw_shapes(_ground, 1.0, false)
	_draw_shapes(_river, 1.0, false)
	_draw_shapes(_forest, 1.0, false)
	_draw_shapes(_north, 1.0, false)

	# Roads from Frontera to each place.
	for rd in _roads:
		var rid: String = rd["id"]
		var known := _is_known(_place_by_id(rid))
		var road_col := PENCIL.lerp(INK, 1.0 if known else 0.25)
		road_col.a = 1.0 if known else 0.42
		_dashed_path(rd["pts"], road_col, 2.0, 8.0, 5.5)

	# Places: colour when known, pencil outline under a cloud when not.
	for place in PLACES:
		var pid: String = place["id"]
		var shapes: Array = _shapes[pid]
		if _is_known(place):
			_draw_shapes(shapes, 1.0, false)
			_draw_label(place)
		else:
			_draw_shapes(shapes, 1.0, true)
			_draw_cloud(place)

	# Pin for the place the story is at.
	if _here_id != "":
		var hp := _place_by_id(_here_id)
		if not hp.is_empty():
			_draw_pin(hp)

	# Paper grain over everything ink and wash.
	for sp in _specks:
		draw_circle(sp["p"], float(sp["r"]), sp["col"])

	# Aged, darkened edges.
	for i in 5:
		var t := float(i) * 6.0
		var edge := Color(0.42, 0.3, 0.16, 0.055)
		draw_rect(Rect2(0.0, t, DESIGN, 6.0), edge)
		draw_rect(Rect2(0.0, DESIGN - t - 6.0, DESIGN, 6.0), edge)
		draw_rect(Rect2(t, 0.0, 6.0, DESIGN), edge)
		draw_rect(Rect2(DESIGN - t - 6.0, 0.0, 6.0, DESIGN), edge)

	# Border, title and compass.
	_draw_border()
	_draw_title(Vector2(DESIGN * 0.5, 46.0))
	_draw_compass(Vector2(786.0, 706.0))

	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# ---------------------------------------------------------------- geometry

func _pt(nx: float, ny: float) -> Vector2:
	return Vector2(nx, ny) * DESIGN


func _ellipse(c: Vector2, rx: float, ry: float, n := 20, rot := 0.0) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n:
		var a := TAU * float(i) / float(n)
		out.append(c + Vector2(cos(a) * rx, sin(a) * ry).rotated(rot))
	return out


func _catmull(pts: Array[Vector2], per: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	var n := pts.size()
	for i in n - 1:
		var p0 := pts[maxi(i - 1, 0)]
		var p1 := pts[i]
		var p2 := pts[i + 1]
		var p3 := pts[mini(i + 2, n - 1)]
		for j in per:
			var t := float(j) / float(per)
			var t2 := t * t
			var t3 := t2 * t
			out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
	out.append(pts[n - 1])
	return out


func _coast_x(y: float) -> float:
	for i in _coast.size() - 1:
		var a := _coast[i]
		var b := _coast[i + 1]
		if (y >= a.y and y <= b.y) or (y <= a.y and y >= b.y):
			var span := b.y - a.y
			if absf(span) < 0.0001:
				return a.x
			return lerpf(a.x, b.x, (y - a.y) / span)
	return DESIGN


# ---------------------------------------------------------------- shapes

func _sh_poly(pts: PackedVector2Array, fill: Color, stroke := CLEAR, w := 2.0) -> Dictionary:
	return {"k": "p", "pts": pts, "fill": fill, "stroke": stroke, "w": w}


func _sh_pl(pts: PackedVector2Array, col: Color, w := 1.6) -> Dictionary:
	return {"k": "o", "pts": pts, "col": col, "w": w}


func _sh_line(a: Vector2, b: Vector2, col: Color, w := 1.6) -> Dictionary:
	return {"k": "l", "a": a, "b": b, "col": col, "w": w}


func _sh_circ(c: Vector2, r: float, fill: Color, stroke := CLEAR, w := 1.6) -> Dictionary:
	return {"k": "c", "c": c, "r": r, "fill": fill, "stroke": stroke, "w": w}


func _draw_shapes(shapes: Array, alpha: float, sketch: bool) -> void:
	if alpha <= 0.002:
		return
	for s in shapes:
		var kind: String = s["k"]
		if kind == "p":
			var pts: PackedVector2Array = s["pts"]
			if sketch:
				var st0: Color = s["stroke"]
				if st0.a > 0.0:
					_stroke_dashed(pts, PENCIL, alpha, true)
			else:
				var fill: Color = s["fill"]
				if fill.a > 0.0:
					draw_colored_polygon(pts, Color(fill.r, fill.g, fill.b, fill.a * alpha))
				var stroke: Color = s["stroke"]
				if stroke.a > 0.0 and float(s["w"]) > 0.0:
					var loop := PackedVector2Array(pts)
					loop.append(pts[0])
					draw_polyline(loop, Color(stroke.r, stroke.g, stroke.b, stroke.a * alpha), float(s["w"]), true)
		elif kind == "o":
			var pts2: PackedVector2Array = s["pts"]
			if sketch:
				_stroke_dashed(pts2, PENCIL, alpha, false)
			else:
				var col2: Color = s["col"]
				draw_polyline(pts2, Color(col2.r, col2.g, col2.b, col2.a * alpha), float(s["w"]), true)
		elif kind == "l":
			var a: Vector2 = s["a"]
			var b: Vector2 = s["b"]
			if sketch:
				_stroke_dashed(PackedVector2Array([a, b]), PENCIL, alpha, false)
			else:
				var col3: Color = s["col"]
				draw_line(a, b, Color(col3.r, col3.g, col3.b, col3.a * alpha), float(s["w"]), true)
		elif kind == "c":
			var c: Vector2 = s["c"]
			var rr: float = float(s["r"])
			if sketch:
				var st1: Color = s["stroke"]
				if st1.a > 0.0:
					_dashed_arc(c, rr, 0.0, TAU, PENCIL, alpha)
			else:
				var fill2: Color = s["fill"]
				if fill2.a > 0.0:
					draw_circle(c, rr, Color(fill2.r, fill2.g, fill2.b, fill2.a * alpha))
				var stroke2: Color = s["stroke"]
				if stroke2.a > 0.0:
					draw_arc(c, rr, 0.0, TAU, maxi(12, int(rr * 1.6)), Color(stroke2.r, stroke2.g, stroke2.b, stroke2.a * alpha), float(s["w"]), true)


func _dashed_path(pts: PackedVector2Array, col: Color, width: float, dash: float, gap: float) -> void:
	var total := dash + gap
	var phase := 0.0
	for i in pts.size() - 1:
		var a := pts[i]
		var b := pts[i + 1]
		var d := a.distance_to(b)
		if d <= 0.001:
			continue
		var dir := (b - a) / d
		var t := 0.0
		while t < d:
			var local := fposmod(phase, total)
			var on := local < dash
			var remain := (dash - local) if on else (total - local)
			var step := minf(remain, d - t)
			if on:
				draw_line(a + dir * t, a + dir * (t + step), col, width, true)
			t += step
			phase += step


func _stroke_dashed(pts: PackedVector2Array, col: Color, alpha: float, closed: bool) -> void:
	if pts.size() < 2:
		return
	var loop := PackedVector2Array(pts)
	if closed:
		loop.append(pts[0])
	_dashed_path(loop, Color(col.r, col.g, col.b, col.a * alpha), 1.7, 7.0, 4.0)


func _dashed_arc(c: Vector2, r: float, a0: float, a1: float, col: Color, alpha: float) -> void:
	if r <= 0.1:
		return
	var full := Color(col.r, col.g, col.b, col.a * alpha)
	var step := deg_to_rad(26.0)
	var gap := deg_to_rad(15.0)
	var a := a0
	while a < a1 - 0.001:
		var e := minf(a + step, a1)
		draw_arc(c, r, a, e, 8, full, 1.5, true)
		a += step + gap


# ---------------------------------------------------------------- build

func _build() -> void:
	_built = true
	_rng.seed = 0x5EED1E
	_place_at.clear()
	for place in PLACES:
		_place_at[place["id"]] = (place["at"] as Vector2) * DESIGN
	_build_paper()
	_build_sea()
	_build_ground()
	_build_river()
	_build_forests()
	_build_north()
	_build_roads()
	_shapes.clear()
	_shapes["frontera"] = _frontera()
	_shapes["lacona"] = _lacona()
	_shapes["maritz"] = _maritz()
	_shapes["cremo"] = _cremo()
	_shapes["orc_canyons"] = _orc_canyons()
	_shapes["capital"] = _capital()
	_build_clouds()


func _build_paper() -> void:
	_stains.clear()
	for i in 7:
		var c := Vector2(_rng.randf_range(90.0, 770.0), _rng.randf_range(90.0, 770.0))
		var blob := _ellipse(c, _rng.randf_range(110.0, 210.0), _rng.randf_range(70.0, 150.0), 16, _rng.randf_range(-0.5, 0.5))
		var col := Color("#cdab6f") if i % 2 == 0 else Color("#eedbab")
		col.a = 0.22
		_stains.append({"pts": blob, "col": col})
	_specks.clear()
	for i in 130:
		var p := Vector2(_rng.randf_range(20.0, 840.0), _rng.randf_range(20.0, 840.0))
		var col := Color("#6f5228")
		col.a = _rng.randf_range(0.06, 0.15)
		_specks.append({"p": p, "r": _rng.randf_range(0.7, 1.5), "col": col})


func _build_sea() -> void:
	var ctrl_n := [
		Vector2(1.06, 0.215), Vector2(0.99, 0.255), Vector2(0.94, 0.30), Vector2(0.89, 0.35),
		Vector2(0.845, 0.405), Vector2(0.812, 0.465), Vector2(0.798, 0.525), Vector2(0.806, 0.565),
		Vector2(0.838, 0.592), Vector2(0.868, 0.622), Vector2(0.842, 0.655), Vector2(0.822, 0.695),
		Vector2(0.838, 0.745), Vector2(0.868, 0.795), Vector2(0.874, 0.845), Vector2(0.856, 0.895),
		Vector2(0.884, 0.955), Vector2(0.905, 1.06),
	]
	var ctrl: Array[Vector2] = []
	for v in ctrl_n:
		ctrl.append((v as Vector2) * DESIGN)
	_coast = _catmull(ctrl, 8)
	_sea_poly = PackedVector2Array(_coast)
	_sea_poly.append(Vector2(DESIGN + 80.0, _coast[_coast.size() - 1].y))
	_sea_poly.append(Vector2(DESIGN + 80.0, _coast[0].y))
	var back := PackedVector2Array()
	for i in range(_coast.size() - 1, -1, -1):
		back.append(_coast[i] + Vector2(-9.0, 0.0))
	_beach = PackedVector2Array(_coast)
	_beach.append_array(back)
	_shores.clear()
	for k in 3:
		var line := PackedVector2Array()
		var off := 12.0 + float(k) * 13.0
		for p in _coast:
			line.append(p + Vector2(off, off * 0.25))
		_shores.append(line)
	_sea_blobs.clear()
	var blob_specs := [
		[Vector2(0.945, 0.545), 26.0, 44.0],
		[Vector2(0.94, 0.885), 24.0, 38.0],
		[Vector2(0.955, 0.735), 18.0, 30.0],
	]
	for b in blob_specs:
		var col := SEA_DEEP
		col.a = 0.22
		_sea_blobs.append({"pts": _ellipse((b[0] as Vector2) * DESIGN, float(b[1]), float(b[2]), 18, 0.2), "col": col})
	_waves.clear()
	for i in 18:
		var y := _rng.randf_range(0.34, 0.96) * DESIGN
		var cx := _coast_x(y)
		var x := cx + _rng.randf_range(20.0, 62.0)
		if x > DESIGN - 18.0:
			continue
		var ang := _rng.randf_range(-0.18, 0.18)
		var pts := PackedVector2Array()
		for q in [Vector2(-10, 0), Vector2(-5, -3), Vector2(0, 0), Vector2(5, 3), Vector2(10, 0)]:
			pts.append(Vector2(x, y) + (q as Vector2).rotated(ang))
		_waves.append(pts)


func _build_ground() -> void:
	_ground.clear()
	var f: Vector2 = _place_at["frontera"]
	_ground.append(_sh_poly(_ellipse(f, 104.0, 66.0, 24, -0.1), Color("#a6b173", 0.55), CLEAR))
	_ground.append(_sh_poly(_ellipse(f + Vector2(-48, 20), 46.0, 26.0, 16, 0.2), Color("#b7bf85", 0.45), CLEAR))
	_ground.append(_sh_poly(_ellipse(f + Vector2(46, -18), 46.0, 26.0, 16, -0.25), Color("#97a565", 0.42), CLEAR))
	for i in 4:
		var y0 := f.y + 34.0 + float(i) * 5.0
		_ground.append(_sh_pl(PackedVector2Array([Vector2(f.x - 80.0, y0), Vector2(f.x - 48.0, y0 - 2.0)]), Color("#6f7f45"), 1.4))


func _build_river() -> void:
	var ctrl_n := [
		Vector2(0.475, 0.105), Vector2(0.49, 0.17), Vector2(0.52, 0.255), Vector2(0.515, 0.34),
		Vector2(0.50, 0.47), Vector2(0.47, 0.57), Vector2(0.44, 0.645), Vector2(0.445, 0.715),
		Vector2(0.415, 0.775), Vector2(0.36, 0.825), Vector2(0.28, 0.875), Vector2(0.17, 0.925),
		Vector2(0.095, 0.955),
	]
	var widths := [2.6, 3.6, 4.2, 5.2, 8.0, 6.0, 4.8, 4.8, 5.4, 5.8, 6.4, 7.6, 8.6]
	var ctrl: Array[Vector2] = []
	for v in ctrl_n:
		ctrl.append((v as Vector2) * DESIGN)
	var samples := _catmull(ctrl, 10)
	var n := samples.size()
	var k := ctrl.size()
	var left := PackedVector2Array()
	var right := PackedVector2Array()
	for i in n:
		var t := float(i) / float(maxi(n - 1, 1))
		var u := t * float(k - 1)
		var idx := mini(int(floor(u)), k - 2)
		var w := lerpf(float(widths[idx]), float(widths[idx + 1]), u - float(idx))
		var prev := samples[maxi(i - 1, 0)]
		var nxt := samples[mini(i + 1, n - 1)]
		var dir := (nxt - prev).normalized()
		if dir == Vector2.ZERO:
			dir = Vector2.DOWN
		var nrm := Vector2(-dir.y, dir.x)
		left.append(samples[i] + nrm * w)
		right.append(samples[i] - nrm * w)
	var fill_poly := PackedVector2Array(left)
	for i in range(n - 1, -1, -1):
		fill_poly.append(right[i])
	_river.clear()
	_river.append(_sh_poly(fill_poly, Color("#8db4bb", 0.88), CLEAR))
	_river.append(_sh_pl(left, INK, 1.8))
	_river.append(_sh_pl(right, INK, 1.8))
	var mid := PackedVector2Array()
	for i in range(0, n, 2):
		mid.append(samples[i])
	_river.append(_sh_pl(mid, Color("#d5e6e2", 0.5), 1.6))


func _build_forests() -> void:
	_forest.clear()
	var clusters := [
		Vector2(0.30, 0.33), Vector2(0.585, 0.375), Vector2(0.73, 0.455),
		Vector2(0.27, 0.79), Vector2(0.645, 0.805), Vector2(0.275, 0.485),
	]
	var trees: Array[Dictionary] = []
	for c_n in clusters:
		var c: Vector2 = (c_n as Vector2) * DESIGN
		for i in 9:
			var ang := _rng.randf_range(0.0, TAU)
			var rad := sqrt(_rng.randf_range(0.02, 1.0)) * 33.0
			var p := c + Vector2(cos(ang) * rad, sin(ang) * rad * 0.78)
			var fill := Color("#7f9a59") if i % 3 != 0 else Color("#6c8750")
			trees.append({"p": p, "r": _rng.randf_range(5.2, 7.8), "fill": fill})
	for tr in trees:
		var p: Vector2 = tr["p"]
		_forest.append(_sh_line(p + Vector2(0, 2), p + Vector2(0, 9), INK, 1.6))
	for tr in trees:
		_forest.append(_sh_circ(tr["p"], float(tr["r"]), tr["fill"], INK, 1.5))


func _build_north() -> void:
	_north.clear()
	# Soft snowdrifts behind the peaks.
	for i in 8:
		var sx := 74.0 + float(i) * 94.0 + _rng.randf_range(-16.0, 16.0)
		var sy := _rng.randf_range(74.0, 96.0)
		_north.append(_sh_poly(_ellipse(Vector2(sx, sy), _rng.randf_range(44.0, 62.0), _rng.randf_range(14.0, 22.0), 16, _rng.randf_range(-0.15, 0.15)), Color("#f2eee0", 0.45), CLEAR))
	var count := 12
	for i in count:
		var nx := 0.062 + float(i) * (0.876 / float(count - 1))
		var x := nx * DESIGN + _rng.randf_range(-9.0, 9.0)
		var w := _rng.randf_range(44.0, 58.0)
		var top := _rng.randf_range(64.0, 84.0)
		var base := _rng.randf_range(128.0, 138.0)
		var h := base - top
		_north.append(_sh_poly(PackedVector2Array([
			Vector2(x - w, base),
			Vector2(x - w * 0.58, base - h * 0.44),
			Vector2(x - w * 0.20, base - h * 0.84),
			Vector2(x + w * 0.02, top),
			Vector2(x + w * 0.22, base - h * 0.72),
			Vector2(x + w * 0.62, base - h * 0.36),
			Vector2(x + w, base),
		]), MOUNTAIN, INK, 2.0))
		_north.append(_sh_poly(PackedVector2Array([
			Vector2(x + w * 0.02, top),
			Vector2(x + w * 0.22, base - h * 0.72),
			Vector2(x + w * 0.62, base - h * 0.36),
			Vector2(x + w, base),
			Vector2(x + w * 0.34, base),
			Vector2(x + w * 0.20, base - h * 0.62),
			Vector2(x + w * 0.06, base - h * 0.55),
		]), Color("#9c7f5c", 0.55), CLEAR))
		_north.append(_sh_line(Vector2(x + w * 0.02, top), Vector2(x + w * 0.62, base - h * 0.36), MOUNTAIN_SHADE, 1.5))
		_north.append(_sh_line(Vector2(x + w * 0.62, base - h * 0.36), Vector2(x + w, base), MOUNTAIN_SHADE, 1.5))
		_north.append(_sh_poly(PackedVector2Array([
			Vector2(x - w * 0.22, top + h * 0.32),
			Vector2(x - w * 0.10, top + h * 0.21),
			Vector2(x - w * 0.02, top + h * 0.35),
			Vector2(x + w * 0.07, top + h * 0.19),
			Vector2(x + w * 0.20, top + h * 0.34),
			Vector2(x + w * 0.13, top + h * 0.48),
			Vector2(x + w * 0.04, top + h * 0.38),
			Vector2(x - w * 0.05, top + h * 0.52),
			Vector2(x - w * 0.13, top + h * 0.41),
		]), SNOW, INK, 1.5))
	var foot := PackedVector2Array()
	for i in 40:
		var fx := 46.0 + float(i) * (768.0 / 39.0)
		foot.append(Vector2(fx, 139.0 + sin(float(i) * 1.7) * 3.5 + _rng.randf_range(-1.5, 1.5)))
	_north.append(_sh_pl(foot, INK, 1.8))
	for i in 26:
		var px := _rng.randf_range(60.0, 800.0)
		var py := _rng.randf_range(143.0, 156.0)
		if px > 320.0 and px < 410.0:
			continue
		_north.append(_sh_poly(PackedVector2Array([
			Vector2(px - 4.5, py + 5.0), Vector2(px, py - 5.0), Vector2(px + 4.5, py + 5.0),
		]), Color("#6f8a55"), INK, 1.3))


func _build_roads() -> void:
	_roads.clear()
	var from_at: Vector2 = _place_at["frontera"]
	for place in PLACES:
		var id: String = place["id"]
		if id == "frontera":
			continue
		var to_at: Vector2 = _place_at[id]
		var dir := (to_at - from_at).normalized()
		var start := from_at + dir * 62.0
		var end := to_at - dir * float(ROAD_TRIM.get(id, 50.0))
		var mid := (start + end) * 0.5
		var perp := Vector2(-dir.y, dir.x)
		var ctrl := mid + perp * float(ROAD_BEND.get(id, 28.0))
		var pts := PackedVector2Array()
		for i in 27:
			var t := float(i) / 26.0
			pts.append(start.lerp(ctrl, t).lerp(ctrl.lerp(end, t), t))
		_roads.append({"id": id, "pts": pts})


func _build_clouds() -> void:
	_clouds.clear()
	for place in PLACES:
		var c: Vector2 = (place["at"] as Vector2) * DESIGN + Vector2(0, -10)
		var pts := PackedVector2Array()
		var n := 26
		for i in n:
			var a := TAU * float(i) / float(n)
			var lump := 1.0 + 0.13 * sin(a * 5.0) + 0.07 * cos(a * 3.0 + 0.7)
			pts.append(c + Vector2(cos(a) * 50.0 * lump, sin(a) * 27.0 * lump))
		_clouds[place["id"]] = pts


# ---------------------------------------------------------------- places

func _house(out: Array, at: Vector2, w: float, h: float, roof: Color, wall := Color("#e8d8b4")) -> void:
	var x0 := at.x - w * 0.5
	var x1 := at.x + w * 0.5
	var y0 := at.y - h
	var y1 := at.y
	out.append(_sh_poly(PackedVector2Array([Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)]), wall, INK, 1.8))
	var rh := h * 0.72
	out.append(_sh_poly(PackedVector2Array([Vector2(x0 - 2.6, y0 + 1.0), Vector2(at.x, y0 - rh), Vector2(x1 + 2.6, y0 + 1.0)]), roof, INK, 1.8))
	out.append(_sh_line(Vector2(at.x, y1), Vector2(at.x, y1 - h * 0.42), INK, 1.4))


func _ring(out: Array, c: Vector2, rx: float, ry: float, thick: float, n: int, fill: Color, stroke: Color) -> void:
	for i in n:
		var a0 := TAU * float(i) / float(n)
		var a1 := TAU * float(i + 1) / float(n)
		out.append(_sh_poly(PackedVector2Array([
			c + Vector2(cos(a0) * rx, sin(a0) * ry),
			c + Vector2(cos(a1) * rx, sin(a1) * ry),
			c + Vector2(cos(a1) * (rx - thick), sin(a1) * (ry - thick)),
			c + Vector2(cos(a0) * (rx - thick), sin(a0) * (ry - thick)),
		]), fill, CLEAR))
	out.append(_sh_poly(_ellipse(c, rx, ry, n), CLEAR, stroke, 1.9))
	out.append(_sh_poly(_ellipse(c, rx - thick, ry - thick, n), CLEAR, stroke, 1.5))


func _mesa(out: Array, at: Vector2, k: float) -> void:
	var w := 40.0 * k
	var h := 25.0 * k
	var tw := 20.0 * k
	out.append(_sh_poly(PackedVector2Array([
		at + Vector2(-w, 14.0 * k),
		at + Vector2(-w * 0.78, -2.0 * k),
		at + Vector2(-tw * 0.62, -h),
		at + Vector2(tw * 0.58, -h),
		at + Vector2(w * 0.76, -4.0 * k),
		at + Vector2(w, 14.0 * k),
	]), MESA, INK, 1.9))
	out.append(_sh_poly(PackedVector2Array([
		at + Vector2(tw * 0.28, -h + 4.0 * k),
		at + Vector2(tw * 0.58, -h + 4.0 * k),
		at + Vector2(w * 0.76, -4.0 * k),
		at + Vector2(w, 14.0 * k),
		at + Vector2(w * 0.34, 14.0 * k),
		at + Vector2(w * 0.3, 0.0),
	]), Color("#9c4f34", 0.5), CLEAR))
	out.append(_sh_poly(PackedVector2Array([
		at + Vector2(-tw * 0.62, -h),
		at + Vector2(tw * 0.58, -h),
		at + Vector2(tw * 0.68, -h + 5.0 * k),
		at + Vector2(-tw * 0.72, -h + 5.0 * k),
	]), Color("#cf7a4e"), INK, 1.4))
	out.append(_sh_line(at + Vector2(-w * 0.5, 1.0 * k), at + Vector2(w * 0.32, 1.0 * k), MESA_DARK, 1.4))
	out.append(_sh_line(at + Vector2(-w * 0.66, 7.0 * k), at + Vector2(w * 0.58, 7.0 * k), MESA_DARK, 1.3))


func _tent(out: Array, at: Vector2, k: float) -> void:
	var w := 12.0 * k
	var h := 14.0 * k
	out.append(_sh_poly(PackedVector2Array([at + Vector2(-w, 0), at + Vector2(0, -h), at + Vector2(w, 0)]), Color("#ecdcae"), INK, 1.8))
	out.append(_sh_poly(PackedVector2Array([at + Vector2(-3.4 * k, 0), at + Vector2(0, -6.8 * k), at + Vector2(3.4 * k, 0)]), Color("#5d4227"), INK, 1.2))
	out.append(_sh_line(at + Vector2(0, -h), at + Vector2(0, -h - 4.0 * k), INK, 1.5))


func _boat(out: Array, at: Vector2, k: float) -> void:
	out.append(_sh_poly(PackedVector2Array([
		at + Vector2(-13, 5) * k, at + Vector2(13, 5) * k,
		at + Vector2(9, 11) * k, at + Vector2(-9, 11) * k,
	]), Color("#7d5b3b"), INK, 1.8))
	out.append(_sh_line(at + Vector2(0, 5) * k, at + Vector2(0, -20) * k, INK, 1.9))
	out.append(_sh_poly(PackedVector2Array([
		at + Vector2(1.5, -20) * k, at + Vector2(16, -2) * k, at + Vector2(1.5, -1) * k,
	]), Color("#f3ead2"), INK, 1.8))
	out.append(_sh_poly(PackedVector2Array([
		at + Vector2(-1.5, -16) * k, at + Vector2(-1.5, -2) * k, at + Vector2(-11, -2) * k,
	]), Color("#e7d9b8"), INK, 1.8))
	out.append(_sh_pl(PackedVector2Array([
		at + Vector2(-15, 13) * k, at + Vector2(-9, 10.5) * k, at + Vector2(-3, 13) * k,
		at + Vector2(3, 10.5) * k, at + Vector2(9, 13) * k, at + Vector2(15, 10.5) * k,
	]), SEA_DEEP, 1.6))


func _frontera() -> Array:
	var out: Array = []
	var f: Vector2 = _place_at["frontera"]
	var m := f + Vector2(0.0, -4.0)
	# Left wing.
	out.append(_sh_poly(PackedVector2Array([m + Vector2(-34, 2), m + Vector2(-22, -10), m + Vector2(-22, 18), m + Vector2(-34, 18)]), Color("#e8d9b6"), INK, 1.9))
	# Main keep.
	out.append(_sh_poly(PackedVector2Array([m + Vector2(-22, -18), m + Vector2(22, -18), m + Vector2(22, 18), m + Vector2(-22, 18)]), Color("#ecdcb8"), INK, 2.2))
	# Left pointed tower.
	out.append(_sh_poly(PackedVector2Array([m + Vector2(-35, -30), m + Vector2(-21, -30), m + Vector2(-21, 18), m + Vector2(-35, 18)]), Color("#e2d0aa"), INK, 2.0))
	out.append(_sh_poly(PackedVector2Array([m + Vector2(-39, -30), m + Vector2(-28, -66), m + Vector2(-17, -30)]), ROOF, INK, 2.1))
	# Right pointed tower.
	out.append(_sh_poly(PackedVector2Array([m + Vector2(21, -26), m + Vector2(35, -26), m + Vector2(35, 18), m + Vector2(21, 18)]), Color("#e2d0aa"), INK, 2.0))
	out.append(_sh_poly(PackedVector2Array([m + Vector2(17, -26), m + Vector2(28, -58), m + Vector2(39, -26)]), ROOF_DARK, INK, 2.1))
	# Main pointed roof.
	out.append(_sh_poly(PackedVector2Array([m + Vector2(-26, -18), m + Vector2(0, -52), m + Vector2(26, -18)]), ROOF, INK, 2.2))
	out.append(_sh_line(m + Vector2(0, -50), m + Vector2(15, -18), ROOF_DARK, 1.5))
	out.append(_sh_line(m + Vector2(0, -50), m + Vector2(-15, -18), ROOF_DARK, 1.5))
	# Pennant.
	out.append(_sh_line(m + Vector2(0, -52), m + Vector2(0, -64), INK, 1.8))
	out.append(_sh_poly(PackedVector2Array([m + Vector2(0, -64), m + Vector2(14, -60), m + Vector2(0, -56)]), PIN, INK, 1.4))
	# Arched door and lit windows.
	out.append(_sh_poly(PackedVector2Array([m + Vector2(-5, 18), m + Vector2(-5, 7), m + Vector2(0, 2), m + Vector2(5, 7), m + Vector2(5, 18)]), Color("#6f4c2b"), INK, 1.5))
	for wx in [-15.0, 8.0]:
		out.append(_sh_poly(PackedVector2Array([m + Vector2(wx, -8), m + Vector2(wx + 7, -8), m + Vector2(wx + 7, 2), m + Vector2(wx, 2)]), Color("#f0d27a"), INK, 1.3))
	out.append(_sh_line(m + Vector2(-28, -10), m + Vector2(-28, -2), INK_DARK, 2.0))
	out.append(_sh_line(m + Vector2(28, -8), m + Vector2(28, 0), INK_DARK, 2.0))
	# Orange-roofed houses.
	_house(out, f + Vector2(-64, 18), 15.0, 11.0, ROOF_DARK)
	_house(out, f + Vector2(-44, 34), 14.0, 10.0, ROOF)
	_house(out, f + Vector2(-74, 2), 13.0, 10.0, ROOF)
	_house(out, f + Vector2(46, 26), 15.0, 11.0, ROOF)
	_house(out, f + Vector2(68, 10), 14.0, 10.0, ROOF_DARK)
	_house(out, f + Vector2(30, 38), 13.0, 10.0, ROOF)
	# Orchard trees round the valley.
	for t in [Vector2(-90, -12), Vector2(-84, 32), Vector2(88, -18), Vector2(76, 38), Vector2(-2, 46), Vector2(-18, 50)]:
		var p: Vector2 = f + (t as Vector2)
		out.append(_sh_line(p + Vector2(0, 2), p + Vector2(0, 9), INK, 1.6))
		out.append(_sh_circ(p, 6.5, Color("#7f9a59"), INK, 1.5))
	return out


func _lacona() -> Array:
	var out: Array = []
	var l: Vector2 = _place_at["lacona"]
	out.append(_sh_poly(_ellipse(l, 42.0, 33.0, 20), Color("#d6c59f", 0.85), CLEAR))
	_house(out, l + Vector2(-13, -1), 12.0, 9.0, ROOF_DARK)
	_house(out, l + Vector2(8, -5), 12.0, 9.0, ROOF_DARK)
	_house(out, l + Vector2(-4, 11), 12.0, 9.0, Color("#7b5a3c"))
	_house(out, l + Vector2(16, 9), 11.0, 8.0, ROOF_DARK)
	_house(out, l + Vector2(-19, 9), 10.0, 8.0, Color("#7b5a3c"))
	# Wall band with crenellations along the northern half.
	_ring(out, l, 36.0, 27.0, 5.0, 28, STONE, INK)
	for i in 9:
		var a := PI + PI * (float(i) + 0.5) / 9.0
		var p := l + Vector2(cos(a) * 36.0, sin(a) * 27.0)
		var nrm := Vector2(cos(a) / 36.0, sin(a) / 27.0).normalized()
		var tan := Vector2(-nrm.y, nrm.x)
		out.append(_sh_poly(PackedVector2Array([p - tan * 3.2, p + tan * 3.2, p + tan * 3.2 + nrm * 5.5, p - tan * 3.2 + nrm * 5.5]), STONE, INK, 1.4))
	# Gate on the southern wall.
	out.append(_sh_poly(PackedVector2Array([l + Vector2(-5, 29), l + Vector2(-5, 24), l + Vector2(0, 20), l + Vector2(5, 24), l + Vector2(5, 29)]), Color("#5d4227"), INK, 1.5))
	# Gate towers.
	for side in [-1.0, 1.0]:
		var s: float = float(side)
		var tp: Vector2 = l + Vector2(s * 35.0, 3.0)
		out.append(_sh_circ(tp, 6.5, STONE, INK, 1.8))
		out.append(_sh_poly(PackedVector2Array([tp + Vector2(-8, -5), tp + Vector2(0, -18), tp + Vector2(8, -5)]), ROOF_DARK, INK, 1.7))
		out.append(_sh_line(tp + Vector2(0, -18), tp + Vector2(0, -23), INK, 1.5))
		out.append(_sh_poly(PackedVector2Array([tp + Vector2(0, -23), tp + Vector2(7, -21), tp + Vector2(0, -19)]), PIN, CLEAR))
	return out


func _maritz() -> Array:
	var out: Array = []
	var m: Vector2 = _place_at["maritz"]
	out.append(_sh_poly(_ellipse(m, 104.0, 60.0, 22, -0.12), Color("#93a273", 0.55), CLEAR))
	out.append(_sh_poly(_ellipse(m + Vector2(-30, 6), 60.0, 34.0, 18, 0.2), Color("#a5b07c", 0.45), CLEAR))
	out.append(_sh_poly(_ellipse(m + Vector2(36, -4), 56.0, 32.0, 18, -0.3), Color("#88996c", 0.4), CLEAR))
	# Pools.
	var pools := [
		[Vector2(-64, -10), 24.0, 10.0],
		[Vector2(42, 14), 26.0, 11.0],
		[Vector2(-18, 26), 18.0, 7.0],
		[Vector2(14, -28), 20.0, 8.0],
		[Vector2(72, -12), 14.0, 6.0],
		[Vector2(-76, 22), 13.0, 5.5],
		[Vector2(-36, -34), 15.0, 6.0],
	]
	for q in pools:
		var qc: Vector2 = m + (q[0] as Vector2)
		var rx: float = float(q[1])
		var ry: float = float(q[2])
		out.append(_sh_poly(_ellipse(qc, rx, ry, 16, 0.1), Color("#9dbdc0", 0.92), INK, 1.7))
		out.append(_sh_line(qc + Vector2(-rx * 0.35, -1.0), qc + Vector2(rx * 0.15, -1.0), SEA_DEEP, 1.3))
	# Reed tufts.
	var drawn := 0
	for i in 26:
		var a := _rng.randf_range(0.0, TAU)
		var rr := sqrt(_rng.randf_range(0.08, 1.0))
		var p := m + Vector2(cos(a) * rr * 96.0, sin(a) * rr * 54.0)
		if absf(p.x - m.x) < 14.0:
			continue
		var hgt := _rng.randf_range(10.0, 16.0)
		var lean := _rng.randf_range(-3.0, 3.0)
		var col := Color("#566b3a")
		var base := p + Vector2(0, 5.0)
		out.append(_sh_line(base, base + Vector2(lean - 3.5, -hgt), col, 1.6))
		out.append(_sh_line(base, base + Vector2(lean, -hgt * 1.15), col, 1.6))
		out.append(_sh_line(base, base + Vector2(lean + 3.5, -hgt * 0.9), col, 1.6))
		drawn += 1
		if drawn >= 16:
			break
	return out


func _cremo() -> Array:
	var out: Array = []
	var c: Vector2 = _place_at["cremo"]
	out.append(_sh_poly(_ellipse(c + Vector2(-6, 6), 42.0, 30.0, 18, 0.15), Color("#cdbb8f", 0.75), CLEAR))
	out.append(_sh_poly(_ellipse(c + Vector2(-16, -4), 26.0, 18.0, 14), Color("#a7b173", 0.6), CLEAR))
	_house(out, c + Vector2(-26, 4), 15.0, 11.0, ROOF)
	_house(out, c + Vector2(-8, 12), 15.0, 11.0, ROOF_DARK)
	_house(out, c + Vector2(8, 2), 16.0, 12.0, ROOF)
	_house(out, c + Vector2(-18, -14), 14.0, 10.0, ROOF_DARK)
	_house(out, c + Vector2(2, -12), 14.0, 10.0, ROOF)
	_house(out, c + Vector2(22, 10), 13.0, 10.0, ROOF_DARK)
	# Lighthouse on the point.
	var lt := c + Vector2(-36, -18)
	out.append(_sh_poly(PackedVector2Array([lt + Vector2(-4.5, 8), lt + Vector2(-3.5, -12), lt + Vector2(3.5, -12), lt + Vector2(4.5, 8)]), PAPER_LIGHT, INK, 1.8))
	out.append(_sh_poly(PackedVector2Array([lt + Vector2(-5.5, -12), lt + Vector2(0, -21), lt + Vector2(5.5, -12)]), ROOF_DARK, INK, 1.7))
	out.append(_sh_poly(PackedVector2Array([lt + Vector2(-2, -8), lt + Vector2(2, -8), lt + Vector2(2, -3), lt + Vector2(-2, -3)]), Color("#f0d27a"), INK, 1.2))
	# Dock reaching into the water.
	out.append(_sh_poly(PackedVector2Array([c + Vector2(16, 21), c + Vector2(48, 27), c + Vector2(48, 32), c + Vector2(15, 26)]), Color("#b48a5a"), INK, 1.6))
	for i in 4:
		var dx := 22.0 + float(i) * 6.5
		var dy := 21.0 + (dx - 16.0) * 0.19
		out.append(_sh_line(c + Vector2(dx, dy + 0.6), c + Vector2(dx, dy + 6.6), INK, 1.2))
	# Two ships under sail.
	_boat(out, c + Vector2(54, -36), 1.0)
	_boat(out, c + Vector2(62, 14), 0.9)
	return out


func _orc_canyons() -> Array:
	var out: Array = []
	var o: Vector2 = _place_at["orc_canyons"]
	out.append(_sh_poly(_ellipse(o, 94.0, 62.0, 22, 0.1), Color("#dbb06a", 0.62), CLEAR))
	out.append(_sh_poly(_ellipse(o + Vector2(-24, 8), 60.0, 38.0, 18, -0.2), Color("#cfa158", 0.5), CLEAR))
	out.append(_sh_poly(_ellipse(o + Vector2(30, -10), 52.0, 30.0, 18, 0.3), Color("#e2bc7a", 0.45), CLEAR))
	for i in 5:
		var p := o + Vector2(_rng.randf_range(-72.0, 44.0), _rng.randf_range(-42.0, 44.0))
		out.append(_sh_pl(PackedVector2Array([p, p + Vector2(14, -4), p + Vector2(26, 0), p + Vector2(38, -3)]), Color("#b5874a"), 1.5))
	_mesa(out, o + Vector2(-42, -6), 1.0)
	_mesa(out, o + Vector2(24, -26), 0.82)
	_mesa(out, o + Vector2(38, 16), 0.72)
	_tent(out, o + Vector2(-26, 26), 1.0)
	_tent(out, o + Vector2(-8, 34), 0.92)
	_tent(out, o + Vector2(8, 28), 1.0)
	_tent(out, o + Vector2(-44, 18), 0.85)
	return out


func _capital() -> Array:
	var out: Array = []
	var k: Vector2 = _place_at["capital"]
	out.append(_sh_poly(_ellipse(k + Vector2(0, 4), 62.0, 42.0, 22), Color("#d5c49b", 0.8), CLEAR))
	_house(out, k + Vector2(-42, 16), 14.0, 10.0, ROOF)
	_house(out, k + Vector2(-24, 28), 14.0, 10.0, ROOF_DARK)
	_house(out, k + Vector2(2, 30), 15.0, 10.0, ROOF)
	_house(out, k + Vector2(28, 26), 14.0, 10.0, ROOF_DARK)
	_house(out, k + Vector2(44, 12), 13.0, 10.0, ROOF)
	_house(out, k + Vector2(-46, 0), 13.0, 10.0, ROOF_DARK)
	# City wall and south gate.
	_ring(out, k + Vector2(0, 6), 58.0, 36.0, 4.5, 30, STONE, INK)
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-6, 43), k + Vector2(-6, 36), k + Vector2(0, 31), k + Vector2(6, 36), k + Vector2(6, 43)]), Color("#5d4227"), INK, 1.6))
	# Castle: side towers with pointed roofs.
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-34, -6), k + Vector2(-22, -6), k + Vector2(-22, 14), k + Vector2(-34, 14)]), Color("#e2d2ae"), INK, 2.0))
	out.append(_sh_poly(PackedVector2Array([k + Vector2(22, -6), k + Vector2(34, -6), k + Vector2(34, 14), k + Vector2(22, 14)]), Color("#e2d2ae"), INK, 2.0))
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-37, -6), k + Vector2(-28, -27), k + Vector2(-19, -6)]), ROOF, INK, 1.9))
	out.append(_sh_poly(PackedVector2Array([k + Vector2(19, -6), k + Vector2(28, -25), k + Vector2(37, -6)]), ROOF_DARK, INK, 1.9))
	# Central keep with battlements.
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-20, -16), k + Vector2(20, -16), k + Vector2(20, 10), k + Vector2(-20, 10)]), Color("#e9dab8"), INK, 2.2))
	for i in 5:
		var bx := -20.0 + float(i) * 8.6
		out.append(_sh_poly(PackedVector2Array([k + Vector2(bx, -21), k + Vector2(bx + 4.6, -21), k + Vector2(bx + 4.6, -16), k + Vector2(bx, -16)]), Color("#e9dab8"), INK, 1.5))
	# High tower and pointed roof.
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-9, -40), k + Vector2(9, -40), k + Vector2(9, -16), k + Vector2(-9, -16)]), Color("#eddcb8"), INK, 2.1))
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-12, -40), k + Vector2(0, -62), k + Vector2(12, -40)]), ROOF, INK, 2.1))
	# Pennants.
	out.append(_sh_line(k + Vector2(0, -62), k + Vector2(0, -74), INK, 1.8))
	out.append(_sh_poly(PackedVector2Array([k + Vector2(0, -74), k + Vector2(13, -70), k + Vector2(0, -66)]), PIN, INK, 1.4))
	out.append(_sh_line(k + Vector2(-28, -27), k + Vector2(-28, -36), INK, 1.6))
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-28, -36), k + Vector2(-19, -33), k + Vector2(-28, -30)]), PIN, CLEAR))
	# Gate and lit windows on the keep.
	out.append(_sh_poly(PackedVector2Array([k + Vector2(-5, 10), k + Vector2(-5, 2), k + Vector2(0, -3), k + Vector2(5, 2), k + Vector2(5, 10)]), Color("#6f4c2b"), INK, 1.5))
	for wx in [-14.0, 8.0]:
		out.append(_sh_poly(PackedVector2Array([k + Vector2(wx, -8), k + Vector2(wx + 6, -8), k + Vector2(wx + 6, 0), k + Vector2(wx, 0)]), Color("#f0d27a"), INK, 1.2))
	return out


# ---------------------------------------------------------------- overlays

func _text_centered(fnt: Font, pos: Vector2, text: String, fsize: int, fill: Color, outline_col: Color, outline_w: int) -> void:
	var w := fnt.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
	var asc := fnt.get_ascent(fsize)
	var desc := fnt.get_descent(fsize)
	var base := pos + Vector2(-w * 0.5, (asc - desc) * 0.5)
	if outline_w > 0:
		draw_string_outline(fnt, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, outline_w, outline_col)
	draw_string(fnt, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, fill)


func _draw_label(place: Dictionary) -> void:
	if _font_speech == null:
		return
	var at: Vector2 = _place_at[place["id"]]
	var dy := float(LABEL_DY.get(place["id"], 56.0))
	_draw_ribbon(at + Vector2(0.0, dy), String(place["label"]), NAME_SIZE, _font_speech)


func _draw_ribbon(center: Vector2, text: String, fsize: int, fnt: Font) -> void:
	var tw := fnt.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
	var hw := tw * 0.5 + 14.0
	var hh := 14.0
	var tail := 15.0
	var notch := 6.5
	for side in [-1.0, 1.0]:
		var s: float = float(side)
		var fold_x := s * hw
		var tip_x := s * (hw + tail)
		var pts := PackedVector2Array([
			center + Vector2(fold_x, -hh + 1.0),
			center + Vector2(tip_x, -hh - 2.5),
			center + Vector2(tip_x - s * notch, 0.0),
			center + Vector2(tip_x, hh + 2.5),
			center + Vector2(fold_x, hh - 1.0),
		])
		draw_colored_polygon(pts, PAPER_DARK)
		var loop := PackedVector2Array(pts)
		loop.append(pts[0])
		draw_polyline(loop, INK, 1.9, true)
	var band := Rect2(center.x - hw, center.y - hh, hw * 2.0, hh * 2.0)
	draw_rect(band, PAPER_LIGHT)
	draw_rect(band, INK, false, 2.2, true)
	for side in [-1.0, 1.0]:
		var s: float = float(side)
		var fold_x := s * hw
		var tri := PackedVector2Array([
			center + Vector2(fold_x, hh),
			center + Vector2(fold_x - s * 8.0, hh),
			center + Vector2(fold_x, hh + 7.0),
		])
		draw_colored_polygon(tri, Color("#b0915b"))
	_text_centered(fnt, center + Vector2(0.0, 0.5), text, fsize, INK_DARK, PAPER_LIGHT, NAME_OUTLINE)


func _draw_title(center: Vector2) -> void:
	if _font_speech == null:
		return
	var text := "THE KINGDOM"
	var fsize := 30
	var tw := _font_speech.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
	var hw := tw * 0.5 + 22.0
	var hh := 19.0
	var tail := 26.0
	var notch := 10.0
	for side in [-1.0, 1.0]:
		var s: float = float(side)
		var fold_x := s * hw
		var tip_x := s * (hw + tail)
		var pts := PackedVector2Array([
			center + Vector2(fold_x, -hh + 1.5),
			center + Vector2(tip_x, -hh - 4.0),
			center + Vector2(tip_x - s * notch, 0.0),
			center + Vector2(tip_x, hh + 4.0),
			center + Vector2(fold_x, hh - 1.5),
		])
		draw_colored_polygon(pts, PAPER_DARK)
		var loop := PackedVector2Array(pts)
		loop.append(pts[0])
		draw_polyline(loop, INK, 2.4, true)
	var band := Rect2(center.x - hw, center.y - hh, hw * 2.0, hh * 2.0)
	draw_rect(band, PAPER_LIGHT)
	draw_rect(band, INK, false, 2.8, true)
	draw_rect(Rect2(center.x - hw + 4.5, center.y - hh + 4.5, hw * 2.0 - 9.0, hh * 2.0 - 9.0), Color(INK.r, INK.g, INK.b, 0.55), false, 1.2, true)
	for side in [-1.0, 1.0]:
		var s: float = float(side)
		var fold_x := s * hw
		var tri := PackedVector2Array([
			center + Vector2(fold_x, hh),
			center + Vector2(fold_x - s * 11.0, hh),
			center + Vector2(fold_x, hh + 9.0),
		])
		draw_colored_polygon(tri, Color("#b0915b"))
	_text_centered(_font_speech, center + Vector2(0.0, 0.5), text, fsize, INK_DARK, PAPER_LIGHT, 7)


func _draw_cloud(place: Dictionary) -> void:
	var pts: PackedVector2Array = _clouds[place["id"]]
	draw_colored_polygon(pts, Color(PAPER_LIGHT.r, PAPER_LIGHT.g, PAPER_LIGHT.b, 0.95))
	var loop := PackedVector2Array(pts)
	loop.append(pts[0])
	draw_polyline(loop, PENCIL, 2.0, true)
	var c: Vector2 = _place_at[place["id"]] + Vector2(0.0, -10.0)
	var curl := Color(PENCIL.r, PENCIL.g, PENCIL.b, 0.85)
	draw_arc(c + Vector2(-18.0, 2.0), 8.0, PI * 1.05, PI * 1.85, 8, curl, 1.5, true)
	draw_arc(c + Vector2(15.0, -3.0), 7.0, PI * 0.15, PI * 0.95, 8, curl, 1.5, true)
	if _font_sound != null:
		_text_centered(_font_sound, c + Vector2(0.0, 1.0), "?", 30, Color("#7a6b55"), PAPER_LIGHT, 5)


func _draw_pin(place: Dictionary) -> void:
	var at: Vector2 = _place_at[place["id"]]
	var base_dy := float(PIN_DY.get(place["id"], -48.0))
	var bob := absf(sin(_time * 2.6)) * 7.0
	var tip := at + Vector2(0.0, base_dy - bob)
	var shadow_c := at + Vector2(0.0, base_dy + 3.0)
	draw_colored_polygon(_ellipse(shadow_c, 8.0, 2.8, 12), Color(0.23, 0.15, 0.09, 0.28))
	var head_c := tip + Vector2(0.0, -19.0)
	var pts := PackedVector2Array([tip])
	var a0 := deg_to_rad(146.6)
	var a1 := deg_to_rad(393.4)
	var n := 16
	for i in n + 1:
		var a := lerpf(a0, a1, float(i) / float(n))
		pts.append(head_c + Vector2(cos(a), sin(a)) * 10.5)
	draw_colored_polygon(pts, PIN)
	var loop := PackedVector2Array(pts)
	loop.append(pts[0])
	draw_polyline(loop, PIN_DARK, 2.0, true)
	draw_circle(head_c + Vector2(-3.4, -3.2), 3.0, Color(1.0, 1.0, 1.0, 0.55))


func _cp(x: float, y: float, right: bool, bottom: bool) -> Vector2:
	return Vector2(DESIGN - x if right else x, DESIGN - y if bottom else y)


func _mirror_arc(c: Vector2, r: float, a0: float, a1: float, n: int, right: bool, bottom: bool) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n + 1:
		var a := lerpf(a0, a1, float(i) / float(n))
		out.append(_cp(c.x + cos(a) * r, c.y + sin(a) * r, right, bottom))
	return out


func _draw_border() -> void:
	draw_rect(Rect2(14.0, 14.0, DESIGN - 28.0, DESIGN - 28.0), INK, false, 3.0, true)
	draw_rect(Rect2(24.0, 24.0, DESIGN - 48.0, DESIGN - 48.0), Color(INK.r, INK.g, INK.b, 0.9), false, 1.5, true)
	for corner in 4:
		_draw_corner(corner)


func _draw_corner(corner: int) -> void:
	var right := corner == 1 or corner == 2
	var bottom := corner == 2 or corner == 3
	var c1 := Vector2(54.0, 54.0)
	draw_polyline(_mirror_arc(c1, 24.0, PI, PI * 1.5, 14, right, bottom), INK, 1.8, true)
	draw_polyline(_mirror_arc(c1, 13.0, PI, PI * 1.5, 10, right, bottom), INK, 1.5, true)
	# Scroll curls hooked onto the ends of the big arc.
	draw_polyline(_mirror_arc(Vector2(31.0, 62.0), 5.0, -PI * 0.4, PI * 1.1, 12, right, bottom), INK, 1.5, true)
	draw_polyline(_mirror_arc(Vector2(62.0, 31.0), 5.0, PI * 0.4, PI * 1.9, 12, right, bottom), INK, 1.5, true)
	for i in 4:
		var d := 46.0 + float(i) * 11.0
		draw_circle(_cp(d, d, right, bottom), 3.0 - float(i) * 0.55, INK)
	draw_circle(_cp(30.0, 54.0, right, bottom), 2.6, INK)
	draw_circle(_cp(54.0, 30.0, right, bottom), 2.6, INK)
	draw_circle(_cp(41.0, 54.0, right, bottom), 1.9, INK)
	draw_circle(_cp(54.0, 41.0, right, bottom), 1.9, INK)


func _draw_compass(c: Vector2) -> void:
	draw_circle(c, 44.0, Color(PAPER.r, PAPER.g, PAPER.b, 0.6))
	var ring := 38.0
	draw_arc(c, ring, 0.0, TAU, 48, INK, 2.2, true)
	draw_arc(c, ring - 8.0, 0.0, TAU, 40, Color(INK.r, INK.g, INK.b, 0.8), 1.3, true)
	for i in 16:
		var a := TAU * float(i) / 16.0
		var d := Vector2(cos(a), sin(a))
		draw_line(c + d * (ring - 8.0), c + d * ring, INK, 1.3, true)
	# Four diagonal points.
	for i in 4:
		var a := PI * 0.25 + PI * 0.5 * float(i)
		var d := Vector2(cos(a), sin(a))
		var p := Vector2(-d.y, d.x)
		var tip := c + d * 27.0
		draw_colored_polygon(PackedVector2Array([tip, c + p * 5.0, c]), ROOF_DARK)
		draw_colored_polygon(PackedVector2Array([tip, c, c - p * 5.0]), ROOF)
		draw_polyline(PackedVector2Array([tip, c + p * 5.0, c - p * 5.0, tip]), INK, 1.3, true)
	# Four cardinal points, two-tone.
	for i in 4:
		var a := -PI * 0.5 + PI * 0.5 * float(i)
		var d := Vector2(cos(a), sin(a))
		var p := Vector2(-d.y, d.x)
		var tip := c + d * 47.0
		var back := c - d * 9.0
		var l := c + p * 6.5
		var r := c - p * 6.5
		draw_colored_polygon(PackedVector2Array([tip, l, back]), PAPER_LIGHT)
		draw_colored_polygon(PackedVector2Array([tip, back, r]), INK_DARK)
		draw_polyline(PackedVector2Array([tip, l, back, r, tip]), INK, 1.4, true)
	draw_circle(c, 5.0, PAPER_LIGHT)
	draw_arc(c, 5.0, 0.0, TAU, 20, INK, 1.8, true)
	draw_circle(c, 2.0, INK_DARK)
	if _font_speech != null:
		_text_centered(_font_speech, c + Vector2(0.0, -47.0 - 16.0), "N", NAME_SIZE, INK_DARK, PAPER_LIGHT, NAME_OUTLINE)
