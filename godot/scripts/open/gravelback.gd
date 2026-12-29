class_name Gravelback
extends Enemy
## The river's own mason, in reverse. A low, stone-shelled beast that eats lime
## out of walls. It passes for a boulder until somebody stands next to it, its
## shell turns a blade from the front, and it goes over on its back when a rush
## is parried. An original creature for this chapter.

const ARMOUR := .3               ## share of a blow that gets through the front plates
const FLIPPED := 2.6             ## seconds on its back
const WAKE := 5.2

var rig: Rig
var tale := ""                   ## which job put it here (OpenSide)


func _init() -> void:
	kind = "gravelback"
	display_name = "Gravelback"
	model_height = 1.15
	max_hp = 52.0
	damage = 13.0
	speed = 4.4
	attack_range = 2.3
	sight = 17.0
	archetype = "charger"
	drops = ""


func _build_model() -> void:
	_model = CreatureModel.new()
	_model.name = "Model"
	add_child(_model)
	rig = Rig.new()
	rig.beast = self
	_model.add_child(rig)


func _physics_process(delta: float) -> void:
	if dormant:
		velocity.x = 0.0
		velocity.z = 0.0
		_apply_gravity(delta)
		move_and_slide()
		var p := _player()
		if p != null and _flat_dist_to(p.global_position) < WAKE and not bool(p.get("input_locked")): wake()
		return
	super(delta)


## The boulder opens an eye. The others nearby follow a beat later.
func wake() -> void:
	if not dormant: return
	dormant = false
	Events.sfx.emit("dig", global_position)
	Juice.dust_ring(get_parent(), global_position, .8)
	_set_state(State.ALERT)
	for e in get_tree().get_nodes_in_group("enemies"):
		if e is Gravelback and e != self and e.dormant and e.global_position.distance_to(global_position) < 16.0:
			get_tree().create_timer(.5 + randf() * 1.1).timeout.connect(e.wake)


func take_hit(amount: float, element: String, from: Vector3) -> void:
	if dormant: wake()
	var dealt := amount
	if _state != State.STUNNED and _state != State.DEAD:
		var side := Vector3(from.x - global_position.x, 0, from.z - global_position.z).normalized()
		if _forward().dot(side) > .25:
			dealt *= ARMOUR
			Events.sfx.emit("place", global_position)
			Juice.burst(get_parent(), global_position + side * .8 + Vector3.UP * .7, Color("ffe2a0"), 9, 4.5, .04, .25)
			Events.enemy_blocked.emit(self)
	super(dealt, element, from)
	if _state == State.HURT and dealt < amount: _set_state(State.CHASE)      # it hardly noticed


## Lloyd turned the blow: over it goes.
func parried() -> void:
	_charge_cd = CHARGE_COOLDOWN
	velocity = _forward() * -3.0
	Events.sfx.emit("slam", global_position)
	Juice.dust_ring(get_parent(), global_position, 1.0)
	_set_state(State.STUNNED)


func _state_stunned(delta: float) -> void:
	_brake(delta)
	if _time_in_state >= FLIPPED:
		_seen_time = 0.0
		_charge_cd = 1.0
		_set_state(State.CHASE)


## A knobbly stone: an icosphere with its corners pushed about, flat shaded.
static var _stones := {}

static func stone(seed_value: int, detail := 1) -> ArrayMesh:
	var key := seed_value * 10 + detail
	if _stones.has(key): return _stones[key]
	var t := (1.0 + sqrt(5.0)) / 2.0
	var pts := [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
		Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var faces := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
		[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var tris := []
	for f in faces: tris.append([pts[f[0]].normalized(), pts[f[1]].normalized(), pts[f[2]].normalized()])
	for d in detail:
		var next := []
		for f in tris:
			var ab: Vector3 = (f[0] + f[1]).normalized()
			var bc: Vector3 = (f[1] + f[2]).normalized()
			var ca: Vector3 = (f[2] + f[0]).normalized()
			next.append_array([[f[0], ab, ca], [f[1], bc, ab], [f[2], ca, bc], [ab, bc, ca]])
		tris = next
	var push := func(p: Vector3) -> Vector3:
		var h := sin(p.x * 91.7 + p.y * 47.3 + p.z * 63.1 + seed_value * 12.9) * 43758.5
		return p * (.86 + .26 * (h - floorf(h)))
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f in tris:
		var a: Vector3 = push.call(f[0])
		var c: Vector3 = push.call(f[1])
		var e: Vector3 = push.call(f[2])
		var n := (e - a).cross(c - a).normalized()
		for v in [a, c, e]:
			tool.set_normal(n if n.dot(a) > 0 else -n)
			tool.add_vertex(v)
	_stones[key] = tool.commit()
	return _stones[key]


class Rig:
	extends Node3D
	var beast: Gravelback
	var body: Node3D
	var head: Node3D
	var shell: Array[Node3D] = []
	var legs: Array[Node3D] = []
	var eyes: Array[Node3D] = []
	var clock := 0.0
	var low := 1.0               ## 1 tucked up like a boulder, 0 standing
	var roll := 0.0
	var lunge := 0.0
	static var _mats := {}

	static func mat(c: String, rough := .95, glow := 0.0) -> StandardMaterial3D:
		if _mats.has(c): return _mats[c]
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(c)
		m.roughness = rough
		if glow > 0.0:
			m.emission_enabled = true
			m.emission = Color(c)
			m.emission_energy_multiplier = glow
		_mats[c] = m
		return m

	func rock(root: Node3D, at: Vector3, size: Vector3, c: String, seed_value: int, turn := Vector3.ZERO) -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		mi.mesh = Gravelback.stone(seed_value)
		mi.material_override = mat(c)
		root.add_child(mi)
		mi.position = at
		mi.scale = size
		mi.rotation = turn
		return mi

	func _ready() -> void:
		body = Node3D.new()
		add_child(body)
		rock(body, Vector3(0, .42, 0), Vector3(.62, .3, .86), "b9a486", 3)                       # soft underneath
		shell.append(rock(body, Vector3(0, .72, -.02), Vector3(.86, .56, .74), "75716b", 11, Vector3(0, .4, 0)))
		shell.append(rock(body, Vector3(0, .68, .5), Vector3(.7, .42, .44), "85807a", 12, Vector3(.25, 1.2, 0)))
		shell.append(rock(body, Vector3(0, .6, -.66), Vector3(.64, .4, .46), "66625d", 13, Vector3(-.3, 2.0, 0)))
		for s in [-1, 1]:
			shell.append(rock(body, Vector3(s * .62, .56, .22), Vector3(.3, .34, .4), "7c766f", 14 + s, Vector3(0, s * .6, s * -.35)))
			shell.append(rock(body, Vector3(s * .58, .52, -.34), Vector3(.28, .32, .38), "6d6963", 17 + s, Vector3(0, s * -.4, s * -.35)))
		# Old meals: lime crusted along the seams, and moss where nobody can reach to wash.
		for q in [[Vector3(.24, 1.12, .3), Vector3(.24, .07, .15)], [Vector3(-.36, 1.08, -.16), Vector3(.19, .08, .26)], [Vector3(.06, 1.0, -.6), Vector3(.28, .07, .11)]]:
			rock(body, q[0], q[1], "e6dcc4", 21)
		for q in [[Vector3(-.12, 1.22, .1), Vector3(.3, .1, .24)], [Vector3(.42, 1.0, -.3), Vector3(.2, .09, .22)], [Vector3(-.5, .86, .36), Vector3(.15, .08, .17)]]:
			rock(body, q[0], q[1], "667f3c", 24)
		head = Node3D.new()
		body.add_child(head)
		head.position = Vector3(0, .44, .86)
		rock(head, Vector3(0, .06, .14), Vector3(.34, .25, .36), "93866f", 31)
		rock(head, Vector3(0, -.1, .38), Vector3(.4, .09, .27), "a89a80", 32)                     # a jaw like a trowel
		rock(head, Vector3(0, -.05, .6), Vector3(.35, .045, .09), "efe7d2", 33)
		for s in [-1, 1]:
			rock(head, Vector3(s * .2, .27, .22), Vector3(.085, .13, .085), "93866f", 34)
			var eye := MeshInstance3D.new()
			var ball := SphereMesh.new()
			ball.radius = .068
			ball.height = .136
			ball.radial_segments = 10
			ball.rings = 6
			eye.mesh = ball
			eye.material_override = mat("ffb638", .3, .8)
			head.add_child(eye)
			eye.position = Vector3(s * .215, .36, .28)
			eyes.append(eye)
			var slit := MeshInstance3D.new()
			var bar := BoxMesh.new()
			bar.size = Vector3(.018, .09, .02)
			slit.mesh = bar
			slit.material_override = mat("241a14")
			eye.add_child(slit)
			slit.position = Vector3(0, 0, .062)
			for z in [.46, -.48]:
				var leg := Node3D.new()
				body.add_child(leg)
				leg.position = Vector3(s * .5, .4, z)
				rock(leg, Vector3(s * .06, -.16, 0), Vector3(.17, .26, .19), "93866f", 36)
				rock(leg, Vector3(s * .08, -.35, .07), Vector3(.19, .07, .24), "7d715e", 37)
				legs.append(leg)
		for i in 3: rock(body, Vector3(0, .4 - i * .07, -1.02 - i * .22), Vector3.ONE * (.19 - i * .045), "7c766f", 40 + i)
		if beast and not beast.dormant: low = 0.0

	func _process(delta: float) -> void:
		if beast == null or body == null: return
		clock += delta
		var s := beast.state
		var pace := Vector2(beast.velocity.x, beast.velocity.z).length()
		var dead := s == "DEAD"
		low = move_toward(low, 1.0 if beast.dormant else 0.0, delta * 2.6)
		roll = lerpf(roll, 1.0 if s == "STUNNED" else 0.0, 1.0 - exp(-13.0 * delta)) if not dead else lerpf(roll, .82, 1.0 - exp(-6.0 * delta))
		lunge = lerpf(lunge, 1.0 if s == "ATTACK" else -.5 if s == "WINDUP" else 0.0, 1.0 - exp(-(22.0 if s == "ATTACK" else 9.0) * delta))
		var pitch := -.3 if s == "CHARGE_WINDUP" else .16 if s == "CHARGING" else -.14 * clampf(-lunge, 0, 1) + .12 * clampf(lunge, 0, 1)
		body.rotation.x = lerpf(body.rotation.x, pitch, 1.0 - exp(-10.0 * delta))
		body.rotation.z = roll * PI + (0.0 if roll < .5 or dead else sin(clock * 9.0) * .12)
		body.position.y = -.3 * low + roll * 1.02 + absf(sin(clock * pace * 2.4)) * .05 * clampf(pace, 0, 1)
		var rattle := .02 if s in ["CHARGE_WINDUP", "WINDUP"] else 0.0
		for i in shell.size(): shell[i].position.x += sin(clock * 70.0 + i * 2.0) * rattle * .3
		head.position = Vector3(0, .44, .86 - .5 * low + .3 * lunge)
		head.rotation.x = sin(clock * 1.7) * .05 + (.3 if s == "CHARGING" else 0.0)
		for e in eyes: e.scale.y = .08 if beast.dormant or dead else (.12 if fmod(clock + beast.get_instance_id() % 7, 4.3) < .12 else 1.0)
		for i in legs.size():
			var phase := clock * (4.0 + pace * 3.4) + (PI if i in [0, 3] else 0.0)
			var kick := clampf(pace * .3, 0, 1) if roll < .5 else (0.0 if dead else 1.2)
			legs[i].rotation.x = sin(phase) * .7 * kick
			legs[i].position.y = .4 + maxf(0.0, cos(phase)) * .1 * kick
			legs[i].scale = Vector3.ONE * (1.0 - .55 * low)
