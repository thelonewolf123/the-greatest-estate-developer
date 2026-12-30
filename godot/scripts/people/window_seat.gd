class_name WindowSeat
extends Node3D
## Somebody at an upstairs window over the market: the sash is taken out of the shared casements, a dim room
## put behind it, and one of the town leans on the sill. In the first chapters they step back when Lloyd comes by.

## House in the world's list, which window of its front (see the mesh's own list), who, hours, what they do.
const SEATS := [
	{"house": 22, "window": 4, "look": {"kind": "oldwoman", "n": 41, "top": "7a4a3a"}, "from": 7.5, "to": 17.5, "doing": ["IdleCrossed", "Talk", "IdleCrossed", "Listen"]},
	{"house": 24, "window": 5, "look": {"kind": "woman", "n": 63, "top": "8a6a3c"}, "from": 9.0, "to": 19.0, "doing": ["Listen", "IdleCrossed", "Talk_2", "Think"]},
	{"house": 21, "window": 4, "look": {"kind": "man", "n": 17, "top": "4c5a4a"}, "from": 16.0, "to": 20.5, "doing": ["IdleCrossed", "Listen"]},
]
const LINES := ["Mind your heads! ...Too late. Sorry!", "I can see everything from here. Everything.", "He walks differently now. Straight lines.", "Bread's cheaper at the far stall. Don't say I said so."]
const SILL := -.80                        ## from the window's middle

var member: Crowd.Member
var seat := {}
var out := Vector3.BACK                   ## the way the window looks
var ready_ := false
var _back := 0.0
var _turn := 0.0
var _hush := 8.0


static func all(crowd: Crowd) -> Array[WindowSeat]:
	var got: Array[WindowSeat] = []
	for s: Dictionary in SEATS:
		var w := WindowSeat.new()
		w.seat = s
		crowd.add_child(w)
		if w._open(): got.append(w)
		else: w.queue_free()
	return got


## Finds the house's window among the shared ones and takes its glass out.
func _open() -> bool:
	var b: Array = Game.world.meta.buildings[int(seat.house)]
	var yaw := float(b[5] if b.size() > 5 else 0) * PI / 2
	var frame := Transform3D(Basis(Vector3.UP, yaw), Vector3(b[1], Game.height_at(b[1], b[2]), b[2]))
	var best: Array = []
	for mi: MultiMeshInstance3D in Crowd.here.get_parent().find_children("*", "MultiMeshInstance3D", true, false):
		if mi.multimesh == null or mi.multimesh.mesh == null: continue
		if mi.multimesh.mesh != EstateSkin.mesh("win_oak_a"): continue
		for i in mi.multimesh.instance_count:
			var t: Transform3D = mi.global_transform * mi.multimesh.get_instance_transform(i)
			var q := frame.affine_inverse() * t.origin
			if q.y < 4.6 or q.y > 6.4 or q.z < float(b[4]) * .5 - 1.0 or absf(q.x) > float(b[3]) * .5: continue
			best.append([q.x, mi, i, t])
	if best.size() < 2: return false
	best.sort_custom(func(x, y): return x[0] < y[0])
	var one: Array = best[int(seat.window) % best.size()]
	var mi: MultiMeshInstance3D = one[1]
	global_transform = one[3].orthonormalized()
	mi.multimesh = mi.multimesh.duplicate()
	mi.multimesh.set_instance_transform(one[2], Transform3D(Basis.from_scale(Vector3.ONE * .0001), mi.multimesh.get_instance_transform(one[2]).origin))
	var sash := MeshInstance3D.new()
	sash.mesh = DonkeyCart._piece(EstateSkin.mesh("win_oak_a"), func(c: Vector3, size: Vector3) -> bool: return not (absf(c.x) < .1 and absf(c.y) < .3 and c.z < .1 and size.x < 1.30))
	sash.material_override = mi.material_override
	add_child(sash)
	_room()
	return true


## A dim room, as much of it as shows from the street.
func _room() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var x := 1.0
	var y := 1.05
	var z := -1.5
	for f: Array in [[Vector3(-x, -y, z), Vector3(x, -y, z), Vector3(x, y, z), Vector3(-x, y, z), .55], [Vector3(-x, -y, 0), Vector3(-x, -y, z), Vector3(-x, y, z), Vector3(-x, y, 0), .8], [Vector3(x, -y, z), Vector3(x, -y, 0), Vector3(x, y, 0), Vector3(x, y, z), .8], [Vector3(-x, y, z), Vector3(x, y, z), Vector3(x, y, 0), Vector3(-x, y, 0), .35], [Vector3(-x, -y, 0), Vector3(x, -y, 0), Vector3(x, -y, z), Vector3(-x, -y, z), 1.0]]:
		st.set_color(Color(f[4], f[4], f[4]))
		for i in [0, 2, 1, 0, 3, 2]: st.add_vertex(f[i])
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color("2a2018")
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	var room := MeshInstance3D.new()
	room.mesh = st.commit()
	room.material_override = m
	room.visibility_range_end = 60.0
	add_child(room)


func tick(delta: float, me: Vector3) -> void:
	var h := Sim.world.clock.hour_f()
	var here := h > float(seat.from) and h < float(seat.to) and not WeatherSystem.raining(Sim.world) and me.distance_to(global_position) < 60.0
	if here and member == null: member = Crowd.here.tied("sill%d" % int(seat.house), seat.look, self, Vector3.ZERO, "IdleCrossed", 0.0)
	if member == null: return
	if not here:
		if member.out: Crowd.here.away(member)
		return
	member.out = true
	var shy: bool = Game.mode == "novel" and Crowd.here.chapter() < 4 and Vector2(me.x - global_position.x, me.z - global_position.z).length() < 11.0
	_back = move_toward(_back, 1.0 if shy else 0.0, delta * .8)
	_turn -= delta
	if _turn <= 0.0:
		_turn = randf_range(6.0, 14.0)
		member.clip = seat.doing.pick_random()
		member.t = 0.0
	var tall := float(People.cast()[member.who].height)
	member.place = Transform3D(Basis(Vector3.RIGHT, .21 * (1.0 - _back)) * Basis(Vector3.UP, sin(_turn * .4) * .30), Vector3(-.05, SILL - tall * .54, -.52 - _back * .7))
	_hush -= delta
	if _hush <= 0.0 and not shy and member.whole and Crowd.here._bubble_left <= 0.0 and me.distance_to(global_position) < 11.0:
		_hush = randf_range(40.0, 80.0)
		Crowd.here._say(member, LINES.pick_random())
