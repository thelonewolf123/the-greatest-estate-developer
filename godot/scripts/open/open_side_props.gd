class_name OpenSideProps
extends Node3D
## What the side jobs look like: the dry well and its root, the short chimney,
## the goat on her shed, three walls and a string, buns that won't stay put.
## Each job's things are redrawn from its step.

const MOUND := Vector3(36.4, 6, 31.6)
const LADDER := Vector3(-77.2, 6, -34.7)
const PILE := Vector3(-79.6, 6, -38.6)
const TABLE := Vector3(-3.9, 0, 5.9)
const HOLE := Vector3(-83.05, 6.95, -33)
const WELL := Vector3(30, 6, 29)

var side: OpenSide
var _roots := {}
var _held := {}
var _buns: Array[Node3D] = []
var _goat: Node3D
var _music: AudioStreamPlayer3D
var _clock := 0.0


func _ready() -> void:
	name = "OpenSideProps"
	for k in ["stone", "goat"]:
		var n := Node3D.new()
		add_child(n)
		n.visible = false
		_held[k] = n
	OpenTown.boxes(_held.stone, [OpenTown.b(Vector3.ZERO, Vector3(.5, .3, .4), OpenTown.PALE)], false, 1.0, 60)
	goat(_held.goat)


static func scales() -> Vector3:
	return OpenFolk.building(6) * Vector3(3.3, 0, 1.0)


static func lamp(i: int) -> Vector3:
	return Vector3(-48 + (-5.6 if i < 5 else 5.6), 6, 34 + (i % 5) * 11)


static func letterbox() -> Vector3:
	return Vector3(-250.4, Game.height_at(-250.4, 73.6), 73.6)


func _root(id: String) -> Node3D:
	if _roots.has(id) and is_instance_valid(_roots[id]): _roots[id].queue_free()
	var n := Node3D.new()
	add_child(n)
	_roots[id] = n
	return n


func flags() -> Dictionary:
	return Game.state.open.flags


func draw(id: String) -> void:
	var root := _root(id)
	call("_draw_" + id, root, side.at(id))


# --- shapes ------------------------------------------------------------------------------

static func ball(root: Node3D, at: Vector3, size: Vector3, c: String, turn := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = _sphere()
	mi.material_override = FolkBody.mat(c)
	root.add_child(mi)
	mi.position = at
	mi.scale = size
	mi.rotation = turn
	return mi


static var _ball: SphereMesh
static func _sphere() -> SphereMesh:
	if _ball == null:
		_ball = SphereMesh.new()
		_ball.radius = 1
		_ball.height = 2
		_ball.radial_segments = 14
		_ball.rings = 7
	return _ball


static func disc(root: Node3D, at: Vector3, r: float, c: Color, shine := .1) -> void:
	var mi := MeshInstance3D.new()
	var m := CylinderMesh.new()
	m.top_radius = r
	m.bottom_radius = r
	m.height = .02
	m.radial_segments = 20
	mi.mesh = m
	var mat := StandardMaterial3D.new()
	mat.albedo_color = c
	mat.roughness = shine
	mi.material_override = mat
	root.add_child(mi)
	mi.position = at


static func words(root: Node3D, at: Vector3, text: String, size := .004, c := Color("bfe9ff")) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = 44
	l.pixel_size = size
	l.outline_size = 12
	l.modulate = c
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.visibility_range_end = 22
	root.add_child(l)
	l.position = at
	return l


## Pim's friend. Front +Z.
static func goat(root: Node3D) -> void:
	ball(root, Vector3(0, .5, 0), Vector3(.2, .22, .36), "e9e2d2")
	ball(root, Vector3(0, .56, -.12), Vector3(.17, .14, .2), "c8a878")
	ball(root, Vector3(0, .72, .32), Vector3(.1, .18, .11), "e9e2d2", Vector3(.5, 0, 0))
	ball(root, Vector3(0, .88, .44), Vector3(.1, .1, .16), "e9e2d2", Vector3(.25, 0, 0))
	ball(root, Vector3(0, .84, .58), Vector3(.062, .055, .06), "c79c8a")
	ball(root, Vector3(0, .72, .54), Vector3(.03, .09, .03), "d8cdb6")
	for s in [-1, 1]:
		ball(root, Vector3(s * .13, .9, .38), Vector3(.1, .03, .05), "c8a878", Vector3(0, 0, s * -.5))
		ball(root, Vector3(s * .075, .92, .52), Vector3(.02, .024, .02), "2a1e18")
		ball(root, Vector3(s * .05, 1.02, .36), Vector3(.022, .1, .026), "6b5a48", Vector3(-.6, 0, 0))
		for z in [.2, -.22]:
			ball(root, Vector3(s * .11, .2, z), Vector3(.045, .21, .05), "e2d9c6")
			ball(root, Vector3(s * .11, .03, z), Vector3(.05, .035, .055), "3a2e26")
	ball(root, Vector3(0, .66, -.38), Vector3(.04, .1, .05), "c8a878", Vector3(.6, 0, 0))


# --- one per job ----------------------------------------------------------------------------

func _draw_well(root: Node3D, step: String) -> void:
	var B := OpenTown.b
	var list := []
	if flags().has("well_fixed"):
		disc(root, WELL + Vector3(0, .62, 0), .62, Color("4c93b8"))
		list.append(B.call(WELL + Vector3(1.25, .22, .9), Vector3(.36, .4, .36), OpenTown.OAK))
	else: disc(root, WELL + Vector3(0, .3, 0), .62, Color("15110f"), 1.0)
	if step in ["dig", "root"]:
		for i in 14: list.append(B.call(WELL.lerp(MOUND, .18 + i * .058) + Vector3(sin(i * 1.7) * .16, .045, cos(i * 1.3) * .16), Vector3(.34, .02, .2), Color("58b9ea"), .35))
	# The mound, the plum tree that did it, and what's left after.
	var open := step in ["root", "tell", "done"]
	for i in 9:
		var a := i * TAU / 9.0
		list.append(B.call(MOUND + Vector3(cos(a) * .85, .1 if not open else .16, sin(a) * .7), Vector3(.62, .3 if not open else .42, .5), Color("6b4b30").lightened(.03 * (i % 3)), a, 0, .2))
	if not open: list.append(B.call(MOUND + Vector3(0, .2, 0), Vector3(1.2, .34, 1.0), Color("73553a"), .3))
	else: disc(root, MOUND + Vector3(0, .05, 0), .66, Color("4c93b8") if step != "root" else Color("2a1c12"), .2)
	if step == "root":
		for i in 5: ball(root, MOUND + Vector3(-.5 + i * .25, .3 + sin(i * 1.2) * .1, .05 * i), Vector3(.2, .13, .13), "6f4a2c", Vector3(0, 0, sin(i * 1.2) * .5))
	OpenTown.boxes(root, list)
	var tree: Node3D = load("res://assets/models/nature/CommonTree_5.gltf").instantiate()
	root.add_child(tree)
	tree.position = MOUND + Vector3(1.7, -.05, 1.5)
	tree.scale = Vector3.ONE * .55
	for i in 9: ball(root, tree.position + Vector3(cos(i * 2.4) * (.7 + i % 3 * .25), 1.9 + (i % 4) * .33, sin(i * 2.4) * (.7 + i % 3 * .25)), Vector3.ONE * .07, "5a2a5e")


## Digging shows: the mound sinks a little with each swing.
func dug(id: String, left: int) -> void:
	if id == "well" and _roots.has("well"): _roots.well.position.y = 0.0 if left == 0 else -.0


func _draw_forge(root: Node3D, step: String) -> void:
	var fixed: bool = flags().has("forge_fixed")
	var B := OpenTown.b
	var top := Vector3(-73.36, 15.15, -34.7)
	var n := 4 if fixed else int(Game.state.open.side.get("forge", {}).get("n", 0))
	var list := []
	for i in n: list.append(B.call(top + Vector3(0, .28 + i * .5, 0), Vector3(.9 - .02 * (i % 2), .5, .98), OpenTown.PALE.darkened(.05 * (i % 2)), 0))
	if fixed: list.append(B.call(top + Vector3(0, 2.32, 0), Vector3(1.12, .16, 1.2), OpenTown.STONE))
	if fixed: root.add_child(OpenTown.smoke(top + Vector3(0, 2.7, 0), 16, 1.1))
	else:
		var s := OpenTown.smoke(Vector3(-70, 8.0, -45.9), 22, 1.2)
		s.direction = Vector3(0, .5, -1)
		root.add_child(s)
		var m := OpenTown.smoke(Vector3(-70, 7.4, -41), 10, 1.0)
		root.add_child(m)
	if step == "build":
		for sx in [-.28, .28]: list.append(B.call(LADDER + Vector3(.55, 2.3, sx), Vector3(.08, 5.0, .08), OpenTown.OAK, 0, 0, -.2))
		for i in 9: list.append(B.call(LADDER + Vector3(.1 + i * .1, .5 + i * .46, 0), Vector3(.06, .06, .56), OpenTown.OAK))
		for i in maxi(0, 6 - n): list.append(B.call(PILE + Vector3((i % 3) * .55 - .5, .17 + (i / 3) * .32, (i / 3) * .1), Vector3(.5, .3, .4), OpenTown.PALE.darkened(.04 * (i % 3)), i * .2))
	OpenTown.boxes(root, list)


func _draw_fiddle(root: Node3D, step: String) -> void:
	var at := OpenTown.STAG + TABLE
	if step == "bench":
		var list := [OpenTown.b(at + Vector3(0, .74, 0), Vector3(1.3, .08, .8), OpenTown.OAK)]
		for sx in [-1, 1]:
			for sz in [-1, 1]: list.append(OpenTown.b(at + Vector3(sx * .56, .36, sz * .3), Vector3(.08, .72, .08), OpenTown.DARK))
		OpenTown.boxes(root, list)
		fiddle(root, Transform3D(Basis(Vector3.UP, .5), at + Vector3(0, .84, 0)), int(Game.state.open.side.fiddle.get("n", 0)) >= 1)
	if flags().has("fiddle"):
		if _music == null:
			_music = AudioStreamPlayer3D.new()
			_music.stream = load("res://assets/audio/fiddle_stag.wav") if ResourceLoader.exists("res://assets/audio/fiddle_stag.wav") else null
			_music.max_distance = 34
			_music.unit_size = 5
			_music.volume_db = -5
			add_child(_music)
			_music.finished.connect(func() -> void: on_hour(Sim.world.clock.hour()))
		on_hour(Sim.world.clock.hour() if Sim.world else 0)


static func fiddle(root: Node3D, at: Transform3D, whole := true) -> void:
	var n := Node3D.new()
	root.add_child(n)
	n.transform = at
	ball(n, Vector3(-.12, 0, 0), Vector3(.12, .035, .1), "8a4a24")
	ball(n, Vector3(.08, 0, 0), Vector3(.1, .035, .085), "8a4a24")
	if whole: ball(n, Vector3(-.02, 0, 0), Vector3(.1, .036, .065), "8a4a24")
	OpenTown.boxes(n, [OpenTown.b(Vector3(.27, .02, 0), Vector3(.24, .025, .03), Color("3a241a")), OpenTown.b(Vector3(.05, .045, 0), Vector3(.5, .006, .02), Color("e9dfc8")), OpenTown.b(Vector3(0, .02, .24), Vector3(.62, .012, .012), Color("6b4a2b"))], false, 1.0, 30)


func _draw_goat(root: Node3D, step: String) -> void:
	var s := OpenSide.SHED
	var list := []
	for sx in [-1, 1]:
		for sz in [-1, 1]: list.append(OpenTown.b(s + Vector3(sx * 1.9, 1.65, sz * 1.35), Vector3(.18, 3.3, .18), OpenTown.DARK))
	list.append(OpenTown.b(s + Vector3(0, 3.36, 0), Vector3(4.4, .16, 3.2), OpenTown.OAK))
	for i in 7: list.append(OpenTown.b(s + Vector3(-1.95 + i * .65, 3.45, 0), Vector3(.56, .06, 3.3), OpenTown.OAK.lightened(.05 * (i % 2))))
	for y in 5:
		for x in 7 - y % 2: list.append(OpenTown.b(s + Vector3(-1.5 + x * .5 + (y % 2) * .25, .2 + y * .34, .6), Vector3(.34, .32, 1.1), Color("8a6038").lightened(.06 * ((x + y) % 3)), 0))
	OpenTown.boxes(root, list)
	OpenTown.solid(root, s + Vector3(0, 3.36, 0), Vector3(4.4, .2, 3.2))
	OpenTown.solid(root, s + Vector3(0, 1.0, .6), Vector3(3.4, 2.0, 1.2))
	for sx in [-1, 1]:
		for sz in [-1, 1]: OpenTown.solid(root, s + Vector3(sx * 1.9, 1.65, sz * 1.35), Vector3(.2, 3.3, .2))
	_goat = null
	if side.carry == "goat": return
	var up: bool = step in ["", "up"] or flags().has("goat_back")
	_goat = Node3D.new()
	root.add_child(_goat)
	_goat.position = s + (Vector3(.3, 3.48, -.2) if up else Vector3(-2.8, 0, -2.2))
	_goat.rotation.y = 2.6
	goat(_goat)


func _draw_bread(root: Node3D, step: String) -> void:
	_buns.clear()
	var frame := OpenFolk.building(21)
	var fixed: bool = flags().has("bread")
	var tray := Node3D.new()
	root.add_child(tray)
	tray.transform = frame * Transform3D(Basis.IDENTITY, Vector3(3.36, .9, 1.0))
	for i in 5:
		var bun := ball(tray, Vector3(-.3 + (i % 2) * .5, .07, -.9 + i * .42), Vector3(.1, .075, .1), "c98a45")
		_buns.append(bun)
	set_meta("still", fixed)
	if step == "measure" or step == "jack":
		for c in OpenSide.CORNERS:
			var at := side.corner(c)
			var known: bool = flags().has("lvl_" + c)
			OpenTown.boxes(root, [OpenTown.b(at + Vector3(0, .03, 0), Vector3(.5, .05, .12), Color("e0c06a"), .3), OpenTown.b(at + Vector3(0, .07, 0), Vector3(.12, .03, .06), Color("7ec3a0"), .3)], false, 1.0, 20)
			if known: words(root, at + Vector3(0, .55, 0), "0" if int(OpenSide.CORNERS[c][2]) == 0 else "−%d cm" % int(OpenSide.CORNERS[c][2]))
	if fixed:
		var j := side.corner("shelf")
		OpenTown.boxes(root, [OpenTown.b(j + Vector3(0, .14, 0), Vector3(.34, .28, .34), Color("4b4f55")), OpenTown.b(j + Vector3(0, .34, 0), Vector3(.1, .2, .1), Color("8d949c")), OpenTown.b(j + Vector3(.2, .2, 0), Vector3(.5, .04, .04), OpenTown.OAK, .4)], false, 1.0, 20)


func _draw_tilda(root: Node3D, step: String) -> void:
	var list := []
	var lean := {"tidy": .11, "tall": .03, "ugly": 0.0}
	for w in OpenSide.WALLS:
		var at: Vector3 = OpenSide.WALLS[w][1]
		var rows := 7 if w == "tall" else 5
		for r in rows:
			for i in 4:
				var rough: float = .09 if w == "ugly" else .02
				var c: Color = [OpenTown.STONE, OpenTown.PALE][(r + i) % 2] if w != "ugly" else [Color("7a6a5a"), Color("9a8a70"), Color("6b6f66")][(r * 2 + i) % 3]
				list.append(OpenTown.b(at + Vector3((i - 1.5) * .52 + (r % 2) * .13 + sin(r * 3.1 + i) * rough, .2 + r * .37, lean[w] * r * .5 + cos(i * 2.7 + r) * rough), Vector3(.5, .35, .42), c, sin(i * 1.9 + r) * rough))
		OpenTown.solid(root, at + Vector3(0, rows * .19, .1), Vector3(2.2, rows * .37, .6))
		if flags().has("wall_" + w) and step in ["walls", "say"]:
			list.append(OpenTown.b(at + Vector3(0, 1.1, -.36), Vector3(.015, 1.7, .015), Color("f3e9cf")))
			list.append(OpenTown.b(at + Vector3(0, .28, -.36), Vector3(.09, .16, .09), Color("b3914e"), .6))
			words(root, at + Vector3(0, rows * .37 + .5, 0), {"tidy": "out by 4 cm", "tall": "out by 1 cm", "ugly": "true"}[w], .005)
	if step == "bench":
		var r := 3.1
		for i in 24:
			var a := i * TAU / 24.0
			list.append(OpenTown.b(OpenSide.BENCH + Vector3(cos(a) * r, .1, sin(a) * r), Vector3(.05, .03, .84), Color("f3e9cf"), -a))
			if i % 6 == 0: list.append(OpenTown.b(OpenSide.BENCH + Vector3(cos(a) * r, .2, sin(a) * r), Vector3(.09, .5, .09), OpenTown.OAK))
	OpenTown.boxes(root, list)


func _draw_scales(root: Node3D, step: String) -> void:
	var at := scales() + Vector3(0, .88, 0)
	var tip := .16 if step in ["", "weigh"] else .22 if step == "pan" else 0.0
	var frame := OpenFolk.building(6).basis.get_euler().y
	var list := [OpenTown.b(at + Vector3(0, .03, 0), Vector3(.46, .05, .2), Color("9c7a3c"), frame), OpenTown.b(at + Vector3(0, .26, 0), Vector3(.05, .46, .05), Color("9c7a3c"), frame), OpenTown.b(at + Vector3(0, .48, 0), Vector3(.7, .035, .035), Color("c9a45a"), frame, 0, tip)]
	var arm := Basis(Vector3.UP, frame)
	for s in [-1, 1]:
		var pan := at + arm * Vector3(s * .33, .3 + s * tip * .33, 0)
		list.append(OpenTown.b(pan, Vector3(.24, .02, .24), Color("c9a45a"), frame))
		list.append(OpenTown.b(pan + Vector3(0, .09, 0), Vector3(.012, .18, .012), Color("6b5a3a"), frame))
		if s == 1: list.append(OpenTown.b(pan + Vector3(0, .07, 0), Vector3(.12, .12, .12), Color("55585c"), frame))
		elif step == "pan": list.append(OpenTown.b(pan + Vector3(0, .11, 0), Vector3(.13, .2, .13), Color("a8623c"), frame + .4))
	OpenTown.boxes(root, list, false, 1.0, 30)


func _draw_lamps(root: Node3D, step: String) -> void:
	if step != "light": return
	# Oil cans at the feet of the posts still to do.
	var list := []
	for i in OpenSide.LAMP_POSTS:
		if flags().has("lamp_%d" % i): continue
		list.append(OpenTown.b(lamp(i) + Vector3(.35, .16, .2), Vector3(.22, .3, .22), Color("b0672f"), .4))
		list.append(OpenTown.b(lamp(i) + Vector3(.35, .36, .2), Vector3(.06, .12, .06), Color("8d4f22"), .4))
	OpenTown.boxes(root, list, false, 1.0, 60)


func _draw_mortar(root: Node3D, step: String) -> void:
	var list := []
	# Courses of the wall with the joints gone, and lime dust below.
	for r in 5:
		for i in 5:
			var hole := Vector2(i - 2, r - 2).length() < 2.3
			var at := HOLE + Vector3(-.02 if hole else .02, (r - 2) * .36, (i - 2) * .62 + (r % 2) * .3)
			list.append(OpenTown.b(at, Vector3(.1, .3, .54), OpenTown.STONE.darkened(.06 * ((r + i) % 3))))
	list.append(OpenTown.b(HOLE + Vector3(-.05, 0, 0), Vector3(.06, 1.95, 3.2), Color("1d1815")))
	for i in 7: list.append(OpenTown.b(Vector3(HOLE.x + .5 + (i % 3) * .3, 6.03, HOLE.z - 1.0 + i * .33), Vector3(.3, .05, .22), Color("eee6d2"), i))
	if step in ["hunt", "tell", "done"]:
		var path := [Vector2(-82.0, -32), Vector2(-81.0, -26), Vector2(-84.0, -22), Vector2(-92.0, -21.4), Vector2(-101, -22.6), Vector2(-106, -23)]
		for k in path.size() - 1:
			for i in 8:
				var q: Vector2 = path[k].lerp(path[k + 1], i / 8.0) + Vector2(sin(i * 5.1 + k), cos(i * 3.7 + k)) * .35
				list.append(OpenTown.b(Vector3(q.x, Game.height_at(q.x, q.y) + .04, q.y), Vector3(.2, .05, .16), Color("eee6d2"), i * 1.3))
	OpenTown.boxes(root, list, false, 1.0, 120)
	if step in ["tell", "done"]:
		for i in 3:
			var p := OpenSide.CLAY + Vector3(cos(i * 2.1) * 4.0, 0, sin(i * 2.1) * 4.0)
			p.y = Game.height_at(p.x, p.z) + .3
			var shell := MeshInstance3D.new()
			shell.mesh = Gravelback.stone(11 + i)
			shell.material_override = FolkBody.mat("75716b")
			root.add_child(shell)
			shell.position = p
			shell.scale = Vector3(.8, .5, .7)


func _draw_letters(root: Node3D, _step: String) -> void:
	var at := letterbox()
	OpenTown.boxes(root, [
		OpenTown.b(at + Vector3(0, .55, 0), Vector3(.1, 1.1, .1), OpenTown.DARK), OpenTown.b(at + Vector3(0, 1.2, 0), Vector3(.3, .32, .44), Color("35607c")), OpenTown.b(at + Vector3(.155, 1.24, 0), Vector3(.01, .03, .26), Color("14212b")),
		OpenTown.b(Vector3(-251.9, Game.height_at(-256, 72) + 1.0, 72), Vector3(.12, 2.12, 1.22), Color("35607c")), OpenTown.b(Vector3(-251.82, Game.height_at(-256, 72) + 1.0, 72.4), Vector3(.05, .08, .08), Color("c9a45a")),
	], false, 1.0, 120)


# --- every frame ---------------------------------------------------------------------------------

func on_hour(hour: int) -> void:
	if _music == null or _music.stream == null: return
	_music.global_position = OpenTown.STAG + Vector3(5.6, 1.4, 1.6)
	var on := hour >= 17 and hour < 23
	if on and not _music.playing: _music.play()
	elif not on: _music.stop()


func _process(delta: float) -> void:
	_clock += delta
	var p := Game.player as Player
	if p == null or side == null: return
	for k in _held:
		_held[k].visible = side.carry == k
		if side.carry == k:
			_held[k].global_position = p.global_position + p.facing() * .5 + Vector3.UP * (1.05 if k == "stone" else .78)
			_held[k].rotation.y = p.body.rotation.y + (PI / 2 if k == "goat" else 0.0)
	if _goat and is_instance_valid(_goat) and _goat.global_position.distance_to(p.global_position) < 40.0:
		_goat.rotation.y = 2.6 + sin(_clock * .4) * .9
		_goat.position.y += (absf(sin(_clock * 1.6)) * .03 - .015) * delta
	if not _buns.is_empty() and is_instance_valid(_buns[0]) and not bool(get_meta("still", false)) and _buns[0].global_position.distance_to(p.global_position) < 14.0:
		for i in _buns.size():                 # off they go, down the slope and onto the floor
			var u := fmod(_clock * .32 + i * .21, 1.0)
			var roll := clampf(u * 1.5 - .4, 0.0, 1.0)
			_buns[i].position = Vector3(-.3 + (i % 2) * .5 - roll * .1, .07 - (maxf(0.0, roll - .72) * 3.0 if roll > .72 else 0.0), -.9 + i * .42 + roll * -1.5)
			_buns[i].rotation.x = -roll * 14.0
