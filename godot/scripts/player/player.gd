class_name Player
extends CharacterBody3D
## Lloyd Frontera. Movement, shovel combat and estate abilities.

const COLLISION_RADIUS := 0.55
const DEFAULT_MOVE_SPEED := 7.5
const DEFAULT_JUMP_VELOCITY := 10.5
const ACCEL_GROUND := 55.0
const ACCEL_AIR := 18.0
const FRICTION := 40.0
const GRAVITY := 28.0
const GRAVITY_RISE := 24.0
const GRAVITY_FALL := 40.0
const COYOTE_TIME := 0.12
const JUMP_BUFFER := 0.12

const DASH_SPEED := 22.0
const DASH_TIME := 0.18
const DASH_COOLDOWN := 1.1
const DASH_COST := 10.0

const MANA_REGEN := 4.0
const REGEN_DELAY := 1.0

var camera_rig: CameraRig = null

var respawn_point := Vector3.ZERO
var input_locked := false

var move_speed := DEFAULT_MOVE_SPEED
var jump_velocity := DEFAULT_JUMP_VELOCITY

var body: Node3D = null
var lloyd: CreatureModel
const FieldWork = preload("res://scripts/player/field_work.gd")

var shovel: Node3D
var swing_length := 0.0
var swing_time := 0.0
var struck := false
var connected := false
var quiet := false
var fight: OpenFight = null       ## the open world's swordplay; null in Season One
var pace_scale := 1.0            ## mud, paving or a heavy load (set by OpenSite)
var _dead := false
var _coyote := 0.0
var _jump_buffer := 0.0
var _jump_cut := false
var _dash_time := 0.0
var _dash_cool := 0.0
var _dash_dir := Vector3.FORWARD
var _attack_cool := 0.0
var _skill_cool := 0.0
var _burst_cool := 0.0
var _since_attack := REGEN_DELAY
var _step_dist := 0.0
var _swing_queue := 0.0
var _wet := false
var _wake_time := 0.0
var _wake_at := Vector2.ZERO
## Metres between the footfalls while moving on the ground.
const STEP_LENGTH := 1.9


func _ready() -> void:
	name = "Player"
	collision_layer = 2
	collision_mask = 1 | 4 | Ways.PEOPLE       # people don't let him walk through them

	var shape := CapsuleShape3D.new()
	shape.height = 1.8
	shape.radius = COLLISION_RADIUS
	var col := CollisionShape3D.new()
	col.name = "Collision"
	col.shape = shape
	col.position = Vector3.UP * 0.9
	add_child(col)

	floor_snap_length = 0.4
	floor_max_angle = deg_to_rad(50.0)
	safe_margin = 0.02

	_build_visual()

	respawn_point = global_position
	Game.player = self

	Events.player_damaged.connect(_on_damaged)
	Events.player_died.connect(_on_died)

	if camera_rig == null:
		camera_rig = CameraRig.new()
		camera_rig.name = "CameraRig"
		var parent := get_parent()
		if parent != null:
			parent.add_child.call_deferred(camera_rig)
		camera_rig.target = self


func _exit_tree() -> void:
	if Events.player_damaged.is_connected(_on_damaged):
		Events.player_damaged.disconnect(_on_damaged)
	if Events.player_died.is_connected(_on_died):
		Events.player_died.disconnect(_on_died)


func _build_visual() -> void:
	body = Node3D.new()
	body.name = "Body"
	add_child(body)
	lloyd = CreatureModel.new()
	body.add_child(lloyd)
	lloyd.rotation.y = PI
	lloyd.setup("res://assets/models/citizens/lloyd.glb", 1.83, {}, true)
	lloyd.play("Idle")
	shovel = preload("res://scripts/player/shovel.gd").new()
	# Placed on the camera every rendered frame; interpolating it again would lag.
	shovel.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(shovel)
	shovel.setup(self)


func _physics_process(delta: float) -> void:
	_coyote = maxf(0.0, _coyote - delta)
	_jump_buffer = maxf(0.0, _jump_buffer - delta)
	_dash_cool = maxf(0.0, _dash_cool - delta)
	_dash_time = maxf(0.0, _dash_time - delta)
	_attack_cool = maxf(0.0, _attack_cool - delta)
	_skill_cool = maxf(0.0, _skill_cool - delta)
	_burst_cool = maxf(0.0, _burst_cool - delta)
	_since_attack += delta

	var was_air := not is_on_floor()
	var fall_speed := -velocity.y
	quiet = Input.is_action_pressed("quiet") and not input_locked and is_on_floor()

	if is_on_floor() and velocity.y <= 0.0:
		_coyote = COYOTE_TIME
		_jump_cut = false

	if Input.is_action_just_pressed("jump") and not input_locked and not _dead:
		_jump_buffer = JUMP_BUFFER

	_tick_lock_on()
	_handle_lock_on()

	if not input_locked and not _dead:
		_handle_dash()
		_handle_attack()
		_handle_powers()
	else:
		_dash_time = 0.0
		_swing_queue = 0.0

	# --- dash burst -----------------------------------------------------------
	if _dash_time > 0.0 and not _dead:
		velocity = _dash_dir * DASH_SPEED
	else:
		var move_input := Vector2.ZERO
		if not input_locked and not _dead:
			move_input = Inputs.move_vector()

		var wish := Vector3.ZERO
		if camera_rig != null and is_instance_valid(camera_rig):
			wish = camera_rig.right_flat() * move_input.x - camera_rig.forward_flat() * move_input.y
		else:
			wish = Vector3(move_input.x, 0.0, move_input.y)
		if wish.length() > 1.0:
			wish = wish.normalized()

		var horiz := Vector3(velocity.x, 0.0, velocity.z)
		if wish.length_squared() > 0.001 and _dash_time <= 0.0:
			var accel := ACCEL_GROUND if is_on_floor() else ACCEL_AIR
			horiz = horiz.move_toward(wish * move_speed * (.32 if quiet else 1.48 if Input.is_action_pressed("sprint") else 1.0) * (1.3 if Powers.active("energy") else 1.0) * pace_scale * (fight.pace() if fight else 1.0), accel * delta)
			if not _dead:
				if camera_rig != null and camera_rig.in_eyes():
					body.rotation.y = camera_rig.yaw
				elif swing_length == 0 and not (fight and (fight.guard or fight.busy())):
					_face_move(wish, delta)
		else:
			var decel := FRICTION if (is_on_floor() or input_locked or _dead) else ACCEL_AIR * 0.5
			horiz = horiz.move_toward(Vector3.ZERO, decel * delta)
		velocity.x = horiz.x
		velocity.z = horiz.z

		# --- jump / glide ------------------------------------------------------
		if _jump_buffer > 0.0 and _coyote > 0.0 and jump_velocity > 0.0 \
				and not input_locked and not _dead:
			velocity.y = jump_velocity
			_jump_buffer = 0.0
			_coyote = 0.0
			_jump_cut = false
			Events.sfx.emit("jump", global_position)
			if is_on_floor():
				Juice.dust_ring(_host(), global_position - Vector3(0.0, COLLISION_RADIUS, 0.0), 0.15)

		if not _dead and Input.is_action_just_released("jump") and velocity.y > 0.0 and not _jump_cut:
			velocity.y *= 0.5
			_jump_cut = true

		# --- gravity ----------------------------------------------------------
		if not is_on_floor():
			var g := GRAVITY
			if velocity.y > 0.0 and Input.is_action_pressed("jump"):
				g = GRAVITY_RISE
			elif velocity.y < 0.0:
				g = GRAVITY_FALL
			velocity.y -= g * delta

		elif velocity.y < 0.0:
			velocity.y = 0.0

	_swim(delta)
	move_and_slide()
	_update_wake(delta)

	if was_air and is_on_floor() and fall_speed > 6.0 and not _dead and not _wet:
		Inputs.rumble(0.2, clampf((fall_speed - 6.0) / 20.0, 0.0, 0.5), 0.12)
		Events.sfx.emit("land", global_position)
		if camera_rig: camera_rig.recoil(clampf(fall_speed*.005,.03,.09))
		Juice.dust_ring(_host(), global_position + Vector3.UP*.03,
			clampf((fall_speed - 6.0) / 14.0, 0.2, 1.0))
		_step_dist = 0.0

	_tick_steps(delta)

	if not _dead and global_position.y < -40.0:
		teleport(respawn_point)


## Deep water carries Lloyd at the surface instead of letting him walk the bed.
func _swim(delta: float) -> void:
	if Game.world == null or _dead: return
	var depth: float = Game.world.water_level - global_position.y
	if depth < 1.05: return
	velocity.y = move_toward(velocity.y, clampf((depth - 1.2) * 4.0, -1.0, 3.2), 60.0 * delta)
	velocity.x *= pow(.12, delta)
	velocity.z *= pow(.12, delta)
	var flat := Vector2(velocity.x, velocity.z).limit_length(3.4)
	velocity.x = flat.x
	velocity.z = flat.y
	_coyote = 0.0
	if Input.is_action_pressed("jump"): velocity.y = 3.4


func _process(delta: float) -> void:
	if camera_rig != null and is_instance_valid(camera_rig) and camera_rig.target == null:
		camera_rig.target = self
	if camera_rig != null and camera_rig.camera != null:
		body.visible = not camera_rig.in_eyes()
		shovel.global_transform = camera_rig.camera.global_transform
		shovel.pose(self,swing_time/swing_length if swing_length>0 else 0.0,delta)
		if building(): shovel.visible = false
		# The novel's Lloyd wakes up empty-handed; the shovel comes with work.
		shovel.packed = Game.mode == "novel" and Game.story != null and str(Game.story.current().get("id", "")) in ["seoul", "road", "hall"]
	_animate_body(delta)
	_regen(delta)
	if not input_locked:
		Powers.tick(delta)


func _animate_body(delta: float) -> void:
	if body == null or _dead or swing_length>0:
		return
	var pace := Vector2(velocity.x, velocity.z).length()
	var gait := "Run" if pace > 3.5 else ("Walk" if pace > 0.2 else "Idle")
	if lloyd.current != gait:
		lloyd.play(gait)
## Turn to look at a point (whoever Lloyd is about to talk to). Movement
## turns him again as soon as he moves.
func face_towards(at: Vector3) -> void:
	var dir := at - global_position
	dir.y = 0.0
	if dir.length_squared() > 0.0001 and body != null:
		var tw := create_tween()
		tw.tween_method(func(y: float) -> void: body.rotation.y = y,
			body.rotation.y, body.rotation.y + angle_difference(body.rotation.y, atan2(-dir.x, -dir.z)), 0.3)


func _face_move(wish: Vector3, delta: float) -> void:
	var want := atan2(-wish.x, -wish.z)
	body.rotation.y = lerp_angle(body.rotation.y, want, 1.0 - exp(-12.0 * delta))


func _handle_dash() -> void:
	if fight:
		fight.dodge()
		return
	var dash_id := "footwork" if _has_skill("footwork") else ""
	if dash_id == "" or _dash_cool > 0.0 or not Input.is_action_just_pressed("dash"):
		return
	if not Game.spend_mana(_skill_num(dash_id, "mana", DASH_COST)):
		Events.toast.emit("Not enough mana")
		return
	var dir := facing()
	dir.y = 0.0
	if dir.length_squared() < 0.001:
		dir = Vector3.FORWARD
	_dash_dir = dir.normalized()
	_dash_time = DASH_TIME
	_dash_cool = maxf(0.05, _skill_num(dash_id, "cooldown", DASH_COOLDOWN))
	Events.sfx.emit("dash", global_position)


func _aim_direction(origin: Vector3) -> Vector3:
	if camera_rig != null and is_instance_valid(camera_rig):
		if camera_rig.lock_target != null and is_instance_valid(camera_rig.lock_target):
			return (_aim_point(camera_rig.lock_target) - origin).normalized()
		if camera_rig.camera != null and is_instance_valid(camera_rig.camera):
			var cam: Camera3D = camera_rig.camera
			var cam_dir := -cam.global_transform.basis.z
			var target := _enemy_under_crosshair(cam.global_position, cam_dir)
			if target == null and Inputs.mode == "gamepad":
				target = _aim_assist_target(cam.global_position, cam_dir)
			if target != null:
				return (_aim_point(target) - origin).normalized()
			var flat := Vector3(cam_dir.x, 0.0, cam_dir.z)
			if flat.length_squared() > 0.0001:
				# Allow aiming upward (ledges, flyers) but never down into the floor.
				return Vector3(flat.normalized().x, clampf(cam_dir.y, 0.0, 0.35), flat.normalized().z).normalized()
	var fwd := -global_transform.basis.z
	fwd.y = 0.0
	return fwd.normalized() if fwd.length_squared() > 0.0001 else Vector3.FORWARD


func _aim_point(target: Node3D) -> Vector3:
	var h := 1.0
	var mh = target.get("model_height")
	if mh != null:
		h = float(mh)
	return target.global_position + Vector3(0.0, h * 0.5, 0.0)


## Controller aim assist: the living enemy closest to the centre of the view
## within a narrow cone (and in range, with line of sight).
const AIM_ASSIST_DEG := 13.0
const AIM_ASSIST_RANGE := 45.0

func _aim_assist_target(from: Vector3, dir: Vector3) -> Node3D:
	var best: Node3D = null
	var best_angle := deg_to_rad(AIM_ASSIST_DEG)
	var flat_dir := Vector3(dir.x, 0.0, dir.z).normalized()
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Node3D
		if e == null or not is_instance_valid(e):
			continue
		var hp: Variant = node.get("hp")
		if hp != null and float(hp) <= 0.0:
			continue
		var to := _aim_point(e) - global_position
		if to.length() > AIM_ASSIST_RANGE:
			continue
		var flat := Vector3(to.x, 0.0, to.z).normalized()
		var angle := flat_dir.angle_to(flat)
		if angle < best_angle and _clear_shot(e):
			best_angle = angle
			best = e
	return best


func _clear_shot(e: Node3D) -> bool:
	var space := get_world_3d().direct_space_state
	var from := global_position + Vector3(0, 0.6, 0)
	var q := PhysicsRayQueryParameters3D.create(from, _aim_point(e), 1)
	return space.intersect_ray(q).is_empty()


func _enemy_under_crosshair(from: Vector3, dir: Vector3) -> Node3D:
	var space := get_world_3d().direct_space_state
	if space == null:
		return null
	var query := PhysicsRayQueryParameters3D.create(from, from + dir * 60.0, 1 | 4)
	var exclude: Array[RID] = [get_rid()]
	query.exclude = exclude
	var hit := space.intersect_ray(query)
	var other := hit.get("collider") as Node3D
	if other != null and other.is_in_group("enemies"):
		return other
	return null


func cooldown_left(id: String) -> float:
	match id:
		"shovel": return _attack_cool
		"survey": return _skill_cool
		"summon": return _burst_cool
		"footwork": return _dash_cool
	return 0.0


func _handle_powers() -> void:
	if building() or Game.open_mode():
		return                     # the open world has its own survey lens (OpenSite)
	if Input.is_action_just_pressed("skill") and _has_skill("survey") and _skill_cool <= 0:
		if Game.spend_mana(_skill_num("survey","mana",6)):
			_skill_cool = _skill_num("survey","cooldown",4)
			FieldWork.survey(self)
		else:
			Events.toast.emit("Not enough mana")
	if Input.is_action_just_pressed("burst") and _has_skill("summon") and _burst_cool <= 0:
		if FieldWork.summon(self):
			_burst_cool = _skill_num("summon","cooldown",8)
	for action in ["energy","surge"]:
		if Input.is_action_just_pressed(action):
			Powers.activate(action)


func building() -> bool:
	var b := Builder.get_instance()
	return b != null and b.active


func _handle_attack() -> void:
	_swing_queue = maxf(0,_swing_queue-get_physics_process_delta_time())
	if building():
		_swing_queue = 0.0
		swing_length = 0
		return
	if Input.is_action_just_pressed("attack") and not (fight and fight.armed()):
		_swing_queue = .15
	if swing_length > 0:
		swing_time += get_physics_process_delta_time()
		if not struck and swing_time >= swing_length*7.0/16:
			struck = true
			_strike()
		if swing_time < swing_length:
			return
		swing_length = 0
		lloyd.play("Idle",.04)
	if fight and fight.armed():
		if Input.is_action_just_pressed("attack"): fight.attack_pressed()
		return
	if _attack_cool > 0.0 or (_swing_queue <= 0 and not Input.is_action_pressed("attack")):
		return
	var info := Data.skill("shovel")
	_swing_queue = 0.0
	_attack_cool = maxf(0.05, float(info.get("cooldown", 0.42)) - .035 * Powers.rank("shovel"))
	_since_attack = 0.0
	swing_time = 0
	swing_length = _attack_cool
	struck = false
	connected = false
	body.rotation.y = camera_rig.yaw
	lloyd.play("ShovelStrike",.045,(16.0/24)/swing_length)

func _strike() -> void:
	if Game.story and Game.story.work("attack"):
		_contact(.055)
		return
	var ledger := get_tree().get_first_node_in_group("novel_ledger")
	if ledger and ledger.work("attack"):
		_contact(.055)
		return
	if Game.mode == "novel" and Game.story and Game.story.current().get("id","") == "ondol" and Sim.world.flags.estate.stage == 1 and global_position.distance_to(Game.story.work_point()) > 1.1:
		var street := get_tree().get_first_node_in_group("first_street")
		if street: street.quip("miss")
	var info := Data.skill("shovel")
	var reach := float(info.get("range", 4.4))
	var arc := deg_to_rad(float(info.get("arc", 75.0)) * 0.5)
	var damage := (float(info.get("damage", 16.0)) + 4 * Powers.rank("shovel")) * Powers.multiplier()
	var element := str(info.get("element", "physical"))

	var origin := global_position + Vector3(0.0, 0.5, 0.0)
	var dir := _aim_direction(origin)
	dir.y = 0.0
	if dir.length_squared() < 0.001:
		dir = facing()
	dir = dir.normalized()
	body.rotation.y = atan2(-dir.x, -dir.z)

	var hits: Array = []
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Node3D
		if e == null or not is_instance_valid(e) or not node.has_method("take_hit"):
			continue
		if "state" in node and str(node.get("state")) == "DEAD":
			continue
		var to := e.global_position - global_position
		to.y = 0.0
		var dist := to.length()
		var size := 0.6 + float(node.get("model_height")) * 0.25 if "model_height" in node else 0.6
		if dist > reach + size or absf(e.global_position.y-global_position.y)>2.0 or not _clear_shot(e):
			continue
		if dist > 0.4 and dir.angle_to(to / dist) > arc:
			continue
		hits.append([dist, node])
	hits.sort_custom(func(a, b): return a[0] < b[0])

	for i in mini(hits.size(), 3):
		var victim := hits[i][1] as Enemy
		if victim == null: continue
		var ambush := quiet and victim.kind == "wild_ant" and not victim._is_engaged() and victim._forward().dot((global_position-victim.global_position).normalized()) < -.3
		victim.take_hit(damage * (4 if ambush else 1), element, global_position)
	if not hits.is_empty() and Powers.rank("core") > 0:
		Game.state.mana = minf(Game.state.mana_max, Game.state.mana + 3.0 * Powers.multiplier())
	if not hits.is_empty():
		_contact(.038)
		camera_rig.shake(.095)
	if hits.is_empty() and camera_rig and camera_rig.camera:
		# Nothing to hit: the shovel bites the ground ahead (clay and stone for building).
		var b := Builder.get_instance()
		var cam := camera_rig.camera
		if b and b.dig(cam.global_position, -cam.global_transform.basis.z):
			_contact(.045)
			return
	Events.sfx.emit("enemy_hit" if not hits.is_empty() else "dash", global_position)
	Inputs.rumble(.15,.35 if not hits.is_empty() else .1,.07)


func _skill_num(id: String, key: String, fallback: float) -> float:
	var d := Data.skill(id)
	if d.has(key):
		return float(d[key])
	return fallback


## Grounded footsteps follow distance travelled.
func _contact(weight: float) -> void:
	connected = true
	if camera_rig: camera_rig.recoil(weight)
	Inputs.rumble(.16,.32,.075)
	var fauna: Node = Game.world.get_node_or_null("Wildlife") if Game.world else null
	if fauna: fauna.scare(global_position,16.0)


func _update_wake(delta: float) -> void:
	if not Game.world or not Game.world.water_material: return
	var entered: bool = not _wet and global_position.y < Game.world.water_level
	_wet = global_position.y < Game.world.water_level + (.07 if _wet else 0.0)
	_wake_time = maxf(0,_wake_time-delta)
	var p := Vector2(global_position.x,global_position.z)
	if entered or (_wet and _wake_time < .48 and p.distance_to(_wake_at) > .95):
		_wake_time = 1.0
		_wake_at = p
		Events.sfx.emit("step_water",global_position)
	Game.world.water_material.set_shader_parameter("wake",Vector3(_wake_at.x,_wake_at.y,_wake_time))


func _tick_steps(_delta: float) -> void:
	if _wet or _dead or not is_on_floor() or _dash_time > 0.0:
		return
	var speed := Vector2(velocity.x, velocity.z).length()
	if speed < 1.5:
		_step_dist = minf(_step_dist, STEP_LENGTH * 0.6)
		return
	var pace := STEP_LENGTH * clampf(sqrt(speed/7.5),.65,1.22)
	var travel := get_position_delta()
	_step_dist += Vector2(travel.x,travel.z).length()
	if _step_dist < pace:
		return
	_step_dist = fmod(_step_dist,pace)
	var sound: String = Game.world.footing(global_position) if Game.world else "step"
	Events.sfx.emit("step_quiet" if quiet else sound,global_position)


func _host() -> Node:
	var host := get_tree().current_scene
	if host == null:
		host = get_parent()
	return host


## Flattened forward of the visual body (models face -Z), for aiming/arcs.
func facing() -> Vector3:
	if camera_rig and camera_rig.in_eyes():
		return camera_rig.forward_flat()
	var dir := Vector3.FORWARD
	if body != null and is_instance_valid(body):
		dir = -body.global_transform.basis.z
	dir.y = 0.0
	if dir.length_squared() < 0.0001:
		return Vector3.FORWARD
	return dir.normalized()


# --- lock-on ----------------------------------------------------------------

var _switch_cool := 0.0

func _handle_lock_on() -> void:
	if building() or fight:
		return                     # the open world guards with this key (OpenFight)
	_switch_cool = maxf(0.0, _switch_cool - get_physics_process_delta_time())
	if camera_rig != null and is_instance_valid(camera_rig) and camera_rig.lock_target != null \
			and not input_locked and not _dead and _switch_cool <= 0.0:
		# Flick the right stick (or move the mouse hard) to hop to the next
		# enemy on that side while locked on.
		var flick := Input.get_action_raw_strength("look_right") - Input.get_action_raw_strength("look_left")
		if absf(flick) > 0.8:
			var next := _side_enemy(camera_rig.lock_target, signf(flick))
			if next != null:
				camera_rig.lock_target = next
				Inputs.rumble(0.25, 0.0, 0.05)
			_switch_cool = 0.35
	if not Input.is_action_just_pressed("lock_on") or input_locked or _dead:
		return
	if camera_rig == null or not is_instance_valid(camera_rig):
		return

	if camera_rig.lock_target != null and is_instance_valid(camera_rig.lock_target):
		camera_rig.lock_target = null
		return
	camera_rig.lock_target = _nearest_front_enemy()


func _nearest_front_enemy() -> Node3D:
	var cam_pos := global_position
	var cam_fwd := -global_transform.basis.z
	if camera_rig != null and is_instance_valid(camera_rig):
		if camera_rig.camera != null and is_instance_valid(camera_rig.camera):
			cam_pos = camera_rig.camera.global_position
			cam_fwd = -camera_rig.camera.global_transform.basis.z
		else:
			cam_fwd = camera_rig.forward_flat()

	var best: Node3D = null
	var best_dist := 25.0
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Node3D
		if e == null or not is_instance_valid(e):
			continue
		var hp: Variant = node.get("hp")
		if hp != null and float(hp) <= 0.0:
			continue
		var dist := cam_pos.distance_to(e.global_position)
		if dist > 25.0:
			continue
		var dir := (e.global_position + Vector3(0.0, 0.9, 0.0) - cam_pos).normalized()
		if cam_fwd.dot(dir) <= 0.5:
			continue
		if dist < best_dist:
			best_dist = dist
			best = e
	return best


func _side_enemy(current: Node3D, side: float) -> Node3D:
	var right := camera_rig.right_flat()
	var best: Node3D = null
	var best_score := INF
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Node3D
		if e == null or e == current or not is_instance_valid(e):
			continue
		var hp: Variant = node.get("hp")
		if hp != null and float(hp) <= 0.0:
			continue
		if global_position.distance_to(e.global_position) > 30.0:
			continue
		var lateral := (e.global_position - current.global_position).dot(right) * side
		if lateral <= 0.5:
			continue
		var score := lateral + current.global_position.distance_to(e.global_position) * 0.3
		if score < best_score:
			best_score = score
			best = e
	return best


func _tick_lock_on() -> void:
	if camera_rig == null or not is_instance_valid(camera_rig):
		return
	var t := camera_rig.lock_target
	if t == null:
		return
	if not is_instance_valid(t):
		camera_rig.lock_target = null
		return
	var hp: Variant = t.get("hp")
	if hp != null and float(hp) <= 0.0:
		camera_rig.lock_target = null
		return
	if global_position.distance_to(t.global_position) > 35.0:
		camera_rig.lock_target = null


func _regen(delta: float) -> void:
	if fight or _dead or _since_attack < REGEN_DELAY:
		return
	var mana_max: float = float(Game.state.get("mana_max", 60.0))
	var mana: float = float(Game.state.get("mana", 0.0))
	if mana < mana_max:
		Game.state.mana = minf(mana_max, mana + MANA_REGEN * delta * (2.0 if Powers.stats().saving and mana < 10 else 1.0))


func _on_damaged(_amount: float) -> void:
	Events.sfx.emit("hurt", global_position)
	Inputs.rumble(0.45, 0.7, 0.18)
	if camera_rig != null and is_instance_valid(camera_rig):
		camera_rig.shake(0.25)


## Something swung at Lloyd: dodge, parry and guard get their say first.
func take_blow(amount: float, who: Node3D) -> void:
	if fight: fight.take_blow(amount, who)
	else: Game.damage(amount)


func _on_died() -> void:
	if _dead:
		return
	_dead = true
	swing_length = 0
	lloyd.play("Death",.08)
	input_locked = true
	velocity = Vector3.ZERO
	_dash_time = 0.0
	await get_tree().create_timer(1.5).timeout
	if not is_inside_tree():
		return
	_respawn()


func _respawn() -> void:
	var pos := respawn_point
	var built: Array = Game.state.get("built", [])
	if built.has("hearth"):
		pos = Game.design_position("hearth")
	teleport(pos)
	Game.state.hp = float(Game.state.get("hp_max", 100.0))
	Game.state.mana = float(Game.state.get("mana_max", 60.0))
	if body != null:
		body.scale = Vector3.ONE
	_dead = false
	input_locked = false
	Events.player_respawned.emit()


func _has_skill(id: String) -> bool:
	var skills: Dictionary = Game.state.get("skills", {})
	return bool(skills.get(id, false))


## Move the player instantly and keep the camera from lagging behind.
func teleport(pos: Vector3) -> void:
	_swing_queue = 0
	_step_dist = 0
	_wet = false
	_wake_time = 0
	global_position = pos
	velocity = Vector3.ZERO
	_dash_time = 0.0
	_jump_buffer = 0.0
	_coyote = 0.0
	reset_physics_interpolation()
	if camera_rig != null and is_instance_valid(camera_rig):
		camera_rig.global_position = pos + Vector3(0.0, 1.1, 0.0)
		camera_rig.reset_physics_interpolation()
