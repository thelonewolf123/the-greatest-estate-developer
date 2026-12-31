class_name ValleyMap
extends Control
## The valley as a hand-inked parchment map: ochre paper, watercolour washes
## from the real terrain, ink contours, mountains, trees, roads and places.
## World metres map onto the control with point(); north (-z) is up.

const HALF := 600.0
const TEX_SIZE := 900
const GRID := 180
const PAPER_RES := 360
const NOISE_RES := 96
const ROAD_GRID := 451
const ROAD_LEVEL := 2.6

const FONT_SPEECH := "res://assets/fonts/ComicRelief-Bold.ttf"
const TITLE := "FRONTERA VALLEY"

const PAPER_COLOR := Color("#e9d8ae")
const PAPER_EDGE := Color("#b98f52")
const INK := Color("#3a2616")
const CONTOUR_INK := Color("#7a5a36")
const BANK_INK := Color("#6e4b2a")
const ROAD_INK := Color("#6b4a2a")
const ROAD_PALE := Color("#f2e6c4")

const WATER_WASH := Color("#8fbfc6")
const GRASS_WASH := Color("#c3cf8b")
const WOODS_WASH := Color("#93ab69")
const HIGH_WASH := Color("#d3b987")
const SNOW_WASH := Color("#f4efe2")

const CONTOURS := [20.0, 45.0, 75.0, 105.0, 140.0]
const HIGH_LEVEL := 45.0
const MOUNTAIN_LEVEL := 55.0
const TREE_CELLS := 28
const MOUNTAIN_CELLS := 16

const WASH_R := [143, 195, 147, 211, 244]
const WASH_G := [191, 207, 171, 185, 239]
const WASH_B := [198, 139, 105, 135, 226]

const HAIR_COLOR := Color("#633630")
const PIN_COLOR := Color("#cf3a2e")
const PIN_EDGE := Color("#6f1d15")


class MarkerLayer extends Control:
	var host: ValleyMap = null

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		if host != null and is_instance_valid(host):
			host._draw_markers(self)


var _paper_tex: ImageTexture
var _font: Font

var _hg := PackedFloat32Array()
var _bg := PackedByteArray()
var _road_d := PackedFloat32Array()
var _water_level := -1.2

var _contours_uv: Array[PackedVector2Array] = []
var _bank_uv := PackedVector2Array()
var _roads_uv := PackedVector2Array()
var _contours_px: Array[PackedVector2Array] = []
var _bank_px := PackedVector2Array()
var _roads_px := PackedVector2Array()

var _mountains: Array[Dictionary] = []
var _trees: Array[Dictionary] = []
var _places: Array[Dictionary] = []
var _labels: Array[Dictionary] = []

var _overlay: MarkerLayer
var _player_at := Vector2.ZERO
var _player_yaw := 0.0
var _player_on := false
var _goal_at := Vector2.ZERO
var _goal_on := false
var _bob := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(FONT_SPEECH)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	if _font == null:
		_font = load(FONT_SPEECH)
	_overlay = MarkerLayer.new()
	_overlay.host = self
	add_child(_overlay)
	_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_rebuild_px()
	queue_redraw()


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED and is_inside_tree():
		_rebuild_px()
		queue_redraw()
		if is_instance_valid(_overlay):
			_overlay.queue_redraw()


func _process(delta: float) -> void:
	if not _goal_on:
		return
	_bob += delta
	if is_instance_valid(_overlay):
		_overlay.queue_redraw()


## Maps world metres (x, z) to this control's pixels; north (-z) is up.
func point(x: float, z: float) -> Vector2:
	var u := clampf((x + HALF) / (HALF * 2.0), 0.0, 1.0)
	var v := clampf((z + HALF) / (HALF * 2.0), 0.0, 1.0)
	return Vector2(u * size.x, v * size.y)


## Re-reads Game.world and Data.places and rebuilds the map picture and inks.
func refresh() -> void:
	_read_places()
	_sample_terrain()
	_load_roads()
	_build_paper()
	_build_lines()
	_scatter()
	_rebuild_px()
	queue_redraw()


## Places the player marker at world (x, z), looking along `yaw` (0 = north).
func set_player(at: Vector2, yaw: float) -> void:
	_player_at = at
	_player_yaw = yaw
	_player_on = true
	if is_instance_valid(_overlay):
		_overlay.queue_redraw()


## Shows or hides the red goal pin at world (x, z).
func set_goal(at: Vector2, on: bool) -> void:
	if on and not _goal_on:
		_bob = 0.0
	_goal_at = at
	_goal_on = on
	if is_instance_valid(_overlay):
		_overlay.queue_redraw()


# --- data ---------------------------------------------------------------------

func _read_places() -> void:
	_places.clear()
	var order := 0
	for key in Data.places:
		order += 1
		var entry = Data.places[key]
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		if entry.has("label") and entry["label"] == null:
			continue
		var at = entry.get("at", [])
		if typeof(at) != TYPE_ARRAY or at.size() < 2:
			continue
		var title := str(entry.get("name", str(key)))
		var kind := _icon_kind(str(key), title)
		_places.append({
			"key": str(key),
			"text": title,
			"kind": kind,
			"at": Vector2(float(at[0]), float(at[1])),
			"imp": _importance(str(key), title, kind),
			"order": order,
		})


func _icon_kind(key: String, title: String) -> String:
	var kl := key.to_lower()
	var nl := title.to_lower()
	if "manor" in kl or "manor" in nl:
		return "manor"
	if "windmill" in kl or "windmill" in nl or "mill" in kl or "mill" in nl:
		return "windmill"
	if "mine" in kl or "mine" in nl:
		return "mine"
	if "tent" in kl or "tent" in nl or "camp" in kl or "camp" in nl:
		return "tent"
	if "town" in kl or "town" in nl or "village" in kl or "village" in nl:
		return "houses"
	return "flag"


func _importance(key: String, title: String, kind: String) -> int:
	var kl := key.to_lower()
	var nl := title.to_lower()
	if "manor" in kl or "manor" in nl:
		return 100
	if kl == "spawn" or "frontera" in nl:
		return 95
	if kind == "mine":
		return 85
	if kind == "houses" or kind == "tent" or kind == "windmill":
		return 75
	if kl == "pub":
		return 65
	if "lake" in nl or "peak" in nl or "mountain" in nl or "pass" in nl \
			or "gorge" in nl or "swamp" in nl or "river" in nl:
		return 55
	return 40


func _sort_places(a: Dictionary, b: Dictionary) -> bool:
	if int(a["imp"]) != int(b["imp"]):
		return int(a["imp"]) > int(b["imp"])
	return int(a["order"]) < int(b["order"])


func _sample_terrain() -> void:
	_hg.resize(GRID * GRID)
	_bg.resize(GRID * GRID)
	_water_level = -1.2
	var world: World = null
	if is_instance_valid(Game.world) and Game.world is World:
		world = Game.world
	if world == null or world.heights.is_empty() or world.biome_data.is_empty():
		_hg.fill(0.0)
		_bg.fill(2)
		return
	_water_level = world.water_level
	var hs: PackedFloat32Array = world.heights
	var bs: PackedByteArray = world.biome_data
	var wsize: int = world.size
	var wstep: float = world.step
	var whalf: float = world.half
	if wsize < 2 or hs.size() < wsize * wsize or bs.size() < wsize * wsize:
		_hg.fill(0.0)
		_bg.fill(2)
		return
	var inv := (HALF * 2.0) / float(GRID - 1)
	for j in GRID:
		var z := -HALF + float(j) * inv
		var fz := clampf((z + whalf) / wstep, 0.0, float(wsize - 1))
		var iz := int(fz)
		var tz := fz - float(iz)
		var iz1 := mini(iz + 1, wsize - 1)
		var bz := clampi(roundi(fz), 0, wsize - 1)
		var row0 := iz * wsize
		var row1 := iz1 * wsize
		var brow := bz * wsize
		var out_row := j * GRID
		for i in GRID:
			var x := -HALF + float(i) * inv
			var fx := clampf((x + whalf) / wstep, 0.0, float(wsize - 1))
			var ix := int(fx)
			var tx := fx - float(ix)
			var ix1 := mini(ix + 1, wsize - 1)
			var h00 := hs[row0 + ix]
			var h10 := hs[row0 + ix1]
			var h01 := hs[row1 + ix]
			var h11 := hs[row1 + ix1]
			var htop := h00 + (h10 - h00) * tx
			var hbot := h01 + (h11 - h01) * tx
			_hg[out_row + i] = htop + (hbot - htop) * tz
			_bg[out_row + i] = bs[brow + clampi(roundi(fx), 0, wsize - 1)]


func _load_roads() -> void:
	_road_d.resize(ROAD_GRID * ROAD_GRID)
	_road_d.fill(7.97)
	var tex := World.roads()
	if tex == null:
		return
	var img := tex.get_image()
	if img == null:
		return
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_L8)
	img.resize(ROAD_GRID, ROAD_GRID, Image.INTERPOLATE_BILINEAR)
	var bytes := img.get_data()
	var n := mini(bytes.size(), _road_d.size())
	for k in n:
		_road_d[k] = float(bytes[k]) / 32.0


func _road_at(u: float, v: float) -> float:
	if _road_d.is_empty():
		return 99.0
	var i := clampi(roundi(u * float(ROAD_GRID - 1)), 0, ROAD_GRID - 1)
	var j := clampi(roundi(v * float(ROAD_GRID - 1)), 0, ROAD_GRID - 1)
	return _road_d[j * ROAD_GRID + i]


# --- paper picture ------------------------------------------------------------

func _hash01(a: int, b: int, salt: int = 0) -> float:
	var h := (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
	h = absi(h)
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF
	h = h ^ (h >> 16)
	return float(h & 0xFFFF) / 65535.0


func _noise_val(u: float, v: float, phase: float) -> float:
	var a := sin(u * 7.3 + v * 4.1 + phase) * 0.5 + 0.5
	var b := sin(v * 9.7 - u * 3.3 + phase * 1.7) * 0.5 + 0.5
	var c := sin((u + v) * 13.1 + phase * 0.6) * 0.5 + 0.5
	return clampf(a * 0.45 + b * 0.35 + c * 0.2, 0.0, 1.0)


func _build_paper() -> void:
	# Wash colours per sampled cell.
	var cells := GRID * GRID
	var cats := PackedByteArray()
	cats.resize(cells)
	for j in GRID:
		for i in GRID:
			var idx := j * GRID + i
			var h := _hg[idx]
			var b := _bg[idx]
			var cat := 1
			if h < _water_level:
				cat = 0
			elif h >= float(CONTOURS[4]):
				cat = 4
			elif h >= HIGH_LEVEL or b == 4 or b == 5:
				cat = 3
			elif b == 3:
				cat = 2
			cats[idx] = cat
	var wd := PackedByteArray()
	wd.resize(cells * 4)
	for j in GRID:
		for i in GRID:
			var idx := j * GRID + i
			var cat := cats[idx]
			var tone := 0.96 + 0.08 * _hash01(i, j, 11)
			if (i > 0 and cats[idx - 1] != cat) or (i < GRID - 1 and cats[idx + 1] != cat) \
					or (j > 0 and cats[idx - GRID] != cat) or (j < GRID - 1 and cats[idx + GRID] != cat):
				tone *= 0.94
			var k4 := idx * 4
			wd[k4] = clampi(int(float(WASH_R[cat]) * tone), 0, 255)
			wd[k4 + 1] = clampi(int(float(WASH_G[cat]) * tone), 0, 255)
			wd[k4 + 2] = clampi(int(float(WASH_B[cat]) * tone), 0, 255)
			wd[k4 + 3] = 210
	var wash := Image.create_from_data(GRID, GRID, false, Image.FORMAT_RGBA8, wd)
	wash.resize(PAPER_RES, PAPER_RES, Image.INTERPOLATE_BILINEAR)
	var wbytes := wash.get_data()

	# Low-frequency fields: blotches, torn edge, grain.
	var nb := PackedByteArray()
	nb.resize(NOISE_RES * NOISE_RES * 4)
	for j in NOISE_RES:
		for i in NOISE_RES:
			var u := (float(i) + 0.5) / float(NOISE_RES)
			var v := (float(j) + 0.5) / float(NOISE_RES)
			var k4 := (j * NOISE_RES + i) * 4
			nb[k4] = int(_noise_val(u, v, 1.3) * 255.0)
			nb[k4 + 1] = int(_noise_val(u, v, 5.7) * 255.0)
			nb[k4 + 2] = int(_noise_val(u, v, 9.1) * 255.0)
			nb[k4 + 3] = 255
	var nimg := Image.create_from_data(NOISE_RES, NOISE_RES, false, Image.FORMAT_RGBA8, nb)
	nimg.resize(PAPER_RES, PAPER_RES, Image.INTERPOLATE_BILINEAR)
	var nbytes := nimg.get_data()

	# Paper: ochre with darker blotched edges and a ragged, torn alpha edge.
	var pd := PackedByteArray()
	pd.resize(PAPER_RES * PAPER_RES * 4)
	for j in PAPER_RES:
		var v := (float(j) + 0.5) / float(PAPER_RES)
		var dv := minf(v, 1.0 - v) * float(TEX_SIZE)
		for i in PAPER_RES:
			var u := (float(i) + 0.5) / float(PAPER_RES)
			var k4 := (j * PAPER_RES + i) * 4
			var blot := float(nbytes[k4]) / 255.0
			var tear := float(nbytes[k4 + 1]) / 255.0
			var grain := float(nbytes[k4 + 2]) / 255.0
			var d := minf(dv, minf(u, 1.0 - u) * float(TEX_SIZE))
			var cut := 4.0 + 12.0 * tear
			var af := clampf((d - (cut - 2.2)) / 4.4, 0.0, 1.0)
			af = af * af * (3.0 - 2.0 * af)
			var edge := 1.0 - clampf(d / 90.0, 0.0, 1.0)
			edge = edge * edge * 0.65 + edge * 0.35
			var dm := clampf(edge * (0.30 + 0.90 * blot), 0.0, 0.92)
			var tone := 0.96 + 0.08 * (blot - 0.5) + 0.05 * (grain - 0.5)
			var r := 233.0 * tone
			var g := 216.0 * tone
			var bl := 174.0 * tone
			r += (185.0 - r) * dm
			g += (143.0 - g) * dm
			bl += (82.0 - bl) * dm
			pd[k4] = clampi(int(r), 0, 255)
			pd[k4 + 1] = clampi(int(g), 0, 255)
			pd[k4 + 2] = clampi(int(bl), 0, 255)
			pd[k4 + 3] = clampi(int(af * 255.0), 0, 255)

	# Lay the washes over the paper, letting the paper grain show through, then
	# stain the outer edge with darker ochre blotches.
	var out := PackedByteArray()
	out.resize(PAPER_RES * PAPER_RES * 4)
	for j in PAPER_RES:
		var v := (float(j) + 0.5) / float(PAPER_RES)
		var dv := minf(v, 1.0 - v) * float(TEX_SIZE)
		for i in PAPER_RES:
			var u := (float(i) + 0.5) / float(PAPER_RES)
			var k4 := (j * PAPER_RES + i) * 4
			var pa := int(pd[k4 + 3])
			if pa == 0:
				out[k4] = pd[k4]
				out[k4 + 1] = pd[k4 + 1]
				out[k4 + 2] = pd[k4 + 2]
				out[k4 + 3] = 0
				continue
			var t := int(wbytes[k4 + 3])
			if pa < 255:
				t = (t * pa) / 255
			var inv := 255 - t
			var blot := float(nbytes[k4]) / 255.0
			var grain := float(nbytes[k4 + 2]) / 255.0
			var tone := 0.97 + 0.07 * (blot - 0.5) + 0.04 * (grain - 0.5)
			var r := float((int(pd[k4]) * inv + int(wbytes[k4]) * t) / 255) * tone
			var g := float((int(pd[k4 + 1]) * inv + int(wbytes[k4 + 1]) * t) / 255) * tone
			var bl := float((int(pd[k4 + 2]) * inv + int(wbytes[k4 + 2]) * t) / 255) * tone
			var d := minf(dv, minf(u, 1.0 - u) * float(TEX_SIZE))
			if d < 120.0:
				var edge := clampf(1.0 - (d + (0.5 - blot) * 50.0) / 105.0, 0.0, 1.0)
				var dm := clampf(edge * (0.30 + 0.70 * blot) * 1.15, 0.0, 0.85)
				r += (185.0 - r) * dm
				g += (143.0 - g) * dm
				bl += (82.0 - bl) * dm
			out[k4] = clampi(int(r), 0, 255)
			out[k4 + 1] = clampi(int(g), 0, 255)
			out[k4 + 2] = clampi(int(bl), 0, 255)
			out[k4 + 3] = pa
	var img := Image.create_from_data(PAPER_RES, PAPER_RES, false, Image.FORMAT_RGBA8, out)
	img.resize(TEX_SIZE, TEX_SIZE, Image.INTERPOLATE_BILINEAR)
	_paper_tex = ImageTexture.create_from_image(img)


# --- lines and scatter --------------------------------------------------------

func _march(vals: PackedFloat32Array, n: int, level: float) -> PackedVector2Array:
	var segs := PackedVector2Array()
	if n < 2 or vals.size() < n * n:
		return segs
	var inv := 1.0 / float(n - 1)
	for j in n - 1:
		var row := j * n
		for i in n - 1:
			var a := vals[row + i]
			var b := vals[row + i + 1]
			var c := vals[row + n + i + 1]
			var d := vals[row + n + i]
			var lo := minf(minf(a, b), minf(c, d))
			var hi := maxf(maxf(a, b), maxf(c, d))
			if level < lo or level > hi:
				continue
			var pts: Array[Vector2] = []
			if (a >= level) != (b >= level):
				var t := (level - a) / (b - a)
				pts.append(Vector2(float(i) + t, float(j)))
			if (b >= level) != (c >= level):
				var t := (level - b) / (c - b)
				pts.append(Vector2(float(i + 1), float(j) + t))
			if (d >= level) != (c >= level):
				var t := (level - d) / (c - d)
				pts.append(Vector2(float(i) + t, float(j + 1)))
			if (a >= level) != (d >= level):
				var t := (level - a) / (d - a)
				pts.append(Vector2(float(i), float(j) + t))
			if pts.size() == 2:
				segs.append(Vector2(pts[0].x * inv, pts[0].y * inv))
				segs.append(Vector2(pts[1].x * inv, pts[1].y * inv))
			elif pts.size() == 4:
				segs.append(Vector2(pts[0].x * inv, pts[0].y * inv))
				segs.append(Vector2(pts[1].x * inv, pts[1].y * inv))
				segs.append(Vector2(pts[2].x * inv, pts[2].y * inv))
				segs.append(Vector2(pts[3].x * inv, pts[3].y * inv))
	return segs


func _build_lines() -> void:
	_contours_uv.clear()
	for level in CONTOURS:
		_contours_uv.append(_march(_hg, GRID, float(level)))
	_bank_uv = _march(_hg, GRID, _water_level)
	_roads_uv = _march(_road_d, ROAD_GRID, ROAD_LEVEL)


func _scatter() -> void:
	_mountains.clear()
	_trees.clear()
	if _hg.size() < GRID * GRID:
		return
	# Round trees where the ground is wooded.
	for cy in TREE_CELLS:
		for cx in TREE_CELLS:
			var r1 := _hash01(cx, cy, 31)
			var r2 := _hash01(cx, cy, 37)
			var r3 := _hash01(cx, cy, 41)
			var u := (float(cx) + 0.18 + 0.64 * r1) / float(TREE_CELLS)
			var v := (float(cy) + 0.18 + 0.64 * r2) / float(TREE_CELLS)
			var gi := clampi(roundi(u * float(GRID - 1)), 0, GRID - 1)
			var gj := clampi(roundi(v * float(GRID - 1)), 0, GRID - 1)
			var h := _hg[gj * GRID + gi]
			if _bg[gj * GRID + gi] != 3:
				continue
			if h <= _water_level + 0.8 or h >= MOUNTAIN_LEVEL:
				continue
			if _road_at(u, v) < 3.2:
				continue
			_trees.append({"uv": Vector2(u, v), "s": 0.82 + 0.5 * r3, "shade": _hash01(cx, cy, 43)})
	# Inked mountains on the high ground.
	for cy in MOUNTAIN_CELLS:
		for cx in MOUNTAIN_CELLS:
			var r1 := _hash01(cx, cy, 61)
			var r2 := _hash01(cx, cy, 67)
			var u := (float(cx) + 0.16 + 0.68 * r1) / float(MOUNTAIN_CELLS)
			var v := (float(cy) + 0.16 + 0.68 * r2) / float(MOUNTAIN_CELLS)
			var gi := clampi(roundi(u * float(GRID - 1)), 0, GRID - 1)
			var gj := clampi(roundi(v * float(GRID - 1)), 0, GRID - 1)
			var h := _hg[gj * GRID + gi]
			if h < MOUNTAIN_LEVEL or h <= _water_level:
				continue
			if _road_at(u, v) < 4.0:
				continue
			var s := clampf(0.72 + (h - MOUNTAIN_LEVEL) / 110.0, 0.72, 1.5)
			_mountains.append({
				"uv": Vector2(u, v),
				"s": s,
				"tilt": _hash01(cx, cy, 71) * 2.0 - 1.0,
				"double": _hash01(cx, cy, 73) > 0.55,
				"hatch": _hash01(cx, cy, 79),
			})


# --- pixel caches and label placement -----------------------------------------

func _scale() -> float:
	return minf(size.x, size.y) / 860.0


func _to_px(uv: Vector2) -> Vector2:
	return Vector2(uv.x * size.x, uv.y * size.y)


func _to_px_arr(src: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	out.resize(src.size())
	for i in src.size():
		out[i] = Vector2(src[i].x * size.x, src[i].y * size.y)
	return out


func _rebuild_px() -> void:
	_contours_px.clear()
	if size.x <= 0.0 or size.y <= 0.0:
		return
	for segs in _contours_uv:
		_contours_px.append(_to_px_arr(segs))
	_bank_px = _to_px_arr(_bank_uv)
	_roads_px = _to_px_arr(_roads_uv)
	_layout_labels()


func _layout_labels() -> void:
	_labels.clear()
	if _font == null or size.x <= 0.0 or size.y <= 0.0:
		return
	var k := _scale()
	var fs := maxi(8, int(round(15.0 * k)))
	var asc := _font.get_ascent(fs)
	var th := _font.get_height(fs)
	var outline := maxi(3, int(round(5.0 * k)))
	var pad := 2.5 * k
	var margin := 22.0 * k
	var inner := Rect2(Vector2(margin, margin), size - Vector2(margin, margin) * 2.0)
	var obstacles: Array[Rect2] = []
	obstacles.append(_ribbon_rect(k))
	obstacles.append(_compass_rect(k))
	for pl in _places:
		var p := point(pl["at"].x, pl["at"].y)
		obstacles.append(Rect2(p - Vector2(15.0, 18.0) * k, Vector2(30.0, 33.0) * k))
	var items: Array = _places.duplicate()
	items.sort_custom(_sort_places)
	for pl in items:
		var txt: String = str(pl["text"])
		var ts := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var tw := ts.x
		var p := point(pl["at"].x, pl["at"].y)
		var gap := 4.0 * k
		var hw := 15.0 * k
		var hh := 17.0 * k
		var cands: Array[Rect2] = [
			Rect2(p.x + hw + gap, p.y - th * 0.5, tw, th),
			Rect2(p.x - hw - gap - tw, p.y - th * 0.5, tw, th),
			Rect2(p.x - tw * 0.5, p.y - hh - gap - th, tw, th),
			Rect2(p.x - tw * 0.5, p.y + 14.0 * k + gap, tw, th),
		]
		var chosen := -1
		for ci in 4:
			var rect: Rect2 = cands[ci]
			if not inner.encloses(rect):
				continue
			var probe := rect.grow(pad)
			var hit := false
			for ob in obstacles:
				if ob.intersects(probe):
					hit = true
					break
			if not hit:
				chosen = ci
				break
		if chosen < 0:
			continue
		var used: Rect2 = cands[chosen]
		obstacles.append(used.grow(pad))
		_labels.append({
			"text": txt,
			"pos": Vector2(used.position.x, used.position.y + asc),
			"fs": fs,
			"outline": outline,
		})


func _ribbon_rect(k: float) -> Rect2:
	var fs := int(round(22.0 * k))
	var tw := 280.0 * k
	if _font != null:
		tw = _font.get_string_size(TITLE, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var bw := tw + 62.0 * k
	var bh := 34.0 * k
	var x0 := (size.x - bw) * 0.5
	var y0 := 16.0 * k
	return Rect2(x0 - 22.0 * k, y0 - 2.0 * k, bw + 44.0 * k, bh + 14.0 * k)


func _compass_rect(k: float) -> Rect2:
	var r := 28.0 * k
	var cx := 74.0 * k
	var cy := size.y - 78.0 * k
	return Rect2(cx - r - 12.0 * k, cy - r - 30.0 * k, r * 2.0 + 24.0 * k, r * 2.0 + 42.0 * k)


# --- map drawing --------------------------------------------------------------

func _draw() -> void:
	if size.x <= 0.0 or size.y <= 0.0:
		return
	var k := _scale()
	if _paper_tex != null:
		draw_texture_rect(_paper_tex, Rect2(Vector2.ZERO, size), false)

	if _bank_px.size() >= 2:
		draw_multiline(_bank_px, Color(BANK_INK, 0.85), 1.5 * k, true)
	for segs in _contours_px:
		if segs.size() >= 2:
			draw_multiline(segs, Color(CONTOUR_INK, 0.5), 1.2 * k, true)

	for m in _mountains:
		_draw_mountain(self, m, k)
	for t in _trees:
		_draw_tree(self, t, k)

	if _roads_px.size() >= 2:
		draw_multiline(_roads_px, Color(ROAD_INK, 0.9), 4.6 * k, true)
		draw_multiline(_roads_px, ROAD_PALE, 2.4 * k, true)

	for pl in _places:
		var p := point(pl["at"].x, pl["at"].y)
		match str(pl["kind"]):
			"manor":
				_draw_manor(self, p, k)
			"houses":
				_draw_houses(self, p, k)
			"mine":
				_draw_mine(self, p, k)
			"tent":
				_draw_tent(self, p, k)
			"windmill":
				_draw_windmill(self, p, k)
			_:
				_draw_flag(self, p, k)

	if _font != null:
		for lab in _labels:
			var pos: Vector2 = lab["pos"]
			var fs := int(lab["fs"])
			var ol := int(lab["outline"])
			draw_string_outline(_font, pos, str(lab["text"]), HORIZONTAL_ALIGNMENT_LEFT, -1, fs, ol, PAPER_COLOR)
			draw_string(_font, pos, str(lab["text"]), HORIZONTAL_ALIGNMENT_LEFT, -1, fs, INK)

	_draw_compass(self, k)
	_draw_ribbon(self, k)


func _shape(ci: CanvasItem, pts: PackedVector2Array, fill: Color, edge: Color, lw: float) -> void:
	if pts.size() < 2:
		return
	if fill.a > 0.0 and pts.size() >= 3:
		ci.draw_colored_polygon(pts, fill)
	if lw > 0.0 and edge.a > 0.0:
		var loop := PackedVector2Array(pts)
		loop.append(pts[0])
		ci.draw_polyline(loop, edge, lw, true)


func _draw_mountain(ci: CanvasItem, m: Dictionary, k: float) -> void:
	var pos := _to_px(m["uv"])
	var u: float = float(m["s"]) * k
	var tilt: float = float(m["tilt"])
	var ink := Color("#5a3e22")
	var lw := maxf(1.0, 1.5 * u)
	var peak := pos + Vector2(tilt * 2.4 * u, -12.0 * u)
	var l := pos + Vector2(-11.0 * u, 5.0 * u)
	var r := pos + Vector2(11.0 * u, 5.0 * u)
	_shape(ci, PackedVector2Array([l, peak, r]), Color("#e2d1a7", 0.6), ink, lw)
	if bool(m["double"]):
		var l2 := pos + Vector2(2.0 * u, 5.0 * u)
		var p2 := pos + Vector2(10.0 * u, -5.5 * u)
		var r2 := pos + Vector2(17.5 * u, 5.0 * u)
		_shape(ci, PackedVector2Array([l2, p2, r2]), Color("#e2d1a7", 0.5), ink, lw * 0.9)
	var count := 3 + int(float(m["hatch"]) * 2.0)
	for i in count:
		var t := 0.26 + 0.56 * float(i) / float(maxi(1, count - 1))
		var a := peak.lerp(r, t)
		var ln := (3.4 + 2.4 * (1.0 - t)) * u
		ci.draw_line(a, a + Vector2(-ln * 0.85, ln * 0.85), Color(ink, 0.85), maxf(0.9, 1.05 * k), true)


func _draw_tree(ci: CanvasItem, t: Dictionary, k: float) -> void:
	var pos := _to_px(t["uv"])
	var r: float = float(t["s"]) * 4.1 * k
	var ink := Color("#4b3a24")
	ci.draw_line(pos + Vector2(0.0, r * 0.55), pos + Vector2(0.0, r * 1.5), ink, maxf(1.0, 1.3 * k), true)
	var fill := Color("#86a057").lerp(Color("#77914b"), float(t["shade"]))
	ci.draw_circle(pos, r, fill)
	ci.draw_arc(pos, r, 0.0, TAU, 16, ink, maxf(1.0, 1.3 * k), true)
	ci.draw_arc(pos + Vector2(-r * 0.2, -r * 0.15), r * 0.55, PI * 0.85, PI * 1.55, 8, Color(ink, 0.45), maxf(0.8, 1.0 * k), true)


func _house(ci: CanvasItem, p: Vector2, k: float, scl: float, roof: Color) -> void:
	var ink := INK
	var lw := maxf(1.0, 1.4 * k)
	var wall := Color("#efe0bd")
	var hw := 4.5 * scl * k
	var bh := 6.5 * scl * k
	var body := PackedVector2Array([
		Vector2(p.x - hw, p.y), Vector2(p.x - hw, p.y + bh),
		Vector2(p.x + hw, p.y + bh), Vector2(p.x + hw, p.y)])
	_shape(ci, body, wall, ink, lw)
	var roof_pts := PackedVector2Array([
		Vector2(p.x - hw - 1.6 * scl * k, p.y), Vector2(p.x, p.y - 6.2 * scl * k),
		Vector2(p.x + hw + 1.6 * scl * k, p.y)])
	_shape(ci, roof_pts, roof, ink, lw)
	ci.draw_rect(Rect2(p.x - 1.1 * scl * k, p.y + bh - 3.0 * scl * k, 2.2 * scl * k, 3.0 * scl * k), Color("#5a3a22"))


func _draw_manor(ci: CanvasItem, p: Vector2, k: float) -> void:
	var ink := INK
	var lw := maxf(1.1, 1.5 * k)
	var wall := Color("#ead8ae")
	var roof := Color("#a94b38")
	for sx in [-1.0, 1.0]:
		var tx := p.x + float(sx) * 9.0 * k
		var body := PackedVector2Array([
			Vector2(tx - 3.1 * k, p.y + 11.0 * k), Vector2(tx - 3.1 * k, p.y - 1.5 * k),
			Vector2(tx + 3.1 * k, p.y - 1.5 * k), Vector2(tx + 3.1 * k, p.y + 11.0 * k)])
		_shape(ci, body, wall, ink, lw)
		var cap := PackedVector2Array([
			Vector2(tx - 4.1 * k, p.y - 1.5 * k), Vector2(tx, p.y - 12.5 * k),
			Vector2(tx + 4.1 * k, p.y - 1.5 * k)])
		_shape(ci, cap, roof, ink, lw)
		ci.draw_rect(Rect2(tx - 0.9 * k, p.y + 3.5 * k, 1.8 * k, 2.4 * k), ink)
	var keep := PackedVector2Array([
		Vector2(p.x - 5.4 * k, p.y + 11.0 * k), Vector2(p.x - 5.4 * k, p.y - 4.5 * k),
		Vector2(p.x + 5.4 * k, p.y - 4.5 * k), Vector2(p.x + 5.4 * k, p.y + 11.0 * k)])
	_shape(ci, keep, wall, ink, lw)
	var spire := PackedVector2Array([
		Vector2(p.x - 6.4 * k, p.y - 4.5 * k), Vector2(p.x, p.y - 14.5 * k),
		Vector2(p.x + 6.4 * k, p.y - 4.5 * k)])
	_shape(ci, spire, roof, ink, lw)
	var door := PackedVector2Array([
		Vector2(p.x - 2.0 * k, p.y + 11.0 * k), Vector2(p.x - 2.0 * k, p.y + 6.2 * k),
		Vector2(p.x + 2.0 * k, p.y + 6.2 * k), Vector2(p.x + 2.0 * k, p.y + 11.0 * k)])
	_shape(ci, door, Color("#5a3a22"), ink, maxf(0.8, 1.0 * k))
	ci.draw_line(Vector2(p.x, p.y - 14.5 * k), Vector2(p.x, p.y - 19.5 * k), ink, maxf(1.0, 1.2 * k), true)
	var flag := PackedVector2Array([
		Vector2(p.x, p.y - 19.5 * k), Vector2(p.x + 5.5 * k, p.y - 17.8 * k),
		Vector2(p.x, p.y - 16.0 * k)])
	_shape(ci, flag, Color("#b8402d"), ink, maxf(0.8, 1.0 * k))


func _draw_houses(ci: CanvasItem, p: Vector2, k: float) -> void:
	_house(ci, p + Vector2(-7.6 * k, 1.6 * k), k, 0.92, Color("#d98a3c"))
	_house(ci, p + Vector2(7.6 * k, 2.0 * k), k, 0.94, Color("#cf7c31"))
	_house(ci, p + Vector2(0.0, -2.4 * k), k, 1.05, Color("#e09343"))


func _draw_mine(ci: CanvasItem, p: Vector2, k: float) -> void:
	var ink := INK
	var lw := maxf(1.1, 1.5 * k)
	var mound := PackedVector2Array([
		Vector2(p.x - 13.0 * k, p.y + 7.5 * k), Vector2(p.x - 8.5 * k, p.y - 0.5 * k),
		Vector2(p.x - 2.5 * k, p.y - 7.5 * k), Vector2(p.x + 3.5 * k, p.y - 8.5 * k),
		Vector2(p.x + 9.5 * k, p.y - 1.5 * k), Vector2(p.x + 13.0 * k, p.y + 7.5 * k)])
	_shape(ci, mound, Color("#cbb183"), ink, lw)
	var arch := PackedVector2Array()
	arch.append(Vector2(p.x - 5.0 * k, p.y + 7.5 * k))
	for i in 10:
		var a := PI + PI * float(i) / 9.0
		arch.append(Vector2(p.x + cos(a) * 5.0 * k, p.y + 2.0 * k + sin(a) * 5.0 * k))
	arch.append(Vector2(p.x + 5.0 * k, p.y + 7.5 * k))
	_shape(ci, arch, Color("#2c2014"), ink, maxf(0.9, 1.2 * k))
	ci.draw_line(Vector2(p.x - 6.4 * k, p.y - 3.2 * k), Vector2(p.x + 6.4 * k, p.y - 3.2 * k), ink, maxf(1.2, 1.8 * k), true)
	ci.draw_line(Vector2(p.x - 5.8 * k, p.y - 3.8 * k), Vector2(p.x - 5.8 * k, p.y + 1.0 * k), ink, maxf(1.1, 1.5 * k), true)
	ci.draw_line(Vector2(p.x + 5.8 * k, p.y - 3.8 * k), Vector2(p.x + 5.8 * k, p.y + 1.0 * k), ink, maxf(1.1, 1.5 * k), true)


func _draw_tent(ci: CanvasItem, p: Vector2, k: float) -> void:
	var ink := INK
	var lw := maxf(1.1, 1.5 * k)
	var canvas := PackedVector2Array([
		Vector2(p.x - 12.0 * k, p.y + 8.0 * k), Vector2(p.x, p.y - 10.0 * k),
		Vector2(p.x + 12.0 * k, p.y + 8.0 * k)])
	_shape(ci, canvas, Color("#efe2bf"), ink, lw)
	var shade := PackedVector2Array([
		Vector2(p.x, p.y - 10.0 * k), Vector2(p.x + 12.0 * k, p.y + 8.0 * k),
		Vector2(p.x + 3.2 * k, p.y + 8.0 * k)])
	ci.draw_colored_polygon(shade, Color("#b99a68", 0.5))
	ci.draw_line(Vector2(p.x, p.y - 10.0 * k), Vector2(p.x, p.y + 8.0 * k), ink, maxf(0.9, 1.2 * k), true)
	var door := PackedVector2Array([
		Vector2(p.x, p.y + 8.0 * k), Vector2(p.x - 4.2 * k, p.y + 8.0 * k),
		Vector2(p.x - 1.0 * k, p.y + 0.5 * k)])
	_shape(ci, door, Color("#5a3b22"), ink, maxf(0.7, 0.9 * k))
	ci.draw_line(Vector2(p.x - 12.0 * k, p.y + 8.0 * k), Vector2(p.x - 15.0 * k, p.y + 9.0 * k), ink, maxf(0.9, 1.2 * k), true)
	ci.draw_line(Vector2(p.x + 12.0 * k, p.y + 8.0 * k), Vector2(p.x + 15.0 * k, p.y + 9.0 * k), ink, maxf(0.9, 1.2 * k), true)


func _draw_windmill(ci: CanvasItem, p: Vector2, k: float) -> void:
	var ink := INK
	var lw := maxf(1.1, 1.5 * k)
	var tower := PackedVector2Array([
		Vector2(p.x - 4.4 * k, p.y + 10.0 * k), Vector2(p.x - 2.8 * k, p.y - 2.5 * k),
		Vector2(p.x + 2.8 * k, p.y - 2.5 * k), Vector2(p.x + 4.4 * k, p.y + 10.0 * k)])
	_shape(ci, tower, Color("#ead8ae"), ink, lw)
	var cap := PackedVector2Array([
		Vector2(p.x - 3.8 * k, p.y - 2.5 * k), Vector2(p.x, p.y - 7.5 * k),
		Vector2(p.x + 3.8 * k, p.y - 2.5 * k)])
	_shape(ci, cap, Color("#a94b38"), ink, lw)
	var hub := Vector2(p.x, p.y - 4.0 * k)
	for i in 4:
		var a := float(i) * PI * 0.5 + PI * 0.25
		var d := Vector2(cos(a), sin(a))
		var e := hub + d * 10.5 * k
		ci.draw_line(hub + d * 2.0 * k, e, ink, maxf(1.2, 1.8 * k), true)
		ci.draw_line(hub + d * 4.5 * k, e, Color("#efe2bf"), maxf(0.8, 1.0 * k), true)
	ci.draw_circle(hub, 1.9 * k, Color("#efe2bf"))
	ci.draw_arc(hub, 1.9 * k, 0.0, TAU, 10, ink, maxf(0.8, 1.1 * k), true)


func _draw_flag(ci: CanvasItem, p: Vector2, k: float) -> void:
	var ink := INK
	var lw := maxf(1.0, 1.3 * k)
	ci.draw_line(Vector2(p.x - 0.5 * k, p.y + 9.0 * k), Vector2(p.x - 0.5 * k, p.y - 11.0 * k), ink, maxf(1.2, 1.7 * k), true)
	ci.draw_arc(Vector2(p.x - 0.5 * k, p.y + 9.0 * k), 3.0 * k, PI, TAU, 8, ink, maxf(0.9, 1.2 * k), true)
	var pennant := PackedVector2Array([
		Vector2(p.x - 0.5 * k, p.y - 11.0 * k), Vector2(p.x + 10.0 * k, p.y - 7.4 * k),
		Vector2(p.x - 0.5 * k, p.y - 3.8 * k)])
	_shape(ci, pennant, Color("#b8402d"), ink, lw)
	ci.draw_circle(Vector2(p.x - 0.5 * k, p.y - 11.0 * k), 1.5 * k, ink)


func _draw_compass(ci: CanvasItem, k: float) -> void:
	var c := Vector2(74.0 * k, size.y - 78.0 * k)
	var r := 28.0 * k
	var ink := Color("#3f2c1a")
	ci.draw_arc(c, r, 0.0, TAU, 40, Color(ink, 0.7), maxf(1.0, 1.2 * k), true)
	ci.draw_arc(c, r * 0.78, 0.0, TAU, 36, Color(ink, 0.55), maxf(0.8, 1.0 * k), true)
	var order := [1, 3, 5, 7, 0, 2, 4, 6]
	for idx in order:
		var a := -PI * 0.5 + float(idx) * TAU / 8.0
		var d := Vector2(cos(a), sin(a))
		var longp: bool = int(idx) % 2 == 0
		var ln := r if longp else r * 0.58
		var hw := (r * 0.17) if longp else (r * 0.12)
		var side := d.rotated(PI * 0.5) * hw
		var tip := c + d * ln
		ci.draw_colored_polygon(PackedVector2Array([c, c + side, tip]), Color("#5c3e24"))
		ci.draw_colored_polygon(PackedVector2Array([c, c - side, tip]), Color("#e8d4a6"))
		ci.draw_polyline(PackedVector2Array([c + side, tip, c - side, c + side]), ink, maxf(0.8, 1.0 * k), true)
	ci.draw_circle(c, 2.2 * k, ink)
	if _font == null:
		return
	var fs := int(round(15.0 * k))
	var tw := _font.get_string_size("N", HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var npos := Vector2(c.x - tw * 0.5, c.y - r - 6.0 * k)
	ci.draw_string_outline(_font, npos, "N", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(3, int(round(4.0 * k))), PAPER_COLOR)
	ci.draw_string(_font, npos, "N", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, INK)


func _draw_ribbon(ci: CanvasItem, k: float) -> void:
	if _font == null:
		return
	var fs := int(round(22.0 * k))
	var tw := _font.get_string_size(TITLE, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var bw := tw + 62.0 * k
	var bh := 34.0 * k
	var x0 := (size.x - bw) * 0.5
	var y0 := 16.0 * k
	var ink := INK
	var lw := maxf(1.2, 1.8 * k)
	var ty := y0 + 7.0 * k
	var tl := PackedVector2Array([
		Vector2(x0 - 20.0 * k, ty), Vector2(x0 + 4.0 * k, ty),
		Vector2(x0 + 4.0 * k, ty + bh), Vector2(x0 - 20.0 * k, ty + bh),
		Vector2(x0 - 12.0 * k, ty + bh * 0.5)])
	_shape(ci, tl, Color("#b08a50"), ink, lw * 0.8)
	var tr := PackedVector2Array([
		Vector2(x0 + bw + 20.0 * k, ty), Vector2(x0 + bw - 4.0 * k, ty),
		Vector2(x0 + bw - 4.0 * k, ty + bh), Vector2(x0 + bw + 20.0 * k, ty + bh),
		Vector2(x0 + bw + 12.0 * k, ty + bh * 0.5)])
	_shape(ci, tr, Color("#b08a50"), ink, lw * 0.8)
	var band := PackedVector2Array([
		Vector2(x0, y0), Vector2(x0 + bw, y0),
		Vector2(x0 + bw, y0 + bh), Vector2(x0, y0 + bh)])
	_shape(ci, band, Color("#e4cb92"), ink, lw)
	ci.draw_line(Vector2(x0 + 3.0 * k, y0 + 4.0 * k), Vector2(x0 + bw - 3.0 * k, y0 + 4.0 * k), Color(ink, 0.28), maxf(0.8, 1.0 * k), true)
	ci.draw_line(Vector2(x0 + 3.0 * k, y0 + bh - 4.0 * k), Vector2(x0 + bw - 3.0 * k, y0 + bh - 4.0 * k), Color(ink, 0.28), maxf(0.8, 1.0 * k), true)
	for sx in [x0 + 14.0 * k, x0 + bw - 14.0 * k]:
		var cy := y0 + bh * 0.5
		ci.draw_colored_polygon(PackedVector2Array([
			Vector2(float(sx), cy - 3.6 * k), Vector2(float(sx) + 3.0 * k, cy),
			Vector2(float(sx), cy + 3.6 * k), Vector2(float(sx) - 3.0 * k, cy)]), Color("#a94b38"))
	var asc := _font.get_ascent(fs)
	var desc := _font.get_descent(fs)
	var baseline := y0 + (bh - (asc + desc)) * 0.5 + asc
	ci.draw_string(_font, Vector2(x0, baseline), TITLE, HORIZONTAL_ALIGNMENT_CENTER, bw, fs, INK)


# --- markers ------------------------------------------------------------------

func _draw_markers(ci: CanvasItem) -> void:
	if size.x <= 0.0 or size.y <= 0.0:
		return
	var k := _scale()
	if _player_on:
		_draw_player(ci, k)
	if _goal_on:
		_draw_goal(ci, k)


func _draw_player(ci: CanvasItem, k: float) -> void:
	var p := point(_player_at.x, _player_at.y)
	var dir := Vector2(-sin(_player_yaw), -cos(_player_yaw))
	if dir.length_squared() < 0.0001:
		dir = Vector2(0.0, -1.0)
	dir = dir.normalized()
	var ang := dir.angle()
	var half_arc := 0.40
	var reach := 21.0 * k
	var wedge := PackedVector2Array([p])
	for i in 9:
		var a := ang - half_arc + half_arc * 2.0 * float(i) / 8.0
		wedge.append(p + Vector2(cos(a), sin(a)) * reach)
	ci.draw_colored_polygon(wedge, Color("#fff6e2", 0.94))
	ci.draw_arc(p, reach, ang - half_arc, ang + half_arc, 12, Color(INK, 0.8), maxf(1.0, 1.4 * k), true)
	ci.draw_line(p, p + dir.rotated(-half_arc) * reach, Color(INK, 0.8), maxf(1.0, 1.4 * k), true)
	ci.draw_line(p, p + dir.rotated(half_arc) * reach, Color(INK, 0.8), maxf(1.0, 1.4 * k), true)
	ci.draw_circle(p + Vector2(0.0, 1.4 * k), 11.5 * k, Color(0.0, 0.0, 0.0, 0.16))
	ci.draw_circle(p, 11.0 * k, Color("#ffffff"))
	ci.draw_arc(p, 11.0 * k, 0.0, TAU, 28, Color(INK, 0.55), maxf(1.0, 1.3 * k), true)
	ci.draw_circle(p, 8.2 * k, Color("#f3ddb8"))
	var hair := PackedVector2Array()
	for i in 13:
		var a := PI + PI * float(i) / 12.0
		hair.append(p + Vector2(cos(a), sin(a)) * 8.4 * k)
	hair.append(p + Vector2(5.6 * k, -0.6 * k))
	hair.append(p + Vector2(2.8 * k, -2.3 * k))
	hair.append(p + Vector2(0.0, -0.5 * k))
	hair.append(p + Vector2(-2.8 * k, -2.3 * k))
	hair.append(p + Vector2(-5.6 * k, -0.6 * k))
	ci.draw_colored_polygon(hair, HAIR_COLOR)
	ci.draw_circle(p + Vector2(-3.0 * k, 1.8 * k), 1.15 * k, INK)
	ci.draw_circle(p + Vector2(3.0 * k, 1.8 * k), 1.15 * k, INK)
	ci.draw_arc(p + Vector2(0.0, 3.0 * k), 2.6 * k, 0.25 * PI, 0.75 * PI, 8, INK, maxf(0.9, 1.1 * k), true)


func _draw_goal(ci: CanvasItem, k: float) -> void:
	var p := point(_goal_at.x, _goal_at.y)
	var bob := sin(_bob * 3.0) * 2.6 * k
	ci.draw_circle(p + Vector2(0.0, 1.5 * k), 3.0 * k, Color(0.0, 0.0, 0.0, 0.16))
	var tip := p + Vector2(0.0, -2.0 * k + bob)
	var pts := PackedVector2Array([
		tip,
		tip + Vector2(-4.2, -5.0) * k,
		tip + Vector2(-6.4, -10.0) * k,
		tip + Vector2(-5.6, -14.0) * k,
		tip + Vector2(-2.6, -17.0) * k,
		tip + Vector2(0.0, -17.8) * k,
		tip + Vector2(2.6, -17.0) * k,
		tip + Vector2(5.6, -14.0) * k,
		tip + Vector2(6.4, -10.0) * k,
		tip + Vector2(4.2, -5.0) * k])
	_shape(ci, pts, PIN_COLOR, PIN_EDGE, maxf(1.1, 1.6 * k))
	ci.draw_circle(tip + Vector2(-2.0, -12.4) * k, 1.9 * k, Color("#ffd9c8"))
