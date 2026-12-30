class_name LandDressing
extends SiteDressing
## The country round the town: training yard, roads and verges, fields, clay bank, the wood
## camp, the North Pass and the landing by the water. Models are places.py's and props.py's.
## [middle x, middle z, width along x, depth along z, crop]. World keeps the grass off them.
const FIELDS: Array = [
	[-38.0, 138.5, 24.0, 18.0, "wheat"], [-38.0, 157.5, 24.0, 12.0, "greens"], [111.8, -55.0, 12.0, 13.0, "greens"],
]
const ROW := .78


func _ready() -> void:
	name = "Land"
	_training()
	_eastern_road()
	_fields()
	_clay_bank()
	_wood_camp()
	_pass()
	_landing()
	_gates()
	flush(46.0, 95.0)


func _training() -> void:
	place("sand_ring", -52, -78, 0, 1, .025)
	all([["training_dummy", -59, -87], ["training_dummy", -62.6, -86.4, .4], ["training_dummy", -45, -87, -.2],
		["tiers", -50.0, -70.6, PI - .08], ["tiers", -54.8, -70.9, PI + .12], ["flag_pole", -58.8, -71.9, PI], ["flag_pole", -58.8, -84.7], ["flag_pole", -45.4, -71.8, PI], ["flag_pole", -45.4, -84.6],
		["pell", -62.4, -71.2, .2], ["pell", -65.2, -70.6, 1.1], ["pell", -68.0, -71.2, .6], ["pell", -70.8, -70.6, .0], ["quintain", -62.6, -66.0, .5], ["lift_stones", -70.0, -66.4, .1],
		["straw_butt", -80.7, -66.8, PI / 2], ["straw_butt", -80.7, -63.6, PI / 2], ["helmet_rack", -66.2, -62.4, PI], ["weapon_rack", -60.6, -61.9, PI], ["weapon_rack", -57.0, -90.0, .1],
		["bench", -73.6, -62.6, PI], ["bench", -57.4, -73.4, .6], ["trough", -76.6, -62.8, 0], ["barrel_water", -78.2, -62.9], ["bucket", -77.6, -63.7], ["hay_bale", -78.9, -70.2, .5], ["hay_bale", -78.4, -61.9, .1], ["barrel", -63.9, -62.6],
		["crate", -63.0, -62.8, .3], ["sack_slumped", -62.6, -63.5, 1.0], ["bench", -46.6, -90.6, 0], ["stool", -56.6, -86.2], ["firewood", -58.4, -91.2, 0]])
	weeds([[-81.0, -65.2, 1.6, 8], [-50.0, -70.4, 1.9, 6], [-54.8, -70.6, 1.9, 6], [-66.2, -62.2, 1.2, 6], [-58.8, -71.9, .6, 5], [-58.8, -84.7, .6, 5], [-45.4, -84.6, .6, 5]], 31)


## A spot beside the road from a to b: `along` metres from a, `off` metres to its right.
func _by(a: Vector2, b: Vector2, along: float, off: float) -> Vector2:
	var d := (b - a).normalized()
	return a + d * along + Vector2(-d.y, d.x) * off


## Fence or wall modules in a row beside a road.
func _row(id: String, a: Vector2, b: Vector2, from: float, to: float, off: float, length: float) -> void:
	var d := (b - a).normalized()
	var s := from + length * .5
	while s < to:
		var p := _by(a, b, s, off)
		var q := d * length * .5
		var rise := Game.height_at(p.x + q.x, p.y + q.y) - Game.height_at(p.x - q.x, p.y - q.y)
		var level := (Game.height_at(p.x + q.x, p.y + q.y) + Game.height_at(p.x - q.x, p.y - q.y) + Game.height_at(p.x, p.y)) / 3.0
		var along := Vector3(q.x * 2, rise, q.y * 2).normalized()
		var side := along.cross(Vector3.UP).normalized()
		place_at(id, Transform3D(Basis(along, side.cross(along), side), Vector3(p.x, level - .03, p.y)))
		s += length


func _eastern_road() -> void:
	var gate := Vector2(84, -66)
	var works := Vector2(140, -72)
	var mine := Vector2(252, -72)
	_row("dry_wall", gate, works, 8, 26, 5.2, 3.0)
	_row("rail_fence", gate, works, 30, 48, 5.2, 3.0)
	_row("dry_wall", works, mine, 34, 55, -5.3, 3.0)
	_row("rail_fence", works, mine, 60, 84, -5.2, 3.0)
	_row("hurdle", works, mine, 44, 56, 5.4, 2.0)
	# The engineers' road camp.
	all([["lean_to", 150.4, -82.6, 0], ["camp_fire", 150.2, -78.9], ["log_seat", 147.4, -79.2, 1.3], ["stone_pile", 134.6, -79.0, .3], ["stone_pile", 132.4, -79.9, 1.2], ["stone_pile", 146.4, -64.8, .2], ["carry_stone", 148.6, -65.2, .4], ["carry_stone", 149.4, -64.7, 1.1],
		["wheelbarrow_earth", 137.0, -79.6, 2.4], ["plank_pile", 154.6, -80.2, 1.5], ["survey_stakes", 144.2, -79.4, .1], ["survey_stakes", 137.0, -65.4, .0], ["tarpaulin", 151.6, -64.6, .2], ["tool_rack", 141.2, -81.4, 0], ["barrel_water", 145.6, -81.6], ["wagon", 129.6, -65.0, PI / 2 + .1],
		["milestone", 119.6, -65.0, 0], ["milestone", 181.4, -67.4, 0], ["milestone", 231.4, -76.9, PI], ["shrine", 163.4, -66.6, PI], ["stone_bench", 166.4, -66.4, PI], ["cart", 206.6, -78.3, 1.9], ["wheel", 205.0, -78.9, 1.2], ["sack", 206.0, -80.2, 1.0], ["sack_slumped", 207.3, -80.0, .4],
		["fingerpost", 89.8, -60.4, .4], ["stone_bench", 187.6, -66.6, PI], ["log_deck", 215.4, -66.0, .06, .8], ["stump", 210.6, -65.0], ["stump", 212.2, -63.4], ["stump", 220.4, -64.4], ["stump", 219.0, -62.4]])
	fire(Vector3(150.2, Game.height_at(150.2, -78.9) + .3, -78.9), .9, 5.0)
	for q in [[150.4, -81.5, 3.4], [134, -79.5, 2.0], [215.4, -66.0, 3.4], [154.6, -80.2, 1.6], [163.4, -66.6, 1.5]]: clear(q[0], q[1], q[2])
	weeds([[163.4, -66.4, 1.1, 14], [119.6, -65.0, .5, 6], [181.4, -67.4, .5, 6], [231.4, -76.9, .5, 6], [206.4, -78.8, 1.8, 10], [215.4, -65.6, 2.6, 12], [111.0, -63.6, 6.0, 14], [89.8, -60.4, .5, 6]], 33)
	# South road, quarry track, the way to the bend.
	_row("dry_wall", Vector2(-48, 106), Vector2(58, 186), 10, 34, 5.4, 3.0)
	_row("rail_fence", Vector2(-48, 106), Vector2(-75, 157), 16, 43, -5.4, 3.0)
	all([["fingerpost", -42.4, 103.4, 1.1], ["shrine", 14.6, 145.6, PI + .64], ["milestone", 33.0, 159.6, PI + .64], ["milestone", 283.0, -4.4, -1.1], ["cairn", 324.0, 78.6, 0, .8], ["fingerpost", 322.6, 70.4, 2.0], ["stone_bench", 17.4, 147.6, PI + .64],
		["carry_stone", 432.6, 128.6, .4], ["carry_stone", 433.2, 127.4, 1.4], ["carry_stone", 432.4, 126.6, .9], ["stone_pile", 422.4, 121.0, .3], ["carry_stone", 422.6, 118.6, .2], ["timber_pile", 431.6, 113.4, 1.5], ["wheelbarrow", 421.8, 110.4, .8], ["ingots", 432.0, 131.0, .2]])
	weeds([[-42.4, 103.4, .5, 6], [14.6, 145.6, 1.1, 14], [33.0, 159.6, .5, 6], [283.0, -4.4, .5, 6], [324.0, 78.6, 1.0, 8]], 34)


# --- fields ----------------------------------------------------------------------------

func _fields() -> void:
	for f: Array in FIELDS:
		clear(f[0], f[1], maxf(f[2], f[3]) * .62)
		_ploughed(f)
	# Wheat: the near strip is cut and stands in stooks.
	var a: Array = FIELDS[0]
	_crop("wheat", a, 5, 99, 1.5)
	for i in 7: place("stook", a[0] - 10.4 + i * 3.4, a[1] - a[3] * .5 + 1.6 + .5 * (i % 2), i * 1.3)
	place("scarecrow", a[0] + 3.0, a[1] + 1.0, PI)
	var b: Array = FIELDS[1]
	_crop("crop_leeks", b, 1, 4, 3.0)
	_crop("crop_cabbages", b, 5, 10, 3.0)
	_crop("crop_pumpkins", b, 11, 99, 3.0)
	place("scarecrow", b[0] - 5.0, b[1] + 1.0, 2.6)
	var c: Array = FIELDS[2]
	_crop("crop_cabbages", c, 1, 6, 3.0)
	_crop("crop_leeks", c, 7, 10, 3.0)
	_crop("crop_pumpkins", c, 11, 99, 3.0)
	place("scarecrow", c[0] + 1.0, c[1] - 2.0, -PI / 2)
	_fence("hurdle", a, 2.0, 1.1, 2)
	_fence("rail_fence", b, 3.0, 1.2, 0)
	_fence("rail_fence", c, 3.0, 1.0, 3)
	all([["haystack", -20.4, 143.0], ["haystack", -19.4, 147.6, 1.0, .85], ["haystack", 122.6, -52.0, .5, .9], ["cart_hay", -23.4, 135.6, .5], ["skeps", -54.6, 151.0, PI / 2 + .2], ["wheelbarrow", 120.6, -57.4, 1.2], ["basket_onions", 120.0, -56.0], ["crate_cabbages", 120.2, -54.8, .3], ["hay_heap", -52.6, 144.0], ["trough", -52.8, 158.0, PI / 2], ["tool_rack", -52.8, 162.4, PI / 2]])
	clear(-20.0, 145.0, 4.6)
	weeds([[-20.4, 143.0, 1.9, 10], [-19.4, 147.6, 1.7, 10], [122.6, -52.0, 1.8, 10], [-54.6, 151.0, 1.5, 12]], 35)


## Ridges of turned earth that follow the land. The ground's own shader paints them.
func _ploughed(f: Array) -> void:
	var points := PackedVector3Array()
	var cover := PackedColorArray()
	var more := PackedByteArray()
	var rows := int(f[3] / ROW)
	var across := rows * 4
	var cols := int(f[2] / 1.0)
	var rng := RandomNumberGenerator.new()
	rng.seed = int(f[0] * 7 + f[1])
	for i in cols + 1:
		for j in across + 1:
			var x: float = f[0] - f[2] * .5 + f[2] * i / cols
			var z: float = f[1] - f[3] * .5 + f[3] * j / across
			var rim: float = minf(minf(i, cols - i) * 1.0, minf(j, across - j) * ROW * .25)
			var ridge: float = [.0, .10, .17, .10][j % 4]
			var y := Game.height_at(x, z) + (ridge + rng.randf_range(-.02, .025)) * smoothstep(0, .5, rim) + (.05 if rim > .01 else -.07)
			points.append(Vector3(x, y, z + rng.randf_range(-.04, .04)))
			cover.append(Color(0, 1, 0, 0))
			more.append_array(PackedByteArray([0, 0, 0, 0]))
	var index := PackedInt32Array()
	var w := across + 1
	for i in cols:
		for j in across:
			var k := i * w + j
			index.append_array(PackedInt32Array([k, k + w, k + 1, k + w, k + w + 1, k + 1]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = MineDressing._smooth(points, w)
	arrays[Mesh.ARRAY_COLOR] = cover
	arrays[Mesh.ARRAY_CUSTOM0] = more
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = Game.world.ground_material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = 190
	add_child(node)


## Rows `from`..`to` of a field, planted along x with a piece `length` long.
func _crop(id: String, f: Array, from: int, to: int, length: float) -> void:
	var rows := int(f[3] / ROW)
	var n := int((f[2] - 1.2) / length)
	var step: float = f[3] / rows
	var cells := {}
	for r in range(from, mini(to, rows - 2) + 1):
		for i in n:
			var x: float = f[0] + (i - (n - 1) * .5) * length
			var z: float = f[1] - f[3] * .5 + (r + .5) * step
			var y := Game.height_at(x, z) + (.18 if id == "wheat" else .10)
			var key := Vector2i(floori(x / 9.0), floori(z / 9.0))
			if not cells.has(key): cells[key] = []
			var slope := atan2(Game.height_at(x + 1, z) - Game.height_at(x - 1, z), 2.0)
			cells[key].append(Transform3D(Basis(Vector3.BACK, slope) * Basis(Vector3.UP, PI * ((r + i) % 2)).scaled(Vector3(1, 1 + .12 * sin(r * 2.7 + i * 1.9), 1)), Vector3(x, y, z)))
	for key: Vector2i in cells: EstateSkin.scatter(self, id, cells[key], 58.0)


## Round a field, a gap for the gate in side `door` (0 north, 1 east, 2 south, 3 west... as seen on the map).
func _fence(id: String, f: Array, length: float, out: float, door: int) -> void:
	var hx: float = f[2] * .5 + out
	var hz: float = f[3] * .5 + out
	var mid := Vector2(f[0], f[1])
	var corners := [Vector2(-hx, -hz), Vector2(hx, -hz), Vector2(hx, hz), Vector2(-hx, hz)]
	for i in 4:
		var a: Vector2 = mid + corners[i]
		var b: Vector2 = mid + corners[(i + 1) % 4]
		var total := a.distance_to(b)
		var n := roundi(total / length)
		for k in n:
			var s := (k + .5) * total / n
			if i == door and absf(s - total * .5) < 2.1: continue
			_row(id, a, b, s - length * .5, s + .01, 0.0, length)
		if i == door:
			var p := (a + b) * .5
			var d := (b - a).normalized()
			place("field_gate", p.x, p.y, atan2(-d.y, d.x), 1.0)


# --- clay, wood, pass, water -----------------------------------------------------------------

func _clay_bank() -> void:
	all([["brick_clamp", -113.2, -14.2, .25], ["moulding_table", -106.8, -29.8, .15], ["clay_heap", -112.6, -28.6, .6], ["clay_heap", -115.4, -22.0, 2.2, .8], ["wheelbarrow_earth", -111.6, -31.6, 2.0], ["barrel_water", -104.9, -31.0], ["bucket", -105.6, -29.0], ["brick_pile", -108.4, -14.4, .2], ["brick_pile", -107.2, -13.6, .4],
		["firewood", -117.0, -16.6, PI / 2], ["handcart", -101.0, -15.4, 2.2], ["plank_pile", -98.0, -29.4, .1], ["stool", -107.4, -28.6], ["cart", -99.0, -27.0, 1.2]])
	for q in [[-106.0, -34.4], [-110.4, -34.9], [-101.4, -11.6], [-105.6, -10.8]]: place("brick_hack", q[0], q[1], .12, 1.0, 0.0, .6)
	var top := Vector3(-113.2, Game.height_at(-113.2, -14.2) + 1.9, -14.2)
	fire(top, .5, 4.0)
	for q in [[-108.2, -34.6, 4.5], [-103.5, -11.2, 4.5], [-113.2, -14.2, 2.6], [-115.4, -22, 2.0]]: clear(q[0], q[1], q[2])
	weeds([[-113.2, -14.2, 2.0, 8], [-108.2, -34.6, 3.0, 10], [-103.6, -10.4, 3.0, 10], [-116.0, -26.0, 2.4, 10]], 36)


func _wood_camp() -> void:
	for q in [[66.8, 193.0, 3.6], [49.6, 193.4, 3.4], [58.4, 197.2, 3.6], [58.0, 191.6, 2.0], [73.6, 191.0, 2.4]]: clear(q[0], q[1], q[2])
	all([["log_deck", 66.8, 193.0, .12], ["saw_stand", 49.6, 192.8, -.25], ["lean_to", 58.6, 197.4, PI], ["camp_fire", 58.0, 192.4], ["log_seat", 55.2, 192.0, 1.35], ["log_seat", 60.8, 191.6, 1.8], ["wagon", 74.4, 190.6, 1.7], ["firewood", 63.0, 197.0, PI], ["chopping_block", 62.4, 194.6], ["tool_rack", 53.6, 197.0, PI],
		["barrel_water", 55.4, 196.4], ["bucket", 56.0, 195.8], ["sack", 60.9, 196.2], ["stump", 45.0, 190.0], ["stump", 46.4, 197.0, 1.0], ["stump", 53.4, 200.4, 2.0], ["stump", 63.0, 201.0, .6], ["stump", 70.6, 197.6, 1.7], ["stump", 77.8, 193.8, 2.4], ["stump", 43.6, 194.8, .4], ["stump", 67.0, 199.4, 3.0], ["fingerpost", 52.0, 181.4, .3]])
	fire(Vector3(58.0, Game.height_at(58, 192.4) + .3, 192.4), 1.1, 6.0)
	weeds([[66.8, 193.0, 3.2, 14], [49.6, 192.8, 2.8, 12], [58.6, 197.6, 2.4, 10], [45.0, 190.0, .6, 5], [70.6, 197.6, .6, 5]], 37)


func _pass() -> void:
	all([["cairn", -108.0, -350.4, 0, 1.15], ["cairn", -92.0, -351.4, 1, .85], ["cairn", -100.4, -357.4, 2, 1.0], ["cairn", -89.4, -336.0, 2, .7], ["flag_line", -100.0, -354.4, 0], ["flag_line", -109.6, -343.0, 1.05], ["flag_line", -90.8, -343.2, -1.1],
		["shrine", -100.2, -352.2, 0], ["standing_stone", -113.0, -350.0, .5], ["standing_stone", -88.0, -349.6, -.4, .85], ["standing_stone", -106.0, -358.6, .1, 1.15], ["standing_stone", -94.4, -358.8, -.2, .95], ["stone_bench", -106.4, -346.8, .9], ["stone_bench", -93.2, -347.4, -.9], ["fingerpost", -104.4, -327.5, 2.6], ["milestone", -92.4, -332.6, -PI / 2]])
	weeds([[-108.0, -350.4, 1.2, 8], [-92.0, -351.4, 1.0, 8], [-100.4, -357.4, 1.2, 8], [-113.0, -350.0, .8, 6], [-88.0, -349.6, .8, 6], [-106.0, -358.6, .9, 6], [-100.2, -352.4, 1.0, 12]], 38)


func _landing() -> void:
	var tide: float = Game.world.water_level
	# The causeway between two reaches of the river.
	var a := Vector2(-240, -116)
	var b := Vector2(-96, -78)
	for side in [-5.0, 5.0]: _row("parapet", a, b, 100, 124, side, 4.0)
	for s: float in [99.4, 124.6]:
		for side in [-5.0, 5.0]:
			var p := _by(a, b, s, side)
			place("street_lantern", p.x, p.y, 0.0)
	# Landing stage: planks out over the water from where the bank dips under them.
	var x := -138.6
	var z := -78.0
	while Game.height_at(x, z) > tide + .62 and z < -60: z += .25
	EstateSkin.put(self, "jetty", Transform3D(Basis.IDENTITY, Vector3(x, tide + .66, z - .4)), 150.0)
	solid(Transform3D(Basis.IDENTITY, Vector3(x, tide + .56, z + 4.1)), Vector3(2.2, .2, 9.2))
	EstateSkin.put(self, "rowboat", Transform3D(Basis(Vector3.UP, .10), Vector3(x + 1.95, tide - .20, z + 5.2)), 120.0)
	EstateSkin.put(self, "rowboat", Transform3D(Basis(Vector3.UP, 2.6), Vector3(x - 4.4, tide - .21, z + 6.6)), 120.0)
	var up := z - 3.6
	place("rowboat", x - 7.4, up + 1.0, 1.9, 1.0, -.08, 1.0)
	all([["net_rack", x + 6.4, up - .6, .25], ["barrel", x + 2.6, up + .8], ["barrel", x + 3.3, up + .4], ["crate", x - 2.4, up + .6, .3], ["crate", x - 2.9, up - .2, .9], ["basket_onions", x - 1.9, up - .4], ["bench", x - 4.6, up - 2.0, .2], ["handcart", x + .6, up - 3.0, 2.8], ["ferry_sign", x - 2.0, -84.6 + 1.4, .26], ["washtub", x + 9.8, up + .2]])
	clear(x, up, 5.0)
	clear(x + 6.4, up, 3.0)
	letter("FERRY & FISH", Transform3D(Basis(Vector3.UP, .26 + PI), Vector3(x - 2.0, Game.height_at(x - 2.0, -83.2) + 1.75, -83.2)) * Transform3D(Basis.IDENTITY, Vector3(0, 0, .05)), .2)
	weeds([[x + 6.4, up - .6, 2.2, 10], [x - 7.4, up + 1.0, 1.6, 10], [x - 2.0, -83.2, .8, 6]], 39)
	var reeds := []
	for i in 46:
		var rx := x + (7.0 + i * .62) * (1 if i % 2 else -1)
		var rz := -80.0
		while Game.height_at(rx, rz) > tide - .15 and rz < -40: rz += .3
		if rz < -41: reeds.append(Transform3D(Basis(Vector3.UP, i * 1.7).scaled(Vector3.ONE * (.75 + .1 * (i % 5))), Vector3(rx, tide - .45, rz + .2 * (i % 4))))
	Plants.scatter(self, "reeds", reeds, 110.0)


func _gates() -> void:
	all([["street_lantern", -58.2, -124.6], ["street_lantern", -45.8, -124.6], ["street_lantern", 88.6, -58.8], ["street_lantern", 88.6, -73.2], ["street_lantern", -88.6, -29.2], ["street_lantern", -88.6, -14.8], ["street_lantern", -55.4, 92.4], ["street_lantern", -40.6, 92.4],
		["wagon", -61.6, -125.8, .3], ["barrel", -45.0, -122.9], ["crate", -44.2, -122.8, .3], ["stone_bench", 87.4, -76.4, PI / 2], ["barrel", 86.9, -57.6], ["crate", 87.0, -56.4, .2], ["trough", 87.6, -53.4, PI / 2], ["cart_hay", -92.4, -33.2, 1.0], ["bench", -87.0, -12.4, -PI / 2], ["hay_bale", -37.4, 91.0, .3], ["hay_bale", -36.2, 91.4, 1.2], ["goods_stack", -58.8, 91.0, .4]])
	weeds([[-58.2, -124.6, .5, 4], [-45.8, -124.6, .5, 4], [88.6, -58.8, .5, 4], [88.6, -73.2, .5, 4], [-88.6, -29.2, .5, 4], [-88.6, -14.8, .5, 4], [-55.4, 92.4, .5, 4], [-40.6, 92.4, .5, 4]], 40)
