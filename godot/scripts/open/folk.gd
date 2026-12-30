class_name OpenFolk
extends Node3D
## Moves the townspeople through their day. People near Lloyd walk real routes
## and react to him; everyone else is simply put where they ought to be.

signal talked(key: String)

const NEAR := 62.0
const PACE := 1.35
const BUBBLE_TIME := 3.6
const PUB_SPOTS := [[-3.2, 4.8], [3.0, 5.2], [-1.2, 5.6], [5.4, 2.0], [-5.6, -1.4], [.2, -2.6], [7.2, -4.4], [8.0, 2.2], [-2.3, 1.4], [2.3, 1.0], [-4.9, .6], [4.9, -1.0], [6.7, -2.6], [-7.0, 1.8], [1.3, -3.1], [-1.4, -3.2], [6.9, 3.4], [-2.2, -1.6], [2.4, 3.6], [-6.6, 4.6], [7.4, .6], [-7.6, -2.2]]
const SQUARE := Vector3(-48, 6, 25)

var actors := {}
var speaking := ""                 ## whose line is on screen
var listening := ""                ## who Lloyd is in conversation with
var _mutter_cool := 4.0
var _hour := -1
var _placed := false
var _town: OpenTown


class Actor:
	extends Node3D
	var key := ""
	var body: FolkBody
	var tag: Label3D
	var bubble: Label3D
	var use: Interactable
	var goal := Vector3.ZERO
	var face := INF              ## yaw to hold at the goal
	var anim := "Idle"
	var spot := ""
	var path := PackedVector3Array()
	var step := 0
	var bubble_left := 0.0
	var shy := 0.0               ## seconds left turned away from Lloyd
	var hop := 0.0


func _ready() -> void:
	name = "OpenFolk"
	add_to_group("open_folk")
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for key in OpenPeople.FOLK:
		_add(key)


func state() -> Dictionary:
	return Game.state.open


func _add(key: String) -> void:
	var f: Dictionary = OpenPeople.FOLK[key]
	var a := Actor.new()
	a.key = key
	a.name = "Folk_" + key
	add_child(a)
	a.body = FolkBody.new()
	a.add_child(a.body)
	a.body.build(f.look, f.has("child"), key)
	var h := float(f.look[0])
	a.tag = _label(18, h + .28, .0042)
	a.tag.text = str(f.name)
	a.add_child(a.tag)
	a.bubble = _label(26, h + .55, .0046)
	a.bubble.modulate = Color("fff3d6")
	a.bubble.width = 420
	a.bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	a.bubble.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	a.bubble.visible = false
	a.add_child(a.bubble)
	a.use = Interactable.new()
	a.use.prompt_text = "Talk to " + str(f.name)
	a.use.radius = 2.7
	a.use.position.y = .2
	a.add_child(a.use)
	a.use.interacted.connect(func(_p: Node3D) -> void: talked.emit(key))
	actors[key] = a


func _label(size: int, y: float, pixel: float) -> Label3D:
	var l := Label3D.new()
	l.font_size = size * 2
	l.pixel_size = pixel * .5
	l.outline_size = 12
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position.y = y
	l.modulate = Color("e9dcc0")
	l.visibility_range_end = 13
	l.no_depth_test = false
	return l


# --- where people belong -----------------------------------------------------------

static func building(idx: int) -> Transform3D:
	var h: Array = Game.world.meta.buildings[idx]
	return Transform3D(Basis(Vector3.UP, float(h[5] if h.size() > 5 else 0) * PI / 2), Vector3(h[1], Game.height_at(h[1], h[2]), h[2]))


static func post(key: String) -> Vector3:
	var p: Array = OpenPeople.FOLK[key].post
	return Vector3(p[0], Game.height_at(p[0], p[1]), p[1])


func _spot_now(key: String, hour: int) -> String:
	var spot := "home"
	var rows := OpenPeople.day_of(key)
	for r in rows:
		if hour >= int(r[0]):
			spot = str(r[1])
	if hour < int(rows[0][0]):
		spot = str(rows[rows.size() - 1][1])
	var raining := Sim.world != null and WeatherSystem.raining(Sim.world)
	if raining and spot in ["square", "stroll", "well"]:
		spot = "pub" if key != "maud" else "home"
	if key == "pim" and raining: spot = "home"
	# Nobody lingers in an ice-cold taproom; a warm one fills up.
	var s := state()
	if spot == "pub" and s.works.floor.st != "done" and actors.keys().find(key) % 3 != 0:
		spot = "home"
	if s.works.floor.st == "done" and s.works.floor.grade != "poor" and hour >= 17 and hour < 21 and spot in ["home", "square", "post"] and not key in ["rufus", "hilde", "jory", "pim", "elspeth", "padric", "tobiah"]:
		spot = "pub"
	if key in ["elspeth", "padric"] and s.works.bridge.st == "done":
		if hour >= 9 and hour < 17: spot = "square" if key == "elspeth" else "post"
		if hour >= 18 and hour < 22: spot = "pub"
	if bool(s.folk[key].crew) and hour >= OpenRules.SHIFT[0] and hour < OpenRules.SHIFT[1]:
		var site := OpenRules.active_site(s)
		if site != "" and not (site != "floor" and OpenRules.sky(s, OpenEstate.day(Sim.world)) == 2):
			spot = "site_" + site
	if s.flags.has("at_" + key):
		spot = str(s.flags["at_" + key])
	return spot


## Sets an actor's goal, facing and animation for a spot.
func _assign(a: Actor, spot: String) -> void:
	var f: Dictionary = OpenPeople.FOLK[a.key]
	var n := actors.keys().find(a.key)
	a.spot = spot
	a.face = INF
	a.anim = "Idle"
	var tool := ""
	match spot:
		"home":
			if int(f.home) < 0:
				a.goal = post(a.key)
			else:
				var b := building(int(f.home))
				var h: Array = Game.world.meta.buildings[int(f.home)]
				if int(f.home) in [3, 4, 5, 7]:
					a.goal = b * Vector3(-3.0 + (n % 4) * 1.9, 0, 2.2 - (n % 3) * 1.6)
				else:
					a.goal = b * Vector3(.4 - (n % 2) * .9, 0, -float(h[4]) * .5 + 2.6 + (n % 3) * .8)
				a.face = b.basis.get_euler().y
				a.anim = "Eat" if n % 2 else "Idle"
		"work":
			var b := building(int(f.work))
			var at: Array = f.get("in", [0.6, -1.0])
			a.goal = b * Vector3(at[0], 0, at[1])
			a.face = b.basis.get_euler().y
			a.anim = "Work" if a.key in ["harl", "isolde", "alder", "nessa", "ottilie", "mirela", "sabeth"] else "Idle"
			if a.key == "harl": tool = "hammer"
			if a.key == "bettany": tool = "broom" if n % 2 else ""
		"pub":
			var seat := 0                  # one place each, in the order they are listed
			for k in actors:
				if k == a.key: break
				if actors[k].spot == "pub": seat += 1
			var at: Array = PUB_SPOTS[seat % PUB_SPOTS.size()]
			a.goal = OpenTown.STAG + Vector3(at[0], 0, at[1])
			a.face = atan2(-at[0], -at[1])
			a.anim = "Eat" if n % 3 == 0 else "Talk" if n % 3 == 1 else "Idle"
		"square":
			var ang := n * 1.13
			a.goal = SQUARE + Vector3(cos(ang) * (3.2 + n % 3), 0, sin(ang) * 2.6 - 2.0)
			# Never two people on one spot: try round the ring and further out, and keep the
			# spot with the most room.
			var best := a.goal
			var best_room := -1.0
			var best_ang := ang
			for tries in 24:
				var ring := 3.2 + float((n + tries / 8) % 4) * .8
				var try_at := SQUARE + Vector3(cos(ang) * ring, 0, sin(ang) * (2.6 + float(tries / 8) * .6) - 2.0)
				var room := INF
				for k in actors:
					var o: Actor = actors[k]
					if o != a: room = minf(room, Vector2(o.goal.x - try_at.x, o.goal.z - try_at.z).length())
				if room > best_room:
					best_room = room
					best = try_at
					best_ang = ang
				if room >= 1.1: break
				ang += .55
			a.goal = best
			ang = best_ang
			a.face = ang + PI
			a.anim = "Talk" if n % 2 else "Idle"
		"well":
			var done: bool = state().flags.has("well_fixed")
			a.goal = Vector3(31.8, 6, 30.2) if done else Vector3(-54.4, 6, 32.8)
			a.anim = "Work"
			tool = "bucket"
		"stroll":
			a.goal = Vector3(-20 + (n % 5) * 8, 6, 24 + n % 3)
			tool = "bucket" if a.key == "maud" else ""
		"site_floor":
			var i := OpenRules.crew(state()).find(a.key)
			a.goal = OpenTown.STAG + Vector3(1.75 if i % 2 else -1.6, 0, -1.4 + i * 1.5)
			a.face = PI * .5 * (-1 if i % 2 else 1)
			a.anim = "Work"
			tool = ["shovel", "hammer"][i % 2]
		"site_street":
			var i := OpenRules.crew(state()).find(a.key)
			var z := 88.0 - 70.0 * OpenRules.fraction(state(), "street")
			a.goal = Vector3(-50.6 + (i % 3) * 2.5, 6, z - (i / 3) * 2.2)
			a.face = [.6, -2.2, 1.9][i % 3]
			a.anim = "Work"
			tool = ["shovel", "hammer", "shovel"][i % 3]
		"site_bridge":
			var i := OpenRules.crew(state()).find(a.key)
			a.goal = Vector3(-161 + (i % 4) * 1.9, 0, 57 + (i / 4) * 2.6 + (i % 2) * 5.0)
			a.goal.y = Game.height_at(a.goal.x, a.goal.z)
			a.face = -PI * .5 + (i % 3 - 1) * .6
			a.anim = "Work"
			tool = ["hammer", "shovel"][i % 2]
		_:
			if spot.begins_with("@"):
				var p := spot.trim_prefix("@").split(",")
				a.goal = Vector3(float(p[0]), 0, float(p[1]))
				a.goal.y = Game.height_at(a.goal.x, a.goal.z)
				if p.size() > 2: a.face = float(p[2])
				if p.size() > 3: a.anim = p[3]
			elif f.has("post"):
				a.goal = post(a.key)
				a.face = float(f.post[2])
			else:
				a.goal = building(int(f.home)) * Vector3(0, 0, 8)
	if a.key == "grummet" and spot == "work" and state().flags.has("bed_carry"):
		a.goal = Vector3(12.1, 9.6, -99.2)
	a.body.hold(tool)


## Send someone somewhere until told otherwise ("@x,z[,yaw[,anim]]" or a spot
## name); "" gives them their day back.
func send(key: String, spot: String) -> void:
	if spot == "":
		state().flags.erase("at_" + key)
	else:
		state().flags["at_" + key] = spot
	_hour = -1


func place(key: String, at: Vector3, yaw := 0.0) -> void:
	var a: Actor = actors[key]
	a.global_position = at
	a.rotation.y = yaw
	a.path = PackedVector3Array()


func refresh() -> void:
	_hour = -1


# --- every frame --------------------------------------------------------------------

func _process(delta: float) -> void:
	if Sim.world == null or Game.player == null or not is_instance_valid(Game.player):
		return
	if _town == null:
		_town = get_tree().get_first_node_in_group("open_town")
	var hour := Sim.world.clock.hour()
	var fresh := _hour == -1
	if hour != _hour:
		_hour = hour
		for key in actors:
			var spot := _spot_now(key, hour)
			var a: Actor = actors[key]
			if spot != a.spot or fresh or spot.begins_with("site_"):
				_assign(a, spot)
				a.path = PackedVector3Array()
				a.step = 0
		if not _placed:             # the day is already under way when a save is loaded
			_placed = true
			for key in actors:
				var a: Actor = actors[key]
				place(key, a.goal if a.goal.y > 9.0 else _ground(a.goal), a.face if a.face != INF else 0.0)
	var me: Vector3 = Game.player.global_position
	_mutter_cool -= delta
	for key in actors:
		_tick(actors[key], me, delta * maxf(1.0, minf(Sim.speed, 8.0)), delta)


func _tick(a: Actor, me: Vector3, walk_delta: float, delta: float) -> void:
	var d := a.global_position.distance_to(me)
	var asleep := _hour < 6 and a.spot == "home"
	a.visible = d < NEAR and not asleep
	a.use.enabled = a.visible
	if d > NEAR and a.goal.distance_to(me) > NEAR:
		a.global_position = a.goal if a.goal.y > 9.0 else _ground(a.goal)
		if a.face != INF: a.rotation.y = a.face
		a.body.pause(true)
		return
	a.body.pause(not a.visible)
	a.body.visible = not blocks_view(a.global_position)
	if a.bubble_left > 0.0:
		a.bubble_left -= delta
		if a.bubble_left <= 0.0: a.bubble.visible = false
	if d < 14.0 and (a.key == speaking or a.key == listening):
		a.path = PackedVector3Array()
		a.rotation.y = lerp_angle(a.rotation.y, atan2(me.x - a.global_position.x, me.z - a.global_position.z), 1.0 - exp(-6.0 * delta))
		a.body.play(["Talk", "Idle"] if a.key == speaking else ["Idle"])
		return
	var flat := Vector2(a.goal.x - a.global_position.x, a.goal.z - a.global_position.z)
	if flat.length() > .25:
		_walk(a, walk_delta)
	else:
		if a.path.size(): a.path = PackedVector3Array()
		if a.shy > 0.0: a.shy -= delta
		var yaw := a.face
		if d < 3.4 and absf(me.y - a.global_position.y) < 1.5 and not a.anim == "Work":
			yaw = atan2(me.x - a.global_position.x, me.z - a.global_position.z)
			if OpenRules.opinion(state(), a.key) < -25.0 and a.spot != "work": yaw += PI * .8     # the cold shoulder
		if yaw != INF: a.rotation.y = lerp_angle(a.rotation.y, yaw, 1.0 - exp(-5.0 * delta))
		a.body.play([a.anim, "Idle"])
	if d < 6.5 and _mutter_cool <= 0.0 and a.visible and not a.bubble.visible and not Game.player.input_locked:
		_mutter(a)


## True for someone standing between the camera and Lloyd, or in its lens.
static func blocks_view(at: Vector3) -> bool:
	var p: Player = Game.player
	if p.camera_rig == null or p.camera_rig.camera == null: return false
	var cam: Vector3 = p.camera_rig.camera.global_position
	var head := at + Vector3.UP * 1.2
	if head.distance_to(cam) < .95: return true
	if p.camera_rig.in_eyes(): return false
	var me := p.global_position + Vector3.UP * 1.2
	if at.distance_to(p.global_position) < .75: return false
	var u := clampf((head - cam).dot(me - cam) / maxf((me - cam).length_squared(), .01), 0.0, 1.0)
	return u < .8 and (cam + (me - cam) * u).distance_to(head) < .55


func _ground(p: Vector3) -> Vector3:
	return Vector3(p.x, _town.surface(p.x, p.z) if _town else Game.height_at(p.x, p.z), p.z)


func _walk(a: Actor, delta: float) -> void:
	if a.path.is_empty():
		a.path = OpenRoute.find(a.global_position, a.goal)
		a.step = 0
	while a.step < a.path.size() - 1 and Vector2(a.path[a.step].x - a.global_position.x, a.path[a.step].z - a.global_position.z).length() < .45:
		a.step += 1
	var to := a.path[a.step]
	var dir := Vector3(to.x - a.global_position.x, 0, to.z - a.global_position.z)
	var pace := PACE
	var player: Vector3 = Game.player.global_position
	var near := a.global_position.distance_to(player)
	# People who dislike Lloyd hurry past; everyone steps round him.
	if near < 7.0 and OpenRules.opinion(state(), a.key) < -25.0: pace *= 1.7
	if near < 1.3:
		var away := (a.global_position - player) * Vector3(1, 0, 1)
		dir += away.normalized().rotated(Vector3.UP, .9) * 1.2
	if dir.length() > .01:
		var stepv := dir.normalized() * minf(pace * delta, maxf(dir.length(), .01))
		var next := _ground(a.global_position + stepv)
		if absf(to.y - next.y) > .8 or absf(a.global_position.y - next.y) > .8:     # stairs and upper floors
			next.y = lerpf(a.global_position.y, to.y, minf(1.0, stepv.length() / maxf(Vector2(to.x - a.global_position.x, to.z - a.global_position.z).length(), .05)))
		a.global_position = next
		a.rotation.y = lerp_angle(a.rotation.y, atan2(dir.x, dir.z), minf(1.0, 8.0 * delta))
	a.body.play("Run" if pace > 2.0 else "Walk")


# --- what people say as he goes by ---------------------------------------------------

func say(key: String, text: String, seconds := BUBBLE_TIME) -> void:
	var a: Actor = actors.get(key)
	if a == null: return
	a.bubble.text = text
	a.bubble.visible = true
	a.bubble_left = maxf(seconds, 1.6 + text.length() * .05)


func _mutter(a: Actor) -> void:
	_mutter_cool = 5.5 + randf() * 4.0
	var s := state()
	var op := OpenRules.opinion(s, a.key)
	var pools := []
	var m: Dictionary = OpenPeople.MUTTER
	if a.key in ["baron", "baroness", "pell", "grummet"]: return
	if a.spot.begins_with("site_"):
		say(a.key, str(m.crew[randi() % m.crew.size()]))
		return
	if a.global_position.distance_to(OpenTown.STAG) < 11.0 and not (a.key == "perrin" and s.flags.has("stag_seen") and not s.side.has("fiddle")):
		var inn: Array = m.inn_warm if s.works.floor.st == "done" else m.inn_cold
		say(a.key, str(inn[randi() % inn.size()]))
		return
	var trouble: String = (Game.story as OpenStory).side.hint(a.key) if Game.story is OpenStory and (Game.story as OpenStory).side else ""
	if trouble != "" and randf() < .8:
		say(a.key, trouble)
		return
	pools.append(m.cold if op < -5 else m.mild if op < 40 else m.warm)
	if WeatherSystem.raining(Sim.world) and s.works.street.st != "done": pools.append(m.rain)
	if (_hour >= 20 or _hour < 5) and int(s.lamps) == 0: pools.append(m.night)
	if s.works.floor.st in ["none", "open"]:
		pools.append(m.stag_cold)
		pools.append(m.stag_cold)
	elif s.works.street.st in ["none", "open"]: pools.append(m.street_bad)
	if s.works.street.st == "done": pools.append(m.street_good)
	if s.works.bridge.st == "done": pools.append(m.bridge_good)
	var pool: Array = pools[randi() % pools.size()]
	var text := str(pool[randi() % pool.size()])
	say(a.key, text)
	if pool == m.stag_cold: s.flags["heard_stag"] = int(s.flags.get("heard_stag", 0)) + 1
