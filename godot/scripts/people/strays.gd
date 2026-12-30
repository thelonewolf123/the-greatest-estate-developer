class_name Strays
extends Node3D
## The animals that belong to the street: hens that scratch about by the gate and scatter from Lloyd's boots,
## and a dog that knows everybody. In the first chapters the dog keeps its distance from him as well.

const FLOCKS := [[Vector3(-54.2, 6, 77.6), 6, 2.6], [Vector3(-13.5, 6, 21.5), 5, 3.0]]
const HAUNTS := [[-50.6, 31.4], [-44.2, 33.0], [-53.2, 25.4], [-46.0, 14.6], [-51.6, 58.6], [-44.6, 62.8], [-52.4, 72.0], [-43.0, 40.6], [-36.4, 22.8], [-46.4, 76.4]]
const SEEN := 32.0

var hens: Array = []                      ## [Beast, home, reach, state, seconds left, where to, speed]
var dog: Beast
var pat: Interactable
var _feet: Ways.Walker
var _mood := "sit"
var _left := 2.0
var _to := Vector3.INF
var _friend: Crowd.Member
var _bark := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	name = "Strays"
	_rng.seed = 51


func _hatch() -> void:
	for f: Array in FLOCKS:
		for i in int(f[1]):
			var b := Beast.new()
			add_child(b)
			b.setup("hen")
			var cock: bool = i == 0
			b.scale = Vector3.ONE * (1.22 if cock else _rng.randf_range(.94, 1.06))
			b.wear([Color("ffffff"), Color("e9dccb"), Color("8d8078"), Color("cfa27e"), Color("fff4de"), Color("b9b0a8")][0 if cock else 1 + _rng.randi() % 5])
			b.global_position = _ground(f[0] + Vector3(_rng.randf_range(-1, 1), 0, _rng.randf_range(-1, 1)) * float(f[2]))
			b.rotation.y = _rng.randf() * TAU
			hens.append([b, f[0], f[2], "peck", _rng.randf() * 4.0, b.global_position, 0.0])
	dog = Beast.new()
	add_child(dog)
	dog.setup("dog")
	dog.global_position = _ground(Vector3(-50.6, 6, 31.4))
	_feet = Ways.join(dog, .24)
	pat = Interactable.new()
	pat.prompt_text = "Pat the dog"
	pat.radius = 1.9
	dog.add_child(pat)
	pat.interacted.connect(func(_p) -> void:
		_mood = "glad"
		_left = 3.4
		_feet.halt()
		dog.play("Happy", .15))


func _ground(p: Vector3) -> Vector3: return Crowd.here._ground(p)


func tick(delta: float, me: Vector3) -> void:
	if me.distance_to(Vector3(-36, 6, 48)) > 80.0:
		visible = false
		return
	if hens.is_empty():
		if People.file("hen.glb") == "" or People.file("dog.glb") == "": return
		_hatch()
	visible = true
	var h := Sim.world.clock.hour_f()
	var day := h > 6.0 and h < 19.0
	for x: Array in hens: _peck(x, delta, me, day)
	_dog(delta, me, day)


# --- hens ------------------------------------------------------------------------------------------

func _peck(x: Array, delta: float, me: Vector3, day: bool) -> void:
	var b: Beast = x[0]
	var d := me.distance_to(b.global_position)
	b.visible = d < SEEN and day
	b.process_mode = Node.PROCESS_MODE_INHERIT if b.visible else Node.PROCESS_MODE_DISABLED
	if not b.visible: return
	x[4] -= delta
	var at := b.global_position
	var scare := Vector3.INF
	if d < 1.7: scare = me
	elif Crowd.here.cart and Crowd.here.cart.out and Crowd.here.cart.speed > .1 and Crowd.here.cart.donkey.global_position.distance_to(at) < 1.6: scare = Crowd.here.cart.donkey.global_position
	if scare != Vector3.INF and x[3] != "flee":
		x[3] = "flee"
		var away := ((at - scare) * Vector3(1, 0, 1)).normalized().rotated(Vector3.UP, _rng.randf_range(-.7, .7))
		x[5] = at + away * _rng.randf_range(1.8, 3.2)
		x[4] = 1.6
		b.play("Happy" if _rng.randf() < .4 else "Run", .08)
	if x[3] in ["walk", "flee"]:
		var fast := 2.3 if x[3] == "flee" else .34
		var go: Vector3 = (x[5] - at) * Vector3(1, 0, 1)
		x[6] = move_toward(x[6], fast, delta * 6.0)
		if b.clip == "Happy" and x[4] < .7: b.play("Run", .1)
		var next: Vector3 = at + go.normalized() * x[6] * delta
		if go.length() < .08 or x[4] <= 0.0 or not Ways.clear(next + go.normalized() * .1): _hen_next(x)
		else:
			b.global_position = _ground(next)
			b.rotation.y = lerp_angle(b.rotation.y, atan2(go.x, go.z), 1.0 - exp(-9.0 * delta))
	elif x[4] <= 0.0: _hen_next(x)


func _hen_next(x: Array) -> void:
	var b: Beast = x[0]
	x[6] = 0.0
	var home: Vector3 = x[1]
	if _rng.randf() < .45 or Vector2(b.global_position.x - home.x, b.global_position.z - home.z).length() > float(x[2]) + 1.0:
		x[3] = "walk"
		var a := _rng.randf() * TAU
		x[5] = home + Vector3(cos(a), 0, sin(a)) * sqrt(_rng.randf()) * float(x[2])
		x[4] = 6.0
		b.play("Walk", .2, 1.35)
	else:
		x[3] = "peck"
		x[4] = _rng.randf_range(2.5, 7.0)
		b.play("Eat" if _rng.randf() < .7 else "Idle", .25, _rng.randf_range(.85, 1.15))


# --- the dog ---------------------------------------------------------------------------------------

func _dog(delta: float, me: Vector3, day: bool) -> void:
	var at := dog.global_position
	var d := me.distance_to(at)
	var shy: bool = Crowd.here.chapter() < 4 and Game.mode == "novel"
	dog.visible = d < 60.0
	pat.enabled = not shy and _mood != "glad" if "enabled" in pat else true
	_left -= delta
	if _mood == "glad":
		var f := (me - at) * Vector3(1, 0, 1)
		if f.length() > .2: dog.rotation.y = lerp_angle(dog.rotation.y, atan2(f.x, f.z), 1.0 - exp(-6.0 * delta))
	if shy and d < 3.4 and _mood != "off":
		_mood = "off"
		_to = Ways.room(_ground(at + ((at - me) * Vector3(1, 0, 1)).normalized() * 6.0), 3.0, dog)
		_left = 5.0
	elif not shy and d < 5.0 and _mood in ["sit", "sniff", "stand"] and _bark <= 0.0:
		_bark = 45.0
		_mood = "greet"
		_left = 6.0
	_bark -= delta
	match _mood:
		"off", "walk", "greet", "follow":
			if _mood == "greet": _to = me + ((at - me) * Vector3(1, 0, 1)).normalized() * 1.1
			if _mood == "follow":
				if _friend == null or not _friend.out: _left = 0.0
				else: _to = _friend.root.global_position - _friend.root.global_basis.z * 1.2 + _friend.root.global_basis.x * .5
			var fast := 3.1 if _mood in ["off", "greet"] else (2.4 if _mood == "follow" and at.distance_to(_to) > 2.5 else 1.25)
			var p := _feet.step(_to, fast, delta) if at.distance_to(_to) > .3 else at
			var v := (p - at) / maxf(delta, .001) * Vector3(1, 0, 1)
			dog.global_position = _ground(p)
			if v.length() > .25:
				dog.rotation.y = lerp_angle(dog.rotation.y, atan2(v.x, v.z), 1.0 - exp(-8.0 * delta))
				if v.length() > 1.9: dog.play("Run", .15, v.length() / 2.1)
				else: dog.play("Walk", .2, clampf(v.length() / .63, .7, 2.2))
			else: dog.play("Idle", .25)
			if _left <= 0.0 or (_feet.there and _mood in ["walk", "off"]): _dog_next(day)
		_:
			if not _feet.stands: _feet.halt()
			dog.global_position = _ground(_feet.make_way(delta))
			if _left <= 0.0: _dog_next(day)


func _dog_next(day: bool) -> void:
	var was := _mood
	_friend = null
	_left = _rng.randf_range(5.0, 14.0)
	if not day:
		_mood = "sleep" if was in ["walk", "sleep"] else "walk"
		_to = _ground(Vector3(-46.0, 6, 14.6))
		_left = 60.0
		if _mood == "sleep": dog.play("Sleep", .6)
		return
	if was in ["sit", "sniff", "stand", "sleep", "glad"]:
		var kids := Crowd.here.members.filter(func(m: Crowd.Member) -> bool: return m.out and m.role == "child" and m.quarter == "market")
		if kids.size() and _rng.randf() < .35:
			_mood = "follow"
			_friend = kids[_rng.randi() % kids.size()]
			_left = _rng.randf_range(8, 18)
			return
		_mood = "walk"
		var p: Array = HAUNTS[_rng.randi() % HAUNTS.size()]
		_to = Ways.room(_ground(Vector3(p[0], 6, p[1])), 2.0, dog)
		_left = 40.0
		return
	_mood = ["sit", "sniff", "sit", "stand", "sleep"][_rng.randi() % 5]
	if _mood == "sleep": _left = 24.0
	dog.play({"sit": "Sit", "sniff": "Eat", "stand": "Idle", "sleep": "Sleep"}[_mood], .4)
