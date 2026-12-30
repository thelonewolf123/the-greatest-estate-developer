class_name Gaze
extends SkeletonModifier3D
## Turns head and eyes to whatever this person is looking at, after the motion clip
## has posed the body. With nothing to look at the eyes still wander a little.

var figure: Figure
var target: Node3D                        ## someone to look at (their eyes are guessed from their height)
var point := Vector3.INF                  ## or a place, world space
var strength := 1.0
var free := true                          ## false: leave the head to the clip

var _yaw := 0.0
var _pitch := 0.0
var _dart := Vector2.ZERO
var _next := 0.0
var _clock := 0.0
var _neck := -1
var _head := -1
var _eyes := [-1, -1]
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	var s := get_skeleton()
	_neck = s.find_bone("neck")
	_head = s.find_bone("head")
	_eyes = [s.find_bone("eye_L"), s.find_bone("eye_R")]
	_rng.randomize()


func _wanted() -> Vector3:
	if is_instance_valid(target) and target.is_inside_tree():
		if target is Camera3D: return target.global_position
		return target.global_position + Vector3.UP * 1.6
	return point


func _process_modification_with_delta(delta: float) -> void:
	var s := get_skeleton()
	if s == null or _head < 0: return
	_clock += delta
	if _clock > _next:
		_next = _clock + _rng.randf_range(.35, 2.6)
		var wide := .035 if _wanted() != Vector3.INF else .16
		_dart = Vector2(_rng.randfn(0, wide), _rng.randfn(0, wide * .5)).limit_length(.32)
	var head := s.get_bone_global_pose(_head)
	var want := _wanted()
	var yaw := 0.0
	var pitch := 0.0
	var eye := Vector2.ZERO
	if want != Vector3.INF and strength > 0.0:
		var to := (s.global_transform.affine_inverse() * want) - (head.origin + Vector3(0, .09, .06))
		var d := head.basis.orthonormalized().inverse() * to
		var y := atan2(d.x, d.z)
		var p := -atan2(d.y, Vector2(d.x, d.z).length())
		if absf(y) < 1.9:
			yaw = clampf(y, -1.05, 1.05) * strength
			pitch = clampf(p, -.5, .55) * strength
	if not free: yaw = 0.0; pitch = 0.0
	var k := 1.0 - exp(-delta * 5.0)
	_yaw = lerpf(_yaw, yaw * .82, k)
	_pitch = lerpf(_pitch, pitch * .75, k)
	if absf(_yaw) + absf(_pitch) > .002:
		var nb := s.get_bone_global_pose(_neck)
		var turn := Basis.from_euler(Vector3(_pitch * .4, _yaw * .4, 0))
		s.set_bone_global_pose(_neck, Transform3D(turn * nb.basis, nb.origin))
		head = s.get_bone_global_pose(_head)
		turn = Basis(head.basis.orthonormalized().y, _yaw * .6) * Basis(head.basis.orthonormalized().x, _pitch * .6)
		s.set_bone_global_pose(_head, Transform3D(turn * head.basis, head.origin))
	eye = Vector2(clampf(yaw - _yaw, -.45, .45), clampf(pitch - _pitch, -.25, .25)) + _dart
	for e: int in _eyes:
		if e >= 0: s.set_bone_pose_rotation(e, s.get_bone_rest(e).basis.get_rotation_quaternion() * Quaternion.from_euler(Vector3(eye.y, eye.x, 0)))
