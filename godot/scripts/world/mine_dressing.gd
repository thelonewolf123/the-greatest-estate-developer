class_name MineDressing
extends SiteDressing
## The coal mine: a hill grown over the tunnel, its walled mouth, the galleries inside and the
## yard before it. Walls, roof and floor to walk on are Frontera's; models are places.py's.
const FLOOR := 23.0
const MID := -72.0
const WEST := 260.0
const SEEN := 186.0                     ## east of this the galleries are drawn
const FACE := 260.35                    ## the hill stands right behind the portal's wall
const UNDER := AABB(Vector3(262, 20, -88), Vector3(110, 16, 32))      ## no rain falls in here
## One piece every 8 m from the mouth in; the lanterns hang left and right by turns.
const PIECES := ["mine_mouth", "mine_0", "mine_1", "mine_turn", "mine_seam_0", "mine_seam_1", "mine_seam_0", "mine_seam_1", "mine_seam_0"]

var _noise := FastNoiseLite.new()
static var _inside: ShaderMaterial
static var _loose: ShaderMaterial


func _ready() -> void:
	name = "Mine"
	_noise.seed = 7
	_noise.frequency = .11
	_noise.fractal_octaves = 3
	_tunnel()
	_hill()
	_shade()
	_yard()


## The lantern-lit material of everything under the hill.
static func inside() -> ShaderMaterial:
	if _inside == null:
		_inside = ShaderMaterial.new()
		_inside.shader = load("res://assets/shaders/mine.gdshader")
		EstateSkin.dress(_inside)
	return _inside


## The same for carts and tools that could stand anywhere.
static func loose() -> ShaderMaterial:
	if _loose == null:
		_loose = inside().duplicate()
		_loose.set_shader_parameter("loose", 1.0)
	return _loose


func _in(id: String, at: Transform3D, far: float, own_light := true) -> MeshInstance3D:
	var node := EstateSkin.put(self, id, at, far, inside() if own_light else loose(), false)
	if node:
		node.layers = 2                   # its light is baked; people's lamps leave it alone
		node.lod_bias = .4                # deep in the dark nobody counts stones
	return node


## Black all round the galleries, a step behind the rock: two pieces never meet to the hair, and the sky would
## glimmer through. Open towards the mouth.
func _sleeve() -> void:
	var at := SurfaceTool.new()
	at.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := []                       # x, half width, height
	for q in [[WEST + 8.4, 6.3, 8.0], [331.0, 6.3, 8.0], [331.0, 11.4, 9.5], [372.0, 11.4, 9.5], [372.0, .1, 0.0]]:
		rings.append([Vector3(q[0], FLOOR - 1.7, MID - q[1]), Vector3(q[0], FLOOR - 1.7, MID + q[1]), Vector3(q[0], FLOOR + q[2], MID + q[1]), Vector3(q[0], FLOOR + q[2], MID - q[1])])
	for k in rings.size() - 1:
		var a: Array = rings[k]
		var b: Array = rings[k + 1]
		for i in 4: for p: Vector3 in [a[i], b[i], b[(i + 1) % 4], a[i], b[(i + 1) % 4], a[(i + 1) % 4]]: at.add_vertex(p)
	var black := StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color.BLACK
	black.disable_fog = true
	black.cull_mode = BaseMaterial3D.CULL_DISABLED
	var node := MeshInstance3D.new()
	node.mesh = at.commit()
	node.material_override = black
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = 320.0 - SEEN
	add_child(node)


func _tunnel() -> void:
	# From the road all of it goes dark at once, or one would see daylight at the far end.
	for i in PIECES.size(): _in(PIECES[i], Transform3D(Basis.IDENTITY, Vector3(WEST + 4 + i * 8, FLOOR, MID)), WEST + 4 + i * 8 - SEEN)
	for i in 2: _in("nest_%d" % i, Transform3D(Basis.IDENTITY, Vector3(340 + i * 16, FLOOR, MID)), 340 + i * 16 - SEEN)
	for q in [[342.0, 2.2], [354.0, 2.6]]:          # what the caps throw on people
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(q[0], FLOOR + q[1], MID)
		lamp.light_color = Color("#4fe0c4")
		lamp.light_energy = .55
		lamp.omni_range = 9.0
		lamp.light_cull_mask = 1
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 30
		lamp.distance_fade_length = 8
		add_child(lamp)
	_sleeve()
	# From the road the galleries aren't drawn yet: only the dark of them.
	var dark := EstateSkin.put(self, "dark_door", Transform3D(Basis(Vector3.UP, -PI / 2).scaled(Vector3(1, 2.4, 4.6)), Vector3(WEST + 6, FLOOR, MID)), 420.0, null, false)
	if dark: dark.visibility_range_begin = WEST + 5 - SEEN
	EstateSkin.put(self, "mine_portal", Transform3D(Basis.IDENTITY, Vector3(WEST, FLOOR, MID)), 380.0)
	for side in [-1, 1]: solid(Transform3D(Basis.IDENTITY, Vector3(WEST + .3, FLOOR + 3.8, MID + side * 7.5)), Vector3(1.3, 8.6, 5.4))      # the wing walls
	for q in [[278.5, true], [280.4, true], [318.0, false]]:
		var at := Transform3D(Basis.IDENTITY, Vector3(q[0], FLOOR + .04, MID - 2.6))
		_in("ore_cart" if q[1] else "ore_cart_empty", at, 60.0, false)
		solid(at * Transform3D(Basis.IDENTITY, Vector3.UP * .6), Vector3(1.7, 1.2, 1.0))


# --- the hill ------------------------------------------------------------------------

## How high the hill stands at a spot; the valley's own ground where there is none.
func _height(x: float, z: float) -> float:
	var ground := Game.height_at(x, z)
	var side := z - MID
	var off := absf(side)
	var n := _noise.get_noise_2d(x, z)
	var into := x - WEST
	var wide := 7.0 + clampf(into * .5, 0, 9)
	var spread := (3.6 if side > 0 else 5.0) + clampf(into * .75, 0, 16)
	var across := 1.0 - smoothstep(wide, wide + spread, off + n * 1.6 * smoothstep(0.0, 4.0, into))
	var lean := lerpf(.05, 6.5, smoothstep(9.6, 12.5, off))
	var front := smoothstep(0.0, 1.0, (into + lean * .35) / lean + n * .25) if off > 9.6 else 1.0
	var top := 8.35 + 12.0 * smoothstep(.6, 21.0, into) + n * 3.4 * smoothstep(1.5, 9.0, into)
	return maxf(ground - .06, lerpf(FLOOR - .3, FLOOR + top, across * front))


func _hill() -> void:
	var xs := PackedFloat32Array([256.5, 257.7, 258.8, 259.7])
	var x := FACE
	while x < 370.0:
		xs.append(x)
		x += .9 if x < 270 else (1.5 if x < 290 else 3.0)
	var zs := PackedFloat32Array()
	for i in range(-30, 31):
		var k := absf(i)
		zs.append(MID + signf(i) * (k * .8 if k <= 13 else 10.4 + (k - 13) * 1.5))
	var w := zs.size()
	var heights := PackedFloat32Array()
	for a in xs:
		for b in zs: heights.append(_height(a, b))
	var points := PackedVector3Array()
	var normals: PackedVector3Array
	var cover := PackedColorArray()
	var more := PackedByteArray()
	var rocky := PackedFloat32Array()
	for i in xs.size():
		for j in w:
			var i0 := maxi(i - 1, 0)
			var i1 := mini(i + 1, xs.size() - 1)
			var j0 := maxi(j - 1, 0)
			var j1 := mini(j + 1, w - 1)
			if xs[i0] < FACE and absf(zs[j] - MID) < 10.0: i0 = i
			var up := Vector3(-(heights[i1 * w + j] - heights[i0 * w + j]) / maxf(xs[i1] - xs[i0], .1), 1, -(heights[i * w + j1] - heights[i * w + j0]) / (zs[j1] - zs[j0])).normalized()
			# Bulges and clefts, so a cliff is not a sheet of paper; none where it meets wall or ground.
			var p := Vector3(xs[i], heights[i * w + j], zs[j])
			var grown := smoothstep(.0, 3.5, p.y - Game.height_at(p.x, p.z)) * smoothstep(.2, 2.0, absf(p.x - FACE) + maxf(absf(p.z - MID) - 10.6, 0))
			p += up * (_noise.get_noise_3d(p.x * 2.1, p.y * 2.6, p.z * 2.1) * 2.6 + _noise.get_noise_3d(p.x * 5.5, p.y * 7.0, p.z * 5.5) * .9) * grown * smoothstep(.96, .70, up.y)
			points.append(p)
			rocky.append(smoothstep(.90, .74, up.y))
			var wood := smoothstep(-.1, .25, _noise.get_noise_2d(xs[i] * 1.7 + 40, zs[j] * 1.7)) * .9
			var bare := smoothstep(.93, .80, up.y) * .7
			cover.append(Color(wood * (1 - bare), bare, 0, 0))
	normals = _smooth(points, w)
	for i in xs.size():
		for j in w:                                # rock runs down to the foot, whatever way the last corner faces
			var k := i * w + j
			var r := rocky[k]
			for q in [[1, 0], [-1, 0], [0, 1], [0, -1]]:
				if i + q[0] >= 0 and i + q[0] < xs.size() and j + q[1] >= 0 and j + q[1] < w: r = maxf(r, rocky[(i + q[0]) * w + j + q[1]] * .8)
			cover[k] = cover[k] * (1.0 - r)
			more.append_array(PackedByteArray([int(255 * r), 0, 0, 0]))
	var index := PackedInt32Array()
	var solid := PackedVector3Array()
	for i in xs.size() - 1:
		for j in w - 1:
			var a := i * w + j
			if xs[i] < FACE - .01 and absf((zs[j] + zs[j + 1]) * .5 - MID) < 10.7: continue        # the way in and its wing walls
			var stands := false
			for q in [a, a + 1, a + w, a + w + 1]: stands = stands or points[q].y > Game.height_at(points[q].x, points[q].z) + .02
			if not stands: continue
			var quad := [a, a + w, a + 1, a + w, a + w + 1, a + 1]
			for q: int in quad:
				index.append(q)
				solid.append(points[q])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = cover
	arrays[Mesh.ARRAY_CUSTOM0] = more
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	var hill := MeshInstance3D.new()
	hill.name = "Hill"
	hill.mesh = mesh
	hill.material_override = Game.world.ground_material
	hill.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	add_child(hill)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(solid)
	var col := CollisionShape3D.new()
	col.shape = shape
	body.add_child(col)
	add_child(body)
	_clear_and_plant()


## A box of shadow round the galleries. The sun's shadows reach only some thirty metres back towards it,
## so a low morning sun would find its way in under the far side of the hill.
func _shade() -> void:
	var st := SurfaceTool.new()
	var long := 108.0
	for q: Array in [[Vector3(long, .3, 15), Vector3(long * .5, 7.5, 0)], [Vector3(.3, 8, 15), Vector3(long, 3.7, 0)], [Vector3(long, 8, .3), Vector3(long * .5, 3.7, 7.4)], [Vector3(long, 8, .3), Vector3(long * .5, 3.7, -7.4)]]:
		var slab := BoxMesh.new()
		slab.size = q[0]
		st.append_from(slab, 0, Transform3D(Basis.IDENTITY, q[1]))
	var node := MeshInstance3D.new()
	node.name = "Shade"
	node.mesh = st.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	node.position = Vector3(WEST + .1, FLOOR, MID)
	node.visibility_range_end = 150.0
	add_child(node)


static func _smooth(points: PackedVector3Array, w: int) -> PackedVector3Array:
	var sums := PackedVector3Array()
	sums.resize(points.size())
	for i in range(0, points.size() - w, w):
		for j in w - 1:
			var a := i + j
			var n := (points[a + 1] - points[a + w]).cross(points[a + w + 1] - points[a])
			for q in [a, a + 1, a + w, a + w + 1]: sums[q] += n
	for k in sums.size(): sums[k] = sums[k].normalized()
	return sums


## What grew on the old ravine floor is under the hill now; new things grow on top.
func _clear_and_plant() -> void:
	var world: World = Game.world
	for i in world._prop_items.size():
		var item: Array = world._prop_items[i]
		var x := float(item[1])
		var z := float(item[3])
		if x > 255 and x < 372 and absf(z - MID) < 36 and _height(x, z) > float(item[2]) + .25: world.set_prop_hidden(i, true)
	var rng := RandomNumberGenerator.new()
	rng.seed = 90
	var lists := {}
	for i in 420:
		var x := WEST + 1.2 + pow(rng.randf(), 1.7) * 62.0
		var z := MID + rng.randf_range(-24, 24)
		var y := _height(x, z)
		if y < Game.height_at(x, z) + .5: continue
		var steep := absf(_height(x + .8, z) - y) + absf(_height(x, z + .8) - y)
		var id: String = "wall_grass"
		var roll := rng.randf()
		if steep > 1.1: continue
		if roll < .14 and steep < .6 and x > WEST + 3: id = "Bush_Common" if roll < .10 else "Bush_Common_Flowers"
		elif roll < .30: id = "wall_weeds"
		elif roll < .42: id = "wall_flowers"
		elif roll < .56: id = "Fern_1"
		if not lists.has(id): lists[id] = []
		lists[id].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(.8, 1.4)), Vector3(x, y - .05, z)))
	for id: String in lists: Plants.scatter(self, id, lists[id], 70.0)
	for q in [[267.5, -66.5, "Pine_2", .8], [272.5, -76.0, "CommonTree_2", .75], [281.0, -67.5, "Pine_4", .9], [288.0, -75.5, "Pine_1", .95], [297.0, -70.0, "CommonTree_4", .8]]:
		Plants.tree(self, q[2], Transform3D(Basis(Vector3.UP, q[0]).scaled(Vector3.ONE * q[3]), Vector3(q[0], _height(q[0], q[1]) - .1, q[1])))


# --- the yard before it -----------------------------------------------------------------

func _yard() -> void:
	letter("BITUMEN COAL MINE", Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(WEST - .665, FLOOR + 6.40, MID)), .50, Color("#e2cfa4"), 120.0)
	letter("House Frontera", Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(WEST - .665, FLOOR + 6.05, MID)), .22, Color("#e2cfa4"), 60.0)
	EstateSkin.put(self, "mine_rails_out", Transform3D(Basis.IDENTITY, Vector3(WEST, FLOOR + .01, MID - 2.6)), 110.0)
	var track := MID - 2.6 - 3.35
	all([["ore_cart", 251.6, track, 0, 1, .02], ["ore_cart_empty", 249.6, track, PI, 1, .02], ["ore_cart", 233.6, track, 0, 1, .02]])
	place("loading_stage", 233.4, track - 1.6, PI)
	place("wagon", 233.4, track - 5.6, PI / 2)
	place("coal_heap", 226.6, track - 2.6, .4)
	place("coal_heap", 238.0, track - 9.5, 1.9, .8)
	var fan := place("blower", 256.2, MID - 7.0, -PI / 2)
	EstateSkin.put(self, "air_line", fan, 90.0)
	place("helmet_rack", 254.6, MID - 11.0, .15)
	var sign_ := place("board_sign", 247.2, MID + 5.3, -PI / 2 + .25)
	letter("COAL WORKINGS\nHelmets on. Heads down.\nNo vegetable plots.", sign_ * Transform3D(Basis.IDENTITY, Vector3(0, 1.9, .08)), .17)
	_headframe()
	place("spoil_heap", 229.0, MID + 10.2, .3)
	place("spoil_heap", 266.5, MID - 25.0, 2.0, 1.15)
	all([["timber_pile", 251.5, -94.0, .2], ["timber_pile", 251.8, -96.2, .1], ["plank_pile", 255.6, -93.4, 1.4], ["tool_rack", 236.6, -58.1, -PI / 2], ["barrel_water", 252.6, -83.2], ["barrel", 253.2, -82.2], ["crate", 236.0, -84.4, .3], ["crate", 236.4, -83.4, .9],
		["chopping_block", 236.0, -62.8, .4], ["firewood", 248.0, -58.0, PI / 2], ["bench", 240.0, -63.4, 0.0], ["wheelbarrow_earth", 232.6, -65.6, 2.2], ["wheelbarrow", 256.6, -84.4, 4.0], ["handcart", 249.6, -63.9, 1.9],
		["bucket", 253.4, -83.6], ["sack", 236.9, -84.6], ["stool", 241.6, -64.0], ["street_lantern", 247.0, -76.0, 0.0], ["street_lantern", 251.6, -67.0, PI]])
	flush()
	weeds([[229.0, MID + 10.2, 4.4, 26], [247.2, MID + 5.3, .8, 6], [226.6, track - 2.6, 3.2, 10], [251.6, -95.0, 1.9, 12], [262.5, MID + 11.6, 1.6, 8], [261.0, MID - 12.6, 2.2, 14]])
	# Boulders where wall, hill and yard meet.
	for q in [[260.4, -84.6, 1.1, .3], [262.6, -87.4, 1.5, 1.9], [265.6, -91.0, 1.2, 4.0], [260.6, -60.4, .85, 2.4], [263.6, -58.2, 1.0, 5.0], [269.5, -52.2, 1.3, .9]]:
		Plants.put(self, "Rock_Medium_%d" % (1 + int(q[3]) % 3), Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * q[2]), Vector3(q[0], Game.height_at(q[0], q[1]) - .25, q[1])), 160.0, true)


func _headframe() -> void:
	var x := 271.5
	var z := MID + 1.5
	var y := 99.0
	for q in [[-1.7, -1.5], [1.7, -1.5], [-1.7, 1.5], [1.7, 1.5]]: y = minf(y, _height(x + q[0], z + q[1]))
	EstateSkin.put(self, "headframe", Transform3D(Basis(Vector3.UP, .35), Vector3(x, y + .15, z)), 420.0)
