class_name CameraRig
extends Node3D
## Third-person orbit camera built entirely in code: a SpringArm3D keeps the
## view out of walls, and yaw/pitch are driven by the mouse or the right stick.

const MIN_PITCH := -1.36
const MAX_PITCH := 1.18
const FOLLOW_HEIGHT := 1.1
const FOLLOW_RATE := 14.0
const LOCK_RATE := 8.0
const EYES_FOV := 58.0        ## vertical, in a 16:9 window (Lens): 89 degrees from side to side
const BACK_FOV := 50.0
const TALK_FOV := 43.0

var target: Node3D = null
var lock_target: Node3D = null
## During a story scene: who the camera frames (Events.scene_focus).
var focus: Node3D = null
var yaw := 0.0
var pitch := -0.12
var first_person := true

func in_eyes() -> bool:
	if is_instance_valid(Director.me) and Director.me.active: return false
	return first_person and is_instance_valid(target) and not is_instance_valid(focus) and not target.get("_dead")


var spring: SpringArm3D = null
var camera: Camera3D = null

var _shake := 0.0
var _lower := 0.0
var _snapped := false


func _ready() -> void:
	# The rig follows the already-interpolated player in _process.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	spring = SpringArm3D.new()
	spring.name = "SpringArm"
	spring.spring_length = 6.5
	spring.collision_mask = 129    # the ground and walls, and open doors in the open world
	spring.margin = 0.3
	var sphere := SphereShape3D.new()
	sphere.radius = 0.25
	spring.shape = sphere
	add_child(spring)

	camera = Camera3D.new()
	camera.name = "Camera"
	camera.fov = 58.0
	camera.near = 0.05
	camera.far = 900.0
	camera.current = true
	spring.add_child(camera)

	rotation = Vector3(pitch, yaw, 0.0)
	Events.scene_focus.connect(func(node: Node3D) -> void: focus = node)


func _unhandled_input(event: InputEvent) -> void:
	if get_tree().paused:
		return

	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.button_index == MOUSE_BUTTON_LEFT and button.pressed:
			if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return

	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var motion := event as InputEventMouseMotion
		yaw -= motion.relative.x * Inputs.mouse_sensitivity
		pitch = clampf(pitch - motion.relative.y * Inputs.mouse_sensitivity, MIN_PITCH, MAX_PITCH)


var _idle_look := 0.0


func _process(delta: float) -> void:
	if Input.is_action_just_pressed("view_mode") and is_instance_valid(target):
		first_person = not first_person
		_snapped = false
	var look := Inputs.stick_look(delta)
	yaw += look.x
	pitch = clampf(pitch - look.y, MIN_PITCH, MAX_PITCH)
	if not in_eyes():
		_auto_follow(delta)

	_frame_scene(delta)

	if lock_target != null and is_instance_valid(lock_target):
		var to_target := lock_target.global_position - global_position
		if to_target.length_squared() > 0.0001:
			var want_yaw := atan2(-to_target.x, -to_target.z)
			yaw = lerp_angle(yaw, want_yaw, 1.0 - exp(-LOCK_RATE * delta))
		pitch = lerpf(pitch, -0.3, 1.0 - exp(-LOCK_RATE * delta))

	if target != null and is_instance_valid(target):
		var eyes := in_eyes()
		_lower = lerpf(_lower,.18 if target is Player and (target as Player).quiet else 0.0,1-exp(-9*delta))
		# Physics interpolation is on: a body's global_position in _process is the
		# last physics step, which stutters against the interpolated mesh whenever
		# a frame lands between ticks (web, high refresh rates). Follow the
		# interpolated transform the renderer draws.
		var want := _follow_point() + Vector3.UP * (1.64-_lower if eyes else FOLLOW_HEIGHT)
		# Named for a 16:9 window; Lens fits them to the one the game is in.
		var wide := Lens.aspect_of(get_viewport())
		var fov := Lens.play(EYES_FOV if eyes else BACK_FOV, wide)
		if not eyes and Game.open_mode() and is_instance_valid(focus) and not focus is Enemy:
			# Conversations in the open world: move in on whoever is speaking.
			var gap := Vector2(focus.global_position.x - want.x, focus.global_position.z - want.z).length()
			var slide := clampf(1.0 - 1.9 / maxf(gap, .1), 0.0, .85)
			want = want.lerp(focus.global_position + Vector3.UP * (FOLLOW_HEIGHT + .12), slide)
			fov = Lens.fit(TALK_FOV, wide, .35)
		if eyes and Input.is_action_pressed("sprint") and (target as CharacterBody3D).velocity.length() > 6:
			fov += 3.5
		camera.fov = lerpf(camera.fov,fov,1-exp(-8*delta))
		if eyes:
			global_position = want
			_snapped = true
		elif _snapped:
			global_position = global_position.lerp(want, 1.0 - exp(-FOLLOW_RATE * delta))
		else:
			global_position = want
			_snapped = true

	rotation = Vector3(pitch, yaw, 0.0)
	_update_shake(delta)
	# Exact damped spring response, including on slow Web frames.
	var v := _dip_speed + 16.0*_dip
	var decay := exp(-16.0*delta)
	_dip = (_dip+v*delta)*decay
	_dip_speed = (_dip_speed-16.0*v*delta)*decay
	if camera and Game.state.get("settings",{}).get("shake",true):
		camera.v_offset += _dip


func _follow_point() -> Vector3:
	if target.is_physics_interpolated_and_enabled():
		return target.get_global_transform_interpolated().origin
	return target.global_position


const SCENE_RATE := 3.0
const SCENE_LENGTH := 4.6     ## closer than play (6.5) for conversations
const SCENE_SIDE := 0.42      ## radians off the line of sight: over the shoulder
const NOVEL_SIDE := 0.78      ## the novel's conversations stand closer: wider angle


## Story scenes: swing round behind Lloyd's shoulder to frame whoever is
## speaking, pull in a little, and look up at anything big. Released (and the
## arm eased back) when the scene ends.
func _frame_scene(delta: float) -> void:
	var length := 3.8
	if focus != null and is_instance_valid(focus) and target != null and is_instance_valid(target):
		var to := focus.global_position - target.global_position
		to.y = 0.0
		var dist := to.length()
		if dist > 0.3:
			var k := 1.0 - exp(-SCENE_RATE * delta)
			var side := SCENE_SIDE
			if Game.mode == "novel" and not focus is Enemy:
				# Wider over the shoulder, so someone standing close in front
				# of Lloyd is not hidden behind him; the side with a clear view.
				if focus != _side_for:
					_side_for = focus
					_side = _clear_side(atan2(-to.x, -to.z), [NOVEL_SIDE, -NOVEL_SIDE, 1.05, -1.05])
				side = _side
			elif Game.open_mode() and not focus is Enemy:
				if focus != _side_for:
					_side_for = focus
					_side = _clear_side(atan2(-to.x, -to.z))
				side = _side
			yaw = lerp_angle(yaw, atan2(-to.x, -to.z) + side, k)
			# Look up at a creature that towers over Lloyd (the boss).
			var tall := 0.0
			if focus is Enemy:
				tall = clampf(float((focus as Enemy).model_height) / maxf(dist, 1.0), 0.0, 0.5)
			pitch = lerpf(pitch, -0.14 + tall * 0.6, k)
			length = clampf(dist * 0.8 + 2.4, 3.6, SCENE_LENGTH) if not (focus is Enemy) else 6.5
	elif focus != null and not is_instance_valid(focus):
		focus = null
	if focus == null:
		_side_for = null
	if spring != null:
		spring.spring_length = 0.0 if in_eyes() else lerpf(spring.spring_length, length, 1.0 - exp(-4.0 * delta))


var _dip := 0.0
var _dip_speed := 0.0

func recoil(amount: float) -> void:
	if Game.state.get("settings",{}).get("shake",true):
		_dip_speed = maxf(-3.5,_dip_speed-amount*38.0)

var _side_for: Node3D = null
var _side := SCENE_SIDE


## Which shoulder to look over: the first one with no post, wall or door between
## the lens and the two people talking.
func _clear_side(line: float, sides: Array = [SCENE_SIDE, -SCENE_SIDE, .95, -.95, 1.5, -1.5]) -> float:
	var space := get_world_3d().direct_space_state
	var them := focus.global_position + Vector3.UP * 1.5
	var us := target.global_position + Vector3.UP * 1.3
	var skip: Array[RID] = []
	for node: Node in [target, focus]:
		if node is CollisionObject3D: skip.append((node as CollisionObject3D).get_rid())
	var best: float = sides[0]
	var best_score := -1.0
	for side: float in sides:
		var back := Basis(Vector3.UP, line + side) * Vector3(0, .14, 1).normalized()
		var from := us.lerp(them, .4) + Vector3.UP * .25
		var reach := 4.2
		var wall := PhysicsRayQueryParameters3D.create(from, from + back * reach, 129, skip)
		var hit := space.intersect_ray(wall)
		if not hit.is_empty(): reach = maxf(.3, from.distance_to(hit.position) - .3)
		var lens := from + back * reach
		var score := reach / 4.2
		for wide: float in [-.35, 0.0, .35]:
			var at := them + Basis(Vector3.UP, line + side) * Vector3(wide, 0, 0)
			if space.intersect_ray(PhysicsRayQueryParameters3D.create(lens, at, 129, skip)).is_empty(): score += .5
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(lens, us, 129, skip)).is_empty(): score += .4
		score -= absf(side) * .12
		if score > best_score + .05:
			best_score = score
			best = side
	return best


## On a controller, when the player is running and has left the right stick
## alone for a moment, swing gently in behind the direction of travel (never
## when running towards the camera) and ease the pitch back to the default.
func _auto_follow(delta: float) -> void:
	if Inputs.mode != "gamepad" or (lock_target != null and is_instance_valid(lock_target)):
		_idle_look = 0.0
		return
	if Inputs.is_looking():
		_idle_look = 0.0
		return
	_idle_look += delta
	if _idle_look < 0.7 or target == null or not (target is CharacterBody3D):
		return
	var v := (target as CharacterBody3D).velocity
	var flat := Vector2(v.x, v.z)
	if flat.length() < 2.0:
		return
	var want := atan2(-v.x, -v.z)
	var diff := angle_difference(yaw, want)
	if absf(diff) > deg_to_rad(115.0):
		return
	var rate := 0.9 * clampf(flat.length() / 7.5, 0.3, 1.5)
	yaw = lerp_angle(yaw, want, 1.0 - exp(-rate * delta))
	pitch = lerpf(pitch, -0.32, 1.0 - exp(-0.8 * delta))


## Camera-relative ground direction pointing "into" the screen.
func forward_flat() -> Vector3:
	return Vector3(-sin(yaw), 0.0, -cos(yaw)).normalized()


## Camera-relative ground direction pointing to the right of the screen.
func right_flat() -> Vector3:
	return Vector3(cos(yaw), 0.0, -sin(yaw)).normalized()


## Kick the view; strength is in metres of camera offset (decays quickly).
## Respects the "Camera shake" setting.
func shake(strength: float) -> void:
	if not bool(Game.state.get("settings", {}).get("shake", true)):
		return
	_shake = maxf(_shake, strength)


func _update_shake(delta: float) -> void:
	if camera == null:
		return
	if _shake > 0.001 and Game.state.get("settings",{}).get("shake",true):
		_shake = maxf(0.0, _shake - delta * 1.8)
		camera.h_offset = randf_range(-1.0, 1.0) * _shake * 0.25
		camera.v_offset = randf_range(-1.0, 1.0) * _shake * 0.25
	else:
		_shake = 0.0
		camera.h_offset = move_toward(camera.h_offset, 0.0, delta * 2.0)
		camera.v_offset = 0.0
