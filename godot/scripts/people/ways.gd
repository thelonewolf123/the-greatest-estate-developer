class_name Ways
extends Node
## Where people can walk, and how they get past each other.
##
## The map is read from the real collision boxes, a few square metres at a time, nearest to Lloyd first and
## again every so often. So a stall, a table or a cart that anybody adds counts by itself: give it a solid
## box and people walk round it. Nothing has to be baked or listed.
##
##   var w := Ways.join(node)                    someone who walks (or just stands in the way)
##   node.global_position = w.step(goal, pace, delta)    next place on the way there; w.there when arrived
##   Ways.room(at)                               the nearest spot to stand that is not inside anything
##
## People keep to the ground floor of the map. Upstairs they follow the hand-placed points in OpenRoute.

const CELL := .4
const TILE := 24                             ## cells a side; one tile is read in one go
const BODY := .31                            ## shoulders
const KNEE := .34                            ## what they step over
const HEAD := 1.66
const PEOPLE := 16                           ## collision layer of people's bodies: they stop Lloyd, not the camera
const BUDGET := 1200                         ## microseconds a frame for reading the map
const AGAIN := 25.0                          ## seconds until a tile near Lloyd is read again
## The parts of the world with a fine map: [x, z, width, depth]. Elsewhere the baked two-metre grid does.
const DISTRICTS := [[-100.0, -132.0, 200.0, 236.0], [-322.0, -164.0, 78.0, 72.0], [-262.0, 34.0, 44.0, 52.0], [-182.0, 40.0, 28.0, 40.0]]

static var here: Ways

var walkers: Array[Walker] = []
var _maps: Array[Map] = []
var _near := {}                              ## Vector2i of two-metre squares -> walkers in them
var _tick := 0
var _cursor := 0
var _probe := CylinderShape3D.new()
var _block := BoxShape3D.new()
var _q := PhysicsShapeQueryParameters3D.new()
var _lloyd: Walker
var _push := Vector3.ZERO                    ## which way Lloyd wants to go, also when somebody stands there
var _asked := 0                              ## ways looked for this frame: two at most, the others wait their turn
var dread := 0.0                             ## how wide a berth people give Lloyd, metres
var spent := [0, 0, 0]                       ## microseconds on reading, on finding ways, on walking (for tests)


class Map:
	extends RefCounted
	var rect: Rect2
	var cols := 0
	var rows := 0
	var star := AStarGrid2D.new()
	var solid := PackedByteArray()            ## 0 open, 1 solid
	var read := PackedFloat32Array()          ## when each tile was last read, -1 for never
	var tiles := Vector2i.ZERO

	func _init(r: Array) -> void:
		rect = Rect2(r[0], r[1], r[2], r[3])
		cols = int(rect.size.x / CELL)
		rows = int(rect.size.y / CELL)
		star.region = Rect2i(0, 0, cols, rows)
		star.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
		star.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
		star.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
		star.update()
		solid.resize(cols * rows)
		tiles = Vector2i(ceili(cols / float(TILE)), ceili(rows / float(TILE)))
		read.resize(tiles.x * tiles.y)
		read.fill(-1.0)

	func cell(p: Vector3) -> Vector2i:
		return Vector2i(floori((p.x - rect.position.x) / CELL), floori((p.z - rect.position.y) / CELL))

	func has(c: Vector2i) -> bool:
		return c.x >= 0 and c.y >= 0 and c.x < cols and c.y < rows

	func spot(c: Vector2i) -> Vector3:
		var x := rect.position.x + (c.x + .5) * CELL
		var z := rect.position.y + (c.y + .5) * CELL
		return Vector3(x, 0, z)

	func open(c: Vector2i) -> bool:
		return has(c) and solid[c.y * cols + c.x] == 0


## Someone on foot.
class Walker:
	extends RefCounted
	var node: Node3D
	var radius := .3
	var vel := Vector3.ZERO
	var there := true
	var stands := true                        ## not going anywhere: others plan round them
	var body: AnimatableBody3D
	var claim := Vector3.INF                  ## a spot they are on their way to: nobody else takes it
	var _goal := Vector3.INF
	var _path := PackedVector3Array()
	var _i := 0
	var _end := Vector3.INF                   ## where the way really ends: as near to the goal as a person can get
	var _aim := Vector3.INF
	var _look := 0.0                          ## seconds until they look where they are going again
	var _best := INF                          ## nearest they have been to the goal
	var _stall := 0.0
	var _tries := 0
	var _stamp := Vector2i(-9999, -9999)
	var _map: Map
	var _side := 1.0
	var _pressed := 0.0                       ## seconds Lloyd has been pushing at them

	func step(goal: Vector3, pace: float, delta: float) -> Vector3:
		return Ways.here._step(self, goal, pace, delta)

	## Where they are heading just now.
	func aim() -> Vector3:
		return _aim if _aim != Vector3.INF else node.global_position

	## Put them somewhere at once, standing.
	func put(at: Vector3) -> void:
		if not Ways.here: return
		Ways.here._unsettle(self)
		node.global_position = at
		halt()

	## Someone standing makes room for Lloyd when he comes straight at them. Returns where to be.
	func make_way(delta: float) -> Vector3:
		return Ways.here._make_way(self, delta) if Ways.here else node.global_position

	func halt() -> void:
		vel = Vector3.ZERO
		there = true
		_goal = Vector3.INF
		_end = Vector3.INF
		_path = PackedVector3Array()
		if not stands: Ways.here._settle(self)


static func join(node: Node3D, radius := .3, solid_ := false) -> Walker:
	var w := Walker.new()
	w.node = node
	w.radius = radius
	if here == null: return w
	here.walkers.append(w)
	if solid_:
		w.body = AnimatableBody3D.new()
		w.body.sync_to_physics = false
		w.body.collision_layer = PEOPLE
		w.body.collision_mask = 0
		var col := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = .24
		cap.height = 1.6
		col.shape = cap
		col.position.y = .85
		w.body.add_child(col)
		node.add_child(w.body)
	node.tree_exited.connect(func() -> void:
		if is_instance_valid(here):
			here._unsettle(w)
			here.walkers.erase(w))
	return w


## The nearest place to stand to `at` (same floor) that is not inside anything, nor on top of somebody.
static func room(at: Vector3, reach := 4.0, but: Node3D = null) -> Vector3:
	return here._room(at, reach, but) if here else at


## Somewhere near `home` to stroll to: room to stand, and no wall in between.
static func stroll(home: Vector3, reach: float, but: Node3D = null) -> Vector3:
	if here == null: return home
	for i in 8:
		var a := randf() * TAU
		var p := home + Vector3(cos(a), 0, sin(a)) * lerpf(minf(1.0, reach), reach, sqrt(randf()))
		if not here._upstairs(home): p.y = Game.height_at(p.x, p.z)
		if absf(p.y - home.y) < 1.2 and here._clear(p) and not here._taken(p, but) and not here._wall_between(home, p): return p
	return home


static func clear(at: Vector3) -> bool:
	return here == null or here._clear(at)


## The way from one place to another, round everything solid.
static func route(from: Vector3, to: Vector3) -> PackedVector3Array:
	return here._route(from, to) if here else PackedVector3Array([to])


func _enter_tree() -> void:
	here = self
	name = "Ways"
	process_priority = -5
	process_mode = Node.PROCESS_MODE_PAUSABLE


func _exit_tree() -> void:
	if here == self: here = null


func _ready() -> void:
	_probe.radius = BODY
	_probe.height = HEAD - KNEE
	_q.collision_mask = 1
	_q.margin = 0.0
	for d in DISTRICTS: _maps.append(Map.new(d))


# --- reading the map ------------------------------------------------------------------

func _map_at(p: Vector3) -> Map:
	for m in _maps:
		if m.rect.has_point(Vector2(p.x, p.z)): return m
	return null


func _solid_there(shape: Shape3D, at: Vector3) -> bool:
	_q.shape = shape
	_q.transform = Transform3D(Basis.IDENTITY, at)
	for hit in _world().intersect_shape(_q, 8):
		if hit.collider is StaticBody3D: return true      # people and loose things are not walls
	return false


func _world() -> PhysicsDirectSpaceState3D:
	return get_viewport().world_3d.direct_space_state


## Is there room for a person here? Works on any floor.
func _clear(at: Vector3) -> bool:
	return not _solid_there(_probe, at + Vector3.UP * ((KNEE + HEAD) * .5))


func _read(m: Map, t: Vector2i) -> void:
	var from := t * TILE
	var to := Vector2i(mini(from.x + TILE, m.cols), mini(from.y + TILE, m.rows))
	m.read[t.y * m.tiles.x + t.x] = Time.get_ticks_msec() * .001
	_read_part(m, from, to)
	# People keep a little away from walls and tables where there is room to.
	for y in range(from.y, to.y):
		for x in range(from.x, to.x):
			var i := y * m.cols + x
			if m.solid[i]: continue
			var close := (x > 0 and m.solid[i - 1]) or (x < m.cols - 1 and m.solid[i + 1]) or (y > 0 and m.solid[i - m.cols]) or (y < m.rows - 1 and m.solid[i + m.cols])
			m.star.set_point_weight_scale(Vector2i(x, y), 2.6 if close else 1.0)


func _read_part(m: Map, from: Vector2i, to: Vector2i) -> void:
	var size := Vector2(to - from) * CELL
	var mid := m.spot(from) + Vector3(size.x - CELL, 0, size.y - CELL) * .5
	mid.y = Game.height_at(mid.x, mid.z)
	var one := to - from == Vector2i.ONE
	var hit: bool
	if one: hit = _solid_there(_probe, mid + Vector3.UP * ((KNEE + HEAD) * .5))
	else:
		_block.size = Vector3(size.x + BODY * 2, HEAD - KNEE, size.y + BODY * 2)
		hit = _solid_there(_block, mid + Vector3.UP * ((KNEE + HEAD) * .5))
	if one or not hit:
		for y in range(from.y, to.y):
			for x in range(from.x, to.x):
				var i := y * m.cols + x
				if m.solid[i] != int(hit):
					m.solid[i] = int(hit)
					m.star.set_point_solid(Vector2i(x, y), hit)
		return
	var half := (from + to) / 2
	for part in [[from, half], [Vector2i(half.x, from.y), Vector2i(to.x, half.y)], [Vector2i(from.x, half.y), Vector2i(half.x, to.y)], [half, to]]:
		if part[1].x > part[0].x and part[1].y > part[0].y: _read_part(m, part[0], part[1])


func _sure(m: Map, c: Vector2i) -> bool:
	var t := c / TILE
	if m.read[t.y * m.tiles.x + t.x] >= 0.0: return false
	_read(m, t)
	return true


## Read whatever is unread or out of date, nearest to Lloyd first, a little every frame.
func _keep_up() -> void:
	if Game.player == null or not is_instance_valid(Game.player): return
	var p: Vector3 = Game.player.global_position
	var m := _map_at(p)
	if m == null: return
	var until := Time.get_ticks_usec() + BUDGET
	var now := Time.get_ticks_msec() * .001
	var mid := m.cell(p) / TILE
	var n := 0
	while Time.get_ticks_usec() < until and n < 60:
		n += 1
		_cursor = (_cursor + 1) % (13 * 13)
		var t := mid + _ring(_cursor)
		if t.x < 0 or t.y < 0 or t.x >= m.tiles.x or t.y >= m.tiles.y: continue
		var last := m.read[t.y * m.tiles.x + t.x]
		if last < 0.0 or now - last > AGAIN + _cursor * .3: _read(m, t)


static var _spiral: Array[Vector2i] = []

static func _ring(i: int) -> Vector2i:
	if _spiral.is_empty():
		for y in range(-6, 7):
			for x in range(-6, 7): _spiral.append(Vector2i(x, y))
		_spiral.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.length_squared() < b.length_squared())
	return _spiral[i]


# --- finding a way --------------------------------------------------------------------------

static func _upstairs(p: Vector3) -> bool:
	return p.y > Game.height_at(p.x, p.z) + 1.0


func _route(from: Vector3, to: Vector3) -> PackedVector3Array:
	var a := _map_at(from)
	var b := _map_at(to)
	if _upstairs(from) or _upstairs(to): return OpenRoute.find(from, to)
	if a != null and a == b: return _fine(a, from, to)
	var far := OpenRoute.find(from, to)
	var out := PackedVector3Array()
	var i := 0
	if a:
		while i < far.size() - 1 and a.rect.has_point(Vector2(far[i + 1].x, far[i + 1].z)): i += 1
		out.append_array(_fine(a, from, far[i]))
		i += 1
	var j := far.size()
	if b:
		while j > i + 1 and b.rect.has_point(Vector2(far[j - 1].x, far[j - 1].z)): j -= 1
	for k in range(i, mini(j + 1, far.size())): out.append(far[k])
	if b and j < far.size(): out.append_array(_fine(b, far[j], to))
	return out


func _fine(m: Map, from: Vector3, to: Vector3) -> PackedVector3Array:
	var a := _open_near(m, m.cell(from))
	var b := _open_near(m, m.cell(to))
	var out := PackedVector3Array()
	for again in 12:                           # the way may lead over ground nobody has looked at yet
		var ids := m.star.get_id_path(a, b, true)
		var fresh := false
		for c in ids: fresh = _sure(m, c) or fresh
		if fresh and again < 11: continue
		for c in ids:
			var p := m.spot(c)
			out.append(Vector3(p.x, to.y, p.z))
		break
	if m.open(m.cell(to)) and (out.is_empty() or Vector2(out[-1].x - to.x, out[-1].z - to.z).length() < CELL * 1.5): out.append(to)
	return out


func _open_near(m: Map, c: Vector2i) -> Vector2i:
	c = c.clamp(Vector2i.ZERO, Vector2i(m.cols - 1, m.rows - 1))
	_sure(m, c)
	if m.open(c): return c
	for r in range(1, 14):
		var best := Vector2i(-1, -1)
		var bd := INF
		for y in range(-r, r + 1):
			for x in range(-r, r + 1):
				if maxi(absi(x), absi(y)) != r: continue
				var n := c + Vector2i(x, y)
				if not m.has(n): continue
				_sure(m, n)
				if m.open(n) and Vector2(x, y).length() < bd:
					bd = Vector2(x, y).length()
					best = n
		if best.x >= 0: return best
	return c


## Can someone walk straight from here to there?
func _straight(m: Map, a: Vector3, b: Vector3) -> bool:
	var d := Vector2(b.x - a.x, b.z - a.z)
	var n := ceili(d.length() / (CELL * .5))
	for i in range(1, n + 1):
		var c := m.cell(a.lerp(b, i / float(n)))
		if not m.open(c): return false
	return true


func _room(at: Vector3, reach: float, but: Node3D) -> Vector3:
	var turn := 0.0
	var r := 0.0
	while r <= reach:
		var n := maxi(1, roundi(TAU * r / .4))
		for i in n:
			var p := at + Vector3(cos(turn + i * TAU / n), 0, sin(turn + i * TAU / n)) * r
			if not _upstairs(at): p.y = Game.height_at(p.x, p.z)
			if _taken(p, but) or not _clear(p): continue
			# Not through a wall: whoever is put beside a table stays in the room.
			if r > .4 and _wall_between(at, p): continue
			return p
		r += .3
		turn += .7
	return at


func _wall_between(a: Vector3, b: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(a + Vector3.UP * 1.9, b + Vector3.UP * 1.9, 1)
	q.hit_from_inside = false
	var hit := _world().intersect_ray(q)
	return not hit.is_empty() and hit.collider is StaticBody3D


func _taken(p: Vector3, but: Node3D) -> bool:
	for w in walkers:
		if w.node == but or not w.node.is_inside_tree(): continue
		if w.claim != Vector3.INF and absf(w.claim.y - p.y) < 1.5 and Vector2(w.claim.x - p.x, w.claim.z - p.z).length() < w.radius + .3: return true
		if not w.stands: continue
		var d := w.node.global_position - p
		if absf(d.y) < 1.5 and Vector2(d.x, d.z).length() < w.radius + .3: return true
	return false


# --- everyone else --------------------------------------------------------------------------------

func _process(_delta: float) -> void:
	_tick += 1
	_asked = 0
	var from := Time.get_ticks_usec()
	_keep_up()
	spent[0] += Time.get_ticks_usec() - from
	_push = Vector3.ZERO
	var p: Player = Game.player if is_instance_valid(Game.player) else null
	if p and not p.input_locked and p.camera_rig:
		var v := Inputs.move_vector()
		if v.length() > .2: _push = (p.camera_rig.right_flat() * v.x - p.camera_rig.forward_flat() * v.y).normalized()
	if _tick % 3: return
	_near.clear()
	if Game.player and is_instance_valid(Game.player):
		if _lloyd == null or _lloyd.node != Game.player:
			_lloyd = Walker.new()
			_lloyd.node = Game.player
			_lloyd.radius = .36
		_lloyd.radius = .36 + dread
		_lloyd.vel = Vector3(Game.player.velocity.x, 0, Game.player.velocity.z)
		_put(_lloyd)
	for w in walkers:
		if w.node.is_inside_tree() and w.node.is_visible_in_tree(): _put(w)


func _put(w: Walker) -> void:
	var k := Vector2i(floori(w.node.global_position.x * .5), floori(w.node.global_position.z * .5))
	if _near.has(k): _near[k].append(w)
	else: _near[k] = [w]


## Someone who stops becomes part of the scenery for the others: they plan a way round.
func _settle(w: Walker) -> void:
	w.stands = true
	if not w.node.is_inside_tree(): return
	var m := _map_at(w.node.global_position)
	if m == null or _upstairs(w.node.global_position): return
	w._map = m
	w._stamp = m.cell(w.node.global_position)
	_weigh(m, w._stamp, 7.0)


func _unsettle(w: Walker) -> void:
	w.stands = false
	if w._map == null: return
	_weigh(w._map, w._stamp, 1.0)
	w._map = null


func _weigh(m: Map, c: Vector2i, much: float) -> void:
	for y in range(-1, 2):
		for x in range(-1, 2):
			var n := c + Vector2i(x, y)
			if m.has(n): m.star.set_point_weight_scale(n, much)


func _make_way(w: Walker, delta: float) -> Vector3:
	var at := w.node.global_position
	if w.body and w.body.collision_layer == 0 and (_lloyd == null or at.distance_to(_lloyd.node.global_position) > .8): w.body.collision_layer = PEOPLE
	if _lloyd == null or not is_instance_valid(_lloyd.node) or _push.length() < .3: return at
	var d := (at - _lloyd.node.global_position) * Vector3(1, 0, 1)
	if absf(at.y - _lloyd.node.global_position.y) > 1.3 or d.length() > .95 or d.dot(_push) <= 0.0:
		w._pressed = 0.0
		return at
	w._pressed += delta
	if w._pressed > .7 and w.body: w.body.collision_layer = 0      # nowhere to go: he squeezes past
	var aside := d - _push * d.dot(_push)
	if aside.length() < .05: aside = _push.rotated(Vector3.UP, PI * .5)
	var m := _map_at(at)
	for way: Vector3 in [aside.normalized() + _push * .3, -aside.normalized() + _push * .3, _push]:
		if m == null or _upstairs(at) or m.open(m.cell(at + way.normalized() * .35)):
			if w.stands: _unsettle(w)
			return at + way.normalized() * 1.5 * delta
	return at


func _step(w: Walker, goal: Vector3, pace: float, delta: float) -> Vector3:
	var at := w.node.global_position
	var left := Vector2(goal.x - at.x, goal.z - at.z).length()
	if w._goal == Vector3.INF or w._goal.distance_to(goal) > .3:
		w._goal = goal
		w._end = Vector3.INF
		w._path = PackedVector3Array()
		w._best = INF
		w._stall = 0.0
		w._tries = 0
	if w._end != Vector3.INF: left = minf(left, Vector2(w._end.x - at.x, w._end.z - at.z).length())
	if left < .12 or (w._tries >= 1 and left < 2.0) or (w._tries >= 3 and left < 4.0):
		w.halt()
		return at
	if w.stands: _unsettle(w)
	w.there = false
	if w._path.is_empty():
		if _asked >= 2: return at
		_asked += 1
		var from := Time.get_ticks_usec()
		w._path = _route(at, goal)
		if w._path.size(): w._end = w._path[-1]
		spent[1] += Time.get_ticks_usec() - from
		w._i = 0
		w._look = 0.0
	w._look -= delta
	if w._look <= 0.0:
		var from := Time.get_ticks_usec()
		# Out of Lloyd's sight nobody minds whom they brush past.
		var away := _lloyd != null and is_instance_valid(_lloyd.node) and at.distance_squared_to(_lloyd.node.global_position) > 1100.0
		w._look = (.34 if away else .11) + (w.get_instance_id() % 7) * .006
		_look_ahead(w, at)
		if away: w.vel = Vector3(w._aim.x - at.x, 0, w._aim.z - at.z).normalized() * pace
		else: _choose(w, at, pace)
		spent[2] += Time.get_ticks_usec() - from
		# Getting nowhere: look for another way, and in the end be content to stand here.
		var togo := left + (w._path.size() - w._i) * .3
		if togo < w._best - .25:
			w._best = togo
			w._stall = 0.0
		else: w._stall += w._look
		if w._stall > .8 and left < 2.4:              # somebody is standing there: this is near enough
			w.halt()
			return at
		if w._stall > 1.6:
			w._stall = 0.0
			w._best = INF
			w._tries += 1
			w._side = -w._side
			w._path = PackedVector3Array()
			if w._tries > 3:
				w.halt()
				return at
	var move := w.vel * delta
	if move.length() > left: move = move.normalized() * left
	var to := at + move
	if _upstairs(at): return to
	var m := _map_at(at)
	if m == null: return to
	if m.open(m.cell(to)) or not m.open(m.cell(at)): return to
	if m.open(m.cell(at + Vector3(move.x, 0, 0))): return at + Vector3(move.x, 0, 0)
	if m.open(m.cell(at + Vector3(0, 0, move.z))): return at + Vector3(0, 0, move.z)
	return at


## Walk at the furthest point of the way that can be reached in a straight line.
func _look_ahead(w: Walker, at: Vector3) -> void:
	var n := w._path.size()
	if n == 0:
		w._aim = w._goal
		return
	while w._i < n - 1 and Vector2(w._path[w._i].x - at.x, w._path[w._i].z - at.z).length() < .5: w._i += 1
	w._aim = w._path[w._i]
	var m := _map_at(at)
	if m == null or _upstairs(at): return
	var ahead := mini(w._i + 14, n - 1)
	while ahead > w._i:
		if m.rect.has_point(Vector2(w._path[ahead].x, w._path[ahead].z)) and _straight(m, at, w._path[ahead]):
			w._i = ahead
			w._aim = w._path[ahead]
			return
		ahead -= 3 if ahead - w._i > 5 else 1


const TURNS := [0.0, .3, -.3, .62, -.62, 1.05, -1.05, 1.6, -1.6, 2.3, -2.3]

## Which way and how fast, given who else is about.
func _choose(w: Walker, at: Vector3, pace: float) -> void:
	var want := Vector3(w._aim.x - at.x, 0, w._aim.z - at.z)
	if want.length() < .02:
		w.vel = Vector3.ZERO
		return
	want = want.normalized() * pace
	var others: Array[Walker] = []
	var k := Vector2i(floori(at.x * .5), floori(at.z * .5))
	for y in range(-1, 2):
		for x in range(-1, 2):
			for o: Walker in _near.get(k + Vector2i(x, y), []):
				if o != w and is_instance_valid(o.node) and absf(o.node.global_position.y - at.y) < 1.5: others.append(o)
	if others.is_empty():
		w.vel = w.vel.lerp(want, .6)
		return
	var m := _map_at(at) if not _upstairs(at) else null
	var best := Vector3.ZERO
	var bill := 2.6 + (0.0 if w._stall < 1.0 else 2.0)
	for turn: float in TURNS:
		for haste: float in [1.0, .5]:
			var v := want.rotated(Vector3.UP, turn * w._side) * haste
			var cost := absf(turn) * .55 + (1.0 - haste) * .8 + (.04 if turn < 0.0 else 0.0) + v.distance_to(w.vel) / pace * .12
			if cost >= bill: continue
			if m and not (m.open(m.cell(at + v * .28)) and m.open(m.cell(at + v * .6))): continue
			for o in others:
				cost += _bump(at, v, o, w.radius)
				if cost >= bill: break
			if cost < bill:
				bill = cost
				best = v
	w.vel = w.vel.lerp(best, .75)


## How bad it is to go on like this with that person there.
func _bump(at: Vector3, v: Vector3, o: Walker, radius: float) -> float:
	var d := Vector2(o.node.global_position.x - at.x, o.node.global_position.z - at.z)
	var r := radius + o.radius + .06
	var u := Vector2(v.x - o.vel.x, v.z - o.vel.z)
	var gap := d.length()
	if gap < r:                                # touching already: only moving apart is any good
		return 0.0 if d.dot(u) < 0.0 else 3.0 * (1.2 - gap / r)
	var uu := u.length_squared()
	if uu < .0004: return 0.0
	var t := d.dot(u) / uu                     # when they would be closest
	if t <= 0.0 or t > 3.0: return 0.0
	var miss := (d - u * t).length()
	if miss >= r: return 0.0
	return (1.0 - miss / r) * 2.0 / (.35 + t)
