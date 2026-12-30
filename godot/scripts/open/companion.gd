class_name OpenCompanion
extends CharacterBody3D
## Javier in the open world: walks at Lloyd's shoulder, catches up when lost,
## stands guard, joins a fight, helps on site, and has something to say about
## most of it. His remarks are written for this mode.

const GRAVITY := 24.0

var model: CreatureModel
var use: Interactable
var post := Vector3.INF           ## stand here instead of following
var post_yaw := 0.0
var talking := false
var _path := PackedVector3Array()
var _repath := 0.0
var _stuck := 0.0
var _settled := false
var _heading := Vector3.ZERO    ## the way Lloyd last walked
var _side := 1.0                ## which side of Lloyd Javier keeps to
var _still := 0.0
var _last := Vector3.ZERO
var _strike := 0.0
var _swing := 0.0
var arm: SwordArm
var sparring := false

# --- remarks ---------------------------------------------------------------------
var _cool := {}
var _quiet := 8.0
var _idle := 0.0
var _jumps: Array[float] = []
var _was_floor := true
var _fall_from := 0.0
var _turned := 0.0
var _yaw := 0.0
var _swings := 0
var _wet := 0.0
var _table := 0.0

## trigger: [seconds before it can come up again, [exchange, ...]]; an exchange
## is a list of [speaker, line]. Used in order, then repeated.
const REMARKS := {
	"swim": [70, [[["Javier", "The water is cold, sir. I can tell from the noise you're making."]], [["Javier", "There is a perfectly good bank on both sides of this."], ["Lloyd", "I'm surveying."], ["Javier", "You're sinking, sir. They're easy to confuse."]], [["Javier", "Shall I hold your coat, or is it coming too?"]]]],
	"jumping": [60, [[["Javier", "Is there something on the ground, sir?"]], [["Javier", "The cobbler asked me to thank you. He's putting in a second window."]], [["Lloyd", "I'm testing the ground."], ["Javier", "It won, sir."]]]],
	"spinning": [90, [[["Javier", "If sir is looking for north, it's stopped moving. You could too."]]]],
	"fall": [25, [[["Javier", "There were stairs."]], [["Javier", "Ten out of ten for commitment. Two for landing."]], [["Lloyd", "Nothing's broken."], ["Javier", "I'll have the ground checked."]]]],
	"idle": [150, [[["Javier", "I once guarded a statue for a week. It fidgeted more than this."]], [["Javier", "Are we thinking, sir, or has it stopped?"]], [["Javier", "Take your time. The interest does."]]]],
	"swinging": [60, [[["Javier", "The air has surrendered, sir."]], [["Javier", "A little lower and you'd have had that shadow."]]]],
	"table": [80, [[["Javier", "People eat off that."], ["Lloyd", "I need the height."], ["Javier", "We've all noticed, sir."]]]],
	"night": [400, [[["Javier", "It's late. Even the debts are asleep."]], [["Javier", "No lamps on this street. I counted nine posts and no light. Someone still walks it, though."]]]],
	"rain": [500, [[["Javier", "Rain. The street will be deeper than it is wide by evening."]], [["Lloyd", "Good. I can see where the water goes."], ["Javier", "Into my left boot, sir. I could have told you that indoors."]]]],
	"broke": [300, [[["Javier", "I took the liberty of weighing the purse. It thanked me for the company."]]]],
	"rich": [600, [[["Javier", "You're smiling at the ledger again. It's frightening the clerk."]]]],
	"mud": [420, [[["Javier", "I'd offer you my arm, sir, but I think the street has it."]]]],
	"manor_yard": [900, [[["Javier", "The gardener left in spring. The garden, you'll notice, stayed."]]]],
	"paved": [500, [[["Javier", "I walked here without looking down. I don't know what to do with my face."]]]],
	"on_bridge": [500, [[["Javier", "It doesn't move."], ["Lloyd", "That's the feature."], ["Javier", "I keep waiting for it to."]]]],
	"river_bank": [500, [[["Javier", "Fifty-eight metres. I've lost arguments that were shorter."]]]],
	"chapel": [900, [[["Javier", "You're outside a chapel and nothing's on fire. Progress."]]]],
	"smith": [900, [[["Javier", "Is the forge meant to smoke from the door?"], ["Lloyd", "No. Remember that, there's money in it."]]]],
	"hurt": [40, [[["Javier", "Behind me, sir. It's what I'm for."]], [["Javier", "You're meant to hit it before it hits you. I'll draw a diagram."]]]],
	"parry": [90, [[["Javier", "That was a parry. An actual one. I'd like it noted that I saw it."]]]],
	"kill": [60, [[["Javier", "Tidy."]], [["Javier", "It's down. You can open your eyes."]], [["Javier", "That's one the river can have back."]]]],
	"lamps": [900, [[["Javier", "I can see the puddles before I'm in them. I hardly know what to do with the warning."]]]],
	"forge_clear": [900, [[["Javier", "The forge is smoking upwards, sir. I'd got used to sideways."]]]],
	"goat": [700, [[["Javier", "The goat's on the roof again."], ["Lloyd", "She has stairs now."], ["Javier", "Yes, sir. I believe that's what's called a precedent."]]]],
	"sleepy": [900, [[["Javier", "You could sleep, sir. You used to be very good at it."]]]],
	"blocks": [400, [[["Javier", "What is it, sir?"], ["Lloyd", "It's a start."], ["Javier", "I'll tell people that, when they ask."]]]],
}


func _ready() -> void:
	name = "OpenCompanion"
	add_to_group("open_companion")
	collision_layer = 0
	collision_mask = 1
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = .5
	var shape := CapsuleShape3D.new()
	shape.radius = .34
	shape.height = 1.8
	var col := CollisionShape3D.new()
	col.shape = shape
	col.position.y = .92
	add_child(col)
	model = CreatureModel.new()
	add_child(model)
	model.setup("res://assets/models/citizens/javier.glb", 1.92, {}, true)
	model.play("Idle")
	use = Interactable.new()
	use.prompt_text = "Talk to Javier"
	use.radius = 2.0
	use.position.y = .2
	add_child(use)
	arm = SwordArm.attach(model)
	Events.player_damaged.connect(func(_a: float) -> void: remark("hurt"))
	Events.enemy_killed.connect(func(_k: String, _at: Vector3) -> void: remark("kill"))


func teleport(at: Vector3) -> void:
	global_position = at
	velocity = Vector3.ZERO
	_path = PackedVector3Array()
	reset_physics_interpolation()


func stand(at: Vector3, yaw := 0.0) -> void:
	post = at
	post_yaw = yaw


func follow() -> void:
	post = Vector3.INF
	_lead.clear()


## Walk ahead through these points, waiting for Lloyd to keep up; then follow.
var _lead: Array = []

func lead(points: Array) -> void:
	_lead = points.duplicate()
	post = _lead.pop_front()


func _keep_leading(p: Player) -> void:
	if post == Vector3.INF or (_lead.is_empty() and not _leading): return
	_leading = true
	var here := Vector2(post.x - global_position.x, post.z - global_position.z).length() < .7
	post_yaw = atan2(p.global_position.x - global_position.x, p.global_position.z - global_position.z)
	if not here or p.global_position.distance_to(global_position) > 4.5: return
	if _lead.is_empty():
		_leading = false
		follow()
	else: post = _lead.pop_front()

var _leading := false


func _physics_process(delta: float) -> void:
	var p := Game.player as Player
	if p == null: return
	_swing = maxf(0.0, _swing - delta)
	_strike = maxf(0.0, _strike - delta)
	velocity.y = velocity.y - GRAVITY * delta if not is_on_floor() else -1.0
	_keep_leading(p)
	var foe := _foe(p)
	arm.on = foe != null or sparring
	if foe or _swing > 0.0:
		arm.move = "a" if _swing > 0.0 else ""
		arm.at = 1.0 - _swing / .5
	var goal := post
	var gap := .3
	var speed_cap := 3.2
	if sparring:
		goal = p.global_position
		gap = 2.2
	elif foe:
		# Round the back, where there's no shell.
		goal = foe.global_position - foe._forward() * 1.5
		gap = .7
		speed_cap = 7.5
	elif post == Vector3.INF:
		# A step behind Lloyd and to one side of the way he is walking. The goal follows
		# where he walks, never where the camera looks, so turning on the spot doesn't
		# send Javier round him in circles. When Lloyd stops, Javier stops, unless he is
		# standing on top of him or has fallen behind.
		var vel := Vector2(p.velocity.x, p.velocity.z)
		var moving := vel.length() > .5
		if moving: _heading = Vector3(vel.x, 0, vel.y).normalized()
		elif _heading == Vector3.ZERO: _heading = p.facing()
		var side_axis := _heading.cross(Vector3.UP)
		var rel := global_position - p.global_position
		var across := rel.dot(side_axis)
		if absf(across) > .3: _side = signf(across)
		goal = p.global_position - _heading * .8 + side_axis * _side * 1.2
		var d := Vector2(rel.x, rel.z).length()
		if not moving:
			gap = 99.0 if d > 1.3 and d < 4.5 and not OpenFolk.blocks_view(global_position) else .4
		else:
			gap = .6
		_settled = not moving and gap > 9.0
		speed_cap = clampf(vel.length() * 1.1, 2.6, 12.0)
	var to := goal - global_position
	var flat := Vector3(to.x, 0, to.z)
	var far := flat.length()
	if post == Vector3.INF and foe == null and (far > 24.0 or absf(to.y) > 5.0) and not p.input_locked:
		_catch_up(p)
		return
	if far > gap:
		_go(goal, flat, far, clampf(far * 1.6, 1.6, speed_cap + maxf(0, far - 5.0)), delta)
	else:
		velocity.x = move_toward(velocity.x, 0, 20 * delta)
		velocity.z = move_toward(velocity.z, 0, 20 * delta)
		_path = PackedVector3Array()
		var yaw := post_yaw if post != Vector3.INF and not talking else atan2(p.global_position.x - global_position.x, p.global_position.z - global_position.z)
		if foe: yaw = atan2(foe.global_position.x - global_position.x, foe.global_position.z - global_position.z)
		rotation.y = lerp_angle(rotation.y, yaw, 1.0 - exp(-6.0 * delta))
		if foe and _strike <= 0.0:
			_strike = 1.5
			_swing = .5
			foe.take_hit(7.0, "physical", global_position)
			Events.sfx.emit("slice", global_position)
	move_and_slide()
	var pace := Vector2(velocity.x, velocity.z).length()
	model.play("Run" if pace > 3.4 else "Walk" if pace > .25 else "Idle")
	_watch(p, delta)
	model.visible = not OpenFolk.blocks_view(global_position)
	# He's always about; offer the prompt only when Lloyd stops to talk.
	_still = _still + delta if Vector2(p.velocity.x, p.velocity.z).length() < .2 else 0.0
	use.enabled = _still > .5 or post != Vector3.INF


func _go(goal: Vector3, flat: Vector3, far: float, speed: float, delta: float) -> void:
	_repath -= delta
	var dir := flat / maxf(far, .01)
	if (far > 5.0 or OpenRoute.inside(global_position) != OpenRoute.inside(goal)) and not _leading:
		if _repath <= 0.0:
			_repath = .8
			_path = OpenRoute.find(global_position, goal)
		while _path.size() > 1 and Vector2(_path[0].x - global_position.x, _path[0].z - global_position.z).length() < 1.1:
			_path.remove_at(0)
		if _path.size() > 0:
			var n := Vector3(_path[0].x - global_position.x, 0, _path[0].z - global_position.z)
			if n.length() > .1: dir = n.normalized()
	velocity.x = move_toward(velocity.x, dir.x * speed, 40 * delta)
	velocity.z = move_toward(velocity.z, dir.z * speed, 40 * delta)
	rotation.y = lerp_angle(rotation.y, atan2(dir.x, dir.z), 1.0 - exp(-9.0 * delta))
	if global_position.distance_to(_last) < .01:
		_stuck += delta
		if _stuck > 1.6 and post == Vector3.INF and far < 3.0: _settled = true      # close enough; don't push at the furniture
		elif _stuck > 1.6 and post == Vector3.INF: _catch_up(Game.player as Player)
	else: _stuck = 0.0
	_last = global_position


## Reappear just behind Lloyd, out of his view.
func _catch_up(p: Player) -> void:
	_stuck = 0.0
	var back: Vector3 = -p.camera_rig.forward_flat() if p.camera_rig else Vector3.BACK
	for dist: float in [3.0, 1.8, .6]:
		var at := p.global_position + back * dist
		var q := PhysicsRayQueryParameters3D.create(p.global_position + Vector3.UP, at + Vector3.UP, 1, [p.get_rid()])
		if get_world_3d().direct_space_state.intersect_ray(q).is_empty():
			teleport(at + Vector3.UP * .15)
			return
	teleport(p.global_position + Vector3.UP * .15)


func _foe(p: Player) -> Enemy:
	var best: Enemy = null
	var bd := 11.0
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e is Enemy or e.hp <= 0.0 or e.dormant: continue
		var d: float = e.global_position.distance_to(p.global_position)
		if d < bd and (e._is_engaged() or d < 6.0):
			bd = d
			best = e
	if best and p.fight:                         # leave Lloyd the one in front of him if there's a spare
		for e in get_tree().get_nodes_in_group("enemies"):
			if e is Enemy and e != best and e.hp > 0.0 and not e.dormant and e._is_engaged() and e.global_position.distance_to(p.global_position) < 14.0: return e
	return best


# --- sword lessons ------------------------------------------------------------------------

## One slow swing at Lloyd's head. Returns -1 if he walks away from it.
func swing_at(p: Player, slow: float) -> int:
	sparring = true
	arm.move = ""
	var wait := 1.0 + randf() * 1.1
	var t := 0.0
	while t < wait or global_position.distance_to(p.global_position) > 3.0:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
		if not is_inside_tree() or t > 12.0 or global_position.distance_to(p.global_position) > 14.0: return -1
	arm.move = "raise"
	Events.sfx.emit("ui_move", Vector3.INF)
	Juice.burst(get_parent(), global_position + Vector3.UP * 2.2, Color("fff2c0"), 5, 1.2, .04, .35)
	t = 0.0
	while t < .62 * slow:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
	arm.move = "c"
	t = 0.0
	var landed := false
	while t < .5:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
		arm.at = lerpf(.3, 1.0, t / .5)
		if not landed and arm.at >= .46:
			landed = true
			if global_position.distance_to(p.global_position) < 3.6: p.take_blow(2.0, self)
	arm.move = ""
	return 1


func parried() -> void:
	velocity = -Vector3(sin(rotation.y), 0, cos(rotation.y)) * 4.0


func sheathe() -> void:
	sparring = false
	arm.move = ""


# --- noticing things --------------------------------------------------------------------

## Say something about `trigger` if it hasn't come up lately. Returns true if he did.
func remark(trigger: String, force := false) -> bool:
	if not REMARKS.has(trigger): return false
	var now := Time.get_ticks_msec() / 1000.0
	if not force and (_quiet > 0.0 or now < float(_cool.get(trigger, -1.0))): return false
	if not force and (Game.player.input_locked or _busy()): return false
	var row: Array = REMARKS[trigger]
	_cool[trigger] = now + float(row[0])
	_quiet = 14.0
	var used: Dictionary = Game.state.open.flags.get("remarks", {})
	var i := int(used.get(trigger, 0))
	used[trigger] = i + 1
	Game.state.open.flags["remarks"] = used
	var lines := []
	for l in row[1][i % row[1].size()]: lines.append({"s": l[0], "t": l[1]})
	Events.subtitles_requested.emit(Data.resolve_lines(lines))
	return true


func _busy() -> bool:
	var sub := get_tree().get_first_node_in_group("subtitles")
	return sub != null and sub.is_busy()


func _watch(p: Player, delta: float) -> void:
	_quiet = maxf(0.0, _quiet - delta)
	if p.input_locked: return
	var now := Time.get_ticks_msec() / 1000.0
	var at := p.global_position
	var pace := Vector2(p.velocity.x, p.velocity.z).length()
	_idle = _idle + delta if pace < .1 else 0.0
	if _idle > 40.0:
		_idle = 0.0
		remark("idle")
	if _was_floor and not p.is_on_floor():
		_fall_from = at.y
		if p.velocity.y > 2.0:
			_jumps.append(now)
			while _jumps.size() and now - _jumps[0] > 6.0: _jumps.pop_front()
			if _jumps.size() >= 6: remark("jumping")
	if not p.is_on_floor(): _fall_from = maxf(_fall_from, at.y)
	elif not _was_floor and _fall_from - at.y > 3.0: remark("fall")
	_was_floor = p.is_on_floor()
	if p.camera_rig:
		var turn := angle_difference(_yaw, p.camera_rig.yaw)
		_yaw = p.camera_rig.yaw
		_turned = move_toward(_turned + turn, 0.0, delta * 1.6)
		if absf(_turned) > 16.0:
			_turned = 0.0
			remark("spinning")
	if at.y < Game.world.water_level - .4:
		_wet += delta
		if _wet > .8: remark("swim")
	else: _wet = 0.0
	if at.distance_to(OpenTown.STAG) < 9.0 and at.y > 6.7 and at.y < 8.2 and p.is_on_floor():
		_table += delta
		if _table > .8: remark("table")
	else: _table = 0.0
	if Engine.get_physics_frames() % 30 == 0: _notice_places(at)


func _notice_places(at: Vector3) -> void:
	var s: Dictionary = Game.state.open
	if not s.flags.has("met_javier"): return
	var hour := Sim.world.clock.hour()
	if hour >= 22 or hour < 4: remark("night" if int(s.lamps) == 0 else "lamps" if OpenTown.STREET.has_point(Vector2(at.x, at.z)) else "sleepy")
	if WeatherSystem.raining(Sim.world): remark("rain")
	if int(s.cash) < 6: remark("broke")
	if int(s.cash) > 260: remark("rich")
	if OpenTown.STREET.has_point(Vector2(at.x, at.z)): remark("paved" if s.works.street.st == "done" else "mud")
	if at.distance_to(Vector3(22, 6, -78)) < 8: remark("manor_yard")
	if at.distance_to(Vector3(24, 6, 34)) < 7: remark("chapel")
	if at.distance_to(Vector3(-70, 6, -48)) < 7 and not s.flags.has("forge_fixed"): remark("smith")
	elif at.distance_to(Vector3(-70, 6, -48)) < 9 and s.flags.has("forge_fixed"): remark("forge_clear")
	if at.distance_to(Vector3(-24, 6, 36)) < 14 and s.flags.has("goat_back"): remark("goat")
	if absf(at.z - OpenTown.BRIDGE_Z) < 3 and at.x < -172 and at.x > -218 and s.works.bridge.st == "done": remark("on_bridge")
	elif at.x < -158 and at.x > -172 and absf(at.z - 60) < 14 and s.works.bridge.st in ["none", "open"]: remark("river_bank")
