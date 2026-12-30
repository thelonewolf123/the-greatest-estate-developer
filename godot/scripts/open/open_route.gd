class_name OpenRoute
extends RefCounted
## Walking routes that know about doors. The baked navigation grid covers the
## open ground; inside buildings a few hand-placed points lead round the
## furniture to the door and out.

## Points in a building's own space (x, height, z), and which ones connect.
const PUB := {
	"at": [[0, 0, 9.6], [0, 0, 6.4], [0, 0, 3.0], [0, 0, -2.75], [4.5, 0, -2.75], [4.5, 0, -5.6], [-4.5, 0, -2.75], [-4.5, 0, -5.4], [5.9, 0, 3.4], [6.0, 0, -2.75], [-5.9, 0, 3.6], [-6.0, 0, -2.75]],
	"to": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [3, 6], [6, 7], [2, 8], [8, 9], [9, 4], [2, 10], [10, 11], [11, 6], [1, 8], [1, 10]],
}
const MANOR := {
	"at": [[0, 0, 13.0], [0, 0, 9.0], [0, 0, 5.6], [0, 0, 0.0], [0, 0, -5.6], [6.4, 0, 5.6], [6.4, 0, -5.6], [-6.4, 0, 5.6], [-6.4, 0, -5.6],
		[-10.4, 0, 5.8], [-16.0, 0, 5.8], [-18.24, 0, 2.0], [-18.24, 3.6, -7.6], [-15.6, 3.6, -5.6], [-10.6, 3.6, -5.6], [-10.6, 3.6, 0.6], [-10.6, 3.6, 8.0], [10.4, 0, 5.8], [10.4, 0, -5.0], [-10.4, 0, -5.0]],
	"to": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 6], [6, 4], [2, 7], [7, 8], [8, 4], [7, 9], [9, 10], [10, 11], [11, 12], [12, 13], [13, 14], [14, 15], [15, 16], [5, 17], [6, 18], [8, 19]],
}

static var _doors := {}            ## building index: {frame, half: Vector2}


## The building a point is inside, or -1.
static func inside(p: Vector3) -> int:
	if Game.world == null: return -1
	if _doors.is_empty():
		var list: Array = Game.world.meta.buildings
		for i in list.size():
			var h: Array = list[i]
			_doors[i] = {"kind": str(h[0]), "frame": Transform3D(Basis(Vector3.UP, float(h[5] if h.size() > 5 else 0) * PI / 2), Vector3(h[1], 6, h[2])), "half": Vector2(float(h[3]) * .5, float(h[4]) * .5)}
	for i in _doors:
		var d: Dictionary = _doors[i]
		if absf(p.x - d.frame.origin.x) > 24 or absf(p.z - d.frame.origin.z) > 24: continue
		var q: Vector3 = d.frame.affine_inverse() * p
		if absf(q.x) < d.half.x and absf(q.z) < d.half.y: return i
	return -1


static func find(from: Vector3, to: Vector3) -> PackedVector3Array:
	var a := inside(from)
	var b := inside(to)
	var out := PackedVector3Array()
	if a == b and a >= 0:
		out.append_array(_within(a, from, to))
		out.append(to)
		return out
	var start := from
	var end := to
	if a >= 0:
		start = _doors[a].frame * Vector3(0, 0, _doors[a].half.y + 1.8)
		out.append_array(_within(a, from, start))
	if b >= 0: end = _doors[b].frame * Vector3(0, 0, _doors[b].half.y + 1.8)
	if Game.nav:
		# Over the river means over the bridge, on at one end and off at the other.
		var east := Vector3(OpenTown.BANK_E + 5, 6, OpenTown.BRIDGE_Z)
		var west := Vector3(OpenTown.BANK_W - 4, 6, OpenTown.BRIDGE_Z)
		if start.x > OpenTown.BANK_E + 1 and end.x < OpenTown.BANK_W - 1 and _bridge_open():
			out.append_array(Game.nav.find_path(start, east))
			out.append(west)
			out.append_array(Game.nav.find_path(west, end))
		elif start.x < OpenTown.BANK_W - 1 and end.x > OpenTown.BANK_E + 1 and _bridge_open():
			out.append_array(Game.nav.find_path(start, west))
			out.append(east)
			out.append_array(Game.nav.find_path(east, end))
		else: out.append_array(Game.nav.find_path(start, end))
	if b >= 0: out.append_array(_within(b, end, to))
	out.append(to)
	return out


static func _bridge_open() -> bool:
	return Game.state.has("open") and Game.state.open.works.bridge.st == "done"


static func _within(i: int, from: Vector3, to: Vector3) -> PackedVector3Array:
	var d: Dictionary = _doors[i]
	var graph: Dictionary
	match d.kind:
		"pub": graph = PUB
		"manor": graph = MANOR
		_: graph = {"at": [[0, 0, d.half.y + 1.8], [0, 0, d.half.y - 1.2]], "to": [[0, 1]]}
	var inv: Transform3D = d.frame.affine_inverse()
	var a := _nearest(graph.at, inv * from)
	var b := _nearest(graph.at, inv * to)
	var out := PackedVector3Array()
	for n in _walk(graph, a, b):
		var p: Array = graph.at[n]
		out.append(d.frame * Vector3(p[0], p[1], p[2]))
	return out


static func _nearest(at: Array, p: Vector3) -> int:
	var best := 0
	var bd := INF
	for i in at.size():
		var d := Vector3(at[i][0], at[i][1] * 6.0, at[i][2]).distance_to(Vector3(p.x, p.y * 6.0, p.z))
		if d < bd:
			bd = d
			best = i
	return best


static func _walk(graph: Dictionary, a: int, b: int) -> Array:
	var from := {a: -1}
	var queue := [a]
	while not queue.is_empty():
		var n: int = queue.pop_front()
		if n == b: break
		for e in graph.to:
			var m: int = e[1] if e[0] == n else e[0] if e[1] == n else -1
			if m >= 0 and not from.has(m):
				from[m] = n
				queue.append(m)
	if not from.has(b): return [b]
	var out := [b]
	while from[out[0]] != -1: out.push_front(from[out[0]])
	return out
