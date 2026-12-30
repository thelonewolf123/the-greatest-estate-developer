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


## The animal itself. The clips in gravelback.glb do the muscles; this turns the
## fight's states into clips and throws the whole body over when a rush is parried.
class Rig:
	extends Node3D
	const Animal := preload("res://scripts/people/beast.gd")
	const STRIDE := {"Walk": .55, "Run": 1.84}      ## metres a second each gait was made for
	var beast: Gravelback
	var animal: Node3D
	var body: Node3D
	var clock := 0.0
	var low := 1.0               ## 1 tucked up like a boulder, 0 standing
	var roll := 0.0
	var lunge := 0.0

	func _ready() -> void:
		body = Node3D.new()
		add_child(body)
		animal = Animal.new()
		body.add_child(animal)
		animal.setup("gravelback")
		clock = float(get_instance_id() % 97) * .1       # neighbours do not breathe together
		if beast and not beast.dormant: low = 0.0
		animal.play("Boulder" if low > 0.0 else "Idle", 0.0)
		if animal.player: animal.player.seek(fmod(clock, 4.0), true)

	func _process(delta: float) -> void:
		if beast == null or body == null: return
		clock += delta
		var s := beast.state
		var pace := Vector2(beast.velocity.x, beast.velocity.z).length()
		var dead := s == "DEAD"
		low = move_toward(low, 1.0 if beast.dormant else 0.0, delta * 2.6)
		roll = lerpf(roll, 1.0 if s == "STUNNED" else 0.0, 1.0 - exp(-13.0 * delta)) if not dead else lerpf(roll, .82, 1.0 - exp(-6.0 * delta))
		lunge = lerpf(lunge, 1.0 if s == "ATTACK" else -.5 if s == "WINDUP" else 0.0, 1.0 - exp(-(22.0 if s == "ATTACK" else 9.0) * delta))
		_act(s, pace, dead)
		body.rotation.x = lerpf(body.rotation.x, -.14 if s == "CHARGE_WINDUP" else .10 if s == "CHARGING" else .06 * clampf(lunge, 0, 1), 1.0 - exp(-10.0 * delta))
		body.rotation.z = roll * PI + (0.0 if roll < .5 or dead else sin(clock * 9.0) * .12)
		body.position = Vector3(sin(clock * 70.0) * (.006 if s in ["CHARGE_WINDUP", "WINDUP"] else 0.0), roll * 1.02, .14 * lunge)

	func _act(s: String, pace: float, dead: bool) -> void:
		if beast.dormant: animal.play("Boulder", .4)
		elif dead: animal.play("Death", .15)
		elif s == "STUNNED": animal.play("Flipped", .12)
		elif s in ["WINDUP", "CHARGE_WINDUP"]:
			animal.play("Windup", .12)
			if animal.player.current_animation_position > .95: animal.player.speed_scale = 0.0      # coiled, waiting to go
		elif s == "ATTACK": animal.play("Attack", .06)
		elif s == "HURT": animal.play("HitReact", .06)
		elif s == "CHARGING": animal.play("Run", .1, clampf(pace / STRIDE.Run, .8, 2.6))
		elif pace > 2.0: animal.play("Run", .2, clampf(pace / STRIDE.Run, .7, 2.6))
		elif pace > .15: animal.play("Walk", .2, clampf(pace / STRIDE.Walk, .6, 3.0))
		else: animal.play("Idle", .35)
