class_name DonkeyCart
extends Node3D
## The carter's round: a donkey, the cart it pulls and the man at its head. They come in by the south gate,
## go up the market, round the square and back by the lane behind it, with two stops on the way. The donkey
## steers and the axle follows, as on a real cart. They wait for whoever is in the way.

const ROUND := [[-47.4, 104.0], [-47.6, 92.0], [-48.0, 80.0], [-48.2, 62.0], [-48.2, 46.0], [-48.2, 34.0], [-47.6, 26.6], [-44.0, 21.6], [-38.0, 20.6], [-30.0, 21.0], [-24.6, 25.0], [-22.8, 32.0], [-22.8, 48.0], [-23.0, 64.0], [-24.4, 74.6], [-29.0, 78.8], [-36.0, 79.6], [-43.0, 82.0], [-47.0, 88.0], [-47.4, 104.0]]
const STOPS := [[-48.2, 36.6, 26.0], [-31.5, 20.9, 14.0], [-22.8, 47.0, 18.0]]       ## x, z, seconds
const SHAFTS := 2.34                      ## from the axle to the donkey's middle
const PACE := 1.02
const WHEEL := .615
const SAYS := {"lloyd": ["Mind the cart, young master. She doesn't.", "She won't move for a lord. I've tried a lord.", "Whenever you're ready, sir. She's in no hurry either."],
	"stop": ["Cabbages! Fresh as gossip!", "Whoa, Duchess. Whoa. Thank you, Duchess.", "She's not stopped. She's thinking."], "folk": ["Cart! Mind your toes!", "Coming through! Slowly!"]}

var donkey: Beast
var cart := Node3D.new()
var carter: Crowd.Member
var speed := 0.0
var at := 0.0                             ## metres along the round
var out := false
var _way := Curve3D.new()
var _axle := Vector3.ZERO
var _wheels: Array[MeshInstance3D] = []
var _marks: Array = []                    ## what people on foot steer round: [walker, where on the cart]
var _look := 0.0
var _blocked := 0.0
var _by: Node3D
var _rest := 0.0
var _next := 0
var _quiet := 0.0
var _body: AnimatableBody3D
var _beast_body: AnimatableBody3D
var _rope: MeshInstance3D
var _rocking := 0.0


func _ready() -> void:
	name = "DonkeyCart"
	visible = false
	_way.bake_interval = .4
	for i in ROUND.size():
		var p := Vector3(ROUND[i][0], 0, ROUND[i][1])
		var a := Vector3(ROUND[maxi(i - 1, 0)][0], 0, ROUND[maxi(i - 1, 0)][1])
		var b := Vector3(ROUND[mini(i + 1, ROUND.size() - 1)][0], 0, ROUND[mini(i + 1, ROUND.size() - 1)][1])
		var t := (b - a).normalized()
		_way.add_point(p, -t * p.distance_to(a) * .32, t * p.distance_to(b) * .32)
	add_child(cart)


## Made when it is first wanted; in the browser the animals arrive in the second download.
func _made() -> bool:
	if donkey: return true
	if People.file("donkey.glb") == "": return false
	_build_cart()
	donkey = Beast.new()
	add_child(donkey)
	donkey.setup("donkey")
	donkey.player.seek(3.0)
	_body = _solid([[Vector3(0, .8, 0), Vector3(1.66, .95, 2.05)], [Vector3(0, .72, 1.6), Vector3(1.0, .2, 1.5)]])
	cart.add_child(_body)
	_beast_body = _solid([[Vector3(0, .85, 0), Vector3(.5, .7, 1.25)], [Vector3(0, 1.1, .75), Vector3(.3, .7, .5)]])
	donkey.add_child(_beast_body)
	_rope = MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = .008
	c.bottom_radius = .008
	c.height = 1.0
	c.radial_segments = 5
	c.rings = 1
	_rope.mesh = c
	_rope.material_override = Beast.material("donkey", "Strap")
	_rope.top_level = true
	_rope.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_rope)
	return true


func _solid(boxes: Array) -> AnimatableBody3D:
	var b := AnimatableBody3D.new()
	b.sync_to_physics = false
	b.collision_layer = Ways.PEOPLE
	b.collision_mask = 0
	for box in boxes:
		var s := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = box[1]
		s.shape = shape
		s.position = box[0]
		b.add_child(s)
	return b


## The village's own cart, taken apart so that the wheels go round and the prop is up.
func _build_cart() -> void:
	var src := EstateSkin.mesh("cart")
	if src == null: return
	for part in ["bed", "left", "right"]:
		var m := _piece(src, func(c: Vector3, size: Vector3) -> bool:
			if absf(c.x) < .1 and c.z > 1.5 and size.y > .4: return false          # the leg it leans on when nobody pulls
			var wheel := absf(c.x) > .62 and absf(c.x) < .8 and Vector2(c.y - .62, c.z).length() < .56 and size.z < 1.3 and size.x < .28 and absf(size.x) < .3
			return (wheel and signf(c.x) == (1.0 if part == "left" else -1.0)) if part != "bed" else not wheel)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.material_override = EstateSkin.material()
		cart.add_child(mi)
		if part != "bed":
			var hub := Vector3(0, .62, 0)
			var spin := Node3D.new()
			spin.position = hub
			cart.add_child(spin)
			mi.reparent(spin, false)
			mi.position = -hub
			_wheels.append(mi)
	for l: Array in [["crate_cabbages", -.24, -.52, .1], ["crate_carrots", .22, .16, -.12], ["sack", -.30, .34, .5], ["sack", -.12, .62, 1.9], ["basket_eggs", .28, .68, 0.0], ["barrel", .27, -.56, 0.0]]:
		var g := EstateSkin.mesh(l[0])
		if g == null: continue
		var mi := MeshInstance3D.new()
		mi.mesh = g
		mi.material_override = EstateSkin.material()
		mi.transform = Transform3D(Basis(Vector3.UP, l[3]).scaled(Vector3.ONE * (.72 if l[0] == "barrel" else .9)), Vector3(l[1], .785, l[2]))
		cart.add_child(mi)


## The connected parts of a mesh that `keep` says yes to, by middle and size.
static func _piece(src: Mesh, keep: Callable) -> ArrayMesh:
	var a := src.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var boss := PackedInt32Array(range(v.size()))
	var same := {}
	for i in v.size():
		var k := v[i].snapped(Vector3.ONE * .0005)
		if same.has(k): boss[i] = same[k]
		else: same[k] = i
	var find := func(i: int) -> int:
		while boss[i] != i:
			boss[i] = boss[boss[i]]
			i = boss[i]
		return i
	for t in range(0, ix.size(), 3):
		for e in [1, 2]:
			var x: int = find.call(ix[t])
			var y: int = find.call(ix[t + e])
			if x != y: boss[y] = x
	var box := {}
	for i in v.size():
		var r: int = find.call(i)
		box[r] = box[r].expand(v[i]) if box.has(r) else AABB(v[i], Vector3.ZERO)
	var yes := {}
	for r: int in box: yes[r] = keep.call(box[r].get_center(), box[r].size)
	var tri := PackedInt32Array()
	for t in range(0, ix.size(), 3):
		if yes[find.call(ix[t])]: tri.append_array(ix.slice(t, t + 3))
	a[Mesh.ARRAY_INDEX] = tri
	var m := ArrayMesh.new()
	if tri.size(): m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, src.surface_get_format(0) & ~(Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES))
	return m


# --- the round ------------------------------------------------------------------------------------

func _hours() -> bool:
	var h := Sim.world.clock.hour_f()
	return h > 6.6 and h < 18.4


## On the road, `far` metres round.
func start(far: float) -> void:
	out = true
	visible = true
	at = far
	speed = 0.0
	_rest = 0.0
	_blocked = 0.0
	_next = 0
	while _next < STOPS.size() and _stop_at(_next) < at + 2.0: _next += 1
	var p := _on(at)
	_axle = _on(maxf(at - SHAFTS, 0.0)) if at > SHAFTS else p + Vector3(0, 0, SHAFTS)
	if _marks.is_empty():
		for m: Array in [[Vector3(0, 0, .55), .5, donkey], [Vector3(0, 0, -.45), .55, donkey], [Vector3(0, 0, .75), .95, cart], [Vector3(0, 0, -.55), .98, cart]]:
			var n := Node3D.new()
			m[2].add_child(n)
			n.position = m[0]
			var w := Ways.join(n, m[1])
			_marks.append(w)
	if carter == null:
		carter = Crowd.here.tied("carter", {"kind": "oldman", "n": 77, "top": "5a4a33", "low": "3c3128"}, donkey, Vector3(.62, 0, .82), "Idle")
	carter.out = true
	_place(0.0)


func stop() -> void:
	out = false
	visible = false
	speed = 0.0
	if carter: Crowd.here.away(carter)
	_body.collision_layer = 0
	_beast_body.collision_layer = 0


func _stop_at(i: int) -> float: return _way.get_closest_offset(Vector3(STOPS[i][0], 0, STOPS[i][1]))


func _on(s: float) -> Vector3:
	var p := _way.sample_baked(clampf(s, 0.0, _way.get_baked_length()), true)
	return Crowd.here._ground(p)


func tick(delta: float, me: Vector3) -> void:
	var held: bool = Crowd.here.gathered(Vector3(-48, 6, 24), 34.0)
	if not out:
		if _hours() and not held and Ways.here and me.distance_to(Vector3(-36, 6, 48)) < 110.0 and _made():
			var from := randf_range(.12, .8) * _way.get_baked_length() if Crowd.here.fresh else 0.0
			if _on(from).distance_to(me) > 24.0 or Crowd.here.fresh: start(from)
		return
	if (not _hours() or held) and at < 6.0 or at >= _way.get_baked_length() - .5 or me.distance_to(donkey.global_position) > 130.0:
		if at >= _way.get_baked_length() - .5 and _hours() and not held and me.distance_to(_on(0)) > 30.0: start(0.0)
		else: stop()
		return
	_look -= delta
	_quiet -= delta
	if _look <= 0.0:
		_look = .22
		_by = _in_the_way(me)
		_blocked = _blocked + .22 if _by else 0.0
		if _by: _ask(me)
	var go := PACE
	if _by and _blocked < 9.0 or _by == Game.player: go = 0.0
	if _rest > 0.0:
		_rest -= delta
		go = 0.0
	elif _next < STOPS.size():
		var d := _stop_at(_next) - at
		if d < .8: go = minf(go, .35)
		if d < .06:
			_rest = float(STOPS[_next][2])
			_next += 1
			if _quiet < 0.0 and me.distance_to(donkey.global_position) < 16.0: _speak("stop")
	speed = move_toward(speed, go, delta * (.7 if go > speed else 1.6))
	at += speed * delta
	_place(delta)


## Whoever stands or walks just ahead.
func _in_the_way(me: Vector3) -> Node3D:
	var t := donkey.global_transform.affine_inverse()
	var near := func(p: Vector3) -> bool:
		var q := t * p
		return absf(q.y) < 1.5 and q.z > .55 and q.z < 2.7 and absf(q.x) < .95
	if near.call(me): return Game.player
	for w in Ways.here.walkers:
		if w == carter.feet or w in _marks or not is_instance_valid(w.node) or not w.node.is_inside_tree() or not w.node.is_visible_in_tree(): continue
		if w.node.global_position.distance_squared_to(donkey.global_position) < 16.0 and near.call(w.node.global_position): return w.node
	return null


## People who stand about step aside; Lloyd is asked.
func _ask(me: Vector3) -> void:
	if _by == Game.player:
		if _blocked > .9 and _quiet < 0.0: _speak("lloyd")
		return
	Crowd.here.shoo(_by, donkey.global_position, donkey.global_basis.x)
	if _blocked > 1.4 and _quiet < 0.0 and me.distance_to(donkey.global_position) < 14.0: _speak("folk")


func _speak(what: String) -> void:
	_quiet = 13.0
	Crowd.here._say(carter, SAYS[what].pick_random())


func _place(delta: float) -> void:
	var p := _on(at)
	var flat := (p - _axle) * Vector3(1, 0, 1)
	if flat.length() < .01: flat = Vector3(0, 0, -1)
	var dir := flat.normalized()
	_axle = Crowd.here._ground(p - dir * SHAFTS)
	var yaw := atan2(dir.x, dir.z)
	var ahead := _on(at + .7) - p
	var want := atan2(ahead.x, ahead.z) if Vector2(ahead.x, ahead.z).length() > .1 else yaw
	donkey.global_position = p
	donkey.global_rotation = Vector3(0, yaw + clampf(angle_difference(yaw, want), -.38, .38), 0)
	_rocking += speed * delta
	var tilt := atan2(_axle.y - p.y, SHAFTS) + (sin(_rocking * 5.1) + sin(_rocking * 8.3)) * .0022 * minf(1.0, speed * 2.0)
	cart.global_transform = Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, tilt) * Basis(Vector3.BACK, sin(_rocking * 6.7) * .0040 * minf(1.0, speed * 2.0)), _axle)
	for w in _wheels: (w.get_parent() as Node3D).rotate_x(speed * delta / WHEEL)
	var v := dir * speed
	for w: Ways.Walker in _marks:
		w.vel = v
		w.stands = speed < .05
	var near := Game.player.global_position.distance_to(p) < 30.0
	_body.collision_layer = Ways.PEOPLE if near else 0
	_beast_body.collision_layer = Ways.PEOPLE if near else 0
	if speed > .08: donkey.play("Walk", .35, maxf(.5, speed / .70))
	elif donkey.clip == "Walk" or not donkey.player.is_playing(): donkey.play("Idle" if _rest < 4.0 else ["Idle", "Happy"][int(randf() < .3)], .4)
	elif donkey.clip == "Happy" and donkey.player.current_animation_position > 2.45: donkey.play("Idle", .4)
	carter.clip = "Walk" if speed > .12 else ("Talk" if _rest > 0.0 and int(_rest / 5.0) % 2 else "Idle")
	carter.speed = speed
	_lead()


## The rope from the carter's hand to the halter, when he is near enough to have hands.
func _lead() -> void:
	_rope.visible = visible and carter.whole and carter.model != null and carter.model.figure != null and Game.player.global_position.distance_to(donkey.global_position) < 20.0
	if not _rope.visible: return
	var sk: Skeleton3D = carter.model.figure.skeleton
	var a := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("hand_R")).origin
	var b := donkey.skeleton.global_transform * (donkey.skeleton.get_bone_global_pose(donkey.skeleton.find_bone("jaw")) * Vector3(.03, -.10, .10))
	var d := b - a
	if d.length() < .05: return
	var y := d.normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.z) < .9 else Vector3.RIGHT).normalized()
	_rope.global_transform = Transform3D(Basis(x, y * d.length(), x.cross(y)), (a + b) * .5)
