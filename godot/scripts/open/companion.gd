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
var _still := 0.0
var _last := Vector3.ZERO
var _strike := 0.0
var _swing := 0.0
var _sword: Node3D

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
	"kill": [60, [[["Javier", "Tidy."]], [["Javier", "It's down. You can open your eyes."]]]],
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
	use.priority = -1
	use.position.y = .2
	add_child(use)
	var rigs := model.find_children("*", "Skeleton3D", true, false)
	if not rigs.is_empty():
		var hand := BoneAttachment3D.new()
		rigs[0].add_child(hand)
		hand.bone_name = "forearm_R"
		_sword = Node3D.new()
		hand.add_child(_sword)
		_sword.position = Vector3(0, .27, .02)
		for p in [[Vector3(.05, .02, .9), Vector3(0, 0, .55), "d4e0e8"], [Vector3(.22, .035, .04), Vector3(0, 0, .1), "b3914e"], [Vector3(.035, .035, .2), Vector3.ZERO, "4a3020"]]:
			var mi := MeshInstance3D.new()
			mi.mesh = FolkBody.mesh("box", p[0].x, p[0].y, p[0].z)
			mi.material_override = FolkBody.mat(p[2], .4)
			mi.position = p[1]
			_sword.add_child(mi)
		_sword.visible = false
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
	_sword.visible = foe != null
	var goal := post
	var gap := .3
	var speed_cap := 3.2
	if foe:
		goal = foe.global_position
		gap = 1.7
		speed_cap = 7.5
	elif post == Vector3.INF:
		# At Lloyd's shoulder as the camera sees it, never in front of the lens.
		var moving := Vector2(p.velocity.x, p.velocity.z).length() > .5
		var right: Vector3 = p.camera_rig.right_flat() if p.camera_rig else p.facing().cross(Vector3.UP)
		goal = p.global_position + right * 1.7 + (p.camera_rig.forward_flat() if p.camera_rig else p.facing()) * (.1 if moving else .5)
		var settled := _settled and not moving and global_position.distance_to(p.global_position) < 3.4 and not OpenFolk.blocks_view(global_position)
		gap = 9.0 if settled else .5 if not moving else 1.1
		_settled = settled or (not moving and Vector2(goal.x - global_position.x, goal.z - global_position.z).length() < .6)
		speed_cap = clampf(Vector2(p.velocity.x, p.velocity.z).length() * 1.05, 2.6, 12.0)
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
		if foe: yaw = atan2(to.x, to.z)
		rotation.y = lerp_angle(rotation.y, yaw, 1.0 - exp(-6.0 * delta))
		if foe and _strike <= 0.0:
			_strike = 1.5
			_swing = .5
			foe.take_hit(11.0, "physical", global_position)
			Events.sfx.emit("slice", global_position)
	move_and_slide()
	var pace := Vector2(velocity.x, velocity.z).length()
	model.play("Work" if _swing > 0 else "Run" if pace > 3.4 else "Walk" if pace > .25 else "Idle")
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
	return best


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
	if hour >= 22 or hour < 4: remark("night")
	if WeatherSystem.raining(Sim.world): remark("rain")
	if int(s.cash) < 6: remark("broke")
	if int(s.cash) > 260: remark("rich")
	if OpenTown.STREET.has_point(Vector2(at.x, at.z)): remark("paved" if s.works.street.st == "done" else "mud")
	if at.distance_to(Vector3(22, 6, -78)) < 8: remark("manor_yard")
	if at.distance_to(Vector3(24, 6, 34)) < 7: remark("chapel")
	if at.distance_to(Vector3(-70, 6, -48)) < 7 and not s.flags.has("forge_fixed"): remark("smith")
	if absf(at.z - OpenTown.BRIDGE_Z) < 3 and at.x < -172 and at.x > -218 and s.works.bridge.st == "done": remark("on_bridge")
	elif at.x < -158 and at.x > -172 and absf(at.z - 60) < 14 and s.works.bridge.st in ["none", "open"]: remark("river_bank")
